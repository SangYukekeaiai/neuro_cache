"""File mode of `python -m lays.tracer gen`: one combo (a pool of workers over chunks
of samples) or --all-layers (a pool of workers over layers), writing one step-cycles
file per sample. The worker initializer, its _STATE and the functions the pools run
are all here, so the workers find them by qualified name. _resolve_samples is here
too; stream.py imports it from this module. Arguments and entry: __main__.py.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import pathlib
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import List, Sequence

from lays.formats.tracer_to_noc_step_cycles import save_step_cycles
from lays.formats.sched_to_tracer_noc_schedule import check_schedule_matches_trace
from lays.tracer.weight_trace import (
    load_schedule,
    node_level_spatial_product,
    reconstruct_samples,
    sample_indices,
)
from lays.formats.input_to_sched_tracer_workload import load_layer_trace, valid_layer_names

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
            _, _, _, _, task_trace_dir_name, task_layer_name, _, _ = futures[future]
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
