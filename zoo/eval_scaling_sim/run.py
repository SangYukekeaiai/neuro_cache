#!/usr/bin/env python3
"""Make the numbers of the simulation scaling study: its stages, in order.

The stages and their order are those of docs/execution_plan.md ("Stages");
plot.py is S6 and is run on its own afterwards. The plan's gates (reviews
between stages, the S2 pilot) are not run here.

  S0      zoo/common/make_configs.py   writes inputs/ (arch YAMLs, mapspaces,
                                        cache configs, sweep_config.json)
  S1      src/gen_inputs.py            solves the schedules with the Gurobi
                                        scheduler into results/s1/
  S1b     src/dedup.py                 writes results/dedup_map.json and
                                        results/cases.txt
  S3/S4   jobs/delta/run_parallel.sh   runs src/run_case.py once per line of
                                        results/cases.txt into results/s4/ and
                                        results/s4c/ (on Stokes the same cases
                                        go through jobs/stokes/run_array.sbatch)
  gate 5  src/dedup.py --identity-check
  S5      src/aggregate.py             writes results/aggregate.csv

Each step runs with the arguments shown (none otherwise), Python steps under
the Python that runs this file, and the first step that fails stops the run.

Run: python zoo/eval_scaling_sim/run.py
"""

import subprocess
import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
PY = sys.executable
STEPS = (
    [PY, str(TASK.parent / "common" / "make_configs.py")],
    [PY, str(TASK / "src" / "gen_inputs.py")],
    [PY, str(TASK / "src" / "dedup.py")],
    ["bash", str(TASK / "jobs" / "delta" / "run_parallel.sh")],
    [PY, str(TASK / "src" / "dedup.py"), "--identity-check"],
    [PY, str(TASK / "src" / "aggregate.py")],
)


def main() -> int:
    for command in STEPS:
        subprocess.run(command, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
