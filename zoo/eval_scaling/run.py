#!/usr/bin/env python3
"""Make the numbers of the scheduler-only scaling study: its two steps, in order.

The steps are the ones the scripts name themselves (T76 S0, S1); plot.py is S2,
reads the schedules S1 writes, and is run on its own afterwards.

  S0  src/make_configs.py  writes inputs/arch_<arch>_<side>_x<m>.yaml and
                           inputs/sweep_config.json, from the x1 YAMLs in
                           zoo/eval_scaling_sim/inputs/ (written by
                           zoo/common/make_configs.py)
  S1  src/gen_inputs.py    solves every point with the Gurobi scheduler into
                           results/s1/

Each step runs with no arguments (its own defaults), under the Python that
runs this file, and the first step that fails stops the run.

Run: python zoo/eval_scaling/run.py
"""

import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
STEPS = ("make_configs.py", "gen_inputs.py")


def main() -> int:
    for step in STEPS:
        subprocess.run([sys.executable, str(SRC / step)], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
