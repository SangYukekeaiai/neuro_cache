"""eventsim -- compiled discrete-event latency backend (optional).

run_eventsim starts the C++ event simulator (the eventsim/eventsim binary,
built in the eventsim/ folder next to this file) on a tc.csv written by
lays.nocsim.sim and reads back the cycle totals it prints as JSON.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
from typing import Dict, Optional


_DEFAULT_EVENTSIM_BINARY = pathlib.Path(__file__).parent / "eventsim" / "eventsim"


def run_eventsim(
    csv_path:     pathlib.Path,
    X:            int,
    Y:            int,
    dram_port:    int,
    dram_latency: float,
    binary:       Optional[pathlib.Path] = None,
) -> Dict[str, int]:
    """Invoke the compiled eventsim backend and return its JSON summary.

    eventsim is a separate discrete-event NoC latency simulator (see
    PLAN_eventsim_latency.md) — it reads the same tc.csv this module writes
    and computes a contention-aware total latency, independent of the
    static unicast_hops/multicast_hops/dram_cost metrics from run()/
    run_from_json().

    Args:
        csv_path:     Path to a tc.csv written by run()/run_from_json().
        X, Y:         NoC mesh dimensions (gen.noc.X / gen.noc.Y).
        dram_port:    DRAM port id (gen.noc.dram_port).
        dram_latency: Per-packet DRAM latency multiplier
                      (bitwidths.dram_latency).
        binary:       Path to the compiled eventsim binary. Defaults to
                      the ``eventsim/eventsim`` binary next to this file.

    Returns:
        ``{"total_cycles": int, "unicast_cycles": int, "multicast_cycles":
        int, "count_cycles": int, "dram_cycles": int}``.

    Raises:
        FileNotFoundError: If the eventsim binary hasn't been built.
        subprocess.CalledProcessError: If eventsim exits non-zero.
    """
    binary = binary or _DEFAULT_EVENTSIM_BINARY
    if not binary.exists():
        raise FileNotFoundError(
            f"eventsim binary not found at {binary} -- build it first: "
            f"cd {binary.parent} && make"
        )

    proc = subprocess.run(
        [
            str(binary), str(csv_path),
            "--X", str(X),
            "--Y", str(Y),
            "--dram-port", str(dram_port),
            "--dram-latency", str(dram_latency),
        ],
        capture_output=True, text=True, check=True,
    )
    return json.loads(proc.stdout)
