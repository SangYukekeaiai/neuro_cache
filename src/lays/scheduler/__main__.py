#!/usr/bin/env python3
"""Command-line interface for SNN CoSA."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
import traceback
from typing import Any, Dict, Optional

from lays.formats.shared_constants import ARCH_NAMES
from lays.scheduler.report import _print_summary, format_enumeration_summary
from lays.util import data_root, repo_root
# gurobipy is imported only inside the handlers that solve, so --help and the
# skip-cached path of solve-trace run without a Gurobi license.

ROOT = repo_root()
DEFAULT_LAYER = "examples/workloads/sample_snn_layer.yaml"
DEFAULT_ARCH = "examples/arch/spinalflow.yaml"
DEFAULT_DATAFLOW = "examples/node_mapspace/spinalflow.yaml"
DEFAULT_OUT = "scheduler/schedule.json"


def main(argv: Optional[list[str]] = None) -> int:
    """Run the SNN CoSA command-line interface."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "solve":
        return _run_solve(args)
    if args.command == "enumerate":
        return _run_enumerate(args)
    if args.command == "solve-trace":
        return _run_solve_trace(args)

    parser.print_help()
    return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m lays.scheduler",
        description="Solve SNN CoSA mapping schedules.",
    )
    subparsers = parser.add_subparsers(dest="command")

    solve = subparsers.add_parser(
        "solve",
        help="solve one SNN layer schedule and write JSON output",
    )
    solve.add_argument("--layer", default=DEFAULT_LAYER, help="layer YAML path")
    solve.add_argument("--arch", default=DEFAULT_ARCH, help="architecture YAML path")
    solve.add_argument(
        "--dataflow", default=DEFAULT_DATAFLOW, help="dataflow YAML path"
    )
    solve.add_argument("--out", default=str(data_root() / DEFAULT_OUT), help="output JSON path")
    solve.add_argument("--time-limit", type=float, default=None, help="seconds")
    solve.add_argument("--mip-gap", type=float, default=None, help="relative MIP gap")
    solve.add_argument(
        "--solver-log",
        action="store_true",
        help="show Gurobi solver log",
    )

    enum_p = subparsers.add_parser(
        "enumerate",
        help="enumerate all traffic-mode variants and report the globally optimal schedule",
    )
    enum_p.add_argument("--layer", default=DEFAULT_LAYER, help="layer YAML path")
    enum_p.add_argument("--arch", default=DEFAULT_ARCH, help="architecture YAML path")
    enum_p.add_argument(
        "--dataflow", default=DEFAULT_DATAFLOW, help="dataflow YAML path"
    )
    enum_p.add_argument("--out", default=str(data_root() / "scheduler/enumeration.json"), help="output JSON path")
    enum_p.add_argument("--time-limit", type=float, default=None, help="per-mode seconds")
    enum_p.add_argument("--mip-gap", type=float, default=None, help="per-mode relative MIP gap")
    enum_p.add_argument(
        "--solver-log",
        action="store_true",
        help="show Gurobi solver log for each mode",
    )
    enum_p.add_argument(
        "--w-u", type=float, default=0.1,
        help="weight for utilization sum term (default: 0.1)",
    )
    enum_p.add_argument(
        "--w-tr", type=float, default=1.0,
        help="weight for per-variable traffic product sum (default: 1.0)",
    )
    enum_p.add_argument(
        "--w-dl", type=float, default=10.0,
        help="weight for compute-latency delay term (default: 10.0)",
    )

    st = subparsers.add_parser(
        "solve-trace",
        help="solve and cache the schedule of every layer of captured trace dirs",
    )
    st.add_argument("--arch", required=True, choices=sorted(ARCH_NAMES))
    st.add_argument(
        "--arch-yaml", default=None,
        help="hardware configuration (default: examples/arch/loas_inst16_node32kb.yaml "
             "for loas, else examples/arch/<arch>.yaml)",
    )
    st.add_argument(
        "--node-mapspace", default=None,
        help="node mapspace YAML (default: examples/node_mapspace/<arch>.yaml)",
    )
    # The in-repo traces are a 5-sample subset cut from the full captures
    # on Delta; pass --trace-root to use a full capture (see
    # examples/input_trace/README.md).
    st.add_argument("--trace-root", default=str(ROOT / "examples/input_trace/loas"))
    st.add_argument("--trace-dirs", nargs="+", default=["vgg16_T4_n5", "resnet19_T4_n5"])
    st.add_argument(
        "--layers", nargs="+", default=None,
        help="layers to solve; each applies to the trace dirs whose meta.json has it "
             "(default: every valid layer in meta.json)",
    )
    st.add_argument("--cache-dir", required=True)
    st.add_argument(
        "--force", action="store_true",
        help="re-solve and overwrite even if a cached schedule already exists",
    )

    return parser


def _run_solve(args: argparse.Namespace) -> int:
    from gurobipy import GurobiError
    from lays.scheduler.solve import solve_schedule

    try:
        result = solve_schedule(
            layer_path=args.layer,
            arch_path=args.arch,
            dataflow_path=args.dataflow,
            time_limit=args.time_limit,
            mip_gap=args.mip_gap,
            output_flag=args.solver_log,
        )
    except (FileNotFoundError, ValueError, GurobiError) as exc:
        print(f"lays.scheduler solve failed: {exc}", file=sys.stderr)
        return 2

    out_path = pathlib.Path(args.out)
    _write_json(result, out_path)
    _print_summary(result, out_path)
    return 0 if result["has_solution"] else 3


def _run_enumerate(args: argparse.Namespace) -> int:
    from gurobipy import GurobiError
    from lays.scheduler.enumerator import enumerate_modes

    try:
        result = enumerate_modes(
            layer_path=args.layer,
            arch_path=args.arch,
            dataflow_path=args.dataflow,
            w_u=args.w_u,
            w_tr=args.w_tr,
            w_dl=args.w_dl,
            time_limit=args.time_limit,
            mip_gap=args.mip_gap,
            output_flag=args.solver_log,
        )
    except (FileNotFoundError, ValueError, GurobiError) as exc:
        print(f"lays.scheduler enumerate failed: {exc}", file=sys.stderr)
        return 2

    out_path = pathlib.Path(args.out)
    _write_json(result, out_path)
    summary = format_enumeration_summary(result, str(out_path))
    sys.stdout.write(summary)
    out_path.with_suffix(".txt").write_text(summary)
    return 0 if result["best_mode"] else 3


def _default_arch_yaml(args: argparse.Namespace) -> pathlib.Path:
    if args.arch_yaml:
        return pathlib.Path(args.arch_yaml)
    # The 16-node loas arch the tracked schedules were solved with;
    # examples/arch/loas.yaml is the single-node one.
    name = "loas_inst16_node32kb" if args.arch == "loas" else args.arch
    return ROOT / "examples/arch" / f"{name}.yaml"


def _run_solve_trace(args: argparse.Namespace) -> int:
    from lays.formats.sched_to_tracer_noc_schedule import sha256_file
    from lays.scheduler.artifact import solve_and_cache_schedule
    from lays.formats.input_to_sched_tracer_workload import valid_layer_names

    arch = args.arch
    arch_yaml = str(_default_arch_yaml(args))
    node_mapspace = args.node_mapspace or str(ROOT / f"examples/node_mapspace/{arch}.yaml")
    trace_root = pathlib.Path(args.trace_root)
    cache_dir = pathlib.Path(args.cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    metas = {}
    for trace_dir_name in args.trace_dirs:
        with open(trace_root / trace_dir_name / "meta.json") as fh:
            metas[trace_dir_name] = json.load(fh)
    if args.layers:
        unknown = [l for l in args.layers if not any(l in m["layers"] for m in metas.values())]
        if unknown:
            print(f"lays.scheduler solve-trace: no trace dir has layers {unknown}", file=sys.stderr)
            return 2

    rows = []
    for trace_dir_name, meta in metas.items():
        if args.layers:
            layer_names = [l for l in args.layers if l in meta["layers"]]
        else:
            layer_names = valid_layer_names(meta)
        for layer_name in layer_names:
            out_path = cache_dir / arch / trace_dir_name / f"{layer_name}.json"
            row = {"arch": arch, "trace_dir": trace_dir_name, "layer": layer_name}
            if out_path.exists() and not args.force:
                try:
                    cached = json.loads(out_path.read_text())
                    cache_matches_configs = (
                        cached.get("arch_yaml_sha256") == sha256_file(arch_yaml)
                        and cached.get("mapspace_yaml_sha256") == sha256_file(node_mapspace)
                    )
                except (OSError, AttributeError, ValueError):
                    cache_matches_configs = False
                if cache_matches_configs:
                    print(f"  skip (exists): {arch}/{trace_dir_name}/{layer_name}")
                    rows.append({**row, "status": "SKIPPED"})
                    continue
            print(f"  solve: {arch}/{trace_dir_name}/{layer_name} ...")
            try:
                artifact = solve_and_cache_schedule(
                    arch, arch_yaml, node_mapspace, trace_dir_name, layer_name, meta, cache_dir,
                )
                row["status"] = "OK"
                row["dram_num_steps"] = artifact.dram_num_steps
            except ValueError as exc:
                row["status"] = "INFEASIBLE"
                row["error"] = str(exc)
            except Exception as exc:  # noqa: BLE001 -- sweep: record, don't abort
                row["status"] = "ERROR"
                row["error"] = f"{type(exc).__name__}: {exc}"
                traceback.print_exc()
            rows.append(row)

    summary_path = cache_dir / "summary.csv"
    fieldnames = ["arch", "trace_dir", "layer", "status", "dram_num_steps", "error"]
    with open(summary_path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

    n_ok = sum(1 for r in rows if r["status"] == "OK")
    n_skip = sum(1 for r in rows if r["status"] == "SKIPPED")
    n_bad = len(rows) - n_ok - n_skip
    print(f"\n{n_ok} solved, {n_skip} skipped (already cached), {n_bad} infeasible/error "
          f"-> {summary_path}")
    return 1 if n_bad else 0


def _write_json(result: Dict[str, Any], out_path: pathlib.Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    raise SystemExit(main())
