# fig1_energy_profiling on Stokes

The five sbatch files run `src/run_task.py` (counts), `src/whole_run_ideal.py` (ideal) and the stage A/B SpikingLM run. Submit them from `zoo/fig1_energy_profiling`. The JSON files and `accounting.txt` here are records of the submitted run.

## What these jobs assume

- **Checkout:** the one they are submitted from (`SLURM_SUBMIT_DIR` is the task folder; the repository is two levels up). The interpreter is the stage folder's `$HOME/snn_edp_stokes_20261114/env/bin/python` (`fig1_ideal.sbatch`: `conda run -p` on that environment). The stage folder `$HOME/snn_edp_stokes_20261114` holds the staged checkout, the environment, outputs and one trace set; where it goes under rule 8 is not decided yet.
- **Traces:** `--trace-root "$HOME/snn_edp_stokes_20261114/input_trace_full500"`, passed explicitly. Stokes holds three trace sets with the same layout: `/lustre/fs1/home/<account>/data/input_trace_delta` (fig2_hw_n_sweep, eval_scaling_sim, wt500_campaign), `$HOME/snn_edp_stokes_20261114/input_trace_full500` (fig1_energy_profiling, cache_dse phase A, fig12_edp) and `$HOME/loas10_20261116` (the cache_dse sweep). One value of `NEURO_CACHE_TRACES` serves one set, so it is set per submission, not once per login.
- **Outputs:** under the task's `outputs/` (temporary files in `outputs/tmp/`).
- **Variables read today:** none besides Slurm's own. Neither `NEURO_CACHE_TRACES` nor `NEURO_CACHE_DATA` is read: the trace root is passed as an argument.

These job files are unchanged on this branch. They are reworked later, with rule 8 (paths from the repository and the two variables `NEURO_CACHE_TRACES` and `NEURO_CACHE_DATA`).
