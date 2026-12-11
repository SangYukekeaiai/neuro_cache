# Reproducing results

Every command runs from the repo root with the venv active. Each claim cites the code
it comes from; `docs/atlas/README.md` explains the code itself.

## Environment

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pip install -e .
make build
```

- `pip install -e .` installs the packages under `src/` and `src/lays/util.py`, so
  `python -m <module>` works from any directory (`pyproject.toml:10-14`).
- `make build` compiles `cachesim_run` and `cachesim_sweep`, the NoC event simulator
  `src/lays/nocsim/eventsim/eventsim`, and the loas replay binary (`Makefile:5-8`).
  `src/lays/pipeline.py` runs the same makes itself, for the benchmark it runs
  (`src/lays/pipeline.py:333-337`), and `python -m lays.cachesim sweep|run` builds the cache
  simulator when its binary is missing (`src/lays/cachesim/__main__.py:18-23`).
- Gurobi (`gurobipy` in `requirements.txt:1`) is needed only to solve a schedule. Set
  `GRB_LICENSE_FILE` to the path of your license file; never copy the file into the repo.
  `solve-trace` imports gurobipy only when it has a layer to solve
  (`src/lays/scheduler/__main__.py:17-18`) and skips a schedule already in `--cache-dir` only when
  that schedule's stored config digests still match the live config files. Without `--force`
  it reads the cached JSON and compares its `arch_yaml_sha256` and `mapspace_yaml_sha256`
  against the SHA-256 of the arch and mapspace YAMLs it was handed
  (`src/lays/scheduler/__main__.py:222-234`, the comparison at :225-228); an unreadable or
  malformed artifact counts as a mismatch (:229-230), and on any mismatch it re-solves
  instead of skipping (:231-234). Editing an arch or mapspace file in place therefore
  invalidates the cached schedules solved from it, with no need to delete them or pass
  `--force`. The pipeline needs it only when a requested layer
  has no schedule in `examples/schedules/` (`src/lays/pipeline.py:322-325`).
- `NEURO_CACHE_DATA` is the root for data kept outside git, default `data/`
  (`src/lays/util.py:15-24`): the pipeline writes to `$NEURO_CACHE_DATA/demo/<bench>` by default
  (`src/lays/pipeline.py:312-313`), a command given no output flag to `scheduler/`, `tracer/weight_traces/` or `nocsim/tc.csv` there.

## Input contract

One directory per benchmark and capture: `examples/input_trace/<bench>/<trace_dir>/meta.json` plus
one `<layer>.npy` per layer (`src/lays/pipeline.py:40-41`), e.g.
`examples/input_trace/loas/resnet19_T4_n5/`.

- `meta.json` `layers`: layer name to the input shape `[T, B, Cin, Hin, Win]`, five
  positive ints (`src/lays/pipeline.py:201-213`).
- `meta.json` `layer_params`: the same layer names to `{"cout", "kernel", "stride"}`,
  positive ints, required for every layer (`src/lays/formats/input_to_sched_tracer_workload.py:84-105`).
- `meta.json` `n_samples`, equal to B, and `dtype`, `"uint8"`
  (`src/lays/pipeline.py:205-206`, `src/lays/pipeline.py:223-229`).
- `<layer>.npy`: uint8 0/1 spikes whose shape is exactly the declared
  `[T, B, Cin, Hin, Win]` (`src/lays/formats/input_to_sched_tracer_workload.py:74-80`,
  `src/lays/pipeline.py:218-222`).
- Only 3x3 stride-1 layers whose output is at least 1x1 with padding 1 can be replayed;
  every other layer is left out (`src/lays/formats/input_to_sched_tracer_workload.py:108-129`). The workload a
  schedule is solved for is KH=KW=3, CIN=Cin, COUT=`cout`, HO=Hin, WO=Win, T=T
  (`src/lays/formats/input_to_sched_tracer_workload.py:152-162`).
- A tracked schedule must have been solved for that workload, or the pipeline stops and
  names it (`src/lays/formats/sched_to_tracer_noc_schedule.py:53-75`, `src/lays/pipeline.py:290-297`).
- Tags: layer `layer_NN_*` of `vgg16_T4_n5` is `V<NN>` and of `resnet19_T4_n5` is
  `R<NN>` (`src/lays/pipeline.py:49`, `src/lays/pipeline.py:105-114`).

`python -m lays.pipeline --check-bench loas` checks all of this for one benchmark (a
name under `examples/input_trace/` or a directory path), lists the excluded layers with the reason,
and exits 0 when it finds no problem (`src/lays/pipeline.py:170-249`,
`src/lays/pipeline.py:468-471`).

The 5-sample subset in `examples/input_trace/loas/` was cut from the full captures on Delta; see `examples/input_trace/README.md`.

## The four modules, each alone

Running example R9: `resnet19_T4_n5/layer_09_layer2_0_conv2`, sample 0, benchmark loas.
`OUT` is any directory; `data/demo/loas` is the pipeline's default output. First:

```
OUT=data/demo/loas; mkdir -p $OUT/streams/resnet19_T4_n5 $OUT/layers/resnet19_T4_n5 $OUT/cachesim
```

### 1. SNN scheduler: `python -m lays.scheduler solve-trace`

```
python -m lays.scheduler solve-trace --arch loas --trace-root examples/input_trace/loas --trace-dirs resnet19_T4_n5 --layers layer_09_layer2_0_conv2 --cache-dir $OUT/schedules
```

- Inputs: `examples/input_trace/loas/resnet19_T4_n5/meta.json` (`src/lays/scheduler/__main__.py:203-206`);
  the hardware config, default `examples/arch/loas_inst16_node32kb.yaml` for loas and
  `examples/arch/<arch>.yaml` otherwise (`src/lays/scheduler/__main__.py:182-188`); the node
  mapspace, default `examples/node_mapspace/<arch>.yaml` (`src/lays/scheduler/__main__.py:198`);
  Gurobi.
- Outputs: `$OUT/schedules/loas/resnet19_T4_n5/layer_09_layer2_0_conv2.json` with keys
  `arch, trace_dir, layer_name, workload, result, dram_num_steps, mode,
  arch_yaml_sha256, mapspace_yaml_sha256` (`src/lays/formats/sched_to_tracer_noc_schedule.py:23-35`,
  `src/lays/scheduler/artifact.py:77-80`), and
  `$OUT/schedules/summary.csv` with `arch, trace_dir, layer, status, dram_num_steps, error`
  (`src/lays/scheduler/__main__.py:251-257`). The last two JSON keys hold the SHA-256 of the
  arch and mapspace YAML bytes as read at solve time (`sha256_file`,
  `src/lays/formats/sched_to_tracer_noc_schedule.py:38-44`, called at `src/lays/scheduler/artifact.py:74-75`); they are `""` in
  schedules written before those fields existed (the dataclass defaults, `src/lays/formats/sched_to_tracer_noc_schedule.py:34-35`).
- Without `--layers` it solves every replayable layer; each `--layers` name applies to the
  trace dirs whose `meta.json` has it, and a name in none of them exits 2
  (`src/lays/scheduler/__main__.py:207-218`). Any infeasible or failed layer exits 1
  (`src/lays/scheduler/__main__.py:264`).
- `solve` and `enumerate` solve one hand-written layer YAML instead, default
  `examples/workloads/sample_snn_layer.yaml` (`src/lays/scheduler/__main__.py:21-24`).

### 2. Weight-trace generator: `python -m lays.tracer gen`

```
python -m lays.tracer gen --arch loas --trace-root examples/input_trace/loas --trace-dir resnet19_T4_n5 --layer layer_09_layer2_0_conv2 --schedule-cache examples/schedules --sample-start 0 --sample-count 1 --out-dir $OUT/weight_traces
python -m lays.tracer gen --arch loas --trace-root examples/input_trace/loas --trace-dir resnet19_T4_n5 --layer layer_09_layer2_0_conv2 --schedule-cache examples/schedules --sample-start 0 --sample-count 1 --stream > $OUT/streams/resnet19_T4_n5/layer_09_layer2_0_conv2_s00000.wcts
```

- Inputs: the schedule `<schedule-cache>/<arch>/<trace_dir>/<layer>.json`
  (`src/lays/tracer/generate.py:97`), `meta.json` and `<layer>.npy`, and the native replay
  binary built from `src/lays/tracer/include/archmodels/loas/` through the bridge named in
  `src/lays/tracer/__init__.py:19-21`.
- Outputs: the per-step cycle counts
  `$OUT/weight_traces/loas/resnet19_T4_n5/layer_09_layer2_0_conv2/sample_00000.json.gz`
  (`src/lays/tracer/generate.py:83-86`), and with `--stream` one WCTS stream (magic
  `WCTRACE1`, `src/lays/formats/tracer_to_cache_weight_stream.py:43`) on stdout for exactly one sample
  (`src/lays/tracer/stream.py:48-56`). `--dump-trace PATH` writes the same stream to a
  file, which is how the pipeline calls it (`src/lays/pipeline.py:349-350`).

### 3. NoC simulator: `python -m lays.nocsim`

nocsim reads the layer as YAML; the pipeline writes it from the schedule's `workload` block
(`src/lays/pipeline.py:356-358`). By hand:

```
python -c 'import json, sys, yaml; yaml.safe_dump(json.load(open(sys.argv[1]))["workload"], open(sys.argv[2], "w"), sort_keys=False)' examples/schedules/loas/resnet19_T4_n5/layer_09_layer2_0_conv2.json $OUT/layers/resnet19_T4_n5/layer_09_layer2_0_conv2.yaml
python -m lays.nocsim --schedule examples/schedules/loas/resnet19_T4_n5/layer_09_layer2_0_conv2.json --layer $OUT/layers/resnet19_T4_n5/layer_09_layer2_0_conv2.yaml --arch examples/arch/loas_inst16_node32kb.yaml --weight-trace $OUT/weight_traces/loas/resnet19_T4_n5/layer_09_layer2_0_conv2/sample_00000.json.gz --out $OUT/nocsim/resnet19_T4_n5/layer_09_layer2_0_conv2_s00000.csv --simulate
```

- Inputs: schedule JSON, layer YAML, arch YAML, one sample's step cycles
  (`src/lays/nocsim/__main__.py:28-82`), and with `--simulate` the binary
  `src/lays/nocsim/eventsim/eventsim` (`src/lays/nocsim/eventsim.py:16`).
- Outputs: the transaction CSV at `--out` (`src/lays/nocsim/__main__.py:115-121`) and, on stdout,
  `total_cycles`, `unicast_cycles`, `multicast_cycles`, `count_cycles`
  (`src/lays/nocsim/__main__.py:167-172`). The pipeline reads `total_cycles`
  (`src/lays/pipeline.py:378-383`).

### 4. Cache simulator: `python -m lays.cachesim sweep | run`

```
python -c "import json; from lays.pipeline import write_grid; write_grid('$OUT/grid', json.load(open('examples/cache/khkw_grid.json')), 'khkw')"
python -m lays.cachesim sweep --config-grid $OUT/grid/khkw_0.json --trace $OUT/streams/resnet19_T4_n5/layer_09_layer2_0_conv2_s00000.wcts --out $OUT/cachesim/R9_s0_khkw_0.csv
```

- The configs: `examples/cache/khkw_grid.json` holds the 48 configs that `zoo/common/cache_grid.py` builds
  by crossing `examples/cache/base.json` with the axes in `examples/cache/khkw_sweep.json`
  (line size x L2 banks x prefetch, 3 x 4 x 4 = 48 configs,
  `examples/cache/khkw_sweep.json:2-4`, `zoo/common/cache_grid.py:20-36`). It writes one file
  per `cin_block` = line bytes / (`cout_block` x `weight_bytes`) with `write_grid`, because one sweep uses
  one mapper: `khkw_0.json`, `khkw_1.json`, `khkw_2.json` for 16, 32 and 64-byte lines
  (`zoo/common/cache_grid.py:26`, `write_grid` in `src/lays/pipeline.py`). Another base or sweep: `full_grid(base, sweep)` of
  `zoo/common/cache_grid.py`, then `write_grid`.
- `sweep` and `run` pass every later argument to the native `cachesim_sweep` /
  `cachesim_run` (`src/lays/cachesim/__main__.py:13-31`); `python -m lays.cachesim sweep --help` prints
  the native usage. The `--out` directory must exist.
- Output: a CSV with one row per config, including `total_cycles`, `l1_hits`, `l2_hits`,
  `dram_bytes` (`src/lays/cachesim/native/src/instrument/stats.cpp:187-189`).

## End to end: `src/lays/pipeline.py`

For one benchmark it checks the inputs, takes the schedules from `examples/schedules/` and
solves the missing ones into `<out>/schedules/` with one `solve-trace` call, builds the
native tools, generates step cycles and streams, then runs nocsim and the cache sweep per
(layer, sample) and joins them (`src/lays/pipeline.py:316-401`). Steps run in parallel
across commands under `--jobs` (`src/lays/pipeline.py:99-102`).

| Flag | Default | Meaning |
|---|---|---|
| `--bench` | `loas` | benchmark under `examples/input_trace/` (`src/lays/pipeline.py:453`) |
| `--layers` | `V8 V9 R9 R16` | tags, `trace_dir/layer`, or `all` for every replayable layer of `vgg16_T4_n5` and `resnet19_T4_n5` (`src/lays/pipeline.py:47`, `src/lays/pipeline.py:117-135`) |
| `--sample-start`, `--sample-count` | `0`, `5` | samples run per layer (`src/lays/pipeline.py:457-458`) |
| `--out` | `$NEURO_CACHE_DATA/demo/<bench>` | output directory (`src/lays/pipeline.py:312-313`) |
| `--grid` | the 48-config khkw grid | a JSON array of cache configs (`src/lays/pipeline.py:301-309`) |
| `--jobs` | `min(8, cpu count)` | parallel commands (`src/lays/pipeline.py:57`) |
| `--verify-baseline [DIR]` | `.baseline/after` | only compare `<out>/results.csv` with DIR (`src/lays/pipeline.py:463-464`) |
| `--check-bench BENCH` | | only check the input contract (`src/lays/pipeline.py:465-471`) |

```
make demo
python -m lays.pipeline --layers R9 --sample-count 1 --out data/demo/R9
python -m lays.pipeline --layers all --sample-count 1 --out data/demo/all_s1
python -m lays.pipeline --verify-baseline --out data/demo/R9
```

- `make demo` is `python -m lays.pipeline` with the defaults above (`Makefile:10-11`).
- `--layers all` needs Gurobi for every layer without a tracked schedule.
- `--verify-baseline` compares `wcache_total_cycles` with `DIR/wcache/khkw_sweep.csv` and
  `nocsim_total_cycles` with `DIR/nocsim/stage3_results.csv`, prints each mismatch, and
  exits 0 only when every row is in the reference and matches
  (`src/lays/pipeline.py:422-448`).

Outputs under `<out>`: `results.csv`, `summary.md` (geomean speedup per config and every
command run, `src/lays/pipeline.py:404-419`), and the intermediate `schedules/` (only when
it solved), `weight_traces/`, `streams/`, `layers/`, `nocsim/`, `grid/`
(`src/lays/pipeline.py:273`, `src/lays/pipeline.py:342-371`).

`results.csv` has one row per (layer, sample, config) (`src/lays/pipeline.py:385-398`):
`trace_dir, layer, sample, config, layout, line_size_bytes, l2_size_bytes, l2_banks,
prefetch_policy, prefetch_distance, nocsim_total_cycles, wcache_total_cycles,
speedup_vs_nocsim`, where `speedup_vs_nocsim` is nocsim cycles / cache-simulator cycles
(`src/lays/pipeline.py:51-52`, `src/lays/pipeline.py:60-79`).

## Adding a benchmark

1. Native replay model: `src/lays/tracer/include/archmodels/<bench>/` with `main.cpp`, the generator
   header, `native_bridge.py` and a `Makefile`, as for the five existing ones (loas, ptb,
   spinalflow, prosperity, gustavsnn), and its name in `ARCH_NAMES`
   (`src/lays/formats/shared_constants.py:106`), from which `ARCH_NATIVE_BRIDGES` is built
   (`src/lays/tracer/__init__.py:19-21`) and which also sets the `--arch` choices
   (`src/lays/scheduler/__main__.py:102`, `src/lays/tracer/__main__.py:59`).
2. `examples/arch/<bench>.yaml` and `examples/node_mapspace/<bench>.yaml`
   (`src/lays/pipeline.py:179-183`, `src/lays/scheduler/__main__.py:187-198`).
3. The nocsim arch: an entry in `NOCSIM_ARCH`; only loas has one
   (`src/lays/pipeline.py:45`).
4. Traces under `examples/input_trace/<bench>/<trace_dir>/` as in the input contract, then
   `python -m lays.pipeline --check-bench <bench>` until it reports 0 problems.
5. Run it: `python -m lays.pipeline --bench <bench> --layers <trace_dir>/<layer> --out <dir>`.
   Tags (`V8`, `R9`) exist only for `vgg16_T4_n5` and `resnet19_T4_n5`
   (`src/lays/pipeline.py:49`). Missing schedules are solved into `<out>/schedules/`
   (`src/lays/pipeline.py:270-289`); copy them to `examples/schedules/<bench>/<trace_dir>/`
   to track them (`src/lays/pipeline.py:42-43`).

## Writing a sweep script

Another cache grid needs no new code: pass a JSON array of configs with `--grid`; configs
with different `cin_block` run as separate sweeps (`src/lays/pipeline.py:368-371`). For
example, only the 64-byte lines of the khkw grid:

```
python -m lays.pipeline --layers R9 --sample-count 1 --grid data/demo/R9/grid/khkw_2.json --out data/demo/R9_64B
```

Anything else (other layers, archs, or axes) is a new run file under `examples/runs/` (`--run FILE`)
or a new script that does `from lays import pipeline` and reuses `run_all`, `join_results`,
`load_grid` and `resolve_layers` (`src/lays/pipeline.py:68-135`, `src/lays/pipeline.py:301-309`),
or call the four CLIs directly. A minimal one, sweeping the L2 size on one stream:

```python
import json, pathlib, sys
from lays.cachesim.grid import load_base
from lays.pipeline import run_all

trace, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
grid = [dict(load_base(), l2_size_bytes=kb * 1024) for kb in (256, 512, 1024)]
(out / "grid.json").write_text(json.dumps(grid))
run_all([[sys.executable, "-m", "lays.cachesim", "sweep", "--config-grid", str(out / "grid.json"),
          "--trace", str(trace), "--out", str(out / "l2_size.csv")]], [], 1)
```

`run_all` runs each command from the repo root and exits on the first failure, so pass
absolute paths (`src/lays/pipeline.py:90-102`).

## Regenerating schedules

The tracked schedules are `examples/schedules/loas/<trace_dir>/<layer>.json` for V8, V9,
R9 and R16. To re-solve them (Gurobi), solve into a scratch directory with `--force`, then
copy the files into `examples/schedules/loas/<trace_dir>/`:

```
python -m lays.scheduler solve-trace --arch loas --trace-root examples/input_trace/loas --trace-dirs vgg16_T4_n5 resnet19_T4_n5 --layers layer_08_features_27 layer_09_features_30 layer_09_layer2_0_conv2 layer_16_layer3_0_conv2 --cache-dir data/schedules --force
```

A schedule whose workload no longer matches `meta.json` is reported with the command to
re-solve it (`src/lays/formats/sched_to_tracer_noc_schedule.py:69-75`).
