# eval_spad_cache: energy-delay product of cache against scratchpad

This task makes the paper's figure `fig:eval-spad-cache` (`fig/eval_spad_cache.pdf`).
The bars show, per benchmark and per architecture (SpinalFlow, PTB, LoAS,
Prosperity, GustavSNN), the whole-model energy-delay product of the scratchpad
arm divided by that of a cache arm, paired per input sample: plain bars for
cache A, hatched bars for cache B. A value above 1 means the cache is better.
Eight benchmarks are drawn, and the last group is the geometric mean over
them. Error bars are 95% Student-t confidence intervals over the complete
samples. The script also prints, per architecture, the geometric means of the
performance, traffic and energy-delay ratios of cache A, and the weakest
performance case.

| Path | What it is |
|---|---|
| `run.py` | Builds `results/extract.csv` from the raw campaign rows through the shared code |
| `plot.py` | Draws the figure from `results/extract.csv` and the repriced campaign results |

## How to run

From the repository root:

```
python zoo/eval_spad_cache/run.py <rows_dir>
python zoo/eval_spad_cache/plot.py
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
Sans, and prints which one it used.

## Inputs

- The raw rows of the EDP campaign, read only by `run.py`. They are not in the
  repository, on no branch or tag, and not public; [the fetch
  record](../fig12_edp/results/full500_rows_fetch_20261116/README.md) lists what
  they hold. Without them `results/extract.csv` cannot be built and the figure
  cannot be redrawn; only the repriced results below are in the repository.
- `zoo/fig12_edp/results/results_asap7_20261116/sample_*/whole_model_asap7.csv`
  (23 samples), the whole-model results repriced with ASAP7 at 1 GHz, from
  which `plot.py` takes the energy-delay product. These are results of the
  campaign, read in place.
- `examples/arch/campaign.yaml`, `examples/node_mapspace/campaign/` and
  `zoo/snn_edp/inputs/characterization/`, from which the shared code
  derives the roofs when `run.py` runs.

## Where the results land

| Path | Content |
|---|---|
| `results/extract.csv` | The summary of the raw rows, from which `plot.py` takes the performance and traffic ratios |
| `results/roofline.csv`, `results/fig12_roofline.png`, `.pdf`, `results/fig12_provenance.md` | Also written by the shared code |
| `results/fig_spad_cache_bars.pdf`, `.png` | The figure |

No result of this task is tracked. `zoo/eval_roofline/` builds its own copy of
the summary; the two tasks share code and no data.
