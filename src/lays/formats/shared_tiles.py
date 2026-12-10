"""Derives one real NodeTileSpec per (dram_i, noc_i, core_id) from a solved
Schedule, with node_bound[dim] = total[dim] // (dram_temporal[dim] *
noc_temporal[dim] * spatial_factors[dim]) (see iter_node_tiles).

For a single_node arch, NoCLevel is empty/irrelevant and every node visit
is fully resident at NodeLevel EXCEPT whatever the MIP pushed to DRAM --
so node_bound[dim] (the width this dim occupies at every node visit,
INCLUDING both spatial fanout and any leftover NodeLevel-temporal
multiplier) is simply the dimension's total divided by whatever fraction
of it was pushed to DRAM-temporal:

    node_bound[dim] = total[dim] // dram_temporal_total[dim]

This differs from lays.nocsim.dense_model.DenseStaticComputeModel's node_j,
which ADDITIONALLY divides out spatial_factors[dim] and any NoC-temporal
factor -- appropriate there because spatial fanout across PEs doesn't
cost extra MAC cycles, but wrong here: NodeTileSpec.node_bound must
describe the tile's actual real-trace RESIDENCY width -- what
a native tile reconstruction slices out of the trace, and what each
bridge's burst spans (e.g. SpinalFlow's burst covers the tile's "whole assigned
output-channel range" -- the full spatial width, not 1 per PE). Tracing
through PTB's `active_rows = min(tile.node_bound[DIM_COUT], PE_ROWS_MAX)`
and every arch's existing "COUT costs zero/clamped cycles regardless of
magnitude" convention confirms this: node_bound[dim] must include the
full spatial fanout, dividing out ONLY whatever the MIP actually pushed
to DRAM for that dim.

tile_offset[dim] only varies across dims that appear in
schedule.dram_temporal_loops -- the only thing that changes from one node
visit to the next for a single_node arch (NodeLevel/NoCLevel factors are
the same resident block on every visit).
"""

from __future__ import annotations

import operator
from dataclasses import dataclass
from functools import reduce
from typing import Any, Dict, Iterator, List, Optional, Protocol, Sequence

from lays.parser.layer import (
    SNNProb,
    DIM_T, DIM_WO, DIM_HO, DIM_CIN, DIM_KW, DIM_KH, DIM_COUT,
)

from lays.formats.sched_to_tracer_noc_decode import Schedule, dim_totals
from lays.formats.sched_to_tracer_noc_steps import StepInfo, _decode_dim  # _decode_dim is private to sched_to_tracer_noc_steps.py --
# reused directly rather than re-deriving its mixed-radix decoding a second
# time (matches this codebase's tolerance for a tiny private cross-module
# import over duplicating nontrivial logic).

# core_id mixed-radix order, inner -> outer. Deliberately matches combine.py's
# Way-2 NoC layout (X = T*WO*HO, Y = CIN*KW*KH*COUT) so a core_id decomposes
# directly into NoC.get_xy's pe_id = x + y*X scheme with no separate
# translation layer, if a later stage wants NoC-hop consistency.
_CORE_ID_ORDER = [DIM_T, DIM_WO, DIM_HO, DIM_CIN, DIM_KW, DIM_KH, DIM_COUT]


def encode_core_id(idx: Dict[int, int], spatial_factors: Dict[int, int]) -> int:
    """Inverse of decode_core_id: a per-dim spatial index -> one flat core_id."""
    core_id = 0
    running_base = 1
    for d in _CORE_ID_ORDER:
        core_id += idx.get(d, 0) * running_base
        running_base *= spatial_factors.get(d, 1)
    return core_id


def decode_core_id(core_id: int, spatial_factors: Dict[int, int]) -> Dict[int, int]:
    """Flat core_id -> {dim: spatial index}, one entry per dim in
    _CORE_ID_ORDER. A dim with spatial_factors[dim] in (missing, 1)
    contributes radix 1 and always decodes to index 0 -- no special-casing
    needed for schedules that don't spatially split every dim."""
    idx: Dict[int, int] = {}
    rem = core_id
    for d in _CORE_ID_ORDER:
        radix = spatial_factors.get(d, 1)
        idx[d] = rem % radix
        rem //= radix
    return idx


def iter_node_tiles(schedule: Schedule, prob: SNNProb) -> Iterator[NodeTileSpec]:
    """Yield one NodeTileSpec per (dram_i, noc_i, core_id), in solved-schedule
    order. Degenerates exactly to the original single-node-only behavior
    (one NodeTileSpec per dram_i, noc_i=0, core_id=0) whenever
    schedule.noc_temporal_loops is empty and schedule.spatial_factors is
    trivial (all 1) -- true for every single_node schedule, since NoCLevel
    is empty/irrelevant there.

    node_bound[dim] now divides out DRAM-temporal, NoC-temporal, AND spatial
    (inter-core) factors -- single-node only ever divided out DRAM-temporal,
    since NoCLevel is empty there. tile_offset[dim] additively composes a
    spatial slice offset (which core owns this dim's slice) with the
    existing per-tile temporal offset (dram + noc), since a dim can be both
    spatially split across cores and still temporally stepped within one
    core's own slice.

    Args:
        schedule: decoded Schedule (from decode() or schedule_from_strategy()).
        prob:     parsed SNN layer (prob.prob_factors gives each dim's total
                  as a prime-factor list).

    Yields:
        NodeTileSpec(dram_i, noc_i, core_id, node_bound, tile_offset,
        is_last_K), one per (dram_i, noc_i, core_id) triple.
    """
    si = StepInfo(schedule, prob)
    dram_t = dim_totals(schedule.dram_temporal_loops)
    noc_t = dim_totals(schedule.noc_temporal_loops)
    spatial = schedule.spatial_factors

    node_bound: Dict[int, int] = {}
    for j, factors in enumerate(prob.prob_factors):
        total_j = reduce(operator.mul, factors, 1)
        divisor = dram_t.get(j, 1) * noc_t.get(j, 1) * spatial.get(j, 1)
        node_bound[j] = max(total_j // divisor, 1)

    offset_dims: List[int] = []
    for item in schedule.dram_temporal_loops + schedule.noc_temporal_loops:
        if item.dim not in offset_dims:
            offset_dims.append(item.dim)
    for j, factor in spatial.items():
        if factor > 1 and j not in offset_dims:
            offset_dims.append(j)

    num_cores = reduce(operator.mul, spatial.values(), 1)

    for dram_i in range(schedule.dram_num_steps):
        for noc_i in range(schedule.noc_num_steps):
            # Combined (DRAM + NoC) K-position -- correct for both single-
            # node (noc_temporal_loops empty, noc_i always 0, coincides
            # exactly with the old DRAM-only si.dram_k_position(dram_i)) and
            # multi-node (where K may be a NoC-temporal dim, which the old
            # DRAM-only call would silently mis-flag).
            _, is_last_K = si.k_position(dram_i, noc_i)
            for core_id in range(num_cores):
                core_idx = decode_core_id(core_id, spatial)
                tile_offset = {
                    j: (
                        core_idx.get(j, 0) * node_bound[j] * noc_t.get(j, 1) * dram_t.get(j, 1)
                        + _decode_dim(noc_i, schedule.noc_temporal_loops, j) * node_bound[j] * dram_t.get(j, 1)
                        + _decode_dim(dram_i, schedule.dram_temporal_loops, j) * node_bound[j]
                    )
                    for j in offset_dims
                }
                yield NodeTileSpec(
                    dram_i=dram_i,
                    noc_i=noc_i,
                    core_id=core_id,
                    node_bound=dict(node_bound),
                    tile_offset=tile_offset,
                    is_last_K=is_last_K,
                )


# ArchComputeModel: pluggable, trace-driven per-node cycle counts.
#
# Replaces combine.py's static dense-tile formula with an architecture-
# specific model that derives MAC/LIF cycle counts (and, for a real trace-
# driven model, the weight addresses touched) from an actual spike trace.
#
# NodeTileSpec identifies which slice of a real trace one node-level tile
# covers, using the same dimension indices as lays.parser.layer
# (DIM_KH, DIM_KW, DIM_CIN, DIM_COUT, DIM_HO, DIM_WO, DIM_T):
#
#   node_bound[dim]  -- how many values of `dim` this tile spans
#   tile_offset[dim] -- the starting index into the real trace for `dim`
#
# The default model (lays.nocsim.dense_model.DenseStaticComputeModel) ignores the
# real trace and both NodeTileSpec fields entirely, returning the same
# static value for every tile -- see its docstring. A real model (e.g.
# lays.tracer.include.archmodels.spinalflow) uses them to slice the trace and reconstruct that
# tile's actual spike sequence.


@dataclass(frozen=True)
class NodeTileSpec:
    dram_i: int
    node_bound: Dict[int, int]
    tile_offset: Dict[int, int]
    is_last_K: bool
    noc_i: int = 0
    core_id: int = 0
    """noc_i/core_id default to 0 so every existing single-node call site
    (which never passes them) is unaffected. See
    lays.formats.shared_tiles.iter_node_tiles's multi-node generalization --
    single-node schedules always yield noc_i=0, core_id=0 (one core),
    identical to this dataclass's pre-multi-node shape."""


@dataclass
class ComputeCycles:
    mac_cycles: int
    lif_cycles: Optional[int] = None
    """None means this architecture has no meaningful split between MAC
    and LIF cycles -- mac_cycles just holds the tile's total_cycle_count.
    This is the general case for single-node/pipelined architectures where
    MAC and LIF work are interleaved per PE rather than separated along a
    schedule-level VAR_VMEM dimension (e.g. PTB, see tracer/include/archmodels/ptb/).
    combine.py treats None as contributing 0 additional LIF-transaction
    cycles."""


class ArchComputeModel(Protocol):
    """Per-architecture plugin, called once per node-level tile."""

    def format_input(self, trace: Any, tile: NodeTileSpec) -> Any:
        """Slice/reconstruct this tile's real-trace-derived representation."""
        ...

    def format_input_batch(self, trace: Any, tile: NodeTileSpec, batch_indices: Sequence[int]) -> List[Any]:
        """Same as format_input, for every sample in batch_indices at once
        (one vectorized reconstruction pass instead of len(batch_indices)
        separate format_input calls). output[i] corresponds to
        batch_indices[i]."""
        ...

    def compute_cycles(self, packed: Any, tile: NodeTileSpec) -> ComputeCycles:
        """Derive this tile's (mac_cycles, lif_cycles) from format_input's output."""
        ...

    def weight_addresses(self, packed: Any, tile: NodeTileSpec) -> List[Any]:
        """Ordered weight addresses this tile touches (this arch's own
        native address traversal, wrapped). Not consumed by combine.py's
        transaction generator (which still uses byte-size accounting) --
        exists so the locality analyzer has one per-arch entry point for
        both timing and addressing, instead of reaching around the
        Protocol into each arch's raw native generator.
        """
        ...

    def weight_ticks(self, packed: Any, tile: NodeTileSpec) -> List[int]:
        """Per-tile-local cycle index (0-based, restarting at 0 for every
        tile) at which each corresponding entry of weight_addresses(...)
        was fetched -- same length and order as weight_addresses(...), so
        callers zip the two to know which addresses shared a cycle.

        For every architecture except GustavSNN, weight fetches are
        strictly one per cycle by construction of that architecture's own
        compute_cycles model (LoAS/PTB: one burst per surviving reduction-
        index row, already covering the full T range per burst;
        SpinalFlow/Prosperity: one event/residual-bit per cycle), so this
        is just range(len(weight_addresses(packed, tile))). GustavSNN is
        the one case with genuine same-cycle parallelism: up to
        the configured wave-width number of submatrices each advance their
        own line pointer every cycle, so multiple addresses can share a tick
        -- see the GustavSNN native bridge's wave assignment.
        """
        ...
