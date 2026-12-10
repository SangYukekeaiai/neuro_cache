"""SNN-CoSA NoC simulator — public API (command line: __main__.py; eventsim backend: eventsim.py).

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

import json
import pathlib
from typing import Dict, Optional, Tuple

import numpy as np

from lays.parser.layer import SNNProb
from lays.parser.arch import SNNArch
from lays.parser.bitwidths import SNNBitwidths
from lays.formats.shared_tiles import ArchComputeModel, ComputeCycles

from lays.formats.sched_to_tracer_noc_decode import decode, schedule_from_strategy
from .buf_spatial import BufSpatial
from lays.formats.sched_to_tracer_noc_steps import StepInfo
from .combine import combine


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
