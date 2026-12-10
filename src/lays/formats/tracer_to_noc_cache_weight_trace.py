"""The weight-trace data model: one layer's trace, per tile, per tick, per core.

LayerWeightTrace is built by lays.tracer.weight_trace (assemble_layer_traces,
reconstruct_samples); its cycle counts are written by lays.formats.tracer_to_noc_step_cycles
and its addresses by lays.formats.tracer_to_cache_weight_stream.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class CoreEntry:
    """One core's weight fetches at one tick, within one (dram_i, noc_i)
    tile. weight_addresses is that core's own raw bursted-event list for
    this tick only -- same [kh, kw, cin, cout_start, cout_end] shape as
    TileWeightTrace.weight_addresses, just scoped to one core/one tick.
    core_id decodes via lays.formats.shared_tiles.decode_core_id."""
    core_id: int
    weight_addresses: List[Any]


@dataclass
class TickEntry:
    """All cores' fetches at one tick, within one (dram_i, noc_i) tile. A
    core absent from `cores` had no fetch this tick (e.g. it finished its
    local work for the tile earlier) -- omitted, never padded with an
    empty CoreEntry."""
    tick: int
    cores: List[CoreEntry]

@dataclass
class TileWeightTrace:
    """One (dram_i, noc_i) tile's reconstructed weight fetches, tick-major.
    noc_i is always 0 and ticks always has exactly one core (core_id=0) for
    a single-node schedule -- the degenerate case of this same shape, not a
    separate format."""
    dram_i: int
    noc_i: int
    mac_cycles: int
    lif_cycles: Optional[int]
    ticks: List[TickEntry]


@dataclass
class LayerWeightTrace:
    arch: str
    trace_dir: str
    layer_name: str
    sample_idx: int
    workload_dims: Dict[str, Any]
    dram_num_steps: int
    noc_num_steps: int
    tiles: List[TileWeightTrace]
