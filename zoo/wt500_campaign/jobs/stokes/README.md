# wt500_campaign on Stokes

The Stokes side of the weight-trace campaign: `launch_full.sh` builds the weighted shards and submits `../slurm/run_array.sbatch`; `monitor.sh` reports progress and quota; `pilot_l1/run_pilot.sbatch` is the one-layer pilot; `sim_shard.sbatch` runs `sim_shard.py`; `s3_measure.py` measures the S3 record counts; `RECON.sh` is a read-only survey of the login node. `BRIEFING.md` is the session briefing of the campaign, not a run book.

## What these jobs assume

- **Checkout:** `launch_full.sh`, `monitor.sh` and `run_pilot.sbatch` use the second checkout `$HOME/neuro_cache_wcache`, fixed in the files, with the interpreter `$HOME/neuro_cache_wcache/.venv311/bin/python`. A job runs that checkout's code, not the code of the checkout it was submitted from. `sim_shard.sbatch` uses `REPO` (default `$PWD`) or `--repo`.
- **Traces:** `launch_full.sh` uses `/lustre/fs1/home/<account>/data/input_trace_delta` and `run_pilot.sbatch` its `B09/`, fixed in the files and passed as `--trace-root`. `s3_measure.py` has the Delta path `/work/<disk>/<project>/<account>/input_trace_delta` built in, and its helper binary at `/tmp/wt500_s3_prosperity_count`. Stokes holds three trace sets with the same layout: `/lustre/fs1/home/<account>/data/input_trace_delta` (fig2_hw_n_sweep, eval_scaling_sim, wt500_campaign), `$HOME/snn_edp_stokes_20261114/input_trace_full500` (fig1_energy_profiling, cache_dse phase A, fig12_edp) and `$HOME/loas10_20261116` (the cache_dse sweep). One value of `NEURO_CACHE_TRACES` serves one set, so it is set per submission, not once per login.
- **Outputs:** under `zoo/wt500_campaign/outputs/` of the second checkout (`outputs/slurm/`, `outputs/pilot_l1/`).
- **Variables read today:** `CPUS`, `MEM`, `TIME_LIMIT` and `TMPDIR_TASKS` (`launch_full.sh`, each with a default; it submits with `--export=ALL`); `REPO`, `PYTHON`, `SHARD_ROOT` and `SIM_CONFIG` (`sim_shard.sbatch`). Neither `NEURO_CACHE_TRACES` nor `NEURO_CACHE_DATA` is read.

These job files are unchanged on this branch. They are reworked later, with rule 8 (paths from the repository and the two variables `NEURO_CACHE_TRACES` and `NEURO_CACHE_DATA`).
