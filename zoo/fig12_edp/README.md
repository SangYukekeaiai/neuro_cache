# Three-arm simulation driver

`run.py` generates one weight stream per selected sample, saves its record count,
runs NoC/event timing and both cache configurations, then calls the mandatory
[archx energy model](../snn_edp/README.md). Three result rows are
committed before the transient stream is deleted. Pending characterization is
zero plus explicit incomplete reasons; time uses 500 MHz by default.

The manifest contains 749 feasible schedules; execution keeps the 559 pairs
selected by [workload_layer_scope.md](docs/workload_layer_scope.md).
`--smoke` selects the smallest kept layer per architecture. Production configs
live in `configs/production_cache_{a,b}.json`. The native simulator is
`demo/native_build/cachesim_run`; its source-staleness guard must pass.

`run.py` reads the input captures under `$NEURO_CACHE_TRACES` (through `lays.util`) and stops
with a message naming the variable when it is unset. Run it from the repository root with
`src` on the import path; its default output folder is `demo/`:

```bash
export NEURO_CACHE_TRACES=/work/<disk>/<project>/<account>/input_trace_delta
PYTHONPATH=src python zoo/fig12_edp/run.py --smoke
```

For a future authorized execution, use the bounded
[all-benchmark driver](src/all_bench/README.md). Model-only verification and
repricing need no traces or simulation; their commands and pinned fixtures
are in the model README. The parked remote deployment scripts remain under
`jobs/ec2/`; their generated outputs are not retained.
