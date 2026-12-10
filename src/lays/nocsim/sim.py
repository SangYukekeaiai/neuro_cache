"""SNN-CoSA NoC simulator — entry point and public API.

Two calling modes
-----------------
1. **Programmatic** (called by the MIP solver):
   ``run(x, prob, bitwidths, out_file)`` — takes live Gurobi variables.

2. **Standalone CLI** (called from the command line):
   ``python -m lays.nocsim --schedule <json> --layer <yaml>
       --arch <yaml> --out <csv>``
   Reconstructs the schedule from the solver JSON output (no Gurobi
   license needed at replay time) and writes a single ``tc.csv``.

CSV format
----------
Each transaction is written as two lines::

    # <human-readable annotation>
    tc_id,actor_id,op,size,src,dest,dep

Columns
~~~~~~~
* ``tc_id``    — unique integer, 0-based
* ``actor_id`` — originating PE or port id
* ``op``       — 0 UNICAST · 1 MULTICAST · 2 COUNT
* ``size``     — packets (unicast/multicast) or cycles (count)
* ``src``      — space-separated source node ids
* ``dest``     — space-separated destination node ids (empty for COUNT)
* ``dep``      — space-separated prerequisite tc_ids (empty if none)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from typing import Dict, Optional, Tuple

import numpy as np

from lays.parser.layer import (
    SNNProb,
    DIM_T, DIM_WO, DIM_HO, DIM_CIN, DIM_KW, DIM_KH, DIM_COUT,
)
from lays.parser.arch import SNNArch
from lays.parser.bitwidths import SNNBitwidths
from lays.formats.shared_tiles import ArchComputeModel, ComputeCycles

from lays.formats.sched_to_tracer_noc_decode import decode, schedule_from_strategy
from .schedule.buf_spatial import BufSpatial
from lays.formats.sched_to_tracer_noc_steps import StepInfo
from .combine import combine
from .core.noc import NoC


# ---------------------------------------------------------------------------
# Programmatic API  (used by the MIP solver pipeline)
# ---------------------------------------------------------------------------

def _solver_result(data: Dict) -> Dict:
    """Return the solver result block of a loaded schedule JSON.

    A raw ``lays.scheduler solve`` document IS the result: top-level ``status``,
    ``has_solution``, ``objective``, ``strategy``, ``metrics``, ``configs``
    and no ``result`` key. A ``lays.formats.sched_to_tracer_noc_schedule.ScheduleArtifact`` wraps that same
    document under ``"result"`` and adds ``arch``/``trace_dir``/
    ``layer_name``/``workload``/``dram_num_steps``/``mode`` beside it.

    Accepting both here widens what loads and narrows nothing: on a raw
    document ``.get("result", data)`` returns the document itself, which is
    exactly the pre-B179 behavior. The alternative -- migrating one of the
    two producers -- would invalidate every cached artifact already on disk.
    """
    return data.get("result", data)


def run(
    x:         Dict,
    prob:      SNNProb,
    bitwidths: SNNBitwidths,
    out_file:  pathlib.Path,
    y:         Optional[Dict] = None,
    arch:      Optional[SNNArch] = None,
    compute_model: Optional[ArchComputeModel] = None,
    trace:     Optional[np.ndarray] = None,
    cycles_by_step: Optional[Dict[Tuple[int, int], ComputeCycles]] = None,
    dram_bytes: Optional[Dict[str, int]] = None,
) -> Tuple[Dict[str, int], Dict[str, int], Dict[str, int]]:
    """Generate the TC list for one solved MIP result and write it to CSV.

    Args:
        x:         Solved Gurobi binary variables ``{(i, j, n, k): Var}``
                   where ``.X`` holds the solved value (0.0 or 1.0).
        prob:      Parsed SNN layer (prime-factor lists, dimension names).
        bitwidths: Per-variable bit widths (bw_weight, bw_psum, bw_vmem,
                   dram_latency).
        out_file:  Destination CSV path.
        y:         Solved Gurobi y-variables (accepted for API symmetry; not
                   used by the NoC simulator).
        arch:      Parsed arch config. Pass whenever arch.single_node may be
                   True, so combine() can route DRAM<->node transfers
                   directly instead of through a nonexistent Global Buffer.
                   None (default) behaves exactly as before this parameter
                   existed.
        compute_model: Optional per-architecture cycle model, passed straight
                   through to combine(). None (default) behaves exactly as
                   before this parameter existed.
        trace:     Optional real spike trace, passed straight through to
                   combine(). None (default) behaves exactly as before this
                   parameter existed.
        cycles_by_step: Optional ``{(dram_i, noc_i): ComputeCycles}`` table
                   read from the per-step cycles file (sample_NNNNN.json.gz)
                   of this schedule (``lays.formats.tracer_to_noc_step_cycles.load_step_cycles(...).by_step``), passed
                   straight through to combine(). When given it is the cycle
                   source for every step and both compute_model and trace are
                   ignored (ruling U31). None (default) behaves exactly as
                   before this parameter existed.

        dram_bytes: Optional output dictionary filled with per-variable DRAM
                    payload bytes, before packet rounding.

    Returns:
        ``(unicast_hops, multicast_hops, dram_cost)`` — each a dict keyed by
        ``"weight"``/``"psum"``/``"vmem"``, always containing all three keys.
        unicast_hops/multicast_hops total on-chip GB-sourced NoC traffic;
        dram_cost totals DRAM-touching traffic (either direction) weighted
        by dram_latency.
    """
    schedule = decode(x, prob)
    bs       = BufSpatial(schedule, prob)
    si       = StepInfo(schedule, prob)
    gen      = combine(schedule, bs, si, prob, bitwidths, arch=arch,
                       compute_model=compute_model, trace=trace,
                       cycles_by_step=cycles_by_step)
    gen.to_file(out_file)
    if dram_bytes is not None:
        dram_bytes.update(gen.dram_bytes)
    return (gen.unicast_hops, gen.multicast_hops, gen.dram_cost)


def run_from_json(
    schedule_path: pathlib.Path,
    prob:          SNNProb,
    bitwidths:     SNNBitwidths,
    out_file:      pathlib.Path,
    arch:          Optional[SNNArch] = None,
    compute_model: Optional[ArchComputeModel] = None,
    trace:         Optional[np.ndarray] = None,
    cycles_by_step: Optional[Dict[Tuple[int, int], ComputeCycles]] = None,
    dram_bytes: Optional[Dict[str, int]] = None,
) -> Tuple[Dict[str, int], Dict[str, int], Dict[str, int]]:
    """Generate the TC list from a solver JSON output file and write it to CSV.

    This variant requires no Gurobi installation at replay time; the schedule
    is reconstructed from the ``strategy`` block in the JSON.

    Two JSON shapes load: a raw ``lays.scheduler solve`` document, whose top
    level *is* the solver result, and a ``lays.formats.sched_to_tracer_noc_schedule.ScheduleArtifact``, which
    nests that same result under ``"result"`` alongside its own identity
    fields (PROGRESS.md B179).

    Args:
        schedule_path: Path to the solver JSON output (``lays.scheduler solve``)
                       or to a persisted ScheduleArtifact.
        prob:          Parsed SNN layer.
        bitwidths:     Per-variable bit widths.
        out_file:      Destination CSV path.
        arch:          Parsed arch config -- see ``run()``.
        compute_model: Optional per-architecture cycle model -- see ``run()``.
        trace:         Optional real spike trace -- see ``run()``.
        cycles_by_step: Optional per-step cycle table -- see ``run()``.

        dram_bytes: Optional output dictionary filled with per-variable DRAM
                    payload bytes, before packet rounding.

    Returns:
        ``(unicast_hops, multicast_hops, dram_cost)`` — see ``run()``.

    Raises:
        ValueError: If the JSON does not contain a feasible solution.
    """
    with open(schedule_path) as fh:
        data = json.load(fh)

    result = _solver_result(data)
    if not result.get("has_solution"):
        raise ValueError(f"No feasible solution found in {schedule_path}")

    schedule = schedule_from_strategy(result["strategy"], prob)
    bs       = BufSpatial(schedule, prob)
    si       = StepInfo(schedule, prob)
    gen      = combine(schedule, bs, si, prob, bitwidths, arch=arch,
                       compute_model=compute_model, trace=trace,
                       cycles_by_step=cycles_by_step)
    gen.to_file(out_file)
    if dram_bytes is not None:
        dram_bytes.update(gen.dram_bytes)
    return (gen.unicast_hops, gen.multicast_hops, gen.dram_cost)


# ---------------------------------------------------------------------------
# eventsim — compiled discrete-event latency backend (optional)
# ---------------------------------------------------------------------------

_DEFAULT_EVENTSIM_BINARY = pathlib.Path(__file__).parent / "eventsim" / "eventsim"


def run_eventsim(
    csv_path:     pathlib.Path,
    X:            int,
    Y:            int,
    dram_port:    int,
    dram_latency: float,
    binary:       Optional[pathlib.Path] = None,
) -> Dict[str, int]:
    """Invoke the compiled eventsim backend and return its JSON summary.

    eventsim is a separate discrete-event NoC latency simulator (see
    PLAN_eventsim_latency.md) — it reads the same tc.csv this module writes
    and computes a contention-aware total latency, independent of the
    static unicast_hops/multicast_hops/dram_cost metrics from run()/
    run_from_json().

    Args:
        csv_path:     Path to a tc.csv written by run()/run_from_json().
        X, Y:         NoC mesh dimensions (gen.noc.X / gen.noc.Y).
        dram_port:    DRAM port id (gen.noc.dram_port).
        dram_latency: Per-packet DRAM latency multiplier
                      (bitwidths.dram_latency).
        binary:       Path to the compiled eventsim binary. Defaults to
                      the ``eventsim/eventsim`` binary next to this file.

    Returns:
        ``{"total_cycles": int, "unicast_cycles": int, "multicast_cycles":
        int, "count_cycles": int, "dram_cycles": int}``.

    Raises:
        FileNotFoundError: If the eventsim binary hasn't been built.
        subprocess.CalledProcessError: If eventsim exits non-zero.
    """
    binary = binary or _DEFAULT_EVENTSIM_BINARY
    if not binary.exists():
        raise FileNotFoundError(
            f"eventsim binary not found at {binary} -- build it first: "
            f"cd {binary.parent} && make"
        )

    proc = subprocess.run(
        [
            str(binary), str(csv_path),
            "--X", str(X),
            "--Y", str(Y),
            "--dram-port", str(dram_port),
            "--dram-latency", str(dram_latency),
        ],
        capture_output=True, text=True, check=True,
    )
    return json.loads(proc.stdout)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

_DEFAULT_OUT = "outputs/tc.csv"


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
        default=_DEFAULT_OUT,
        metavar="CSV",
        help=f"output CSV path (default: {_DEFAULT_OUT})",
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
