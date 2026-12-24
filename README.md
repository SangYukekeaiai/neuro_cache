# lays

This repository is the artifact of the paper whose figures are listed under
[Figure tasks](#figure-tasks): the simulators (the package `lays`), the inputs they run
on, and under `zoo/` one folder per experiment. That section says which folder makes
which figure, what the folder needs, and which figures can be drawn again from the files
tracked here.

## Overview

lays measures how the weight fetches of spiking neural network (SNN) accelerators behave
in an on-chip memory system, on captured spike traces. It has four modules, each with
its own command, and one command that runs the four in order.

- The **SNN scheduler** solves a loop schedule per layer with Gurobi.
- The **tracer** replays the captured spikes against that schedule through the native
  model of one accelerator (LoAS, PTB, SpinalFlow, Prosperity, GustavSNN) and writes the
  per-step cycle counts and the weight-address stream.
- The **NoC simulator** turns the schedule and the cycle counts into NoC and DRAM
  transactions and a cycle total.
- The **cache simulator** runs the weight-address stream through a cache hierarchy over a
  grid of configurations.
- The **one-shot run** runs the four for a set of layers and samples and joins the two
  simulators' cycle totals: speedup = NoC-simulator cycles / cache-simulator cycles.

```
src/lays/scheduler/   SNN scheduler      python -m lays.scheduler {solve,enumerate,solve-trace}
src/lays/tracer/      tracer             python -m lays.tracer gen
src/lays/nocsim/      NoC simulator      python -m lays.nocsim
src/lays/cachesim/    cache simulator    python -m lays.cachesim {sweep,run}
src/lays/pipeline.py  one-shot run       python -m lays.pipeline [--run FILE]
src/lays/formats/     what the modules hand to each other: definitions, writers, readers
src/lays/parser/      readers of the layer, arch and node mapspace YAML files
src/lays/util.py      repo_root, data_root, trace_root
examples/             arch/ node_mapspace/ cache/ schedules/ workloads/ runs/
examples/weight_trace/ WCTS fixtures + to_stream.py
examples/input_trace/loas/   5-sample spike captures: meta.json + one .npy per layer
zoo/                  the experiments built on lays, one folder per task; zoo/common/ is shared
tests/                pytest suite
```

Each module has a `README.md` beside its code, with its flags, formats and limits:
`src/lays/scheduler/`, `src/lays/tracer/`, `src/lays/nocsim/`, `src/lays/cachesim/`,
`src/lays/parser/`. This file covers what joins them.

## Installation

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pip install -e .
make build
```

- Needs Python 3.12 or later, g++ with C++17, and GNU make. `make test` also needs
  `pytest`, which `requirements.txt` does not list.
  Python 3.12 is what the pins of `requirements.txt` need (scipy 1.18.1 needs 3.12, numpy
  2.4.6 needs 3.11), and the two roofline tasks (`zoo/eval_roofline/`,
  `zoo/eval_spad_cache/`) use its syntax. `pyproject.toml` declares 3.10 because it
  describes the package `lays` alone, which the Stokes jobs of `zoo/wt500_campaign/` and
  `zoo/eval_scaling_sim/` run under Python 3.11.
- `pip install -e .` installs the package `lays` from `src/` (`pyproject.toml`), so
  `python -m lays.<module>` works from any directory. Without it, run from the repo root
  with `PYTHONPATH=src`.
- `make build` compiles the cache simulator (`cachesim_run`, `cachesim_sweep`), the NoC
  event simulator `src/lays/nocsim/eventsim/eventsim` and the loas replay binary. The
  other four accelerators are built one by one:
  `make -C src/lays/tracer/include/archmodels/<arch>`. The one-shot run runs the same
  makes for the benchmark it runs, and `python -m lays.cachesim sweep|run` builds the
  cache simulator when its binary is missing.
- Gurobi (`gurobipy` in `requirements.txt`) is needed only to solve a schedule:
  `solve`, `enumerate`, `solve-trace` for a layer without a matching schedule in its
  cache, or the one-shot run for a layer `examples/schedules/` lacks. Set
  `GRB_LICENSE_FILE` to the path of your licence file; never copy the file into the repo.
- scipy, also in `requirements.txt`, gives the Student-t factor of the 95% intervals in
  `zoo/common/fig12_roofline.py`, `zoo/eval_scaling_sim/src/aggregate.py` and
  `zoo/cache_dse/jobs/stokes/aggregate.py`. Without it they use 1.96 and do not say so.

Some scripts under `zoo/` start other commands with `conda run -n <name>`, so the name
must exist or be replaced:

| Name | Needed by | What it must hold |
|---|---|---|
| `gurobi` (the solving environment) | the solve steps of `zoo/wt500_campaign/run.py` and `zoo/eval_scaling_sim/src/gen_inputs.py` (`--conda-env` names another), and of `src/run_baselines.py` and `src/check_consistency.py` in `zoo/fig3_design_space/` (`--env`) | the packages of `requirements.txt` and a Gurobi licence. `lays` need not be installed in it: all of these scripts put `src/` on `PYTHONPATH` for the solver. `zoo/fig12_edp/src/all_bench/launch.sh` uses the same name for its plot, which needs archx and Matplotlib instead. |
| `base` | the solve step of `zoo/eval_scaling/src/gen_inputs.py` (`--conda-env`) | the same |
| `fig12-archx` | the tasks that price energy, next paragraph | archx; [the characterization README](zoo/snn_edp/inputs/characterization/README.md) (Provisioning) creates it |

The energy model in `zoo/snn_edp/`, and the tasks that price energy with it
(`zoo/fig12_edp/`, `zoo/fig1_energy_profiling/` and the CACTI reharvest job of
`zoo/cache_dse/`), also need archx, pinned in `zoo/snn_edp/requirements.txt`. pip builds
its Rust core, so this install needs Rust and Cargo. The `archx -ireg` line copies the
CACTI 7 interface, which the installed archx lacks, into it; run it once in every new
environment. See [the model README](zoo/snn_edp/README.md#the-archx-backend).

```
pip install -r zoo/snn_edp/requirements.txt
archx -ireg -iname cacti7 -idir zoo/snn_edp/src/cacti7
```

## Input traces

- `examples/input_trace/loas/` holds five samples each of VGG16 and ResNet19. They are
  tracked, and `make demo`, `make test` and `zoo/demo_l2pf/` need no others.
- The 500-sample captures that the other tasks replay are a public dataset outside git,
  except one: the SDT capture of Figure 2 (`A04/sdt_2_512_T4_n500`) is not in it.
  [examples/input_trace/README.md](examples/input_trace/README.md) names the dataset and its
  revision, lists the captures and says which folder `NEURO_CACHE_TRACES` must name.

Two environment variables name places outside the repo:

| Variable | Read by | Meaning |
|---|---|---|
| `NEURO_CACHE_DATA` | `data_root()` in `src/lays/util.py` | Root for results kept outside git; default `<repo>/data`. The one-shot run writes to `$NEURO_CACHE_DATA/demo/<bench>`; a module given no output flag writes under `$NEURO_CACHE_DATA/scheduler/`, `tracer/weight_traces/` or `nocsim/`. |
| `NEURO_CACHE_TRACES` | `trace_root()` in `src/lays/util.py` | The folder that holds input traces kept outside the repo; no default. A run file may name it: `trace_root: $NEURO_CACHE_TRACES`. |

## Quick start

```
make demo
make test
```

`make demo` is `python -m lays.pipeline` with no flags. It reads the run file
`examples/runs/loas_demo.yaml`: benchmark loas on `examples/arch/loas_inst16_node32kb.yaml`,
layers V8, V9, R9 and R16, samples 0 to 4, the 48-config cache grid
`examples/cache/khkw_grid.json`. Results go to `data/demo/loas/`. `make test` runs the
tests under `tests/`; `python -m pytest zoo/common` runs the tests of the shared zoo code
(the cache grid and the energy tables). One of them compares the grid files with those of
`make demo` and is skipped until `data/demo/loas/grid/` exists.

## Figure tasks

One row per folder of `zoo/`; each links to its README, which gives the commands.
"Installation" is the environment of the section above, "solving" is the `gurobi` or
`base` environment of its table, "traces" are the 500-sample captures, and "not stated"
means that no README here says it.

| Folder | Makes | Environment | Needs, to make its numbers | Where they were made | Draws again from tracked files |
|---|---|---|---|---|---|
| [fig1_energy_profiling](zoo/fig1_energy_profiling/README.md) | Figure 1 | `fig12-archx`; `plot.py`: Installation | traces for the counts, then archx | VGG16 counts on Stokes; ResNet19 not stated | no: the numbers and counts are on no branch or tag |
| [fig2_hw_n_sweep](zoo/fig2_hw_n_sweep/README.md) | Figure 2 | Installation | traces, of which the SDT capture is not public; no solver | Stokes | yes |
| [fig3_design_space](zoo/fig3_design_space/README.md) | Figure 3 | Installation; solving for steps 2 and 3 | a solve; no traces | not stated | yes, after step 1 (`src/enumerate.py`, no solver), which writes a file of about 320 MB |
| [fig5_reuse_distance](zoo/fig5_reuse_distance/README.md) | Figure 5 | Installation | 130 weight traces that are not in the repository | not stated | yes |
| [eval_scaling](zoo/eval_scaling/README.md) | the scaling figure of the evaluation (number not stated) | Installation; solving | traces and a solve | not stated | yes, with `plot.py --from-csv` |
| [cache_dse](zoo/cache_dse/README.md) | the cache design-space figure of the evaluation (number not stated) | `plot.py`: Installation; the runner: its own on Stokes, with archx for one job | traces and the runner in `jobs/stokes/` | Stokes | yes |
| [eval_spad_cache](zoo/eval_spad_cache/README.md) | `fig:eval-spad-cache` (number not stated) | Installation | the raw rows of the `fig12_edp` campaign | the campaign: Stokes | no: the raw rows are on no branch or tag, and not public |
| [eval_roofline](zoo/eval_roofline/README.md) | `fig:eval-roofline` (number not stated) | Installation | the same raw rows | the campaign: Stokes | no, for the same reason |
| [fig12_edp](zoo/fig12_edp/README.md) | the 500-sample energy-delay campaign: the repriced results that `eval_spad_cache` reads, and the power and area table (number not stated) | `fig12-archx` | traces, archx, and for `run.py` three input files that are on no branch or tag (its README names them) | Stokes | no figure of the paper; the repriced results and the table are tracked in `results/` |
| [wt500_campaign](zoo/wt500_campaign/README.md) | the schedules of the 500-sample campaign | Installation; solving | traces and a solve | schedules on DeltaAI | no figure; the schedules are tracked in `results/` |
| [snn_edp](zoo/snn_edp/README.md) | the energy and delay model that `fig12_edp` and `fig1_energy_profiling` run | `fig12-archx` | saved simulator counters | does not apply | no figure |
| [eval_scaling_sim](zoo/eval_scaling_sim/README.md) | the scaling study by simulation; not the paper's scaling figure | Installation; solving | traces and a solve | not stated; job files for Stokes and Delta | no: no result is tracked |
| [sensitivity_perlayer](zoo/sensitivity_perlayer/README.md) | latency per layer, scratchpad against cache; not in the paper | Installation | the tracked results of `fig12_edp` | does not apply | yes |
| [demo_l2pf](zoo/demo_l2pf/README.md) | a comparison with and without L2 prefetch; not a figure | Installation | the five-sample subset | a cluster run, not named | no figure; the results are tracked |
| [sensitivity](zoo/sensitivity/README.md) | nothing yet: a planned study | none | does not apply | does not apply | no |
| [common](zoo/common/README.md) | code that several tasks share | Installation | does not apply | does not apply | no figure |

The schedules of the campaign (`zoo/wt500_campaign/results/schedules/`) and of the demo
(`examples/schedules/`) are tracked, so a reader solves only to change or check them. The
redrawn figures have the same data; the letter shapes depend on the fonts installed.

## The run file

The one-shot run takes what to run from a YAML file, `--run FILE`, default
`examples/runs/loas_demo.yaml` (`load_run` in `src/lays/pipeline.py`). Every key is
required and no other key is allowed:

| Key | Meaning | Flag that wins over it |
|---|---|---|
| `bench` | the benchmark: a folder under `trace_root` and an accelerator name | `--bench` |
| `arch` | the arch file the NoC simulator runs the benchmark on | |
| `trace_root` | the folder with one folder per benchmark | |
| `workloads` | tag prefix to trace dir, `{V: vgg16_T4_n5, R: resnet19_T4_n5}`: `V8` is layer 8 of `vgg16_T4_n5` | |
| `layers` | tags, `trace_dir/layer`, or `all` (every tag of `workloads`) | `--layers` |
| `samples` | `{start, count}` | `--sample-start`, `--sample-count` |
| `grid` | a JSON array of cache configs | `--grid` |
| `grid_name` | names the configs in `results.csv` (`khkw_00`, ...) and the grid files (`khkw_0.json`, ...) | |
| `out` | the output folder; `null` means `$NEURO_CACHE_DATA/demo/<bench>` | `--out` |

`arch`, `trace_root`, `grid` and `out` are paths: environment variables in them are
expanded (an unset one stops the run) and a relative path starts at the repo root.
With `--grid`, the configs are named after the grid file's name without `.json`.

## Input contract

One folder per benchmark and capture: `<trace_root>/<bench>/<trace_dir>/meta.json`
plus one `<layer>.npy` per layer, e.g. `examples/input_trace/loas/resnet19_T4_n5/`.

- `meta.json` `layers`: layer name to the input shape `[T, B, Cin, Hin, Win]`, five
  positive ints; every layer of one folder has the same B.
- `meta.json` `layer_params`: the same layer names to `{"cout", "kernel", "stride"}`,
  positive ints, required for every layer (`layer_params` in
  `src/lays/formats/input_to_sched_tracer_workload.py`).
- `meta.json` `n_samples`, equal to B, and `dtype`, `"uint8"`.
- `<layer>.npy`: uint8 0/1 spikes whose shape is exactly the declared
  `[T, B, Cin, Hin, Win]` (`load_layer_trace` in the same file).
- Only stride-1 layers with a 1x1 kernel (padding 0) or a 3x3 kernel (padding 1) whose
  output is at least 1x1 can be replayed; every other layer is left out
  (`exclusion_reason`, `valid_layer_names`). The workload a schedule is solved for is
  KH=KW=`kernel`, CIN=Cin, COUT=`cout`, HO=Hin, WO=Win, T=T (`build_workload_from_trace`).
- A tracked schedule must have been solved for that workload, or the one-shot run stops
  and names it, with the command that solves it again (`check_schedule_matches_trace` in
  `src/lays/formats/sched_to_tracer_noc_schedule.py`).

`python -m lays.pipeline --check-bench loas` checks all of this for one benchmark (a
name under the run file's `trace_root`, or a folder path). It also wants
`examples/arch/<bench>.yaml`, `examples/node_mapspace/<bench>.yaml`, a native model with
a `Makefile`, the name in `ARCH_NAMES`, and the benchmark in the run file. It prints one
line per trace dir (layers, usable layers, tracked and stale schedules) and every
excluded layer with the reason, and exits 0 when it finds no problem (`check_bench`).

The 5-sample subset in `examples/input_trace/loas/` is cut from the full captures;
`examples/input_trace/README.md` says how, and where those are.

## How the data flows

```
<trace_root>/<bench>/<trace_dir>/meta.json + <layer>.npy        uint8 [T, B, Cin, Hin, Win]
   | build_workload_from_trace                    formats/input_to_sched_tracer_workload.py
   v
workload {KH, KW, CIN, COUT, HO, WO, T, shape}
   | solve_best_schedule (Gurobi)                 python -m lays.scheduler solve-trace
   v
schedule file <cache>/<arch>/<trace_dir>/<layer>.json           formats/sched_to_tracer_noc_schedule.py
   | check_schedule_matches_trace, load_schedule, iter_node_tiles
   | the native model of the accelerator: src/lays/tracer/include/archmodels/<arch>/
   v
LayerWeightTrace, one per sample                                python -m lays.tracer gen
   |-- save_step_cycles    -> sample_NNNNN.json.gz -> python -m lays.nocsim --weight-trace F --simulate
   |                                                    -> prints total_cycles
   '-- stream_weight_trace -> WCTS stream          -> python -m lays.cachesim sweep --config-grid G --trace X
                                                        -> CSV, one row per config
   python -m lays.pipeline joins the two on (trace_dir, layer, sample) -> results.csv, summary.md
```

What one module hands to the next is defined in `src/lays/formats/`. The file name says
who writes it and who reads it:

| File | What it defines |
|---|---|
| `input_to_sched_tracer_workload.py` | the input contract above, and the workload built from it |
| `sched_to_tracer_noc_schedule.py` | the schedule file (`ScheduleArtifact`) |
| `sched_to_tracer_noc_decode.py` | the loop structure decoded from a schedule's strategy |
| `sched_to_tracer_noc_steps.py` | the NoC simulator's per-step position flags |
| `tracer_to_noc_cache_weight_trace.py` | `LayerWeightTrace`, the tracer's result in memory |
| `tracer_to_noc_step_cycles.py` | the step-cycles file, `sample_NNNNN.json.gz` |
| `tracer_to_cache_weight_stream.py` | the WCTS stream |
| `shared_constants.py`, `shared_tiles.py` | constants and `ARCH_NAMES`; the per-core tiles of a schedule |

The four modules import `lays.formats`, `lays.parser` and `lays.util`, and not each
other; only `src/lays/pipeline.py` runs all four, through their commands.

## The four modules, each alone

Running example R9: `resnet19_T4_n5/layer_09_layer2_0_conv2`, sample 0, benchmark loas.
`OUT` is any folder; `data/demo/loas` is the default output of the one-shot run. Every
command runs from the repo root. First:

```
OUT=data/demo/loas; mkdir -p $OUT/streams/resnet19_T4_n5 $OUT/layers/resnet19_T4_n5 $OUT/cachesim
```

**1. SNN scheduler.** Solves the layer into `$OUT/schedules/loas/resnet19_T4_n5/` and
writes `$OUT/schedules/summary.csv`. Details, `solve` and `enumerate`, and when a cached
schedule is reused: `src/lays/scheduler/README.md`.

```
python -m lays.scheduler solve-trace --arch loas --trace-root examples/input_trace/loas --trace-dirs resnet19_T4_n5 --layers layer_09_layer2_0_conv2 --cache-dir $OUT/schedules
```

**2. Tracer.** The first command writes the step cycles
`$OUT/weight_traces/loas/resnet19_T4_n5/layer_09_layer2_0_conv2/sample_00000.json.gz`;
the second writes the WCTS stream of exactly one sample to stdout (with `--stream`,
`--dump-trace PATH` writes it to a file instead, which is how the one-shot run calls it).
Details and the five accelerator models: `src/lays/tracer/README.md`.

```
python -m lays.tracer gen --arch loas --trace-root examples/input_trace/loas --trace-dir resnet19_T4_n5 --layer layer_09_layer2_0_conv2 --schedule-cache examples/schedules --sample-start 0 --sample-count 1 --out-dir $OUT/weight_traces
python -m lays.tracer gen --arch loas --trace-root examples/input_trace/loas --trace-dir resnet19_T4_n5 --layer layer_09_layer2_0_conv2 --schedule-cache examples/schedules --sample-start 0 --sample-count 1 --stream > $OUT/streams/resnet19_T4_n5/layer_09_layer2_0_conv2_s00000.wcts
```

**3. NoC simulator.** It reads the layer as YAML: the first command writes the schedule's
`workload` block, as the one-shot run does. The second writes the transaction CSV at
`--out` and prints `total_cycles`, `unicast_cycles`, `multicast_cycles`, `count_cycles`
and `dram_cycles`; the one-shot run reads `total_cycles`. Details:
`src/lays/nocsim/README.md`.

```
python -c 'import json, sys, yaml; yaml.safe_dump(json.load(open(sys.argv[1]))["workload"], open(sys.argv[2], "w"), sort_keys=False)' examples/schedules/loas/resnet19_T4_n5/layer_09_layer2_0_conv2.json $OUT/layers/resnet19_T4_n5/layer_09_layer2_0_conv2.yaml
python -m lays.nocsim --schedule examples/schedules/loas/resnet19_T4_n5/layer_09_layer2_0_conv2.json --layer $OUT/layers/resnet19_T4_n5/layer_09_layer2_0_conv2.yaml --arch examples/arch/loas_inst16_node32kb.yaml --weight-trace $OUT/weight_traces/loas/resnet19_T4_n5/layer_09_layer2_0_conv2/sample_00000.json.gz --out $OUT/nocsim/resnet19_T4_n5/layer_09_layer2_0_conv2_s00000.csv --simulate
```

**4. Cache simulator.** One sweep uses one mapper, so `write_grid` in
`src/lays/pipeline.py` splits a grid into one file per `cin_block` (line bytes /
(`cout_block` x `weight_bytes`)): `khkw_0.json`, `khkw_1.json`, `khkw_2.json` for 16, 32
and 64-byte lines. The first command does that by hand; after a one-shot run the files
are in `<out>/grid/`. The sweep writes a CSV with one row per config, `total_cycles`
among its columns; the `--out` folder must exist. Details, the config keys and the
stream format: `src/lays/cachesim/README.md`.

```
python -c 'import json, sys; from lays.pipeline import write_grid; print(*write_grid(sys.argv[2], json.load(open(sys.argv[1])), "khkw").values(), sep="\n")' examples/cache/khkw_grid.json $OUT/grid
python -m lays.cachesim sweep --config-grid $OUT/grid/khkw_0.json --trace $OUT/streams/resnet19_T4_n5/layer_09_layer2_0_conv2_s00000.wcts --out $OUT/cachesim/R9_s0_khkw_0.csv
```

`examples/cache/khkw_grid.json` is `examples/cache/base.json` crossed with the axes in
`examples/cache/khkw_sweep.json`: line size x L2 banks x prefetch, 3 x 4 x 4 = 48
configs. `full_grid` in `zoo/common/cache_grid.py` builds it, and
`zoo/common/test_cache_grid.py` keeps the file equal to it.

## The one-shot run: `python -m lays.pipeline`

What `demo` in `src/lays/pipeline.py` does, in order:

1. **Layers.** `resolve_layers` turns `--layers` into `(trace_dir, layer)` pairs: a
   `trace_dir/layer` as given, a tag through the run file's `workloads`, or `all`.
2. **Checks.** `check_inputs` refuses a missing benchmark folder, a benchmark that is not
   the run file's, a missing `meta.json` or `.npy`, an excluded layer, and samples beyond
   B. A missing schedule when `gurobipy` does not import is refused too. All problems are
   printed, and nothing is written.
3. **Schedules.** When `examples/schedules/<bench>/` has every layer, it is used as is.
   Otherwise it is copied into `<out>/schedules/` and one `solve-trace` call solves the
   missing layers there. Every schedule is then checked against `meta.json`.
4. **Builds.** `make` of the cache simulator, of the NoC event simulator, and of the
   benchmark's native model.
5. **Tracer.** In parallel under `--jobs`: per layer one `gen` that writes the step
   cycles of every sample, and per (layer, sample) one `gen --stream --dump-trace` that
   writes `<out>/streams/<trace_dir>/<layer>_sNNNNN.wcts`.
6. **NoC simulator.** The schedule's `workload` block goes to
   `<out>/layers/<trace_dir>/<layer>.yaml`; per (layer, sample) one `python -m lays.nocsim
   ... --simulate` on the run file's `arch`, its CSV in `<out>/nocsim/`.
7. **Cache simulator.** `write_grid` writes the grid files to `<out>/grid/`; per (layer,
   sample, grid file) one `python -m lays.cachesim sweep`. A sweep that returns another
   row count than its grid file has configs stops the run.
8. **Join.** `join_results` pairs each cache row with the NoC-simulator `total_cycles`
   of its (trace_dir, layer, sample) and adds `speedup_vs_nocsim`.

Every command runs from the repo root with `<repo>/src` first on `PYTHONPATH`; the
first that fails stops the run and prints its stderr.

| Flag | Default | Meaning |
|---|---|---|
| `--run` | `examples/runs/loas_demo.yaml` | the run file |
| `--bench`, `--layers`, `--sample-start`, `--sample-count`, `--out` | the run file's | see the run file |
| `--grid` | the run file's `grid` | a JSON array of cache configs |
| `--jobs` | `min(8, cpu count)` | commands run at once; each can use several GB |
| `--verify-baseline [DIR]` | `.baseline/after` | only compare `<out>/results.csv` with DIR |
| `--check-bench BENCH` | | only check the input contract |

```
make demo
python -m lays.pipeline --layers R9 --sample-count 1 --out data/demo/R9
python -m lays.pipeline --layers all --sample-count 1 --out data/demo/all_s1
python -m lays.pipeline --verify-baseline <reference dir> --out data/demo/loas
```

- `--layers all` needs Gurobi for every layer without a tracked schedule.
- `--verify-baseline` compares `wcache_total_cycles` with `DIR/wcache/khkw_sweep.csv` and
  `nocsim_total_cycles` with `DIR/nocsim/stage3_results.csv`, prints each mismatch, and
  exits 0 only when there are rows and every row is in the reference and matches
  (`verify`). The repo holds no reference folder.

Outputs under `<out>`: `results.csv`, `summary.md` (geomean speedup per config, and every
command run, in order), and the intermediate `schedules/` (only when it solved),
`weight_traces/`, `streams/`, `layers/`, `nocsim/`, `grid/`. `results.csv` has one row per
(layer, sample, config): `trace_dir, layer, sample, config, layout, line_size_bytes,
l2_size_bytes, l2_banks, prefetch_policy, prefetch_distance, nocsim_total_cycles,
wcache_total_cycles, speedup_vs_nocsim` (`join_results`, `speedup`).

## Adding a benchmark

1. Native replay model: `src/lays/tracer/include/archmodels/<bench>/` with `main.cpp`,
   the generator header, `native_bridge.py` and a `Makefile`, as for the five existing
   ones, and the name added to `ARCH_NAMES` in `src/lays/formats/shared_constants.py`.
   `ARCH_NAMES` sets the `--arch` choices of the scheduler and the tracer, and the
   tracer builds its table of bridges from it (`ARCH_NATIVE_BRIDGES` in
   `src/lays/tracer/__init__.py`).
2. `examples/arch/<bench>.yaml` and `examples/node_mapspace/<bench>.yaml`.
3. A run file under `examples/runs/` that names the benchmark, its arch file for the NoC
   simulator, the trace root, the workloads, the layers, the samples and the grid.
4. Traces under `<trace_root>/<bench>/<trace_dir>/` as in the input contract, then
   `python -m lays.pipeline --run <file> --check-bench <bench>` until it reports 0
   problems.
5. Run it: `python -m lays.pipeline --run <file>`. Missing schedules are solved into
   `<out>/schedules/`; copy them to `examples/schedules/<bench>/<trace_dir>/` to track
   them.

## Writing a sweep script

Another cache grid needs no new code: pass a JSON array of configs with `--grid`, or
name it in a run file; configs with different `cin_block` run as separate sweeps. For
example, only the 64-byte lines of the khkw grid, from the grid files of an earlier run:

```
python -m lays.pipeline --layers R9 --sample-count 1 --grid data/demo/R9/grid/khkw_2.json --out data/demo/R9_64B
```

Anything else (other layers, accelerators or axes) is a task under `zoo/`: a folder with
its script, its config and its results. A script there imports `run_all`,
`join_results`, `resolve_layers` and `write_grid` from `lays.pipeline`, and the grid
builder from `zoo/common/cache_grid.py` (`load_base`, `load_sweep`, `full_grid`), or
calls the four commands directly; `zoo/demo_l2pf/run.py` is one. A minimal one,
sweeping the L2 size on one stream (argv: the stream, an output folder):

```python
import json, pathlib, sys
from lays.util import repo_root
sys.path.insert(0, str(repo_root() / "zoo/common"))
from cache_grid import load_base
from lays.pipeline import run_all

trace, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
grid = [dict(load_base(), l2_size_bytes=kb * 1024) for kb in (256, 512, 1024)]
(out / "grid.json").write_text(json.dumps(grid))
run_all([[sys.executable, "-m", "lays.cachesim", "sweep", "--config-grid", str(out / "grid.json"),
          "--trace", str(trace), "--out", str(out / "l2_size.csv")]], [], 1)
```

`run_all` runs each command from the repo root and exits on the first failure, so pass
absolute paths. All points of one grid file must share one `cin_block`; those of
`base.json` do.

## Regenerating schedules

The tracked schedules are `examples/schedules/loas/<trace_dir>/<layer>.json` for V8, V9,
R9 and R16. To solve them again (Gurobi), solve into a scratch folder with `--force`,
then copy the files into `examples/schedules/loas/<trace_dir>/`:

```
python -m lays.scheduler solve-trace --arch loas --trace-root examples/input_trace/loas --trace-dirs vgg16_T4_n5 resnet19_T4_n5 --layers layer_08_features_27 layer_09_features_30 layer_09_layer2_0_conv2 layer_16_layer3_0_conv2 --cache-dir data/schedules --force
```

A schedule solved for another workload than `meta.json` gives is reported with the
command that solves it again (`check_schedule_matches_trace`).

## What is not on this branch

- **The state before the reorganisation** is the git tag `archive-2026-12`. Only there: the
  plans (`docs/plans/`), the copy of archx that is now an installed package
  (`zoo/archx/`), three studies (`zoo/sparseloop_validation/`, `zoo/set_utilization/`,
  `zoo/concat_vs_khkw/`), and older plot scripts and result folders. For example:

  ```
  git show archive-2026-12:docs/plans/
  ```

- **On no branch or tag:** the raw rows of the `fig12_edp` campaign, the `outputs/` folder
  behind Figure 1, and three input files of `zoo/fig12_edp/run.py`. The task READMEs say
  what cannot be run without them.
- **Results a run writes** go under `$NEURO_CACHE_DATA` or into a task's ignored folders,
  and are not tracked unless the task's README says so.
