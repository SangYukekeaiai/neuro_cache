# Three-arm simulation driver

The paper's numbers do not come from the driver in this folder. They come from the 500-sample
campaign on Stokes (`jobs/stokes/full500.py`, see [FULL500.md](jobs/stokes/FULL500.md)): its 23
completed samples were fetched ([fetch record](results/full500_rows_fetch_20261116/README.md))
and repriced with the ASAP7 1 GHz energy table by `jobs/stokes/asap7_reprice.py` into
`results/results_asap7_20261116/`, where `jobs/stokes/table_power_area.py` writes the power and
area table. [zoo/eval_spad_cache](../eval_spad_cache/README.md) draws the energy-delay figure
from those results. `run.py` runs sample 0 only: it reproduces single cases, not the campaign.

| Path | What it is |
|---|---|
| `run.py` | The driver described below |
| `src/` | `energy_driver.py` (calls the energy model), `all_bench/` (sample 0 of every benchmark), `counts/` (analytic counts), `nocsim/` (NoC replay) |
| `demo/` | Default output folder of `run.py` and `src/all_bench/`; the tracked files in it are a one-layer dry run |
| `jobs/` | The runners of each cluster: `stokes/`, `delta/`, `deltaai/`, `ec2/` |
| `results/` | `results_asap7_20261116/` (the 23 repriced samples, the power and area table) and `full500_rows_fetch_20261116/` (the records of the fetch; the raw rows are not in the repository) |
| `docs/` | The workflow, the energy notes, and the plans of the campaign |

`run.py` generates one weight stream per selected sample, saves its record count,
runs NoC/event timing and both cache configurations, then calls the mandatory
[archx energy model](../snn_edp/README.md). Three result rows are
committed before the transient stream is deleted. Pending characterization is
zero plus explicit incomplete reasons; time uses 500 MHz by default.

The manifest contains 749 feasible schedules; execution keeps the 559 pairs
selected by [workload_layer_scope.md](docs/workload_layer_scope.md).
`--smoke` selects the smallest kept layer per architecture.

The two production cache configs, `configs/production_cache_a.json` and
`configs/production_cache_b.json`, are not in the repository, on no branch or tag;
`src/energy_driver.py` pins their SHA-256. No case can run without them, here or in
`src/all_bench/`, and `src/test_cache_configs.py` needs them too. Case selection also reads
`zoo/wt500_campaign/jobs/stokes/shards/shards.json`, which is not in the repository either.

The native simulator is `demo/native_build/cachesim_run`, which git ignores. Build it from the
repository root; its source-staleness guard must pass:

```bash
make -C src/lays/cachesim/native MODE=release BUILDDIR="$PWD/zoo/fig12_edp/demo/native_build" apps
```

`run.py` reads the input captures under `$NEURO_CACHE_TRACES` (through `lays.util`) and stops
with a message naming the variable when it is unset. Run it from the repository root with
`src` on the import path; its default output folder is `demo/`:

```bash
export NEURO_CACHE_TRACES=/work/<disk>/<project>/<account>/input_trace_delta
PYTHONPATH=src python zoo/fig12_edp/run.py --smoke
```

To run every benchmark on sample 0, use the
[all-benchmark driver](src/all_bench/README.md). Model-only verification and
repricing need no traces or simulation; their commands and pinned fixtures
are in the model README. The parked remote deployment scripts remain under
`jobs/ec2/`; their generated outputs are not retained.
