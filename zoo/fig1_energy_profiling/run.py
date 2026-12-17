#!/usr/bin/env python3
"""Make the numbers of Figure 1: the task's five steps, in their documented order.

Steps 1 to 3 are the VGG16 commands of README.md ("Reproduce from retained
counts"); steps 4 and 5 are the ResNet19 commands their scripts document.
plot.py draws the figure and is run on its own afterwards.

  1. archx_config/count.py              Stage A: counter files -> saved price-free graphs
  2. archx_config/price.py --table archx_config/energy_table_asap7_syn.json
                                        Stage B: saved graphs + table -> priced rows
  3. src/collect_whole_run_bounds.py    VGG16 whole-run bounds and figure numbers
  4. archx_config/stage_ab_resnet19.py  ResNet19 Stage A and Stage B, all four sizes
  5. src/resnet19_collect.py            ResNet19 whole-model energies and figure numbers

Each step runs under the Python that runs this file, with the environment
this file is given; each command is printed before it runs, and the first
step that fails stops the run.

Run from the repository root (README.md names the environment):
  python -B zoo/fig1_energy_profiling/run.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "common"))
from energy_tables import table_path  # noqa: E402
STEPS = (
    ("archx_config/count.py",),
    ("archx_config/price.py", "--table", table_path("asap7_syn")),
    ("src/collect_whole_run_bounds.py",),
    ("archx_config/stage_ab_resnet19.py",),
    ("src/resnet19_collect.py",),
)


def main() -> int:
    for script, *args in STEPS:
        command = [sys.executable, "-B", str(ROOT / script), *map(str, args)]
        print(" ".join(command), flush=True)
        subprocess.run(command, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
