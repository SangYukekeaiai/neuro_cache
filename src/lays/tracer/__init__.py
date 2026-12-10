"""lays.tracer: the weight-trace generator.

ARCH_NATIVE_BRIDGES names, for each accelerator, the module holding its
reconstruct_samples_native entry point. The tile and compute-model types
(NodeTileSpec, ComputeCycles, ArchComputeModel) are in lays.formats.shared_tiles.
"""

from __future__ import annotations

# Canonical arch registry: arch name -> the module holding its
# reconstruct_samples_native entry point. The compiled C++ binary reached
# through that bridge is the only reconstruction path. Module
# path strings, not imports, so this module stays free of arch imports.
ARCH_NATIVE_BRIDGES = {
    "loas": "lays.tracer.include.archmodels.loas.native_bridge",
    "spinalflow": "lays.tracer.include.archmodels.spinalflow.native_bridge",
    "ptb": "lays.tracer.include.archmodels.ptb.native_bridge",
    "gustavsnn": "lays.tracer.include.archmodels.gustavsnn.native_bridge",
    "prosperity": "lays.tracer.include.archmodels.prosperity.native_bridge",
}
