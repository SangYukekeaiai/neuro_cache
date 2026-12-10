"""lays.tracer: the weight-trace generator.

ARCH_NATIVE_BRIDGES names, for each accelerator, the module holding its
reconstruct_samples_native entry point; it is built from
lays.formats.shared_constants.ARCH_NAMES. The tile and compute-model types
(NodeTileSpec, ComputeCycles, ArchComputeModel) are in lays.formats.shared_tiles.
"""

from __future__ import annotations

from lays.formats.shared_constants import ARCH_NAMES

# Canonical arch registry: arch name -> the module holding its
# reconstruct_samples_native entry point. The compiled C++ binary reached
# through that bridge is the only reconstruction path. Module
# path strings, not imports, so this module stays free of arch imports.
# One entry per name in ARCH_NAMES, in that order; each bridge is
# include/archmodels/<name>/native_bridge.py.
ARCH_NATIVE_BRIDGES = {
    name: f"lays.tracer.include.archmodels.{name}.native_bridge" for name in ARCH_NAMES
}
