# demo_l2pf: L2 prefetch on the LoAS demo layers

This task compares the weight cache with and without an L2 prefetcher on the
four demo layers of LoAS (`V8`, `V9`, `R9`, `R16`: VGG16 layers 8 and 9,
ResNet19 layers 9 and 16), five input samples each. It draws no figure. For
every layer and sample it starts, through the helpers of the one-shot run
(`lays.pipeline`), the same tools that run uses: the weight trace and the
weight stream of each layer, the NoC simulation without a cache, and one
cache sweep over the four points of `inputs/l2pf_demo.json`. It writes one
row per layer, sample and cache point, with the cache statistics the one-shot
run drops (L1 and L2 hits, DRAM traffic, and the L2 prefetch counters), and a
summary of each enhanced arm against its baseline.

The four cache points are `examples/cache/base.json` with 64 B lines and one
L2 bank, crossed with L1 prefetch `none` or `next_access` (distance 1) and L2
prefetch `none` or `distance_aware` (distance 1). They are named
`l2pf_demo_00` to `l2pf_demo_03` in grid order.

| Path | What it is |
|---|---|
| `run.py` | The comparison: builds, traces, simulations and the two result files |
| `inputs/l2pf_demo.json` | The sweep axes of the four cache points |
| `results/loas/` | The tracked results of an earlier run (below) |
| `docs/demo_l2pf_artifact_prompt.md` | A self-contained prompt for setting up and running this comparison on another machine, with the expected output and the checks that decide whether a run is valid |

## How to run

From the repository root:

```
python zoo/demo_l2pf/run.py
```

Without arguments it runs the four layers above, samples 0 to 4, the grid
`inputs/l2pf_demo.json`, with as many commands at a time as the smaller of 8
and the CPU count, and writes to `$NEURO_CACHE_DATA/demo_l2pf/loas/`
(`data/demo_l2pf/loas/` when the variable is unset). The arguments:
`--bench`, `--layers` (`trace_dir/layer`, a tag such as `V8`, or `all`),
`--sample-start`, `--sample-count`, `--jobs`, `--out` and `--grid` (another
sweep JSON); `--help` lists them. It needs the traces under
`examples/input_trace/loas/` and the schedules under `examples/schedules/`; a
schedule that is missing is solved, which needs `gurobipy` and its licence.
The full run needs more memory than a login node gives (a login node stops
it at about 11 GB); run it as a cluster job.

## Where the results land

| File | Content |
|---|---|
| `results.csv` | One row per layer, sample and cache point (80 rows for the defaults), 32 columns: the cache point, the cycles with and without the cache, and the cache and prefetch statistics |
| `summary.md` | Per layer, L1 prefetch and L2 bank count: the baseline and enhanced cycles, L2 hit rates and speedups, then the run's command line and every command it started, in order |
| `layers/`, `streams/`, `weight_traces/`, `nocsim/`, `grid/` | The intermediate files of the run |

`results/loas/results.csv` and `results/loas/summary.md` are those two files
from a cluster run of `run.py` at commit `3d1ee84` on 2026-12-11. Their
policy names are those of `inputs/l2pf_demo.json`. In `summary.md` the
machine paths are replaced: the checkout by `<repo>`, the output folder by
`<out>` and the interpreter path by `python`. The files they replace are
readable at the tag `archive-2026-12`. `docs/demo_l2pf_artifact_prompt.md` is
pinned to an earlier revision, and its section 4 describes those replaced
files.
