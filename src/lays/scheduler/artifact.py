"""The solved-schedule artifact: one JSON file per (arch, trace_dir, layer).

Written by solve_and_cache_schedule (the SNN scheduler's Gurobi solve);
read by the weight-trace generator (lays.tracer.weight_trace.load_schedule)
through read_artifact.
"""

from __future__ import annotations

import json
import pathlib
import tempfile
from dataclasses import asdict
from typing import Any, Dict

import yaml

from lays.formats.input_to_sched_tracer_workload import build_workload_from_trace
from lays.formats.sched_to_tracer_noc_schedule import ScheduleArtifact, sha256_file
from lays.formats.sched_to_tracer_noc_decode import schedule_from_strategy
from lays.parser.layer import SNNProb

# lays.scheduler.solve is imported lazily, inside solve_and_cache_schedule only:
# it pulls in gurobipy at module load, and everything else in this module
# (the two workload helpers) has no need for Gurobi.

def _dump_workload_path(workload: Dict[str, Any]) -> str:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.safe_dump(workload, f)
        return f.name


def _prob_from_workload(workload: Dict[str, Any]) -> SNNProb:
    return SNNProb(pathlib.Path(_dump_workload_path(workload)))


def solve_and_cache_schedule(
    arch_name: str,
    arch_yaml: str,
    dataflow_yaml: str,
    trace_dir_name: str,
    layer_name: str,
    meta: Dict[str, Any],
    cache_dir: pathlib.Path,
) -> ScheduleArtifact:
    """Solve one (arch, layer)'s schedule across every TrafficMode, keep the
    winner by the CoSA reference score
    (w_u*util_sum + w_tr*tr_sum + w_dl*delay, lower is better), and persist
    it to cache_dir/<arch>/<trace_dir>/<layer_name>.json. Always re-solves --
    callers wanting skip-existing behavior should check for that file
    themselves first, matching every other skip-existing check in this
    pipeline (see tracer/cli.py).

    BASE is always feasible (unconstrained) but is not special-cased, and
    it does sometimes win: over the wt500 campaign's 437 solved (arch,
    layer) pairs (2026-11-11) BASE won 20, against gb_oooo 237, gb_oook
    152, dram_oook 15, dram_ooot 12 and gb_ooot 1.  See
    ``solve_best_schedule`` in scheduler/solve.py for the breakdown.  BASE
    loses on most layers because its objective has no credit for the
    psum/vmem DRAM-traffic elimination the other modes' loop-order
    constraints unlock; that is a tendency, not a rule.

    Raises ValueError if EVERY mode is infeasible (callers sweeping many
    layers should catch this and record it, not let it abort the sweep).
    """
    from lays.scheduler.solve import solve_best_schedule  # lazy: see module-level comment

    workload = build_workload_from_trace(meta, layer_name)
    layer_path = _dump_workload_path(workload)
    prob = SNNProb(pathlib.Path(layer_path))

    try:
        best_mode, best_result = solve_best_schedule(layer_path, arch_yaml, dataflow_yaml)
    except ValueError as exc:
        raise ValueError(
            f"solve_and_cache_schedule: infeasible for {arch_name}/{trace_dir_name}/{layer_name} "
            f"(every TrafficMode infeasible)"
        ) from exc
    schedule = schedule_from_strategy(best_result["strategy"], prob)

    artifact = ScheduleArtifact(
        arch=arch_name,
        trace_dir=trace_dir_name,
        layer_name=layer_name,
        workload=workload,
        result=best_result,
        dram_num_steps=schedule.dram_num_steps,
        mode=best_mode.value,
        arch_yaml_sha256=sha256_file(arch_yaml),
        mapspace_yaml_sha256=sha256_file(dataflow_yaml),
    )
    out_path = cache_dir / arch_name / trace_dir_name / f"{layer_name}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as fh:
        json.dump(asdict(artifact), fh, indent=1)
    return artifact
