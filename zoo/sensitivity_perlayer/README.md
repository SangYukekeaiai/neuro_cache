# Per-layer latency: scratchpad against cache

This task draws how latency changes from layer to layer for the three arms of
the `zoo/fig12_edp/` campaign on the loas architecture: the nocsim multi-node
scratchpad (`spad`) and the two cachesim cache hierarchies (`cacheA`, the V0
base configuration, and `cacheB`). The top panel is VGG16 (12 layers), the
bottom panel SpikingLM (the 48 layers present in all three arms). The figure
is not in the paper. It sits beside `zoo/sensitivity/`, the planned study of
sensitivity to layer size and sparsity.

| File | What it is |
|---|---|
| `plot.py` | Reads the campaign results, draws the figure and prints the headline numbers |
| `results/fig_perlayer_v0_vs_spad.pdf`, `.png` | The figure |
| `results/fig_perlayer_v0_vs_spad.caption.md` | The caption and its headline numbers, written by hand |

There is no `run.py`: the numbers come from the `zoo/fig12_edp/` campaign.

## How to run

`plot.py` takes no arguments and needs `matplotlib`:

```
python zoo/sensitivity_perlayer/plot.py
```

It reads the 23 files
`zoo/fig12_edp/results/results_asap7_20261116/sample_*/results_asap7.csv` and
keeps the rows with `arch` loas, an `arm` among the three, and the captures
`B09/loas_vgg16_T4_n500` (VGG16) and `A07/spikinglm_t4_T4_n500` (SpikingLM).
Per layer it draws the mean of `T_s` over the samples common to all three arms,
with a 95% confidence band (t-interval).

It prints, for each workload and each cache arm, the geometric mean over layers
of the scratchpad-to-cache latency ratio and the sums of the per-layer means.
For VGG16 the sums are 0.005245 s for `spad` against 0.003704 s for `cacheA`,
the 5.24 ms and 3.70 ms of the caption.

## Where the results land

`plot.py` overwrites `results/fig_perlayer_v0_vs_spad.pdf` and `.png`. The
caption file is not written by any script.

## What this task does not settle

The caption and the header of `plot.py` say the latencies are at a 500 MHz
clock derived from the ASAP7 synthesis. Which clock the campaign data uses is
not checked in this task.
