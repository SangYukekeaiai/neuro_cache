"""Command line of the NoC simulator: python -m lays.nocsim.

The arguments (_build_parser) and the entry (main): replay a solved schedule
through lays.nocsim.sim.run_from_json, write the transaction CSV and, with
--simulate, run lays.nocsim.eventsim.run_eventsim.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

from lays.parser.layer import (
    SNNProb,
    DIM_T, DIM_WO, DIM_HO, DIM_CIN, DIM_KW, DIM_KH, DIM_COUT,
)
from lays.parser.arch import SNNArch
from lays.parser.bitwidths import SNNBitwidths
from lays.formats.sched_to_tracer_noc_decode import schedule_from_strategy
from lays.nocsim.core.noc import NoC
from lays.nocsim.eventsim import run_eventsim
from lays.nocsim.sim import _solver_result, run_from_json
from lays.util import data_root

_DEFAULT_OUT = "nocsim/tc.csv"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m lays.nocsim",
        description=(
            "SNN-CoSA NoC simulator: replay a solved schedule and write "
            "the full transaction list to a CSV file."
        ),
    )
    parser.add_argument(
        "--schedule",
        required=True,
        metavar="JSON",
        help="path to the solver JSON output (from `lays.scheduler solve`)",
    )
    parser.add_argument(
        "--layer",
        required=True,
        metavar="YAML",
        help="SNN layer YAML (must match the one used when solving)",
    )
    parser.add_argument(
        "--arch",
        required=True,
        metavar="YAML",
        help="architecture YAML (supplies bit-width information)",
    )
    parser.add_argument(
        "--out",
        default=str(data_root() / _DEFAULT_OUT),
        metavar="CSV",
        help=f"output CSV path (default: $NEURO_CACHE_DATA/{_DEFAULT_OUT})",
    )
    parser.add_argument(
        "--weight-trace",
        metavar="JSON_GZ",
        help=(
            "path to ONE sample's per-step cycles file (sample_NNNNN.json.gz, "
            "written by python -m lays.tracer gen). "
            "Charges every schedule step the per-tile mac_cycles stored in "
            "that file instead of a static formula. One file is one sample, "
            "so there is no --sample flag"
        ),
    )
    parser.add_argument(
        "--simulate",
        action="store_true",
        help=(
            "after writing the CSV, run the compiled eventsim backend "
            "(must be built: cd src/lays/nocsim/eventsim && make) and print "
            "total_cycles"
        ),
    )
    return parser


def main(argv=None) -> int:
    """CLI entry point for the standalone NoC simulator."""
    parser = _build_parser()
    args   = parser.parse_args(argv)

    out_path = pathlib.Path(args.out)

    try:
        prob      = SNNProb(args.layer)
        arch      = SNNArch(args.arch)
        bitwidths = SNNBitwidths(args.arch)
    except (FileNotFoundError, ValueError) as exc:
        print(f"error loading inputs: {exc}", file=sys.stderr)
        return 2

    schedule_path = pathlib.Path(args.schedule)

    cycles_by_step = None
    if args.weight_trace:
        # Imported here, not at module scope: only the CLI -- the one caller
        # that starts from a file path rather than an in-memory table --
        # reads the step-cycles file.
        from lays.formats.tracer_to_noc_step_cycles import load_step_cycles
        try:
            cycles_by_step = load_step_cycles(pathlib.Path(args.weight_trace)).by_step
        except (FileNotFoundError, KeyError, ValueError) as exc:
            print(f"error loading weight trace: {exc}", file=sys.stderr)
            return 2

    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        dram_bytes = {}
        unicast_hops, multicast_hops, dram_cost = run_from_json(
            schedule_path, prob, bitwidths, out_path, arch=arch,
            cycles_by_step=cycles_by_step, dram_bytes=dram_bytes,
        )
    except (FileNotFoundError, ValueError, KeyError) as exc:
        print(f"simulation failed: {exc}", file=sys.stderr)
        return 2

    # Read back the TC count from the written file (line pairs: comment + data)
    lines    = [ln for ln in out_path.read_text().splitlines() if ln and not ln.startswith("#")]
    tc_count = len(lines)

    print(f"transactions  : {tc_count}")
    for var in ("weight", "psum", "vmem"):
        print(
            f"{var:>6}  unicast_hops={unicast_hops[var]:<8} "
            f"multicast_hops={multicast_hops[var]:<8} "
            f"dram_cost={dram_cost[var]:<8} "
            f"dram_bytes={dram_bytes[var]}"
        )
    print(f"output        : {out_path}")
    if cycles_by_step is not None:
        print(
            f"cycle source  : {len(cycles_by_step)} per-step entries from "
            f"{args.weight_trace}"
        )

    if args.simulate:
        # eventsim needs the mesh dimensions and DRAM port id, neither of
        # which run_from_json() exposes. Cheap to recompute (an integer
        # formula, not a re-run of combine()) rather than changing its
        # already-established return shape.
        with open(schedule_path) as fh:
            data = json.load(fh)
        schedule = schedule_from_strategy(_solver_result(data)["strategy"], prob)
        sf = schedule.spatial_factors
        X  = sf[DIM_T] * sf[DIM_WO] * sf[DIM_HO]
        Y  = sf[DIM_CIN] * sf[DIM_KW] * sf[DIM_KH] * sf[DIM_COUT]
        dram_port = NoC(X, Y).dram_port

        try:
            sim_result = run_eventsim(out_path, X, Y, dram_port, bitwidths.dram_latency)
        except FileNotFoundError as exc:
            print(f"eventsim not available: {exc}", file=sys.stderr)
            return 2
        except subprocess.CalledProcessError as exc:
            print(f"eventsim failed: {exc.stderr}", file=sys.stderr)
            return 2

        print()
        print(f"total_cycles  : {sim_result['total_cycles']}")
        print(f"unicast_cycles: {sim_result['unicast_cycles']}")
        print(f"multicast_cycles: {sim_result['multicast_cycles']}")
        print(f"count_cycles  : {sim_result['count_cycles']}")
        print(f"dram_cycles   : {sim_result['dram_cycles']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
