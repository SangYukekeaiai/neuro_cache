# Cache design-space study

This task makes the cache design-space figure of the paper's evaluation. It
compares the chosen cache (`cacheA`) with nine variants that each change one
setting: the L2 size (256 KiB, 1 MiB), the L1 size (8 KiB, 32 KiB), the
replacement policy (pure LRU, pure LFU, Belady on L2) and next-line
prefetching (L1, L1 and L2). The benchmark is VGG16 on the loas architecture,
12 layers by 10 input samples. Each of the four panels shows one measure (L1
hit rate, L2 hit rate, performance, energy) as the paired change of every
variant against `cacheA`, with a 95% confidence interval over the 10 samples.

| Path | What it is |
|---|---|
| `plot.py` | Draws the figure from `results/cache_dse_asap7.csv` |
| `jobs/stokes/` | The runner for the Stokes cluster that makes the numbers; `RUN.md` there gives its commands |
| `results/` | The result tables and the figures (below) |
| `docs/` | The plan of the study and a sketch of the figure |

## How to run

`plot.py` takes no arguments and needs `matplotlib` and `numpy`:

```
python zoo/cache_dse/plot.py
```

The task has no `run.py`: the numbers are made only by the runner in
`jobs/stokes/`. `jobs/stokes/RUN.md` gives its commands in order: write the
manifest, pass the gates, submit the job arrays, then aggregate and plot.

## Where the results land

Everything is in `results/`.

| File | Content |
|---|---|
| `fig_dse_tornado.pdf`, `.png` | The figure. `plot.py` overwrites both. |
| `cache_dse_asap7.csv` | 1,200 layer rows (10 designs, 12 layers, 10 samples) and 10 summary rows, priced with the ASAP7 energy table. `plot.py` reads the layer rows. |
| `summary_asap7.csv` | The 10 summary rows, ASAP7 energy table. |
| `summary.csv` | The 10 summary rows, interim NanGate45 energy table. |
| `cache_dse.pdf`, `.png` | The ten-bar form of the figure, which `jobs/stokes/plot.py` draws from a summary file. |
| `spikinglm_cache_v0.csv` | 720 simulator rows for SpikingLM (72 layers, 10 samples) with the `cacheA` sizes only. |

The columns `performance_ci95` and `edp_ci95` of the summary rows in `summary.csv`,
`summary_asap7.csv` and `cache_dse_asap7.csv` were recomputed on 2026-12-24 from the
per-sample columns of the same rows, with the Student-t factor (2.262 at n = 10). The
first aggregation ran without scipy and used 1.96. The means and every other column are
unchanged. `cache_dse.pdf` and `.png` were redrawn on 2026-12-24 from `summary_asap7.csv`
with Matplotlib 3.11.2 (before: 3.10.0). Their error bars are 15.4% longer than in the
earlier files, and the text sits slightly differently.

By default the Stokes runner writes its outputs beside the traces, outside the
repo, as `cache_dse.csv` and `summary.csv`. No tracked script records how those
outputs became the files named `cache_dse_asap7.csv`, `summary_asap7.csv` and
`spikinglm_cache_v0.csv` here.

`plot.py` uses the first installed font among Gill Sans, Gill Sans MT, Lato,
Source Sans Pro and DejaVu Sans, and prints which one it used. On a machine
without the font of the tracked figure, the redrawn figure has the same data
and different letter shapes.

## Notes

`docs/plan.md` is the plan of the study, and `docs/cache_dse_mock.py` draws a
sketch of the figure with invented numbers.
