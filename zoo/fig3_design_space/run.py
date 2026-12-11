#!/usr/bin/env python3
"""Make the numbers of Figure 3: the task's three steps, in their documented order.

The steps and their order are the ones plot.py records under "regenerate_all"
in results/provenance.json; plot.py, the last entry there, draws the figure
and is run on its own afterwards.

  1. src/enumerate.py          writes results/schedules.csv and results/summary.json
  2. src/run_baselines.py      solves the five mapspaces with the Gurobi scheduler,
                               writes results/baselines.json
  3. src/check_consistency.py  re-solves sampled schedules with the Gurobi scheduler,
                               writes results/consistency.json

Each step runs with no arguments (its own defaults), under the Python that
runs this file, and the first step that fails stops the run.

Run: python zoo/fig3_design_space/run.py
"""

import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
STEPS = ("enumerate.py", "run_baselines.py", "check_consistency.py")


def main() -> int:
    for step in STEPS:
        subprocess.run([sys.executable, str(SRC / step)], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
