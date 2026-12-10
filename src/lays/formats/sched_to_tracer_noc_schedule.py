"""The solved-schedule artifact: one JSON file per (arch, trace_dir, layer).

Written by lays.scheduler.artifact.solve_and_cache_schedule (the SNN
scheduler's Gurobi solve); read by the weight-trace generator
(lays.tracer.weight_trace.load_schedule) through read_artifact.
"""

from __future__ import annotations

import json
import hashlib
import pathlib
import tempfile
from dataclasses import dataclass
from typing import Any, Dict

import yaml

from lays.formats.input_to_sched_tracer_workload import build_workload_from_trace
from lays.parser.layer import SNNProb


@dataclass
class ScheduleArtifact:
    """A solved schedule, persisted once per (arch, trace_dir, layer)."""

    arch: str
    trace_dir: str
    layer_name: str
    workload: Dict[str, Any]
    result: Dict[str, Any]  # raw solve_schedule() output (has_solution, strategy, ...)
    dram_num_steps: int
    mode: str = "base"  # winning TrafficMode's .value; default keeps old caches loadable
    arch_yaml_sha256: str = ""
    mapspace_yaml_sha256: str = ""


def sha256_file(path: pathlib.Path | str) -> str:
    """Return the SHA-256 digest of a configuration file's bytes."""
    digest = hashlib.sha256()
    with pathlib.Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_artifact(path: pathlib.Path) -> ScheduleArtifact:
    """Read a persisted ScheduleArtifact back from its JSON file."""
    with open(path) as fh:
        data = json.load(fh)
    return ScheduleArtifact(**data)


def check_schedule_matches_trace(
    schedule_path: pathlib.Path, trace_dir: pathlib.Path, layer_name: str
) -> None:
    """Raise ValueError when the schedule at schedule_path was solved for a
    different workload than trace_dir/meta.json now gives layer_name, e.g.
    one solved before meta.json carried the layer's true COUT."""
    meta = json.loads((pathlib.Path(trace_dir) / "meta.json").read_text())
    try:
        want = build_workload_from_trace(meta, layer_name)["problem"]
    except ValueError as exc:
        raise ValueError(f"schedule {schedule_path}: {exc}") from exc
    doc = json.loads(pathlib.Path(schedule_path).read_text())
    got = doc["workload"]["problem"]
    if got != want:
        diff = ", ".join(f"{k} {got.get(k)} (meta.json: {want.get(k)})"
                         for k in sorted(set(got) | set(want)) if got.get(k) != want.get(k))
        arch = doc.get("result", {}).get("configs", {}).get("arch") or "the arch it was solved with"
        raise ValueError(
            f"stale schedule {schedule_path}: solved for {diff}. It must be re-solved with "
            f"Gurobi against {arch} (result.configs.arch) and written back to its own "
            f"directory: python -m lays.scheduler solve-trace --force --arch-yaml <that arch> "
            f"--cache-dir <schedule root>"
        )


# A workload dict written to a temporary YAML file that is never removed
# (_dump_workload_path) and read back as an SNNProb (_prob_from_workload).
# The scheduler solves from that file (lays.scheduler.artifact.solve_and_cache_schedule);
# the tracer rebuilds the SNNProb of a stored schedule (lays.tracer.weight_trace.load_schedule).

def _dump_workload_path(workload: Dict[str, Any]) -> str:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
        yaml.safe_dump(workload, f)
        return f.name


def _prob_from_workload(workload: Dict[str, Any]) -> SNNProb:
    return SNNProb(pathlib.Path(_dump_workload_path(workload)))
