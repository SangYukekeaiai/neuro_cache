# Sample-0 campaign

The driver starts from the production manifest and
[canonical kept-layer scope](../../docs/workload_layer_scope.md): 559 feasible
architecture/layer pairs plus six infeasible schedules, across eight benchmarks.
Each feasible case produces spad/cacheA/cacheB rows through the mandatory
[archx model](../../../snn_edp/README.md). No historical case reuse or
snapshot allowlist is part of preparation. A completed receipt must match the
current table, code, configs and binaries exactly to be resumed.

## Execution

The run needs two cache configs and a `shards.json` that are not in the repository, and stops
without them; [the task README](../../README.md) names them. Launch it from the repository root:

```bash
bash zoo/fig12_edp/src/all_bench/launch.sh
```

The launcher caps all thread pools, uses two small workers and one serial heavy
worker, and runs in its own systemd scope with memory/PID limits. Inspect
`status.json` for phase, active cases and the driver process group. For an
intentional stop, verify those fields in the running status file and signal only
its owned group with `kill -TERM -- -<driver_pgid>`.

`run.py --prepare` writes selection and input fingerprints. `--run` executes
pending work; `--retry-failed` deliberately retries failed/OOM cases. Changed
inputs fail closed. Per-case results are durable before traces are removed.
Do not use a stale status file or broad process-name matching to stop work.

## Outputs and validation

The driver writes into `zoo/fig12_edp/demo/all_bench/`: `cases/`, `results.csv`,
`whole_model.csv`, `coverage.json` and `status.json`. The tracked part of `cases/`
is a [dry run of one VGG16 layer](../../demo/layer8_dummy/README.md), sample 0, for the
five architectures; its JSON results are not tracked.

`plot.py` creates per-benchmark latency/energy/EDP figures.
Groups missing a kept layer have hatched markers and no partial bars. Complete
model EDP is `(sum energy)*(sum latency)`; the sum of layer EDPs is separate.
All energy-incomplete results remain labeled lower bounds, even with full
layer coverage. Sample 0 provides no variance estimate.

The commands run in the environment `fig12-archx`, which
[the characterization README](../../../snn_edp/inputs/characterization/README.md)
creates (Provisioning). `plot.py` imports the energy model through the driver, so it needs
archx as well as Matplotlib and NumPy; that recipe does not install Matplotlib.
`launch.sh` runs `plot.py` with `conda run -n gurobi`, a name fixed in the file; that
environment needs the same packages.

```bash
conda run -n fig12-archx python -B zoo/fig12_edp/src/all_bench/run.py --collect-only
conda run -n fig12-archx python -B zoo/fig12_edp/src/all_bench/plot.py
PYTHONPATH=.:src conda run -n fig12-archx python -B -m pytest -q -p no:cacheprovider   zoo/fig12_edp/src/all_bench/test_all_bench.py zoo/fig12_edp/src/all_bench/test_layer_scope.py
```

These tests use synthetic receipt data and the canonical schedule manifest;
they do not depend on completed experiment outputs. The model's independent
15-row reference and five minimal simulator-input sets live under
`../../../snn_edp/`. Count and pricing artifacts stay beside each sample
folder in `archx_artifacts/<sample>/`, outside receipt file sets.

No experiment output is needed to import the driver or validate the energy model.
