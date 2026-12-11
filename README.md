# lays

## Overview

lays simulates spiking neural network (SNN) accelerators on captured spike
traces with four components. The **SNN scheduler** solves a mapping schedule per
layer with Gurobi (`src/lays/scheduler/__main__.py:98-126`). The **weight-trace generator**
replays the captured spikes against that schedule through each architecture's native
model and writes per-step cycle counts and the weight-address stream
(`src/lays/tracer/__main__.py:1-6`). The **NoC simulator** turns the schedule and
the cycle counts into NoC/DRAM transactions and a cycle total (`src/lays/nocsim/__main__.py:145-168`).
The **cache simulator** runs the weight-address stream through a cache hierarchy over a
grid of configurations (`src/lays/cachesim/__main__.py:13-23`). `src/lays/pipeline.py` runs the
four and joins their cycle totals (`src/lays/pipeline.py:107-118`).

```
src/lays/scheduler/          SNN scheduler            python -m lays.scheduler {solve,enumerate,solve-trace}
src/lays/tracer/   weight-trace generator   python -m lays.tracer gen
src/lays/nocsim/             NoC simulator            python -m lays.nocsim
src/lays/cachesim/           cache simulator          python -m lays.cachesim {sweep,run}
src/lays/parser/, src/lays/util.py                   YAML parsers, path helpers
src/lays/pipeline.py         end-to-end run           python -m lays.pipeline [--run FILE]
examples/                    arch/ node_mapspace/ cache/ schedules/ workloads/
examples/runs/               run files of python -m lays.pipeline (loas_demo.yaml)
examples/cachesim/           WCTS fixtures + to_stream.py
examples/input_trace/loas/   5-sample spike captures: meta.json + one .npy per layer
zoo/common/                  code zoo campaigns share: cache_grid.py (builds cache grids) + its test
zoo/demo_l2pf/               L2-prefetch demo campaign: config, driver, committed results
tests/                       pytest suite
```

## Installation

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pip install -e .
make build
```

`make build` compiles the cache simulator, the NoC event simulator and the loas
replay binary (`Makefile:5-8`). Gurobi is needed only to solve schedules: `solve-trace`,
or the pipeline for a layer `examples/schedules/` lacks (`src/lays/pipeline.py:376-379`).
Point `GRB_LICENSE_FILE` at your license file.

## Quick start

`make demo` runs `python -m lays.pipeline`, which reads `examples/runs/loas_demo.yaml` (`Makefile:10-11`): loas layers
V8, V9, R9, R16 (`examples/runs/loas_demo.yaml:11`, `src/lays/pipeline.py:518`), samples 0..4 (`examples/runs/loas_demo.yaml:12`, `src/lays/pipeline.py:521-522`),
the 48 cache configs of `examples/cache/khkw_grid.json` (`examples/runs/loas_demo.yaml:13-14`), written to
`data/demo/loas/` (`src/lays/pipeline.py:367-368`, `src/lays/util.py:23-24`). `make test` runs the tests under `tests/`; `python -m pytest zoo/common` runs the cache-grid ones.

## Reproducing results

Each module alone on R9 (resnet19_T4_n5/layer_09_layer2_0_conv2, sample 0), after `make demo`:
```
OUT=data/demo/loas; mkdir -p $OUT/cachesim
python -m lays.scheduler solve-trace --arch loas --trace-root examples/input_trace/loas --trace-dirs resnet19_T4_n5 --layers layer_09_layer2_0_conv2 --cache-dir $OUT/schedules
python -m lays.tracer gen --arch loas --trace-root examples/input_trace/loas --trace-dir resnet19_T4_n5 --layer layer_09_layer2_0_conv2 --schedule-cache examples/schedules --sample-start 0 --sample-count 1 --out-dir $OUT/weight_traces
python -m lays.nocsim --schedule examples/schedules/loas/resnet19_T4_n5/layer_09_layer2_0_conv2.json --layer $OUT/layers/resnet19_T4_n5/layer_09_layer2_0_conv2.yaml --arch examples/arch/loas_inst16_node32kb.yaml --weight-trace $OUT/weight_traces/loas/resnet19_T4_n5/layer_09_layer2_0_conv2/sample_00000.json.gz --out $OUT/nocsim/resnet19_T4_n5/layer_09_layer2_0_conv2_s00000.csv --simulate
python -c "import json; from lays.pipeline import write_grid; write_grid('$OUT/grid', json.load(open('examples/cache/khkw_grid.json')), 'khkw')" && python -m lays.cachesim sweep --config-grid $OUT/grid/khkw_0.json --trace $OUT/streams/resnet19_T4_n5/layer_09_layer2_0_conv2_s00000.wcts --out $OUT/cachesim/R9_s0_khkw_0.csv
```

Inputs, outputs and the full pipeline: `docs/REPRODUCE.md`. The code: `docs/atlas/README.md`.
