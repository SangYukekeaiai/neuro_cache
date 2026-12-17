# eval_scaling_sim on Delta

`run_parallel.sh` runs one line of `results/cases.txt` per GNU-parallel job, one simulator thread per case, through `src/run_case.py`.

## What these jobs assume

- **Checkout:** its own: `REPO` defaults to the checkout that holds the script.
- **Traces:** `TRACE_ROOT` defaults to `/work/<disk>/<project>/<account>/input_trace_delta/B09` and is passed to `run_case.py --trace-root`.
- **Outputs:** `zoo/eval_scaling_sim/results/s4/` and `results/s4c/` of that checkout (not tracked).
- **Variables read today:** `REPO`, `CASES`, `TRACE_ROOT`, `PYTHON`, `JOBS`, `SCRATCH` and `TMPDIR`, each with a default. Neither `NEURO_CACHE_TRACES` nor `NEURO_CACHE_DATA` is read.

These job files are unchanged on this branch. They are reworked later, with rule 8 (paths from the repository and the two variables `NEURO_CACHE_TRACES` and `NEURO_CACHE_DATA`).
