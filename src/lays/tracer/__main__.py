"""Stage 2 of the generate-once weight-trace pipeline: load a Stage-1-cached
schedule (no re-solving, no Gurobi) and reconstruct real captured samples
against it through the arch's native C++ bridge, persisting one JSON per
sample to $NEURO_CACHE_DATA/tracer/weight_traces/<arch>/<trace_dir>/<layer_name>/sample_<i5>.json.gz.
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
module owns only the arguments of gen and the choice of mode; generate.py picks
the combos and samples and sets up the worker pools, stream.py runs --stream.
"""

from __future__ import annotations

import argparse
from typing import List, Optional
from lays.util import data_root, repo_root
ROOT = repo_root()

from lays.formats.shared_constants import ARCH_NAMES
from lays.tracer.generate import SAMPLE_CHUNK_SIZE, run_all_layers, run_one_combo
from lays.tracer.stream import run_stream

# The in-repo traces are a 5-sample subset cut from the full captures
# on Delta; pass --trace-root to use a full capture (see
# examples/input_trace/README.md).
DEFAULT_TRACE_ROOT = ROOT / "examples/input_trace/loas"
DEFAULT_TRACE_DIRS = ["resnet19_T4_n5", "vgg16_T4_n5"]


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
    p.add_argument("--out-dir", default=str(data_root() / "tracer/weight_traces"))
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


if __name__ == "__main__":
    raise SystemExit(main())
