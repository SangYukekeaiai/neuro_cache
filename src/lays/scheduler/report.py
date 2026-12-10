"""Printing for `python -m lays.scheduler` (command line: __main__.py): the solve summary
(_print_summary) and the enumeration summary (format_enumeration_summary and its helpers).
Imports only the standard library, so loading it never loads gurobipy."""

from __future__ import annotations

import contextlib
import io
import pathlib
from typing import Any, Dict, List


def _print_summary(result: Dict[str, Any], out_path: pathlib.Path) -> None:
    status = result["status"]
    objective = result["objective"]
    print(f"status: {status}")
    if objective is not None:
        print(f"objective: {objective:.6f}")
    print(f"output: {out_path}")


_WRAP_WIDTH = 80


def _print_enumeration_summary(result: Dict[str, Any], out_path: pathlib.Path) -> None:
    w = result["weights"]
    print(f"weights: w_u={w['w_u']}  w_tr={w['w_tr']}  w_dl={w['w_dl']}")
    print()

    candidates = sorted(
        result["candidates"],
        key=lambda c: (c["comparison_score"] is None, c["comparison_score"] or 0),
    )
    best_mode = result["best_mode"]

    for rank, c in enumerate(candidates, 1):
        marker = "*" if c["mode"] == best_mode else " "
        score_str = (
            f"score={c['comparison_score']:.4e}"
            if c["comparison_score"] is not None
            else "infeasible"
        )
        print(f"#{rank}{marker} {c['mode']:<22}  {score_str}  {c['status']}")

        if c.get("strategy"):
            s = c["strategy"]
            _print_wrapped("  dram: ", _fmt_perm(s["DRAM"]["temporal_permutation"]["loops"]))
            _print_wrapped("  gb:   ", _fmt_perm(s["NoCLevel"]["temporal_permutation"]["loops"]))
            _print_wrapped("  sp:   ", _fmt_unordered(s["NoCLevel"]["spatial_splitting"]["loops"]))
            _print_wrapped("  node: ", _fmt_unordered(s["NodeLevel"]["temporal_tile"]["factors"]))
            pe_sp = _fmt_unordered(s["NodeLevel"]["spatial_split"]["factors"])
            if pe_sp != "none":
                _print_wrapped("  pe_sp:", pe_sp)

        if c.get("metrics"):
            m = c["metrics"]
            util_total = sum(m["util"].values())
            traffic_total = sum(
                m["util"][v] * m["spatial_cost"][v] * m["temporal_traffic"][v]
                for v in m["util"]
            )
            cap = m.get("capacity")
            if cap:
                cap_total = sum(cap.values())
                util_str = (
                    f"{_autoscale(util_total)}/{_autoscale(cap_total)}"
                    f" ({100 * util_total / cap_total:.0f}%)"
                )
            else:
                util_str = _autoscale(util_total)
            print(
                f"  latency={m['delay']:,}  "
                f"traffic={_autoscale(traffic_total)}  "
                f"util={util_str}"
            )
            if cap:
                parts = [
                    f"{v}={_autoscale(m['util'][v])}/{_autoscale(cap[v])}"
                    f" ({100 * m['util'][v] / cap[v]:.0f}%)"
                    for v in m["util"]
                ]
                print("  util/cap: " + "  ".join(parts))

            tr_per_var = {
                v: m["util"][v] * m["spatial_cost"][v] * m["temporal_traffic"][v]
                for v in m["util"]
            }
            tr_parts = [f"{v}={_autoscale(tr_per_var[v])}" for v in tr_per_var]
            print("  traffic/: " + "  ".join(tr_parts))

        print()

    if best_mode:
        print(f"best: {best_mode}  score={result['best_comparison_score']:.4e}")
    else:
        print("no feasible solution found")
    print(f"output: {out_path}")


def format_enumeration_summary(result: Dict[str, Any], label: str = "") -> str:
    """Return the full enumeration summary as a formatted string.

    label is appended as the final "output: <label>" line; pass an empty
    string to omit it (e.g. when the caller will write the text elsewhere).
    """
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        _print_enumeration_summary(result, label)
    return buf.getvalue()


def _fmt_perm(loops: List[Dict[str, Any]]) -> str:
    """Format temporal permutation loops, fusing only adjacent same-dim entries."""
    if not loops:
        return "none"
    dims: List[str] = []
    sizes: List[int] = []
    for loop in loops:
        if dims and dims[-1] == loop["dim"]:
            sizes[-1] *= loop["size"]
        else:
            dims.append(loop["dim"])
            sizes.append(loop["size"])
    return " → ".join(f"{d}={s}" for d, s in zip(dims, sizes))


def _fmt_unordered(loops: List[Dict[str, Any]]) -> str:
    """Format unordered factors (spatial/node tile), fusing all same-dim entries."""
    if not loops:
        return "none"
    totals: Dict[str, int] = {}
    order: List[str] = []
    for loop in loops:
        dim, size = loop["dim"], loop["size"]
        if dim not in totals:
            totals[dim] = 1
            order.append(dim)
        totals[dim] *= size
    return "  ".join(f"{d}={totals[d]}" for d in order)


def _autoscale(value: float) -> str:
    """Auto-scale a byte count to a human-readable string."""
    for unit, threshold in [("GB", 1 << 30), ("MB", 1 << 20), ("KB", 1 << 10)]:
        if value >= threshold:
            return f"{value / threshold:.1f} {unit}"
    return f"{value:.0f} B"


def _print_wrapped(prefix: str, content: str) -> None:
    """Print prefix+content, wrapping at ' → ' boundaries when over _WRAP_WIDTH."""
    if len(prefix) + len(content) <= _WRAP_WIDTH:
        print(prefix + content)
        return
    indent = " " * len(prefix)
    tokens = content.split(" → ")
    line = prefix
    for i, tok in enumerate(tokens):
        sep = " → " if i < len(tokens) - 1 else ""
        if line != prefix and len(line) + len(tok) + len(sep) > _WRAP_WIDTH:
            print(line)
            line = indent + tok + sep
        else:
            line += tok + sep
    print(line)
