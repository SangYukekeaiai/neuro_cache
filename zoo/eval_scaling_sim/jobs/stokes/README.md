# eval_scaling_sim on Stokes

`run_array.sbatch` runs one line of `results/cases.txt` per array task through `src/run_case.py`. Submit it from `zoo/eval_scaling_sim` (its Slurm logs go to `results/slurm/` there).

## What these jobs assume

- **Checkout:** the second checkout `$HOME/neuro_cache_wcache`, fixed in the file, with the interpreter `$HOME/neuro_cache_wcache/.venv311/bin/python`. A job runs that checkout's code, not the code of the checkout it was submitted from.
- **Traces:** `/lustre/fs1/home/<account>/data/input_trace_delta/B09`, fixed in the file and passed to `run_case.py --trace-root`. Stokes holds three trace sets with the same layout: `/lustre/fs1/home/<account>/data/input_trace_delta` (fig2_hw_n_sweep, eval_scaling_sim, wt500_campaign), `$HOME/snn_edp_stokes_20261114/input_trace_full500` (fig1_energy_profiling, cache_dse phase A, fig12_edp) and `$HOME/loas10_20261116` (the cache_dse sweep). One value of `NEURO_CACHE_TRACES` serves one set, so it is set per submission, not once per login.
- **Outputs:** `zoo/eval_scaling_sim/results/s4/` and `results/s4c/` of the second checkout.
- **Variables read today:** `TMPDIR` only (default `/dev/shm`). Neither `NEURO_CACHE_TRACES` nor `NEURO_CACHE_DATA` is read.

These job files are unchanged on this branch. They are reworked later, with rule 8 (paths from the repository and the two variables `NEURO_CACHE_TRACES` and `NEURO_CACHE_DATA`).
