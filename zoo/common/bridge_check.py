"""The bridge check of the wt500 campaign.

Decodes every tile of a solved schedule and checks it against the contracts of
its architecture's native bridge (``check_bridge_compatibility``; one tile at
a time, ``_bridge_tile_violations``). Used by ``zoo/wt500_campaign/run.py``
before a schedule enters the campaign manifest, and by the schedule scripts of
``zoo/fig1_energy_profiling/src/``.
"""

from __future__ import annotations

import pathlib
from typing import Any, Dict, List, Mapping

from lays.parser.layer import (
    DIM_CIN,
    DIM_HO,
    DIM_KH,
    DIM_KW,
    DIM_T,
    DIM_WO,
)
from lays.tracer.weight_trace import load_schedule


def _dim(tile: Any, key: int) -> int:
    return int(tile.node_bound.get(key, 1))


def _offset(tile: Any, key: int) -> int | None:
    value = tile.tile_offset.get(key)
    return None if value is None else int(value)


def _bridge_tile_violations(
    arch: str, tile: Any, problem: Mapping[str, int], tile_index: int,
) -> List[Dict[str, Any]]:
    """Return contract violations for one decoded NodeTileSpec.

    The native bridges do not receive the full schedule, so these conditions
    are intentionally checked here rather than relying on the solver's
    mapspace comments.  In particular, Prosperity accepts a resident CIN
    range: its bridge reconstructs one independent native walk per resident
    channel and concatenates those walks in channel order.
    """
    violations: List[Dict[str, Any]] = []

    def bad(code: str, message: str, **details: Any) -> None:
        violations.append({
            "tile": tile_index,
            "code": code,
            "message": message,
            **details,
        })

    # Every bridge's tile record has a complete kernel window and no kernel
    # offset.  An offset would be ignored by the native bridge.
    for dim, name in ((DIM_KH, "KH"), (DIM_KW, "KW")):
        if _offset(tile, dim) not in (None, 0):
            bad("kernel_offset", f"{name} offset is not supported", dimension=name)
        if _dim(tile, dim) != int(problem[name]):
            bad(
                "kernel_tile_bound",
                f"{name} tile bound is not the full kernel",
                dimension=name,
                bound=_dim(tile, dim),
                expected=int(problem[name]),
            )

    if arch in {"loas", "ptb", "spinalflow"}:
        # Section 8: one output pixel, all resident CIN and T.  The native
        # bridges default an absent HO/WO offset to zero; that is safe exactly
        # when the problem dimension is 1, because zero is then the only
        # possible position.  A split dimension still needs an explicit offset.
        for dim, name in ((DIM_HO, "HO"), (DIM_WO, "WO")):
            if _dim(tile, dim) != 1:
                bad(
                    "pixel_tile_bound",
                    f"{arch} requires one output pixel per tile",
                    dimension=name,
                    bound=_dim(tile, dim),
                )
            if _offset(tile, dim) is None and int(problem[name]) != 1:
                bad(
                    "missing_pixel_offset",
                    f"{arch} requires an explicit {name} tile offset when the problem dimension is split",
                    dimension=name,
                )
        for dim, name in ((DIM_CIN, "CIN"), (DIM_T, "T")):
            if _dim(tile, dim) != int(problem[name]):
                bad(
                    "resident_dimension",
                    f"{arch} requires all {name} values in every tile",
                    dimension=name,
                    bound=_dim(tile, dim),
                    expected=int(problem[name]),
                )
    elif arch == "prosperity":
        # Section 5: Prosperity reuses rows across a block. Each resident CIN
        # is reconstructed as an independent sequential walk, and all T
        # values remain resident in the tile.
        if _dim(tile, DIM_T) != int(problem["T"]):
            bad(
                "prosperity_resident_t",
                "Prosperity bridge requires all T values in every tile",
                bound=_dim(tile, DIM_T),
                expected=int(problem["T"]),
            )
    elif arch == "gustavsnn":
        # Section 5: GustavSNN is the complementary shape -- all CIN resident
        # and exactly one timestep, with HO rows allowed to run in parallel.
        if _dim(tile, DIM_CIN) != int(problem["CIN"]):
            bad(
                "gustavsnn_resident_cin",
                "GustavSNN bridge requires all CIN values in every tile",
                bound=_dim(tile, DIM_CIN),
                expected=int(problem["CIN"]),
            )
        if _dim(tile, DIM_T) != 1:
            bad(
                "gustavsnn_t_per_tile",
                "GustavSNN bridge requires exactly one T per tile",
                bound=_dim(tile, DIM_T),
                expected=1,
            )
    else:  # defensive: the CLI constrains this, but gate helpers are public.
        bad("unknown_arch", f"no bridge contract for {arch}")

    # A dimension that is split across tiles needs an offset in the tile record;
    # otherwise a bridge using .get(..., 0) would replay the first slice.
    for dim, name in (
        (DIM_CIN, "CIN"),
        (DIM_T, "T"),
        (DIM_HO, "HO"),
        (DIM_WO, "WO"),
    ):
        total = int(problem[name])
        bound = _dim(tile, dim)
        if total > bound and _offset(tile, dim) is None:
            bad(
                "missing_split_offset",
                f"{name} is split across tiles but has no tile offset",
                dimension=name,
                bound=bound,
                total=total,
            )

    return violations


def check_bridge_compatibility(
    schedule_path: pathlib.Path,
    arch: str,
) -> Dict[str, Any]:
    """Decode every tile and check the native bridge assumptions."""
    try:
        artifact, prob, tiles = load_schedule(schedule_path)
        problem = artifact.workload["problem"]
        violations: List[Dict[str, Any]] = []
        for index, tile in enumerate(tiles):
            violations.extend(_bridge_tile_violations(arch, tile, problem, index))
        # Duplicate messages for every tile are noisy in a frozen manifest;
        # preserve counts and the first few examples while retaining all codes.
        counts: Dict[str, int] = {}
        for violation in violations:
            counts[violation["code"]] = counts.get(violation["code"], 0) + 1
        return {
            "passed": not violations,
            "tiles_checked": len(tiles),
            "violation_count": len(violations),
            "violation_codes": counts,
            "violations": violations[:32],
        }
    except Exception as exc:  # noqa: BLE001 - gate must record, not hide, bad artifacts
        return {
            "passed": False,
            "tiles_checked": 0,
            "violation_count": 1,
            "violation_codes": {"schedule_decode": 1},
            "violations": [{
                "tile": None,
                "code": "schedule_decode",
                "message": f"{type(exc).__name__}: {exc}",
            }],
        }
