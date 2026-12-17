# lays.cachesim: event-driven simulator of the weight caches of a multi-core accelerator

`lays.cachesim` replays the weight fetches of one layer sample through a cache hierarchy
and reports how many cycles the layer takes. It reads a WCTS stream (bursts of weight
addresses per core per tile, written by `python -m lays.tracer gen --stream`) and one or
more cache configs. Each core has a private L1; all cores share one L2 with `l2_banks`
ports; one DRAM port sits behind the L2. A swappable address mapper (four layouts) turns
weight coordinates `[KH][KW][CIN][COUT]` into cache lines, so one stream can be replayed
under several layouts. The output is one CSV row per config.

The simulator is C++ under `native/`. `__main__.py` only starts the two native programs.
The one-shot run `python -m lays.pipeline` calls `python -m lays.cachesim sweep` once per
stream and grid file. Campaign scripts under `zoo/` call the module or start the binaries
themselves.

## How to run

```bash
PYTHONPATH=src python -m lays.cachesim sweep --config-grid GRID.json --trace STREAM [options]
PYTHONPATH=src python -m lays.cachesim run   --config CFG.json       --trace STREAM [options]
```

`sweep` starts `native/build/release/cachesim_sweep`: it reads the stream once and steps
one engine per grid point, tile by tile. `run` starts `native/build/release/cachesim_run`:
one config, plus the debugging outputs. Every argument after the command goes to the
binary unchanged (`--help` included) and its exit code is returned: 0 ok, 2 usage error,
1 any other failure. If the binary is missing, `native()` in `__main__.py` first runs
`make -C src/lays/cachesim/native MODE=release apps`.

Flags of both commands:

| flag | default | meaning |
|---|---|---|
| `--config-grid PATH` (`sweep`) | required | config grid, see "Config keys" |
| `--config PATH` (`run`) | required | one config as a JSON object |
| `--trace PATH` | required | WCTS stream; `-` is stdin, `fd:N` an open descriptor |
| `--out PATH` | `-` | where the CSV goes; `-` is stdout |
| `--header` / `--no-header` | header on | print the CSV header line or not |
| `--arm NAME` | `cache` | `arm` column: `cache`, `spad_oracle`, `spad_wcache`, `spad_nocsim` |
| `--tier`, `--git-commit` | empty | `tier` and `git_commit` columns, free text |
| `--run-id STRING` | a random UUIDv4 | `run_id` column; one value for all rows of a sweep |
| `--hist PATH` | off | distinct addresses per (core, tile), CSV |
| `--oracle PATH` | off | access log of a prior run; needed by `policy` or `l2_policy` `belady` |

Only `sweep`: `--max-engines N` (default 256; a larger grid is refused at startup) and
`--progress` (one line per finished tile on stderr). Only `run` (a filter flag without its
file flag is a usage error):

| flag | meaning |
|---|---|
| `--cache-state PATH` | CSV, one row per fill, evict or invalidate; filters `--cache-state-core N`, `--cache-state-tile N`, `--cache-state-limit N` (default -1 = no filter) |
| `--line-trace PATH` | CSV, one row per stay of a line in a cache; `--line-trace-level l1\|l2\|both` (default `l1`), `--line-trace-core N`, `--line-trace-tile N`, `--line-trace-line N`, `--line-trace-limit N` |
| `--barrier-log PATH` | CSV, one row per (tile, core) at each tile barrier, cumulative stall counters |
| `--access-log PATH` | binary log of every demand probe (input of `--oracle`) |
| `--l2-oracle PATH` | like `--oracle` but only the L2 records; for `l2_policy = belady`; not together with `--oracle` |
| `--oracle-only` | run no engine; the row has `total_cycles == tick_base_total` and empty result columns |

Example for `run`, on the fixture slice tracked in `examples/weight_trace/` (2 tiles, 8
cores; `to_stream.py` writes it as a WCTS stream):

```bash
PYTHONPATH=src python examples/weight_trace/to_stream.py \
    examples/weight_trace/loas_vgg16_layer01_v2.json > data/fixture.wcts
PYTHONPATH=src python -m lays.cachesim run --config examples/cache/base.json \
    --trace data/fixture.wcts --run-id demo
```

Example for `sweep`. All points of one grid must share one line shape (see "Known
limits"), so the 16 points of `examples/cache/khkw_grid.json` with `cin_block` 16 are cut
out first:

```bash
PYTHONPATH=src python -c "import json; g = json.load(open('examples/cache/khkw_grid.json')); \
print(json.dumps([c for c in g if c['cin_block'] == 16]))" > data/khkw_64b.json
PYTHONPATH=src python -m lays.cachesim sweep --config-grid data/khkw_64b.json \
    --trace data/fixture.wcts --run-id demo
```

A stream can also come down a pipe: `python -m lays.tracer gen ... --stream | python -m
lays.cachesim sweep --config-grid GRID.json --trace -`.

## What it reads

- **WCTS stream** (`--trace`): one layer sample, written by `stream_weight_trace` in
  `src/lays/formats/tracer_to_cache_weight_stream.py`, which `python -m lays.tracer gen
  --stream` calls. Format: section "WCTS stream".
- **Config or config grid** (`--config`, `--config-grid`): JSON, read by `parse_config` and
  `parse_config_grid` in `native/src/config.cpp`. Section "Config keys".
- **Access log** (`--oracle`, `--l2-oracle`): the binary file `run --access-log` writes
  (`native/include/cachesim/instrument/access_log.h`): an 8-byte magic, then one 8-byte
  `AccessRecord` (level, core, line id) per demand probe. It must come from a run over the
  same stream and the same layout.

## Where results land

There is no default output file. The CSV goes to stdout unless `--out PATH` is given; the
file at `PATH` is overwritten. Warnings and oracle reports go to stderr. The one-shot run
`python -m lays.pipeline` captures the stdout of each sweep and joins it into
`$NEURO_CACHE_DATA/demo/<bench>/results.csv`; it keeps its grid files in `.../grid/` and
its streams in `.../streams/`.

The CSV has one header line and one row per config, 116 columns, fixed by `csv_columns()`
in `native/src/instrument/stats.cpp`. An undefined ratio is an empty cell. In groups:

- Identity: `run_id`, `git_commit`, `arm`, `tier` (from flags); `arch`, `n_cores`,
  `workload`, `layer`, `sample_idx` (from the stream header).
- The config as run: one column per key of "Config keys" (the L1 prefetch keys under
  their short names `prefetch_policy` and `prefetch_distance`, its axis and directions
  not at all), plus `l1_num_lines`, `l1_num_sets`, `l2_num_lines`, `l2_num_sets`,
  `line_size_bytes`.
- Headline: `total_cycles` (simulated length of the layer), `tick_base_total` (sum of the
  stream's `mac_cycles`, the length with no memory stall), `stretch_cycles` (their
  difference).
- Hits: `l1_hits`, `l1_accesses`, `l1_hit_rate`, `l2_hits`, `l2_accesses`, `l2_hit_rate`,
  `dram_accesses`, `dram_bytes`.
- Stall cycles summed over cores, by cause (`stall_l1_slot` ... `stall_barrier`), their
  sum `stall_total`, then `core_stall_sum`, `fetch_latency_sum`, `hidden_latency`,
  `hidden_fraction`.
- Prefetch outcomes of the L1 (`pf_*`) and the L2 (`l2_pf_*`), and model health
  (`padding_fraction`, MSHR occupancy percentiles, `max_wait_depth`, `events`,
  `sim_wall_seconds`, distinct addresses per core and tile).

`RunStats::check_invariants` stops the program with exit code 1, and no CSV is written,
when the eight stall causes do not sum to `stall_total`, when `hidden_latency` is negative,
when the L1 prefetch outcomes and drops do not sum to `pf_issued`, or when the L2 ones sum
to more than `l2_pf_issued`.

Side files: `--hist` is a CSV with the columns `arch, workload, layer, sample_idx, tile,
core, distinct_addresses`. `--cache-state`, `--line-trace` and `--barrier-log` are CSVs
with `#` comment lines (notes on the columns at the top, a row count at the end); read
them with `pandas.read_csv(path, comment='#')`.

## Files

Paths are under `src/lays/cachesim/`. The sources under `native/src/` follow the folders of
the headers under `native/include/cachesim/` (written `.../` below); some headers have no
source file.

| file | what it holds |
|---|---|
| `__main__.py` | commands `sweep` and `run`: `main`, `native` (build if missing, start the binary) |
| `native/Makefile` | GNU make build: `lib`, `apps`, `test`, `test-cli`, `test-run`, `release`, `clean`; `MODE=fixture` (`-O0 -g`, default) or `MODE=release` (`-O2 -DNDEBUG`), objects in `build/<mode>/`. `make release` builds only `libcachesim.a`; `make MODE=release apps` builds the two programs |
| `native/apps/cachesim_run.cpp`, `cachesim_sweep.cpp` | the two programs: flags (`parse_args`, `kUsage`) and the run loop (`run`) |
| `native/apps/cli_args.h`, `output.h`, `oracle_io.h` | shared by both programs: `UsageError`, `check_arm`, `uuid4`, `TraceFd`; `lines_per_burst`, `PaddingMeter`, `write_out`; `read_oracle_lines`, `build_oracles`, `attach_oracles`, `report_overruns` |
| `native/include/cachesim/config.h` | `RunConfig` (every key and its default), `parse_config`, `parse_config_grid`, `validate`, `to_engine_params` |
| `.../enum_names.h`, `types.h` | config and CSV spellings of the enums; tagged scalar types (`LineId`, `CoreId`, `SimTime`, ...), `Axis`, `Coord`, `Burst`, `WeightShape` |
| `.../trace/` | `stream_format.h` (`StreamHeader`, `decode_header`, `encode_header`), `byte_source.h` (`FdByteSource`, `MemByteSource`), `tile_trace.h` (`TileTrace` interface), `stream_trace.h` (`StreamingTileTrace`, holds one tile at a time) |
| `.../layout/` | `AddressMapper` (`expand`, `locate`, `neighbour`), the four mappers `BlockPackMapper`, `SplitCinMapper`, `KhkwSplitMapper`, `CinKhkwConcatMapper`, and `make_mapper` |
| `.../core/` | `Engine` (event handlers in `engine.cpp`, core and tile barrier in `engine_core.cpp`), `EventQueue`, `CacheLevel` (`triage`), `MshrFile`, `Port`, `Request` |
| `.../index/`, `.../replacement/`, `.../prefetch/` | `CacheArray` and `SetAssociativeArray`; `make_policy` and the policies (LRU, FIFO, Belady with `NextUseOracle`, RRIP, LFU, `PfLruPolicy`); `make_prefetcher` and the prefetchers |
| `.../instrument/` | `RunStats` and `csv_columns` (the results row), `DistinctAddressHistogram`, `CacheStateLog`, `LineTrace`, `AccessLog`, `BarrierLog` |
| `.../sweep.h` | `BroadcastSweep`: many engines over one pass of the stream |
| `native/tests/` | unit tests, shell tests and their helpers (see "Tests") |

## Config keys

A config is one flat JSON object. Values are integers or quoted strings only; a float, a
boolean, an unknown key or a duplicate key is an error. Every key is optional. Defaults
are the member initializers of `RunConfig` in `native/include/cachesim/config.h`.

| key | default | meaning |
|---|---|---|
| `cin_block`, `cout_block`, `weight_bytes` | 1, 16, 1 | weights per line along CIN and COUT, bytes per weight; `line_size_bytes` is their product |
| `layout` | `block_pack` | or `split_cin`, `khkw_split`, `cin_khkw_concat` |
| `cin_lo_blocks` | -1 | `split_cin` only: width of the low CIN digit; -1 = number of L1 sets. Other layouts accept only -1 |
| `l1_size_bytes`, `l1_assoc` | 8192, 8 | L1 of each core |
| `l2_size_bytes`, `l2_assoc` | 524288, 16 | shared L2 |
| `policy` | `lru` | replacement at both levels: `lru`, `fifo`, `belady`, `rrip`, `lfu` |
| `l2_policy` | same as `policy` | replacement at the L2; also `pf_lru`, `pf_lru_rand` (L2 only) |
| `rrip_bits` | 2 | counter width of `rrip`, 1 to 8 |
| `inclusion` | `non_inclusive` | or `inclusive` (an L2 eviction also removes the line from every L1) |
| `l1_mshrs`, `l1_tgts_per_mshr` | 16, 20 | L1 miss entries per core, requests per entry |
| `l2_mshrs`, `l2_tgts_per_mshr` | 20, 12 | the same for the L2 |
| `l1_demand_reserve`, `l2_demand_reserve` | -1, -1 | entries a prefetch may not take; -1 = `lines_per_burst`; must be below the level's `*_mshrs` |
| `l1_latency`, `l1_ii` | 0, 1 | L1 lookup latency; cycles between two requests the L1 port accepts |
| `l2_latency`, `l2_ii`, `l2_banks` | 10, 1, 1 | the same for each L2 bank port; number of bank ports |
| `l2_to_l1_latency` | 0 | from L2 data ready to L1 fill |
| `l2_miss_latency`, `dram_ii` | 100, 1 | DRAM latency; cycles between two requests the DRAM port accepts |
| `core_accept_ii` | 1 | least gap between serving one burst and issuing the next, at least 1 |
| `l1_prefetch_policy` (same key: `prefetch_policy`) | `none` | `next_access`, `next_line`, `neighbour` (also `neighbor`) |
| `l1_prefetch_distance` (same key: `prefetch_distance`) | 0 | must be at least 1 with a policy; `next_line` without the key runs at 1 |
| `l1_prefetch_axis`, `l1_prefetch_up`, `l1_prefetch_down` | `cin`, 1, 1 | `neighbour` only: axis `cin`, `cout`, `kh` (also `pos`), `kw`; each direction is an integer, 0 = off |
| `l2_prefetch_policy` | `none` | as for the L1, plus `distance_aware` (L2 only) |
| `l2_prefetch_distance` | 1 | |
| `l2_prefetch_axis`, `l2_prefetch_up`, `l2_prefetch_down` | `cin`, 1, 1 | `neighbour` only |
| `l2_prefetch_min_touches` | 3 | `distance_aware`: a line triggers after this many demand touches in the tile; 0 = off |
| `l2_prefetch_trigger` | `touch` | `touch` or `miss`. Left out, it becomes `miss` for every policy but `distance_aware`; a written `touch` with another policy is refused |

`lines_per_burst` is the number of lines the widest burst of the stream covers
(`lines_per_burst` in `native/apps/output.h`, from `burst_span` in the stream header).
`validate` resolves the -1 values with it. The parser and `validate` refuse, among others:
a cache size that is not a whole number of lines and sets, `l1_mshrs` below
`lines_per_burst`, `policy` or `l2_policy` `random`, `inclusion` `exclusive`, and `pf_lru`
on the `policy` key. Warnings
(`W_MSHR_VS_LINES`, `W_FEW_SETS`, `W_CIN_LO_VS_SETS`, `W_PREFETCH_BUDGET`,
`W_MIN_TOUCHES_FILTERS_ALL`, `W_ZERO_II`, `W_NEXT_LINE_IGNORED_OPTION`, and
`W_CIN_LO_UNREACHABLE` from `make_mapper`) go to stderr and do not stop the run.

Layouts, as nestings from outer to inner (`native/include/cachesim/layout/mapper.h`):
`block_pack` `[KH][KW][cin_blk][cout_blk]`; `split_cin`
`[KH][KW][cin_hi][cout_blk][cin_lo]`; `khkw_split` `[pos_hi][cout_blk][cin_blk][pos_lo]`
with `pos = kh * KW + kw` split at `min(8, KH*KW)`; `cin_khkw_concat` `[cout_blk][d]` with
`d = cin_blk * KH*KW + kh * KW + kw`.

A config grid file (`--config-grid`) has one of two forms. The first is a JSON array of
configs, run in file order. The second is an object `{"base": {...}, "axes": {key:
[values], ...}}`, expanded to the full cross product with the first axis varying slowest.

- `examples/cache/base.json`: one config (usable with `run --config`).
- `examples/cache/khkw_grid.json`: an array of 48 configs, the grid the one-shot run reads.
  It holds three `cin_block` values (4, 8, 16), so it must be split by `cin_block` before
  `sweep`; `write_grid` in `src/lays/pipeline.py` does that.
- `examples/cache/khkw_sweep.json`: not a grid file. It lists the axes (`line_bytes`,
  `l2_banks`, `prefetch`) that `zoo/common/cache_grid.py` crosses with `base.json` to build
  `khkw_grid.json`.

## WCTS stream

One stream holds one layer sample. All fields are little-endian with no padding. The
reader accepts `format_version` 2 and 3 and refuses any other value. The two versions
have the same bytes; they differ in one rule on burst ticks (below).

Fixed header, 56 bytes:

| offset | type | field | rule checked by `decode_header` |
|---|---|---|---|
| 0 | 8 bytes | magic `WCTRACE1` | |
| 8 | u32 | `format_version` | 2 or 3 |
| 12 | u32 | `header_bytes` | length of the whole header |
| 16 | i32 | `n_tiles` | >= 0 |
| 20 | i32 | `n_cores` | >= 1 |
| 24 | i32 | `weight_bytes` | >= 1 |
| 28 | i32 | `burst_dim` | 0 to 3 (`KH, KW, CIN, COUT`) |
| 32 | i32 | `burst_stride` | >= 1 |
| 36 | i32 | `burst_span` | >= 1 (the writer stores the longest run of the stream) |
| 40 | i32 | `n_addr_fields` | 5 |
| 44 | i32 | `n_spatial` | >= 0 |
| 48 | i32 | `n_dims` | 7 |
| 52 | i32 | `identity_bytes` | >= 0 |

Then, in this order: 5 i32 address field codes, which must be `0, 1, 2, 3, 4` (`KH, KW,
CIN, COUT, RunEnd`); `n_spatial` pairs `(i32 dim_id, i32 factor)` with ascending `dim_id`
in 0..6 and a product of factors equal to `n_cores`; 7 pairs `(i32 dim_id, i32 extent)`
with ids 0..6 in order (`KH, KW, CIN, COUT, HO, WO, T`); the identity block of
`identity_bytes` bytes, four NUL-terminated strings `arch`, `workload`, `layer`,
`sample_idx` (an integer in text). `header_bytes` must equal `56 + 4*5 + 8*n_spatial +
8*7 + identity_bytes`.

Then `n_tiles` tile frames, `tile_index` counting from 0:

- Frame prefix, 24 bytes: `i32 tile_index, i32 n_core_blocks, i64 mac_cycles, u64
  payload_bytes`. `payload_bytes` is the size of the core blocks that follow.
- Core block: `i32 core_id, i32 n_bursts`, then `n_bursts` burst records. Core ids ascend
  inside a frame. A core with no burst in the tile is left out; `n_bursts` is at least 1.
- Burst record, 28 bytes: `i64 local_tick, i32 kh, i32 kw, i32 cin, i32 cout, i32
  run_end`. `(kh, kw, cin, cout)` is the first weight of the run. The run walks the axis
  `burst_dim` from that weight's coordinate up to `run_end` (exclusive) in steps of
  `burst_stride`; an empty run is refused.
- Ticks are offsets inside the tile, >= 0. Inside one core they strictly ascend in
  version 2. Version 3 also allows equal ticks, which stand for bursts issued together by
  one core.
- `mac_cycles` minus the largest tick of the frame must be at least 1. A frame with no
  core block and `mac_cycles` 0 is accepted as an empty tile.

Trailer, 12 bytes: `i32 -1, u64 total_bursts`; the count must equal the bursts decoded.

The header's `weight_bytes` is checked but not used: line sizes come from the config key
`weight_bytes`. `stream_weight_trace` writes version 3 for `arch` `gustavsnn` and version 2
otherwise, always COUT runs (`burst_dim` 3). The reader is `decode_header` in
`native/include/cachesim/trace/stream_format.h` and `StreamingTileTrace::advance` in
`native/src/trace/stream_trace.cpp`.

## How a run is simulated

Time is in integer cycles.

- The first burst of a core is issued at the tile start plus its first tick. Each later
  burst is issued `max(gap, core_accept_ii)` cycles after the previous one is served,
  where `gap` is the tick difference in the stream (`Engine::serve`). A stall thus shifts
  the rest of the tile.
- The mapper expands a burst to its distinct lines; each line is a demand request through
  the L1 port. The burst is served when its last line arrives (`Engine::on_issue`).
- Each level looks in its array, then in its own MSHR entries, and only then forwards
  (`CacheLevel::triage`). An L2 hit fills the L1 after `l2_to_l1_latency`; an L2 miss takes
  the DRAM port and fills the L2 after `l2_miss_latency`, then the L1. A request that finds
  no free MSHR entry waits and is retried; a prefetch in that case is dropped.
- When every core has served its last burst, the tile ends `mac_cycles - max_tick` cycles
  later and all cores start the next tile together (`Engine::on_barrier`). `total_cycles`
  is the end of the last tile.
- Events at the same cycle run in the order fill, barrier, probe, issue
  (`native/include/cachesim/core/event.h`). The only random value in the programs is the
  default `run_id`.

## Known limits

- One sweep uses one mapper. `BroadcastSweep` refuses a grid whose points differ in
  `cin_block`, `cout_block`, `weight_bytes`, `layout` or `cin_lo_blocks`. Run one sweep per
  line shape.
- `stream_weight_trace` writes COUT runs only. The reader accepts runs along KH, KW and CIN
  too, but only `write_stream_header` and `write_tile_frame` can write them.
- `belady` needs the access log of a prior run over the same stream and layout. The L1
  oracles are exact only when nothing blocks: check `max_wait_depth == 0` in the row (the
  program warns on stderr otherwise). Under `policy = belady` the L2 oracle is approximate.
  In a sweep all points share one set of oracles, so the overrun counts on stderr are sums
  over the `belady` points.
- L2 prefetched lines that are still unused at the end of the run are not counted in
  `l2_pf_wasted`, so the L2 prefetch outcomes can sum to less than `l2_pf_issued`.
- `pf_coverage` divides prefetched lines by demand bursts. It is a fraction of bursts only
  when each burst covers one line.
- `sim_wall_seconds` and the default `run_id` differ between two runs of the same input.
  Pass `--run-id` and ignore `sim_wall_seconds` when comparing rows.

## Tests

```bash
make -C src/lays/cachesim/native test       # compile_fail.sh, then every test_*.cpp
make -C src/lays/cachesim/native test-cli   # the four end-to-end shell scripts
PYTHONPATH=src python -m pytest tests/test_cachesim_stream_writer.py tests/test_tracer_stream_dump.py -q
```

`make test` builds in `build/fixture` (`-O0 -g`, asserts on), runs
`tests/compile_fail.sh` (cases that must not compile), then one binary per `test_*.cpp`
under `native/tests/`, all of them even after one fails; `make test-run` runs the binaries
alone. `make test-cli` runs `tests/run_cli.sh`, `tests/sweep_cli.sh`, `tests/v1_pipe.sh`
and `tests/cout_golden.sh` on the two programs; they make their streams with
`examples/weight_trace/to_stream.py`, so they need Python (`PYTHON` picks it, default
`python3`). `tests/mutation_check.sh` is run by hand: it breaks library files one at a
time and expects `make test` to fail.

On the Python side, `tests/test_cachesim_stream_writer.py` checks the bytes
`stream_weight_trace` writes against section "WCTS stream";
`tests/test_tracer_stream_dump.py` checks `emit_stream` and its `--dump-trace` copy;
`test_stream_is_byte_identical_to_snapshot` in `tests/test_tracer_cli.py` pins the bytes
of one `gen --stream`; `zoo/common/test_cache_grid.py` checks that
`examples/cache/khkw_grid.json` equals the grid built from `base.json` and
`khkw_sweep.json`.
