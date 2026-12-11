#!/usr/bin/env python3
"""Build this task's results/extract.csv through zoo/common/fig12_roofline.py.

The shared script reads the raw rows of the EDP campaign (the sample_XXX
folders, its positional argument) and writes extract.csv, roofline.csv, its
own three-panel figure and a provenance note. This file passes the task's
results/ as --output-dir and results/fig12_provenance.md as --provenance;
every other argument goes through unchanged, so the rows folder and --refresh
are given as the shared script documents them. plot.py reads
results/extract.csv afterwards and is run on its own.

Run: python run.py [ROWS_DIR] [--refresh]
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "common" / "fig12_roofline.py"
RESULTS = HERE / "results"


def main() -> int:
    subprocess.run([sys.executable, str(SHARED), *sys.argv[1:],
                    "--output-dir", str(RESULTS),
                    "--provenance", str(RESULTS / "fig12_provenance.md")],
                   check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
