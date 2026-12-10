"""Stage 2 of the generate-once weight-trace pipeline: load a Stage-1-cached
schedule (no re-solving, no Gurobi) and reconstruct real captured samples
against it through the arch's native C++ bridge, persisting one JSON per
sample to outputs/weight_traces/<arch>/<trace_dir>/<layer_name>/sample_<i5>.json.gz.
That file holds the sample's per-step cycle counts only (what nocsim reads);
the weight addresses reach the cache simulator through --stream instead.

Two modes:

  One explicit combo (default): reconstructs --n-samples (or an explicit
  --sample-start/--sample-count range) for one --arch/--trace-dir/--layer.
  Parallelizes by chunking SAMPLES across --workers -- the trace for that
  one layer is loaded once per worker (via Pool initargs, not per task) and
  every worker reconstructs a different slice of the same sample list.

  --all-layers: reconstructs the same sample selection across every valid
  layer of both trace dirs for one --arch. Parallelizes by TASK (one
  (trace_dir, layer) per worker) instead, in two passes -- the first
  FIRST_PASS_SAMPLES samples across every layer, then the rest -- so a
  coverage milestone (some samples for every layer) lands before spending
  remaining time going deeper on earlier layers. Each task chunks its own
  samples into SAMPLE_CHUNK_SIZE-sized groups to bound peak memory (a dense
  layer's full per-tile weight-address list for many samples at once can
  OOM); run via srun on a compute node, not the login node, timing on real
  data showed 2-5s/sample per (arch, layer).

Neither mode contains any native-bridge dispatch of its own -- both call
lays.tracer.weight_trace.reconstruct_samples, the single consolidated
dispatcher, and lays.formats.tracer_to_noc_step_cycles.save_step_cycles for persistence. This
module owns only CLI parsing, which combos/samples to iterate, and worker-pool
setup.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import pathlib
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import List, Optional, Sequence

ROOT = pathlib.Path(__file__).resolve().parents[3]

from lays.formats.tracer_to_cache_weight_stream import stream_weight_trace
from lays.formats.tracer_to_noc_step_cycles import save_step_cycles
from lays.formats.sched_to_tracer_noc_schedule import check_schedule_matches_trace
from lays.tracer.weight_trace import (
    load_schedule,
    node_level_spatial_product,
    reconstruct_samples,
    sample_indices,
)
from lays.formats.shared_constants import ARCH_NAMES
from lays.formats.input_to_sched_tracer_workload import load_layer_trace, valid_layer_names
from lays.formats.sched_to_tracer_noc_decode import schedule_from_strategy

# The in-repo traces are a 5-sample subset cut from the full captures
# on Delta; pass --trace-root to use a full capture (see
# examples/input_trace/README.md).
DEFAULT_TRACE_ROOT = ROOT / "examples/input_trace/loas"
DEFAULT_TRACE_DIRS = ["resnet19_T4_n5", "vgg16_T4_n5"]

# Default chunk size for single-combo and --all-layers reconstruction. The
# campaign can lower this explicitly with --sample-chunk-size when its
# allocation needs a smaller native reconstruction batch.
SAMPLE_CHUNK_SIZE = 10
# --all-layers only: samples covered in the first pass across every layer,
# before the second pass fills in the rest of the requested samples.
FIRST_PASS_SAMPLES = 10


# ----------------------------------------------------------------------
# Shared: sample selection
# ----------------------------------------------------------------------

def _resolve_samples(args: argparse.Namespace) -> List[int]:
    if args.sample_count is not None:
        if args.sample_total is not None:
            return sample_indices(n=args.sample_count, seed=args.seed, n_total=args.sample_total)
        return list(range(args.sample_start, args.sample_start + args.sample_count))
    return sample_indices(n=args.n_samples, seed=args.seed,
                          n_total=args.sample_total or 10000)


# ----------------------------------------------------------------------
# Mode 1: one explicit (arch, trace_dir, layer) combo, sample-chunked workers
# ----------------------------------------------------------------------

# Populated once per worker process by _init_worker, read by _process_chunk.
# The parent reads the trace before Pool(...) so forked workers inherit one
# read-only RAM allocation through initargs instead of each copying it.
_STATE = {}


def _init_worker(trace, tiles, arch_name, trace_dir_name, layer_name, workload_dims, dram_num_steps,
                 out_dir, combo_tag="", wave_width=None):
    _STATE["trace"] = trace
    _STATE["tiles"] = tiles
    _STATE["arch_name"] = arch_name
    _STATE["trace_dir_name"] = trace_dir_name
    _STATE["layer_name"] = layer_name
    _STATE["workload_dims"] = workload_dims
    _STATE["dram_num_steps"] = dram_num_steps
    _STATE["out_dir"] = out_dir
    _STATE["combo_tag"] = combo_tag
    _STATE["wave_width"] = wave_width


def _process_chunk(sample_indices: Sequence[int]) -> int:
    layer_traces = reconstruct_samples(
        _STATE["arch_name"], _STATE["trace"], _STATE["tiles"], sample_indices,
        _STATE["trace_dir_name"], _STATE["layer_name"],
        _STATE["workload_dims"], _STATE["dram_num_steps"],
        wave_width=_STATE["wave_width"],
    )
    for lt in layer_traces:
        out_path = (
            _STATE["out_dir"] / _STATE["arch_name"] / _STATE["combo_tag"] / _STATE["trace_dir_name"]
            / _STATE["layer_name"] / f"sample_{lt.sample_idx:05d}.json.gz"
        )
        save_step_cycles(lt, out_path)
    return len(layer_traces)


def _fixed_chunks(seq: List[int], chunk_size: int) -> List[List[int]]:
    return [seq[i:i + chunk_size] for i in range(0, len(seq), chunk_size)]


def run_one_combo(args: argparse.Namespace) -> int:
    trace_root = pathlib.Path(args.trace_root)
    schedule_path = pathlib.Path(args.schedule_cache) / args.arch / args.trace_dir / f"{args.layer}.json"
    if not schedule_path.exists():
        print(f"ERROR: no cached schedule at {schedule_path} -- run python -m lays.scheduler solve-trace first")
        return 1
    try:
        check_schedule_matches_trace(schedule_path, trace_root / args.trace_dir, args.layer)
    except ValueError as e:
        print(f"ERROR: {e}")
        return 1

    out_dir = pathlib.Path(args.out_dir)
    combo_tag = args.combo_tag or ""
    layer_out_dir = out_dir / args.arch / combo_tag / args.trace_dir / args.layer

    requested = _resolve_samples(args)
    if args.force:
        todo = requested
    else:
        todo = [i for i in requested if not (layer_out_dir / f"sample_{i:05d}.json.gz").exists()]
    n_skipped = len(requested) - len(todo)
    if n_skipped:
        print(f"Skipping {n_skipped} already-generated sample(s)")
    if not todo:
        print("Nothing to do.")
        return 0

    artifact, prob, tiles = load_schedule(schedule_path)
    wave_width = (
        node_level_spatial_product(artifact.result["strategy"])
        if args.arch == "gustavsnn" else None
    )
    trace = load_layer_trace(trace_root / args.trace_dir, args.layer, mmap=False)

    print(f"Reconstructing {len(todo)} sample(s) of {args.arch}/{combo_tag}/{args.trace_dir}/{args.layer} "
          f"({len(tiles)} tiles/sample) with {args.workers} worker(s)")

    try:
        if args.workers <= 1:
            _init_worker(trace, tiles, args.arch, args.trace_dir, args.layer,
                         artifact.workload["problem"], artifact.dram_num_steps, out_dir,
                         combo_tag, wave_width)
            n_done = sum(_process_chunk(chunk) for chunk in _fixed_chunks(todo, args.sample_chunk_size))
        else:
            chunks = _fixed_chunks(todo, args.sample_chunk_size)
            # COW sharing of `trace` requires fork; Python 3.14 defaults
            # Linux to forkserver, which would pickle initargs per worker.
            with multiprocessing.get_context("fork").Pool(
                processes=args.workers,
                initializer=_init_worker,
                initargs=(trace, tiles, args.arch, args.trace_dir, args.layer,
                          artifact.workload["problem"], artifact.dram_num_steps, out_dir,
                          combo_tag, wave_width),
            ) as pool:
                n_done = sum(pool.map(_process_chunk, chunks))
    except Exception:
        traceback.print_exc()
        return 1

    print(f"Wrote {n_done} sample(s) to {layer_out_dir}")
    return 0


# ----------------------------------------------------------------------
# Mode 2: --all-layers, task-chunked workers (one (trace_dir, layer) each)
# ----------------------------------------------------------------------

def _layers_for(trace_root: pathlib.Path, trace_dir_name: str) -> List[str]:
    with open(trace_root / trace_dir_name / "meta.json") as fh:
        meta = json.load(fh)
    return valid_layer_names(meta)


def _all_layer_targets(trace_root: pathlib.Path, trace_dirs: Sequence[str]):
    return [
        (trace_dir_name, layer_name)
        for trace_dir_name in trace_dirs
        for layer_name in _layers_for(trace_root, trace_dir_name)
    ]


def _regenerate_layer(arch_name, trace_root, schedule_cache, out_root, trace_dir_name, layer_name, indices,
                      chunk_size=SAMPLE_CHUNK_SIZE):
    """Reconstruct and save whichever of `indices` aren't already saved for
    this (arch, trace_dir, layer). Returns (num_done, seconds)."""
    sched_path = schedule_cache / arch_name / trace_dir_name / f"{layer_name}.json"
    check_schedule_matches_trace(sched_path, trace_root / trace_dir_name, layer_name)
    out_dir = out_root / arch_name / trace_dir_name / layer_name
    out_dir.mkdir(parents=True, exist_ok=True)

    missing = [i for i in indices if not (out_dir / f"sample_{i:05d}.json.gz").exists()]
    if not missing:
        return 0, 0.0

    t0 = time.time()
    artifact, prob, tiles = load_schedule(sched_path)
    wave_width = (
        node_level_spatial_product(artifact.result["strategy"])
        if arch_name == "gustavsnn" else None
    )
    trace = load_layer_trace(trace_root / trace_dir_name, layer_name, mmap=False)
    for chunk_start in range(0, len(missing), chunk_size):
        chunk = missing[chunk_start:chunk_start + chunk_size]
        traces = reconstruct_samples(
            arch_name, trace, tiles, chunk, trace_dir_name, layer_name,
            artifact.workload["problem"], artifact.dram_num_steps,
            wave_width=wave_width,
        )
        for t in traces:
            save_step_cycles(t, out_dir / f"sample_{t.sample_idx:05d}.json.gz")
    return len(missing), time.time() - t0


def _regenerate_one_layer_task(task) -> tuple:
    arch_name, trace_root, schedule_cache, out_root, trace_dir_name, layer_name, indices, chunk_size = task
    n, dt = _regenerate_layer(arch_name, trace_root, schedule_cache, out_root, trace_dir_name, layer_name, indices,
                              chunk_size)
    return trace_dir_name, layer_name, n, dt


def _run_pass(arch_name, trace_root, schedule_cache, out_root, trace_dirs, indices, label, max_workers,
              chunk_size=SAMPLE_CHUNK_SIZE):
    targets = _all_layer_targets(trace_root, trace_dirs)
    print(f"=== {arch_name}: {label} ({len(indices)} samples), "
          f"{len(targets)} layers, {max_workers} workers ===", flush=True)
    tasks = [
        (arch_name, trace_root, schedule_cache, out_root, trace_dir_name, layer_name, indices, chunk_size)
        for trace_dir_name, layer_name in targets
    ]

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_regenerate_one_layer_task, task): task for task in tasks}
        for future in as_completed(futures):
            _, task_trace_dir_name, task_layer_name, _, _, _, _ = futures[future]
            try:
                trace_dir_name, layer_name, n, dt = future.result()
            except Exception as exc:  # noqa: BLE001 -- a real compute-node failure for one layer shouldn't sink the rest
                print(f"  {task_trace_dir_name}/{task_layer_name}: FAILED ({exc!r})", flush=True)
                continue
            if n == 0:
                print(f"  {trace_dir_name}/{layer_name}: already complete, skip", flush=True)
            else:
                print(f"  {trace_dir_name}/{layer_name}: {n} samples in {dt:.1f}s "
                      f"({dt / n:.2f}s/sample)", flush=True)


def run_all_layers(args: argparse.Namespace) -> int:
    import os

    trace_root = pathlib.Path(args.trace_root)
    schedule_cache = pathlib.Path(args.schedule_cache)
    out_root = pathlib.Path(args.out_dir)
    max_workers = args.workers if args.workers > 0 else len(os.sched_getaffinity(0))

    indices = _resolve_samples(args)
    first_pass = indices[:FIRST_PASS_SAMPLES]
    _run_pass(args.arch, trace_root, schedule_cache, out_root, args.trace_dirs,
              first_pass, f"pass 1, first {len(first_pass)}", max_workers, args.sample_chunk_size)
    _run_pass(args.arch, trace_root, schedule_cache, out_root, args.trace_dirs,
              indices, "pass 2, remaining", max_workers, args.sample_chunk_size)
    return 0


# ----------------------------------------------------------------------
# Mode 3: --stream, one WCTS stream on stdout, nothing materialized
# ----------------------------------------------------------------------

def emit_stream(trace, sink, *, n_cores, spatial_factors, dump_path=None, dump_tiles=None) -> int:
    """Writes `trace` as one WCTS stream to the binary file object `sink` and,
    when --dump-trace is set, a second stream to `dump_path` stopping after
    `dump_tiles` tile frames. Returns the total burst count of the stream.

    Not a byte tee, despite the campaign plan's 10.6 wording: a second pass over
    data already in memory produces a VALID short stream instead of a truncated
    one and cannot get the trailer wrong. Its tile frames are byte-identical to
    the ones the consumer saw, which is what 10.6 actually asks for.
    """
    total = stream_weight_trace(trace, sink, n_cores=n_cores,
                                spatial_factors=spatial_factors)
    sink.flush()
    if dump_path is not None:
        with open(dump_path, "wb") as fh:
            stream_weight_trace(trace, fh, n_cores=n_cores,
                                spatial_factors=spatial_factors,
                                max_tiles=dump_tiles)
    return total


def run_stream(args: argparse.Namespace) -> int:
    """One (arch, trace_dir, layer, sample) reconstructed and written straight to
    stdout as a WCTS stream. Every log line goes to stderr, because stdout is the
    pipe the consumer reads."""
    requested = _resolve_samples(args)
    if len(requested) != 1:
        print(f"ERROR: --stream needs exactly one sample, the selection resolved to "
              f"{len(requested)}; use --sample-start N --sample-count 1", file=sys.stderr)
        return 2

    schedule_path = pathlib.Path(args.schedule_cache) / args.arch / args.trace_dir / f"{args.layer}.json"
    if not schedule_path.exists():
        print(f"ERROR: no cached schedule at {schedule_path} -- run python -m lays.scheduler solve-trace first",
              file=sys.stderr)
        return 1
    try:
        check_schedule_matches_trace(
            schedule_path, pathlib.Path(args.trace_root) / args.trace_dir, args.layer)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    artifact, prob, tiles = load_schedule(schedule_path)
    wave_width = (
        node_level_spatial_product(artifact.result["strategy"])
        if args.arch == "gustavsnn" else None
    )
    # n_cores is the MACHINE size, so it comes from the schedule's spatial
    # unrolling rather than from max(core_id) in the data, which undercounts
    # whenever some core drew no work. schedule_from_strategy is pure, so
    # rebuilding it here costs nothing beyond what load_schedule already did.
    # nocsim's dim indices are lays.parser.layer's DIM_* (0=KH .. 6=T), which are
    # the WCTS wire codes, so spatial_factors passes through untranslated.
    schedule = schedule_from_strategy(artifact.result["strategy"], prob)
    spatial_factors = dict(schedule.spatial_factors)
    n_cores = 1
    for factor in spatial_factors.values():
        n_cores *= factor

    trace = load_layer_trace(pathlib.Path(args.trace_root) / args.trace_dir,
                             args.layer, mmap=False)
    print(f"Streaming {args.arch}/{args.trace_dir}/{args.layer} sample {requested[0]} "
          f"({len(tiles)} tiles, {n_cores} cores)", file=sys.stderr)

    layer_traces = reconstruct_samples(
        args.arch, trace, tiles, requested, args.trace_dir, args.layer,
        artifact.workload["problem"], artifact.dram_num_steps,
        wave_width=wave_width,
    )
    total = emit_stream(layer_traces[0], sys.stdout.buffer, n_cores=n_cores,
                        spatial_factors=spatial_factors,
                        dump_path=args.dump_trace, dump_tiles=args.dump_trace_tiles)
    print(f"Streamed {total} burst(s)", file=sys.stderr)
    return 0


# ----------------------------------------------------------------------

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m lays.tracer")
    subparsers = parser.add_subparsers(dest="command", required=True)
    p = subparsers.add_parser("gen", help="reconstruct weight traces from cached schedules",
                              description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--arch", required=True, choices=sorted(ARCH_NAMES))
    p.add_argument("--all-layers", action="store_true",
                   help="Reconstruct every valid layer of --trace-dirs instead of one --trace-dir/--layer combo.")
    p.add_argument("--trace-dir", help="e.g. vgg16_T4_n5 (single-combo mode only)")
    p.add_argument("--layer", help="e.g. layer_01_features_3 (single-combo mode only)")
    p.add_argument("--trace-dirs", nargs="+", default=DEFAULT_TRACE_DIRS,
                   help="--all-layers mode only (default: both).")
    p.add_argument("--trace-root", default=str(DEFAULT_TRACE_ROOT))
    p.add_argument("--schedule-cache", default=str(ROOT / "examples/schedules"))
    p.add_argument("--out-dir", default=str(ROOT / "outputs/weight_traces"))
    p.add_argument("--combo-tag", default="",
                   help="Optional path segment inserted as <out-dir>/<arch>/<combo-tag>/<trace-dir>/<layer>/ "
                        "(single-combo mode only). Disambiguates output across arch-config sweeps (e.g. "
                        "different instances/node/noc sizes) that reuse the same --schedule-cache directory "
                        "structure otherwise. Empty (default) reproduces the original "
                        "<out-dir>/<arch>/<trace-dir>/<layer>/ layout exactly.")
    p.add_argument("--sample-start", type=int, default=0)
    p.add_argument("--sample-count", type=int,
                   help="Explicit sample range (or selected count with --sample-total) in single-combo mode; mutually exclusive with --n-samples.")
    p.add_argument("--sample-total", type=int,
                   help="Total samples for sample_indices selection; with --sample-count, selects that many from range(sample-total).")
    p.add_argument("--n-samples", type=int, default=100,
                   help="Fixed, reproducible n-sample subset (lays.tracer.weight_trace.sample_indices); "
                        "n=100 (the default) is the canonical subset. Default: 100.")
    p.add_argument("--seed", type=int, default=0, help="Seed for the samples beyond the canonical 100.")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--sample-chunk-size", type=int, default=SAMPLE_CHUNK_SIZE,
                   help="samples per native reconstruction call (default: %(default)s)")
    p.add_argument("--force", action="store_true", help="Regenerate samples even if already present.")
    p.add_argument("--stream", action="store_true",
                   help="Emit one WCTS stream (the weight addresses) on stdout instead of writing "
                        "sample_NNNNN.json.gz per-step cycle files. Requires exactly one (arch, trace-dir, layer, sample) to be "
                        "selected; every log line goes to stderr.")
    p.add_argument("--dump-trace", metavar="PATH",
                   help="With --stream: also write the stream to PATH, byte-identical to what the "
                        "consumer sees. Off by default, so the normal path materializes nothing.")
    p.add_argument("--dump-trace-tiles", type=int, metavar="N",
                   help="With --dump-trace: stop the dump after N tile frames and write the "
                        "trailer, so it is a valid short stream.")
    args = parser.parse_args(argv)

    if args.sample_count is not None and args.n_samples != 100:
        p.error("specify --sample-count or --n-samples, not both")
    if args.sample_total is not None and args.sample_total < 1:
        p.error("--sample-total must be positive")
    if args.sample_total is not None and args.sample_count is not None and args.sample_count < 100:
        p.error("--sample-count must be at least 100 with --sample-total")
    if args.sample_chunk_size < 1:
        p.error("--sample-chunk-size must be positive")
    if args.sample_total is not None and args.sample_start != 0:
        p.error("--sample-start cannot be combined with --sample-total")
    if args.dump_trace_tiles is not None and not args.dump_trace:
        p.error("--dump-trace-tiles needs --dump-trace")
    if args.stream:
        if args.all_layers:
            p.error("--stream emits one stream for one layer; --all-layers selects many")
        if args.workers > 1:
            p.error("--stream is serial: N workers cannot share one stdout pipe. Run N "
                    "independent producer-consumer pipeline pairs instead (campaign plan 10.4).")
        if not args.trace_dir or not args.layer:
            p.error("--trace-dir and --layer are required with --stream")
        return args
    if args.dump_trace:
        p.error("--dump-trace only applies to --stream")
    if args.all_layers:
        if args.sample_count is not None:
            p.error("--sample-count is not supported with --all-layers; use --n-samples")
        if args.trace_dir or args.layer:
            p.error("--trace-dir/--layer are not used with --all-layers; use --trace-dirs")
    else:
        if not args.trace_dir or not args.layer:
            p.error("--trace-dir and --layer are required unless --all-layers is set")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.stream:
        return run_stream(args)
    if args.all_layers:
        return run_all_layers(args)
    return run_one_combo(args)
