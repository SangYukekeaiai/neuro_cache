# eval_roofline: the roofline of scratchpad against cache

This task makes the paper's figure `fig:eval-roofline` (`fig/roofline_spad_cache.pdf`).
One panel places each architecture and benchmark on a roofline, performance
(operations per second) against operational intensity (operations per DRAM
byte): an open marker for the scratchpad arm, a filled marker for cache A, and
an arrow from one to the other. The marker shape is the architecture
(SpinalFlow, PTB, LoAS, Prosperity, GustavSNN) and the colour is the benchmark.
Three benchmarks are drawn: spikformer on CIFAR-100 and the VGG models on
CIFAR10-DVS and DVS128-Gesture. Error bars are 95% confidence intervals over
the complete samples. The points, the roofs and the check that no point lies
above its roof come from the shared code in `zoo/common/fig12_roofline.py`.

| Path | What it is |
|---|---|
| `run.py` | Builds `results/extract.csv` from the raw campaign rows through the shared code |
| `plot.py` | Draws the figure from `results/extract.csv` |
| `docs/` | The plan of the figure, its layout mock and a provenance note of an earlier run |

## How to run

From the repository root:

```
python zoo/eval_roofline/run.py <rows_dir>
python zoo/eval_roofline/plot.py
```

`run.py` runs `zoo/common/fig12_roofline.py` with this task's `results/` as
`--output-dir` and `results/fig12_provenance.md` as `--provenance`, and passes
its own arguments on. `<rows_dir>` is the folder of raw campaign rows, one
`sample_XXX/` folder per input sample; without it the shared code reads
`$NEURO_CACHE_DATA/neuro_cache_figs_20261116/fig12_edp/stokes/full500_rows_fetch_20261116/rows`
(`NEURO_CACHE_DATA` unset means `<repo>/data`). An existing `results/extract.csv`
is reused unless `--refresh` is given.

`plot.py` takes no arguments and needs `matplotlib`. It uses the first
installed font among Gill Sans, Gill Sans MT, Lato, Source Sans Pro and DejaVu
Sans, and prints which one it used, the number of points and the sample count
per point.

## Inputs

- The raw rows of the EDP campaign, read only by `run.py`. They are not in the
  repository, on no branch or tag, and not public; [the fetch
  record](../fig12_edp/results/full500_rows_fetch_20261116/README.md) lists what
  they hold. Without them `results/extract.csv` cannot be built and the figure
  cannot be redrawn.
- `examples/arch/campaign.yaml`, `examples/node_mapspace/campaign/` and
  `zoo/snn_edp/inputs/characterization/`, from which the shared code
  derives the roofs, for `run.py` and `plot.py` alike.

## Where the results land

| Path | Content |
|---|---|
| `results/extract.csv` | The summary of the raw rows that `plot.py` reads |
| `results/roofline.csv`, `results/fig12_roofline.png`, `.pdf`, `results/fig12_provenance.md` | Also written by the shared code |
| `results/fig_roofline_cacheA.pdf`, `.png` | The figure |

No result of this task is tracked. `zoo/eval_spad_cache/` builds its own copy
of the summary; the two tasks share code and no data.

## Notes

`docs/` holds `plan.md`, the layout mock (`roofline_mock.py`, `.pdf`, `.png`,
drawn with made-up numbers) and `fig12_provenance.md`, the provenance note of
an earlier run of the shared code. Both notes are records and keep their
text, including the paths they name.
