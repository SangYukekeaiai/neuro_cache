# Scaling: memory capacity, by simulation

This task studies how performance and DRAM traffic change when the on-chip
memory grows to 1x, 2x and 4x the published capacity, for five architectures
(SpinalFlow, PTB, LoAS, Prosperity, GustavSNN) on VGG16
(`B09/loas_vgg16_T4_n500`), with three series: a single node with a larger
scratchpad, the multi-node design at a fixed node count with larger
scratchpads, and the multi-node design with the cache in place of the
scratchpad. Unlike `zoo/eval_scaling/` (the scheduler-only study behind the
paper's figure), it simulates every case: the scratchpad series with the
tracer and nocsim, the cache series with cachesim. `docs/execution_plan.md`
gives the stages, their inputs and outputs and the gates between them, and
`docs/plan.md` the design.

| Path | What it is |
|---|---|
| `run.py` | Runs the stages below in order |
| `plot.py` | Draws the 2 x 5 figure (performance and DRAM traffic, one column per architecture) from `results/aggregate.csv` |
| `inputs/sweep_config.json` | The sweep: architectures, sides, multipliers, samples, and per point its architecture YAML and mapspace folder |
| `src/gen_inputs.py` | S1: solves the schedules of every point with the scheduler |
| `src/dedup.py` | S1b: deduplicates identical scratchpad schedules and writes the case list; with `--identity-check`, the identity gate over the simulated rows |
| `src/run_case.py` | S3/S4: simulates one case (point and layer) over a batch of samples |
| `src/aggregate.py` | S5: sums over layers and normalizes, with 95% confidence intervals over the samples |
| `src/test_hardening.py` | Tests of `run_case.py`, `dedup.py` and `aggregate.py` |
| `jobs/stokes/run_array.sbatch` | The Slurm array that runs one case per task on Stokes |
| `jobs/delta/run_parallel.sh` | The same cases through GNU parallel on one machine |
| `docs/` | The plan, the execution chain, the superseded campaign state, the Q11 decision, a draft of the paper's text and a mock of the figure |

## How to run

```
python zoo/eval_scaling_sim/run.py
python zoo/eval_scaling_sim/plot.py
PYTHONPATH=src python -m pytest zoo/eval_scaling_sim/src/test_hardening.py
```

`run.py` runs S0 (`zoo/common/make_configs.py`), S1, S1b, S3/S4 through
`jobs/delta/run_parallel.sh`, the identity gate and S5, in the order of
`docs/execution_plan.md`; it does not stop for the reviews the plan puts
between stages. S0 needs the capture's `meta.json` under the trace root named
in `zoo/common/make_configs.py`; S1 needs the Gurobi licence; S3/S4 need the
capture's spike samples (`TRACE_ROOT` in the two job scripts) and the built
simulators. On Stokes, S3/S4 go through `jobs/stokes/run_array.sbatch`
instead, submitted from this folder
(`sbatch --array=0-$((N-1))%64 jobs/stokes/run_array.sbatch`) so that its logs
land in `results/slurm/`.

## Where the results land

Everything the stages write is in `inputs/` (S0) and `results/` (S1 onward),
and none of it is tracked except `inputs/sweep_config.json`:
`results/s1/` (schedules), `results/dedup_map.json`, `results/cases.txt`,
`results/s4/` and `results/s4c/` (one CSV per case), `results/aggregate.csv`
and `results/provenance.json` (S5), and `results/eval_scaling.pdf` and `.png`
(the figure).

The tracked `inputs/sweep_config.json` names its architecture YAMLs and
mapspace folders as `configs/...`, the folder S0 wrote into at the time of
that run. S0 writes the file again into `inputs/`, with `inputs/...` paths,
before any later stage reads it.
