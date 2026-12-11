# lays.nocsim: NoC simulator for one solved layer schedule

nocsim takes one solved loop schedule of an SNN layer and lists every transaction the
schedule causes on a 2-D mesh of processing elements (PEs) with a Global Buffer (GB) port
and a DRAM port: weight, psum and vmem transfers, and the compute time of each PE. Each
transaction names the transactions it must wait for. The list is written as `tc.csv`, and
static costs per tensor (unicast hops, multicast hops, DRAM cost, DRAM bytes) are printed.

With `--simulate`, a compiled C++ event simulator replays the CSV with contention on
ports and links and returns the total run time in cycles (`total_cycles`). The one-shot
run `python -m lays.pipeline` calls nocsim once per layer and sample, reads the
`total_cycles` line, and divides it by the cache simulator's total (`join_results` in
`src/lays/pipeline.py`, column `speedup_vs_nocsim`).

## How to run

```bash
PYTHONPATH=src python -m lays.nocsim --help
```

| Flag | Meaning |
|---|---|
| `--schedule JSON` | required. The schedule file of one layer. |
| `--layer YAML` | required. The layer of that schedule: a `problem:` block with `KH KW CIN COUT HO WO T`. |
| `--arch YAML` | required. Gives the bit widths, `DRAM_LATENCY` and `single_node`. |
| `--out CSV` | where to write the transactions. Default `$NEURO_CACHE_DATA/nocsim/tc.csv`. The suffix picks the form: `.csv` or `.json`. |
| `--weight-trace JSON_GZ` | one sample's per-step cycles file. Each step is charged the `mac_cycles` stored there. Without it the static formula of `DenseStaticComputeModel` is used. |
| `--simulate` | after writing the CSV, run the event simulator on it and print its five cycle counts. |

Example on a schedule tracked in the repo. The schedule file carries its layer under the
key `workload`; the first command writes it out as the layer YAML (`lays.pipeline` does
the same). `examples/workloads/sample_snn_layer.yaml` is a different layer and does not
match these schedules.

```bash
mkdir -p data/nocsim
PYTHONPATH=src python -c "import json, yaml; d = json.load(open('examples/schedules/loas/vgg16_T4_n5/layer_08_features_27.json')); yaml.safe_dump(d['workload'], open('data/nocsim/layer_08_features_27.yaml', 'w'), sort_keys=False)"
PYTHONPATH=src python -m lays.nocsim \
    --schedule examples/schedules/loas/vgg16_T4_n5/layer_08_features_27.json \
    --layer data/nocsim/layer_08_features_27.yaml \
    --arch examples/arch/loas_inst16_node32kb.yaml \
    --simulate
```

To charge the cycles of one captured sample, add the file `python -m lays.tracer gen`
writes for that layer and sample (its default place is shown):

```bash
    --weight-trace data/tracer/weight_traces/loas/vgg16_T4_n5/layer_08_features_27/sample_00000.json.gz
```

The command prints:

- `transactions  : N`, the number of transactions written;
- one line per tensor (`weight`, `psum`, `vmem`) with `unicast_hops`, `multicast_hops`,
  `dram_cost` and `dram_bytes`;
- `output        : <path>`;
- with `--weight-trace`: `cycle source  : N per-step entries from <file>`;
- with `--simulate`: a blank line, then `total_cycles`, `unicast_cycles`,
  `multicast_cycles`, `count_cycles`, `dram_cycles`, one per line.

`--simulate` starts the binary `src/lays/nocsim/eventsim/eventsim`. It is not tracked in
git; build it with `make -C src/lays/nocsim/eventsim` (g++, C++17) or `make build` at the
repo root. `main` computes the mesh size and the DRAM port id it needs from the schedule.

Exit code 0 on success. Exit code 2, with a message on stderr, when an input file cannot
be loaded, the step-cycles file is refused, the schedule has no solution, a step is
missing from the step-cycles file, the suffix of `--out` is neither `.csv` nor `.json`,
the binary is missing, or the binary fails.

From Python:

- `sim.run_from_json(schedule_path, prob, bitwidths, out_file, arch=None,
  compute_model=None, trace=None, cycles_by_step=None, dram_bytes=None)` writes the file
  and returns `(unicast_hops, multicast_hops, dram_cost)`, three dicts keyed
  `weight`/`psum`/`vmem`. It fills `dram_bytes` when a dict is passed.
- `sim.run(x, prob, bitwidths, out_file, ...)` does the same from solved Gurobi variables.
- `eventsim.run_eventsim(csv_path, X, Y, dram_port, dram_latency, binary=None)` runs the
  binary and returns its result as a dict.

## What it reads

| Input | Format | Defined in |
|---|---|---|
| Schedule (`--schedule`) | JSON. Either the solver result itself, or a `ScheduleArtifact` that holds it under `result`. nocsim reads `has_solution` and `strategy`: `NoCLevel.spatial_splitting.loops`, `NoCLevel.temporal_permutation.loops`, `DRAM.temporal_permutation.loops`, each a list of `{dim, size}`. Temporal lists are outer to inner in the file. | `src/lays/formats/sched_to_tracer_noc_schedule.py` (the file), `sched_to_tracer_noc_decode.py` (`schedule_from_strategy`, `Schedule`, `LoopItem`) |
| Layer (`--layer`) | YAML, `problem:` with the seven loop bounds. | `src/lays/parser/layer.py` (`SNNProb`) |
| Arch (`--arch`) | YAML. `arch.bitwidths`: `BW_WEIGHT`, `BW_PSUM`, `BW_VMEM`, `DRAM_LATENCY` (cycles the DRAM port is busy per 256-bit packet; may be a fraction). `arch.single_node`: true means there is no Global Buffer. | `src/lays/parser/bitwidths.py` (`SNNBitwidths`), `src/lays/parser/arch.py` (`SNNArch`) |
| Per-step cycles (`--weight-trace`) | gzip JSON, `format: "step_cycles_v1"`. Per tile: `dram_i`, `noc_i`, `mac_cycles`, `lif_cycles`. Must hold `dram_num_steps * noc_num_steps` tiles, each step once. A plain `.json` is also read, and so is a file with no `format` key; any other `format` value is refused. | `src/lays/formats/tracer_to_noc_step_cycles.py` (`load_step_cycles`, `StepCycles`) |

Other definitions nocsim takes from `src/lays/formats/`: the first/last flags of each step
and `weight_changes` (`StepInfo` in `sched_to_tracer_noc_steps.py`); the tile list and
the compute-model protocol (`iter_node_tiles`, `NodeTileSpec`, `ComputeCycles`,
`ArchComputeModel` in `shared_tiles.py`); which loop dims each tensor depends on (`_A` in
`shared_constants.py`: weight on KH, KW, CIN, COUT; psum on COUT, HO, WO, T; vmem on
COUT, HO, WO).

## Where results land

The transactions go to `--out`. The default is `$NEURO_CACHE_DATA/nocsim/tc.csv`;
`data_root()` in `src/lays/util.py` falls back to `<repo>/data` when the variable is not
set. The parent directory is created.

`tc.csv` has no header row. Each transaction is two lines, written by `TC.format_csv` in
`core/transaction.py`:

```
# <label>: unicast 16→5  <bits>b  <packets>pkts  dep=[...]
tc_id,actor_id,op,size,src,dest,dep,var_name
```

| Column | Meaning |
|---|---|
| `tc_id` | id of the transaction, counted from 0 in the order of creation |
| `actor_id` | the PE or port that runs it |
| `op` | 0 UNICAST, 1 MULTICAST, 2 COUNT (compute time on a PE) |
| `size` | packets for a send, cycles for a COUNT |
| `src` | always `actor_id` |
| `dest` | destination ids separated by spaces; empty for COUNT |
| `dep` | ids of the transactions that must finish first, separated by spaces; may be empty |
| `var_name` | `weight`, `psum` or `vmem`; empty for COUNT |

Labels have the form `<step>__<kind>_<pe ids>`, for example `weight_0_2__send_5`,
`psum_0_2__kchain_4_8`, `mac_0_2__count_5`, `dram_3__load_weight`. They appear only in
the comment line. With a `.json` suffix the file is a JSON array of the same transactions
(fields of `TC`, including `entries`, `datawidth` and `annotation`); the printed
transaction count and `--simulate` expect the CSV form.

The printed static costs, summed per tensor in `TC_Generator` (`core/generator.py`):

- `unicast_hops`: for each unicast from the GB port to a PE, Manhattan distance plus
  `packets * FLITS_PER_PACKET`.
- `multicast_hops`: for each multicast from the GB port, distance to the farthest
  destination plus `packets * FLITS_PER_PACKET`.
- `dram_cost`: for each unicast with the DRAM port at either end,
  `ceil(packets * dram_latency)`.
- `dram_bytes`: payload bytes of the same unicasts, before rounding to packets.

The event simulator returns one JSON line, which `run_eventsim` gives back as a dict:
`total_cycles` is the finish time of the last transaction; `unicast_cycles`,
`multicast_cycles`, `count_cycles` and `dram_cycles` are sums of the durations of the
transactions of each kind (a send that touches the DRAM port counts as DRAM).

## Files

| File | What it holds |
|---|---|
| `__main__.py` | The command line: `_build_parser`, `main`. |
| `sim.py` | `run_from_json` (schedule file to `tc.csv`), `run` (Gurobi variables to `tc.csv`), `_solver_result` (accepts both schedule shapes). |
| `eventsim.py` | `run_eventsim`: starts `eventsim/eventsim` and parses its JSON line. |
| `combine.py` | `combine`: the DRAM and NoC loops that create every transaction and its dependencies. |
| `dense_model.py` | `DenseStaticComputeModel`: compute cycles from the loop bounds alone. |
| `buf_spatial.py` | `BufSpatial`: the index of each PE per loop dim, the tensor address of each PE, the K-chain and T-chain groups. |
| `core/noc.py` | `NoC`: mesh size, GB and DRAM port ids, `get_xy`, `manhattan`. |
| `core/transaction.py` | `TC` (one transaction, `format_csv`), `UNICAST`/`MULTICAST`/`COUNT`, `FLIT_SIZE`, `FLITS_PER_PACKET`, `PACKET_SIZE`, `TCEncoder`. |
| `core/generator.py` | `TC_Generator`: `unicast`, `multicast`, `count`, the four cost dicts, `to_file`. |
| `transactions/weight.py` | `load_weight`: GB to PEs, one unicast per PE or one multicast per group of PEs with the same weights. |
| `transactions/psum.py` | `load_psum`, `k_chain`, `store_psum`. |
| `transactions/vmem.py` | `load_vmem`, `t_chain`, `store_vmem`. |
| `transactions/compute.py` | `mac_count`, `lif_count`: one COUNT per PE. |
| `transactions/dram.py` | `load_from_dram`, `store_to_dram`: one GB tile between the DRAM port and the GB port. |
| `eventsim/` | C++17 event simulator: `main.cpp`, `EventSim.h` (`simulate`), `NoC.h`, `Transaction.h` (`parse_csv`), `constants.h`, `Makefile`. |

`FLITS_PER_PACKET` (4) is defined once, in `eventsim/constants.h`. `EventSim.h` includes
that header and `core/transaction.py` parses it with a regular expression when the module
is imported, so each value in the header must stay on one `constexpr int NAME = N;` line.
A flit is 64 bits (`FLIT_SIZE`), so a packet is 256 bits.

## How one run goes through `combine`

**Mesh.** With `sf` the spatial factor of each dim, `X = sf[T]*sf[WO]*sf[HO]` and
`Y = sf[CIN]*sf[KW]*sf[KH]*sf[COUT]`. PE ids are `y*X + x`. Ports get ids past the grid:
the GB port is `X*Y`, the DRAM port is `X*Y + X + Y` (defaults of `NoC`). Any id maps to
a coordinate by `(id % X, id // X)`.

**Groups.** PEs with the same weight address share one multicast. PEs with the same psum
address form a K-chain (ascending PE id); its last PE is the tail. Among the PEs at the
highest K index, those with the same vmem address form a T-chain, ordered by T index.

**Sizes.** `Schedule.data_size[var]` is the element count of one GB tile. A DRAM transfer
moves the whole tile. A send to or from PEs moves `data_size[var] // number_of_groups`
elements. Bits are elements times the bit width; packets are `ceil(bits / 256)`.

**Compute cycles**, in this order of priority:

1. `cycles_by_step` (the table from `--weight-trace`): each step `(dram_i, noc_i)` takes
   its own `mac_cycles` and `lif_cycles`. A missing step raises `KeyError`.
2. `single_node` arch without the table: the model is called for every tile of
   `iter_node_tiles`, and the step is charged the maximum over its cores.
3. Otherwise: the model is called once and every step gets the same cycles.

The model is `compute_model` if the caller passes one, else `DenseStaticComputeModel`:
MAC cycles are the product over all seven dims of
`max(bound // (spatial * NoC temporal * DRAM temporal), 1)`, LIF cycles the same product
over COUT, HO, WO. The command line never passes a model, so it uses either the table or
the dense formula. `lif_cycles` of `None` counts as 0.

**Loop.**

```
for dram_i:
    DRAM -> GB: weight; psum unless first K at DRAM level or psum DRAM-free;
                vmem only at last K and not first T at DRAM level, unless vmem DRAM-free
    for noc_i:
        1 load_weight   only if StepInfo.weight_changes(dram_i, noc_i)
        2 load_psum     GB -> K-chain tails; skipped at first K or if psum GB-free
        3 mac_count     one COUNT on every PE
        4 k_chain       unicasts along each K-chain
        5 store_psum    K-chain tails -> GB; skipped at last K or if psum GB-free
        (steps 6-9 only at last K)
        6 load_vmem     GB -> T-chain heads; skipped at first T or if vmem GB-free
        7 lif_count     one COUNT on every PE
        8 t_chain       unicasts along each T-chain
        9 store_vmem    T-chain tails -> GB; skipped at last T or if vmem GB-free
    GB -> DRAM: psum unless last K at DRAM level or psum DRAM-free;
                vmem only at last K and not last T at DRAM level, unless vmem DRAM-free
```

"First/last K" and "first/last T" come from `StepInfo.k_position` and `t_position`
(both loop levels together) and from `dram_k_position` and `dram_t_position` (DRAM level
only). "GB-free" means the K dims (or T) are innermost in the NoC and DRAM loops taken
together, so the PE keeps the tensor and it never goes to the GB; "DRAM-free" is the same
test on the DRAM loop alone.

**Dependencies.**

- Weight send: the DRAM weight load of this `dram_i` (at `noc_i` 0) or the weight sends
  of the step before; and the MACs two steps back, which free a weight buffer on the PE.
- DRAM weight load: the GB weight sends made two DRAM steps back.
- MAC: the sends of the weight tile currently on the PEs (kept across steps and DRAM
  steps), the psum loads of this step, and the MACs two steps back.
- Psum load: the psum store two steps back, the psum store `T_noc_steps` back (same T
  index; `T_noc_steps` is the product of the T factors in the NoC loop), and the DRAM
  psum load.
- First link of a chain: all COUNTs of the step. Each later link: the link before it.
- Psum store: the K-chain tails, or the MACs when every chain has one PE. Vmem store:
  the same with the T-chain and the LIFs.
- Vmem load: the last two vmem stores and the DRAM vmem load. LIF: the K-chain tails,
  the vmem loads, the T-chain tails of the LIF step before, and the LIFs two LIF steps
  back. These count LIF steps (steps at last K), not `noc_i`.
- DRAM psum/vmem load of `dram_i`: the GB -> DRAM store of `dram_i - 1`, if there is one.

The per-step histories (weight sends, MACs, psum stores, vmem stores, LIFs) start empty
at each `dram_i`. The weight tile on the PEs carries over.

**Single-node arch** (`arch.single_node`). No transfer between DRAM and GB is created.
Weight, psum and vmem sends go straight between the DRAM port and the PEs. In place of
the weight rule above, a weight send waits for the weight sends of the step before and
for every MAC that ran on the weight tile two tiles back. A psum or vmem load also waits
for the first store transaction of the last NoC step of the DRAM step before, when that
step stored.

## The event simulator

`eventsim <tc.csv> --X <X> --Y <Y> --dram-port <id> --dram-latency <n> [--weight-only]`
prints one JSON line. Rules of `simulate` in `EventSim.h`:

- A transaction is ready when all its dependencies have finished. Ready transactions are
  placed in ascending `tc_id`.
- It starts at the latest of: the finish times of its dependencies, the time its actor
  is free, and the time every link on its route is free. Routes are XY: along X first,
  then Y. An actor runs one transaction at a time.
- Duration: COUNT takes `size` cycles. A send that touches the DRAM port takes
  `ceil(size * dram_latency)` and uses no link. Any other send takes
  `hops + FLITS_PER_PACKET * size` and holds every link of its route for that time. A
  multicast is routed to its farthest destination only.
- `--weight-only` sets the duration of psum and vmem sends to 0 and keeps the
  dependencies. `run_eventsim` does not pass it.
- Rows with 7 fields (no `var_name`) are accepted. An unknown dependency id, a duplicate
  `tc_id` or a dependency cycle ends the run with exit code 1.

## Known limits

- Nothing checks that `--layer` or `--weight-trace` belong to the schedule. A layer YAML
  of another layer gives a CSV without an error. A step-cycles file of another layer is
  accepted when it holds every `(dram_i, noc_i)` of the schedule.
  `StepCycles.check_against` compares the two, but the command line does not call it.
- Step-cycles files written by `python -m lays.tracer gen` store `lif_cycles` as null, so
  with `--weight-trace` every LIF COUNT takes 0 cycles.
- The static hop costs count sends from the GB port only. Stores from PEs to the GB and
  the chain links between PEs add nothing to them; the event simulator does time them.
- A multicast from the DRAM port (single-node arch with several PEs per weight group)
  adds nothing to `dram_cost` or `dram_bytes`; the event simulator charges it as DRAM.
- The event simulator holds the whole route for the whole send and keeps only the last
  finish time of each actor and link, so no transaction is placed into an earlier gap.

## Tests

```bash
PYTHONPATH=src python -m pytest tests/test_nocsim_*.py -q
```

| File | What it covers |
|---|---|
| `tests/test_nocsim_cli.py` | `python -m lays.nocsim --help` runs and lists `--weight-trace`; a step-cycles file with another `format` is refused, and `main` returns 2 for it. |
| `tests/test_nocsim_dram_bytes.py` | `dram_bytes` and `dram_cost` count DRAM transfers in both directions, also straight to PEs, and no on-chip send; `run_from_json` returns the same tuple with or without `dram_bytes`; the command prints the same numbers and writes the same CSV, for a multi-node and a single-node arch. |
| `tests/test_nocsim_eventsim_deps.py` | The built binary on hand-written CSVs: a dependency delays its successor on another actor, independent work overlaps, a fan-in waits for the latest input, a chain adds up. |
| `tests/test_nocsim_flits_per_packet.py` | The built binary and Python use the same `FLITS_PER_PACKET`; fails when the binary does not match `constants.h`. |
| `tests/test_nocsim_weight_dependencies.py` | In `combine`, single-node: a weight send waits for all MACs of the tile two back, and each MAC waits for the send of its tile. Multi-node: the MACs of steps that keep a tile wait for that tile's sends. |
| `tests/test_nocsim_weight_resend.py` | `StepInfo.weight_changes` fires once per weight reload of the schedule (`metrics.temporal_traffic.weight`) on the four schedules under `examples/schedules/loas`, and on a hand-made loop nest. |

The two tests on the binary skip when it is not built. The step-cycles file itself is
covered by `tests/test_formats_step_cycles.py`.
