# Figure 3: the multi-node scheduling design space

This task makes Figure 3 of the paper. For one layer (ResNet-19
`layer3_0_conv2`: KH=3, KW=3, CIN=512, COUT=512, HO=4, WO=4, T=4) on one fixed
hardware configuration (16 nodes of 8 PEs by 4 T-lanes), it counts every valid
multi-node schedule and draws the histogram of their latencies over 24
log-spaced bins. Dashed lines mark where the five published architectures
(LoAS, PTB, GustavSNN, Prosperity, SpinalFlow) land when the MIP scheduler is
run with each architecture's node mapspace. Latency is the scheduler's own
delay term, in loop iterations.

| Path | What it is |
|---|---|
| `run.py` | Runs the three steps below in order |
| `plot.py` | Draws the figure from `results/` and writes its caption and provenance |
| `inputs/` | `arch.yaml` (the hardware), `layer.yaml` (the layer), `mapspaces/` (one node mapspace per architecture, 5 files) |
| `src/enumerate.py` | Step 1: counts the valid schedules in closed form, no solver |
| `src/run_baselines.py` | Step 2: solves the five mapspaces with the scheduler |
| `src/check_consistency.py` | Step 3: re-solves 20 sampled schedules and checks that the scheduler agrees with the count |
| `results/` | The step outputs and the figure (below) |

## How to run

```
python zoo/fig3_design_space/run.py
python zoo/fig3_design_space/plot.py
```

`run.py` runs `src/enumerate.py`, `src/run_baselines.py` and
`src/check_consistency.py`, each with its own defaults, in the order that
`plot.py` records under `regenerate_all` in `results/provenance.json`. Steps 2
and 3 call `python -m lays.scheduler solve` through `conda run -n gurobi`, so
they need the Gurobi solver and its licence ([the root README](../../README.md#installation) says what that environment must hold). Step 1 needs only `pyyaml`; it can
be run alone, and `python zoo/fig3_design_space/src/enumerate.py --self-check`
runs its assertion checks of the model.

`plot.py` needs `matplotlib` and `numpy`, and reads
`results/schedules.csv`, which is not tracked: run step 1 first. It reads
the Gill Sans files (`GIL*.TTF`) from `zoo/fig2_hw_n_sweep/inputs/fonts/`, which is
not tracked (copy your own there), and `DIGITS.ttf` from
`zoo/fig2_hw_n_sweep/inputs/`; without the Gill Sans files it prints a warning
and uses DejaVu Sans.

## Where the results land

Everything is in `results/`.

| File | Written by | Content |
|---|---|---|
| `schedules.csv` | step 1 | One row per valid schedule (3,948,846 rows, about 320 MB). Not tracked: `results/.gitignore` names it. |
| `summary.json` | step 1 | The counts, bounds, buffer caps and best and worst latency |
| `baselines.json` | step 2 | The scheduler's solution for each of the five mapspaces |
| `consistency.json` | step 3 | The result of the cross-check |
| `fig3_design_space.pdf`, `.png` | `plot.py` | The figure |
| `caption.txt` | `plot.py` | The caption, with the numbers filled in from `summary.json` and `baselines.json` |
| `provenance.json` | `plot.py` | The inputs, commit, commands and bin heights of the drawing |
