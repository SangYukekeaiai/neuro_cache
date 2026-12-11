# lays.tracer: replay captured spikes on an accelerator model to get its weight trace

`lays.tracer` takes the captured spike trace of one layer and the solved schedule of
that layer for one accelerator. For each sample it runs the native C++ model of the
accelerator on every tile of the schedule. The model decides which weights the hardware
fetches and on which cycle (tick). Two things come out:

- the cycle count of every schedule step, one `.json.gz` file per sample, read by
  `lays.nocsim`;
- the weight addresses with their ticks, as one WCTS stream, read by the cache simulator
  (`lays.cachesim`).

It solves nothing and needs no Gurobi. Run it by hand with `python -m lays.tracer gen`;
the one-shot run `python -m lays.pipeline` calls the same command, in file mode for each
layer and in stream mode for each sample.

Five accelerators have a model: `loas`, `spinalflow`, `ptb`, `gustavsnn`, `prosperity`
(`ARCH_NAMES` in `src/lays/formats/shared_constants.py`). The repo holds one set of
captured spikes, `examples/input_trace/loas/`, and it is the default `--trace-root` for
every `--arch`: each model replays the same spikes and derives the fetches its own
hardware would make.

## How to run

Build the native model of the accelerator first (`g++`, C++17). `make build` at the repo
root builds the `loas` model only, next to the cache simulator and the NoC event
simulator. Every other model has its own Makefile:

```bash
make build                                              # loas only
make -C src/lays/tracer/include/archmodels/prosperity   # or ptb, spinalflow, gustavsnn
```

A bridge raises `FileNotFoundError` with the build command when its binary is missing.
There is one command, `gen`, and it runs in three ways.

**One layer** (`--arch`, `--trace-dir`, `--layer`). Writes one step-cycles file per
sample and skips a sample whose file exists, unless `--force` is given. With
`--workers N` the sample list is cut into chunks of `--sample-chunk-size` and spread over
N forked workers that share the loaded trace.

```bash
PYTHONPATH=src python -m lays.tracer gen --arch loas \
  --trace-dir resnet19_T4_n5 --layer layer_09_layer2_0_conv2 \
  --sample-start 0 --sample-count 1
```

**`--all-layers`.** Replays every valid layer of `--trace-dirs` (1x1 or 3x3 kernel,
stride 1; `valid_layer_names`), one `(trace_dir, layer)` per worker. It is laid out as two
passes, the first 10 samples of the selection for every layer and then the rest, but in
the tree it stops after the first (see Known limits). `--sample-count` is
refused, so the samples come from `--n-samples`: this mode needs a capture with at least
100 samples, and a schedule for every valid layer. The traces in the repo hold 5 samples
and cannot be used here; `examples/input_trace/README.md` says where the full captures
are.

```bash
PYTHONPATH=src python -m lays.tracer gen --arch loas --all-layers \
  --trace-root <full capture>/input_trace/loas --trace-dirs vgg16_T4_all resnet19_T4_all \
  --schedule-cache <schedule root> --n-samples 100 --workers 8
```

**`--stream`.** Writes the WCTS stream of exactly one sample of one layer to stdout and
no file. Log lines go to stderr. It is serial: `--workers` above 1 and `--all-layers` are
refused. `--dump-trace PATH` also writes the stream to PATH (the one-shot run keeps its
streams this way); `--dump-trace-tiles N` stops that copy after N tile frames and still
writes the trailer, so the copy is a valid short stream.

```bash
PYTHONPATH=src python -m lays.tracer gen --arch loas \
  --trace-dir resnet19_T4_n5 --layer layer_09_layer2_0_conv2 \
  --sample-start 0 --sample-count 1 --stream > data/layer_09_s00000.wcts
```

| Flag | Default | Meaning |
|---|---|---|
| `--arch` | required | `loas`, `spinalflow`, `ptb`, `gustavsnn` or `prosperity` |
| `--trace-dir`, `--layer` | none | the layer to replay; required unless `--all-layers` |
| `--all-layers`, `--trace-dirs` | off, `resnet19_T4_n5 vgg16_T4_n5` | replay every valid layer of these trace dirs |
| `--trace-root` | `<repo>/examples/input_trace/loas` | folder that holds the trace dirs |
| `--schedule-cache` | `<repo>/examples/schedules` | schedule root (see "What it reads") |
| `--out-dir` | `$NEURO_CACHE_DATA/tracer/weight_traces` | root of the step-cycles files |
| `--combo-tag` | empty | one-layer mode: extra path segment after `<arch>/` in the output |
| `--sample-start`, `--sample-count` | 0, none | explicit sample range; not with `--all-layers` |
| `--n-samples` | 100 | size of the fixed sample subset, at least 100 |
| `--seed` | 0 | seed of the samples beyond the first 100 |
| `--sample-total` | none | samples in the capture the subset is drawn from (10000 if unset) |
| `--workers` | 1 | worker processes; with `--all-layers`, 0 means every CPU the process may use |
| `--sample-chunk-size` | 10 | samples per call of the native binary |
| `--force` | off | one-layer mode: write a sample again even if its file exists |
| `--stream` | off | one WCTS stream on stdout instead of files |
| `--dump-trace PATH`, `--dump-trace-tiles N` | none | with `--stream`: a copy of the stream, cut after N tile frames |

**Which samples.** A sample index is a position on the B axis of the trace. With
`--sample-count` the samples are `sample-start` to `sample-start + sample-count - 1`.
Without it, `sample_indices` (`weight_trace.py`) picks a fixed subset of
`range(n_total)`, `n_total` being `--sample-total` or 10000: the 100 indices
`sorted(random.Random(0).sample(range(n_total), 100))`, plus `--n-samples - 100` more
drawn with `--seed`. Fewer than 100 is refused. `--sample-count` with `--sample-total`
draws `sample-count` samples (at least 100) the same way. With the 5-sample traces of the
repo, always pass `--sample-start` and `--sample-count` (indices 0 to 4): the default
subset draws indices from 0 to 9999 and the run ends with an `IndexError`.

## What it reads

The files named in parentheses are under `src/lays/formats/`.

- **Input trace** (`input_to_sched_tracer_workload.py`): `<trace-root>/<trace-dir>/`
  holds `meta.json` and one `<layer>.npy`, a `uint8` array of 0/1 spikes with shape
  `[T, B, Cin, Hin, Win]`. `load_layer_trace` checks the shape against `meta.json`.
- **Schedule file** (`sched_to_tracer_noc_schedule.py`):
  `<schedule-cache>/<arch>/<trace-dir>/<layer>.json`, a `ScheduleArtifact` written by
  `python -m lays.scheduler solve-trace`. The repo tracks four, all for `loas`, under
  `examples/schedules/loas/`. `schedule_from_strategy` (`sched_to_tracer_noc_decode.py`)
  decodes its `result.strategy`.
- **Tiles** (`shared_tiles.py`, with `StepInfo` from `sched_to_tracer_noc_steps.py`): not
  stored. `iter_node_tiles` lists one `NodeTileSpec` per `(dram_i, noc_i, core_id)`.
  `node_bound[dim]` is how many values of the dim the tile spans (the dim's total divided
  by its DRAM-temporal, NoC-temporal and core-spatial factors); `tile_offset[dim]` is
  where the tile starts.

## Where results land

- **File modes**: `<out-dir>/<arch>/<trace_dir>/<layer>/sample_<i5>.json.gz`, with
  `<i5>` the sample index on five digits. Default `--out-dir` is
  `$NEURO_CACHE_DATA/tracer/weight_traces`; `data_root()` in `src/lays/util.py` falls
  back to `<repo>/data`. The file is gzip JSON tagged `format: "step_cycles_v1"`
  (`save_step_cycles`, `src/lays/formats/tracer_to_noc_step_cycles.py`): `arch`,
  `trace_dir`, `layer_name`, `sample_idx`, `workload_dims`, `dram_num_steps`,
  `noc_num_steps`, and one entry per step in `tiles` with `dram_i`, `noc_i`,
  `mac_cycles`, `lif_cycles`. `mac_cycles` is the largest cycle count among the cores of
  that step; `lif_cycles` is always null. The file holds no weight address. nocsim reads
  it through `--weight-trace`.
- **`--stream`**: one WCTS stream on stdout (`stream_weight_trace`,
  `src/lays/formats/tracer_to_cache_weight_stream.py`): a header, one tile frame per
  `(dram_i, noc_i)` step holding each core's bursts `(tick, kh, kw, cin, cout_start,
  cout_end)`, and a trailer with the burst count. `n_cores` in the header is the product
  of the schedule's NoC spatial factors, so idle cores count. The stream is format
  version 2 (ticks strictly ascending inside a core), and version 3 for `gustavsnn`
  (equal ticks allowed: concurrent bursts of one core).

## Files

| File | What it holds |
|---|---|
| `__init__.py` | `ARCH_NATIVE_BRIDGES`: accelerator name to the module path of its bridge |
| `__main__.py` | the arguments of `gen` (`parse_args`) and the choice of mode (`main`) |
| `generate.py` | file modes: `run_one_combo`, `run_all_layers`, `_resolve_samples`, the worker pools |
| `stream.py` | stream mode: `run_stream`, `emit_stream` |
| `weight_trace.py` | `load_schedule`, `node_level_spatial_product`, `reconstruct_samples`, `assemble_layer_traces`, `merge_cores_by_tick`, `sample_indices` |
| `include/tick_output.h` | `write_tick_grouped`: the output record shared by the five binaries |
| `include/archmodels/<arch>/<Arch>Gen.h` | the model: `reconstruct_sample` for one tile and one sample |
| `include/archmodels/<arch>/main.cpp` | the binary (`loasgen`, `ptbgen`, `spinalflowgen`, `gustavgen`, `prosperitygen`) |
| `include/archmodels/<arch>/native_bridge.py` | `reconstruct_samples_native`: packs the task, runs the binary, unpacks |
| `include/archmodels/<arch>/Makefile` | builds the binary in place (`make`, `make clean`) |
| `src/lays/formats/tracer_to_noc_cache_weight_trace.py` | the data classes `CoreEntry`, `TickEntry`, `TileWeightTrace`, `LayerWeightTrace` |

## How one sample is replayed

1. `check_schedule_matches_trace`: the schedule's `workload.problem` must equal the
   workload that `meta.json` gives for the layer. If not, the layer is refused before any
   sample is skipped or written. Then `load_schedule` reads the schedule and lists its
   tiles.
2. `reconstruct_samples` calls the bridge of the accelerator. The bridge cuts the trace
   down to the requested samples, writes `trace.bin` and `task.bin` (trace shape, one
   record per tile, sample list) to a temporary directory and runs the binary once:
   `<binary> trace.bin task.bin out.bin`. The binary calls `reconstruct_sample` for each
   (sample, tile) and writes the tile's cycle count and its addresses grouped by tick.
3. `assemble_layer_traces` groups the cores of each `(dram_i, noc_i)` step and merges
   them tick by tick. One `LayerWeightTrace` per sample comes back.

A **fetch** is `(kh, kw, cin, cout_start, cout_end)`: the weights at kernel position
`(kh, kw)` and input channel `cin` for the tile's output channels
`[cout_start, cout_end)`, fetched as one burst. HO and WO are not part of it, because the
same weights serve every output pixel. Its **tick** is a cycle index that starts at 0 in
every tile of every core.

## The five accelerator models

All five map an output pixel to input pixels the same way: `hin = ho + kh - pad` and
`win = wo + kw - pad`, with `pad = (kernel - 1) / 2` taken from the tile's KH and KW
bounds. A position outside the input counts as no spike.

| Model | Tile it reads | A weight is fetched | Fetches per tick of a core | `mac_cycles` |
|---|---|---|---|---|
| LoAS | one pixel, CIN range, T range | once per `(kh, kw, cin)` that spikes at any t | 1 | fetches |
| PTB | one pixel, CIN range, T range | as LoAS | 1 | `max(fetches, compute)` |
| SpinalFlow | one pixel, CIN range, T range | once per spike `(t, kh, kw, cin)` | 1 | fetches |
| Prosperity | HO x WO block, T range, one CIN per walk | once per bit of a row's pattern | 1 | fetches |
| GustavSNN | HO x WO block, CIN range, one t | once per HO row and `(kh, kw, cin)` | up to the wave width | sum of wave lengths |

### LoAS (`loas/LoASGen.h`)

One tile is one output pixel `(ho, wo)`. Walk `kh`, then `kw`, then `cin`. If that input
spikes at any timestep of the tile's T range, emit one fetch: at most one per weight and
tile. Tick = position in that order, so `mac_cycles` equals the number of fetches.

### PTB (`ptb/PTBGen.h`)

Pass 1 is the LoAS walk; the addresses and their ticks come from it alone. Pass 2 walks
the surviving lines left to right and merges a line with the next one when their spike
vectors never have a 1 at the same timestep. A merged pair is one group and `ln` is the
number of groups. `ln` only enters the cycle count (`compute_cycle_count`), with
`TW_SIZE = 8`, `PE_ROWS_MAX = 16`, `PE_COLS_MAX = 8`, and T and COUT the tile's bounds:

```
active_rows = min(COUT, 16)
active_cols = min(ceil(T / 8), 8)
last_col    = T - 8 * (active_cols - 1)
compute     = max(ln + active_rows + T, ln + active_rows + active_cols + last_col)
mac_cycles  = max(number of fetches, compute)
```

### SpinalFlow (`spinalflow/SpinalFlowGen.h`)

Walk `t` first, then `kh`, `kw`, `cin`, and emit one fetch per spike. `t` is not part of
the address, so a weight is fetched again each time its input spikes. Tick = position in
that order; `mac_cycles` equals the number of fetches.

**Example for the three one-pixel models** (what the three binaries give for it). Pixel
`(ho=1, wo=1)`, 3x3 kernel, `CIN=2`, `T=4`, `COUT=[0,16)`; here `kh = hin`, `kw = win`.
Spikes: `(1,1,0)` at t0 and t1, `(1,1,1)` at t0, `(1,2,0)` at t2, `(2,2,1)` at t1 and t3.
PTB merges `(1,1,1)` with `(1,2,0)`, so `ln = 3` and `compute = max(23, 24) = 24`.

```
loas        mac_cycles 4    (1,1,0) (1,1,1) (1,2,0) (2,2,1)
ptb         mac_cycles 24   (1,1,0) (1,1,1) (1,2,0) (2,2,1)
spinalflow  mac_cycles 6    (1,1,0) (1,1,1) (1,1,0) (2,2,1) (1,2,0) (2,2,1)
```

### Prosperity (`prosperity/ProsperityGen.h`)

The binary handles one input channel per tile record; the bridge makes one record per
resident CIN (`_expand_cin_tiles`) and joins the walks one after the other
(`_combine_cin_results`: ticks shifted, cycle counts added). Within one channel:

1. Each `(ho, wo, t)` of the tile is a row: a bitmask of the kernel positions that see a
   spike, `bit = kh * KW + kw`.
2. Rows are sorted by popcount, ascending; ties keep the `(ho, wo, t)` order.
3. For each row, the most recently processed row whose bits are a subset of it is its
   prefix. The row's pattern is `bits XOR prefix`, or its own bits if there is none.
4. Each set bit of the pattern is one fetch and one cycle.

Fetches follow popcount order, not pixel order, and a row without a prefix can fetch a
weight that an earlier row fetched already.

**Example** (pinned by `test_prosperity_section3_hand_example_keeps_popcount_order` in
`tests/test_tracer_cli.py`). One channel, tile `HO=2, WO=2, T=1`, `COUT=[0,8)`, 3x3
kernel, spikes at `(hin, win)` = (0,2), (1,1), (1,2), (2,0), (2,1):

| Row `(ho,wo)` | Bits | Prefix | Pattern | Fetches `(kh,kw)` | Ticks |
|---|---|---|---|---|---|
| (0,0) | {8} | none | {8} | (2,2) | 0 |
| (0,1) | {5,7,8} | (0,0) | {5,7} | (1,2) (2,1) | 1-2 |
| (1,0) | {5,7,8} | (0,1) | {} | none | none |
| (1,1) | {2,4,5,6,7} | none | {2,4,5,6,7} | (0,2) (1,1) (1,2) (2,0) (2,1) | 3-7 |

Twelve spike bits give 8 fetches and `mac_cycles = 8`; (1,2) and (2,1) are fetched twice.

### GustavSNN (`gustavsnn/GustavGen.h`)

A tile is a block of output pixels at one timestep, with all its resident input channels.

1. `reconstruct_tile` builds a line list for each HO row of the tile. A line is one
   `(kh, kw, cin)`; it is kept if any WO position of the tile sees a spike there. Lines
   are ordered by `kh`, `kw`, `cin`.
2. `addresses_and_ticks` groups the HO rows into waves of up to `wave_width` rows. Rows
   of a wave advance together: line `j` of a row is fetched at `wave_start + j`. A wave
   lasts as long as its longest row, and `mac_cycles` is the sum of the wave lengths.

So several fetches share a tick, and two rows can fetch the same weight at the same tick.
The wave width is not a flag: it is the product of the sizes in
`NodeLevel.spatial_split.factors` of the schedule (`node_level_spatial_product`), passed
to the binary in the task. Because of the shared ticks the stream is WCTS version 3; the
writer and the reader of the cache simulator both accept equal ticks only in version 3.

**Example** (pinned in `tests/test_tracer_cli.py` by
`test_gustavsnn_section4_example1_streams_same_tick_bursts_in_one_core`). Channel 0 as in
the Prosperity example, channel 1 with spikes at (0,0) and (1,1); tile
`HO=2, WO=2, CIN=2, T=1`, wave width 8. Lines as `(kh,kw,cin)`:

```
ho=0   (1,0,1) (1,1,1) (1,2,0) (2,1,0) (2,1,1) (2,2,0) (2,2,1)
ho=1   (0,0,1) (0,1,1) (0,2,0) (1,1,0) (1,1,1) (1,2,0) (1,2,1) (2,0,0) (2,1,0) (2,2,0)
```

Both rows are in one wave of length 10: 17 fetches in `mac_cycles = 10`. Ticks 0 to 6
hold two fetches each (row `ho=0` first), ticks 7 to 9 only row `ho=1`.
`test_gustavsnn_section4_example2_streams_wave2_in_one_core` pins nine rows in two waves.

## Known limits

- The bridges do not check the tile shape their model assumes. The LoAS, PTB and
  SpinalFlow bridges pass the HO and WO offset of a tile but not its HO and WO extent, so
  a schedule whose tiles span more than one output pixel is replayed on the first pixel
  only. The GustavSNN bridge passes the T offset but not the T extent, so only that
  timestep of a tile is read. No bridge passes a KH or KW offset: every tile is taken to
  hold the whole kernel.
- `check_schedule_matches_trace` compares the layer shape only. `StepCycles.check_against`
  can compare a step-cycles file's `arch`, `trace_dir`, `layer_name` and step counts with a
  schedule, but `python -m lays.nocsim` does not call it (see `src/lays/nocsim/README.md`).
- `--all-layers` stops after the layers of pass 1 are written: `_run_pass` in
  `generate.py` unpacks each 8-field task into 7 names, so the first layer to finish
  raises `ValueError: too many values to unpack`. Pass 2 never runs, no per-layer or
  `FAILED` line is printed, and the command exits 1 with a traceback. It ignores `--force`
  and `--combo-tag`.

## Tests

```bash
PYTHONPATH=src python -m pytest tests/test_tracer_*.py -q
```

| File | What it covers |
|---|---|
| `tests/test_tracer_cli.py` | the schedule check, in both file modes and before existing outputs are skipped; the step-cycles file; `--stream` on resnet19 layer 09 sample 0 against a fixed SHA-256; the Prosperity and GustavSNN examples above; wave width from the schedule; a 1x1 kernel on all five models |
| `tests/test_tracer_bridge_offsets.py` | `_pack_task` of the LoAS, PTB and SpinalFlow bridges: a missing HO or WO offset is packed as 0 |
| `tests/test_tracer_stream_dump.py` | `emit_stream`: the `--dump-trace` copy equals the stream; `--dump-trace-tiles` gives a valid short stream |
| `tests/test_tracer_trace.py` | `build_workload_from_trace`, `exclusion_reason`, `valid_layer_names`, `layer_params`, also on the two `meta.json` files of the repo |

A test that needs a native binary is skipped when the binary is not built. The two output
formats have `tests/test_formats_step_cycles.py` and `tests/test_formats_weight_stream.py`.
