# Scaling: scale-out against scale-up, scheduler only

This task makes the scaling figure of the paper's evaluation. At equal total
weight capacity (128, 256 and 512 KiB), it compares one node with a larger
scratchpad (single) against more nodes of the same size (multi), for five
architectures (SpinalFlow, PTB, LoAS, Prosperity, GustavSNN) on VGG16
(`B09/loas_vgg16_T4_n500`). The numbers come from the Gurobi scheduler alone,
with no trace simulation: per point, performance is the reciprocal of the sum
of the per-layer delays, and DRAM weight traffic is the analytic weight
volume, both normalized to the single-node 128 KiB point. The simulation study
of the same question, with a cache series, is `zoo/eval_scaling_sim/`.

| Path | What it is |
|---|---|
| `run.py` | Runs the two steps below in order |
| `plot.py` | Computes `results/sched_scaling.csv` from the schedules and draws the figure |
| `src/make_configs.py` | Step S0: writes the architecture YAMLs of every point and `sweep_config.json` into `inputs/` |
| `src/gen_inputs.py` | Step S1: solves every point with the scheduler into `results/s1/` |
| `results/` | The table and the figure (below); `s1/` when the steps have run |

## How to run

```
python zoo/common/make_configs.py
python zoo/eval_scaling/run.py
python zoo/eval_scaling/plot.py
```

`src/make_configs.py` edits the single- and multi-node `x1` architecture YAMLs
that `zoo/common/make_configs.py` writes into `zoo/eval_scaling_sim/inputs/`,
and the points it writes use the `multi` mapspace folders there; that script
runs first. `src/gen_inputs.py` solves through `conda run -n base` by default;
`--conda-env` names another conda environment, which must have the packages of
the root `requirements.txt` (`gurobipy` among them). It needs the Gurobi licence
and the capture under `$NEURO_CACHE_TRACES` (`--trace-root` names another
folder).

`plot.py` needs `matplotlib`. Without arguments it reads the 13 layer schedules
of every point in `results/s1/`, writes `results/sched_scaling.csv` and draws
the figure. With `--from-csv` it reads the tracked `results/sched_scaling.csv`
instead and only draws the figure.

## Where the results land

| File | Content |
|---|---|
| `results/sched_scaling.csv` | One row per architecture, side and multiplier: node count, summed delay, analytic weight traffic, and both normalized |
| `results/sched_scaling.pdf`, `.png` | The figure: speedup and DRAM weight traffic against total weight capacity |
| `results/s1/` | The solved schedules, one folder per point. Not tracked. |
| `inputs/` | The generated architecture YAMLs and `sweep_config.json`. Not tracked. |

`plot.py` uses the first installed font among Gill Sans, Gill Sans MT, Lato,
Source Sans Pro and DejaVu Sans, and prints which one it used. On a machine
without the font of the tracked figure, the redrawn figure has the same data
and different letter shapes.
