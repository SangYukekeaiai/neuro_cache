"""Stream mode of `python -m lays.tracer gen` (--stream): one sample written to stdout
as a WCTS stream, nothing materialized. Arguments and entry: __main__.py; the sample
selection (_resolve_samples) comes from generate.py.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

from lays.formats.tracer_to_cache_weight_stream import stream_weight_trace
from lays.formats.sched_to_tracer_noc_schedule import check_schedule_matches_trace
from lays.tracer.weight_trace import (
    load_schedule,
    node_level_spatial_product,
    reconstruct_samples,
)
from lays.formats.input_to_sched_tracer_workload import load_layer_trace
from lays.formats.sched_to_tracer_noc_decode import schedule_from_strategy
from lays.tracer.generate import _resolve_samples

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
