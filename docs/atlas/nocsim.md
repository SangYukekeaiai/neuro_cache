# Code atlas: src/lays/nocsim

Built from code only, at commit 0c55f2f (branch wcache-rebuild-phase-a).

**Scope of this stamp.** Paths, module names and policy spellings are true at `0c55f2f`, and
every line number was re-resolved across the three restructure commits (`aa6c593` src-layout,
`ed926d1` `examples/`+`zoo/`, `0c55f2f` policy rename): in those, every edit to a cited file was an in-place substitution at the
same line number, so no line number moved. Method: of the 305 entries in `git diff -M b2c4a88 0c55f2f`,
git pairs 294 by rename or modification, and every hunk of those pairs starts at the same line and spans
the same count on both sides; the 5 moves git reported as an unpaired add plus delete were checked the
same way by hand (`khkw_sweep.json`, `l2pf_demo.json`, `parsers/__init__.py`, `scheduler/__main__.py`,
`scheduler/objectives/traffic/__init__.py`, each one balanced hunk at an identical position), and the one
genuinely new file, `src/lays/__init__.py` (1 line), is cited nowhere. The
three exceptions - `.gitignore`, `pyproject.toml` and `zoo/demo_l2pf/compare_l2pf.py` - were
re-resolved by content. Coverage claim: this applies to BOTH citation forms (`path:N` attached and
bare `:N`) in BOTH backtick states.

No citation in this file has cited text that changed between its previous stamp `e151510` and
`b2c4a88`: all 187 attached citations were checked by comparing the text at each cited line number in
those two commits, which covers a line rewritten in place as well as one that moved.

No
markdown, text or log file was read. Line numbers come from `grep -n` and
`sed -n`. All paths are relative to the repo root.

WCTS: nocsim does not read WCTS streams. Its only trace input is one
per-step cycles `sample_NNNNN.json.gz` (per tile: dram_i, noc_i, mac_cycles,
lif_cycles; no weight addresses), read by `lays.formats.tracer_to_noc_step_cycles.load_step_cycles`
with `json.load` (src/lays/nocsim/__main__.py:108-110, src/lays/formats/tracer_to_noc_step_cycles.py:142, :161);
`grep -i wcts src/lays/nocsim` finds nothing.

---

## 1. Top-down

### 1.1 Purpose

nocsim turns one solved SNN-CoSA loop schedule (output of
`python -m lays.scheduler solve` or `solve-trace`)
into a dependency graph of NoC transactions ("TCs") for a 2-D mesh of PEs
with a Global Buffer (GB) port and a DRAM port. It writes that graph as
`tc.csv` and reports three static per-tensor costs (unicast hops, multicast
hops, DRAM cost) for weight, psum and vmem. A separate C++ program,
`eventsim`, replays the CSV as a discrete-event simulation with
dependency, actor and link contention and reports a makespan
(`total_cycles`). In this repo that makespan is the **baseline the cache
simulator is compared against**: `join_results` in `scripts/pipeline.py`
writes `speedup_vs_nocsim = nocsim total_cycles / wcache total_cycles`.
Decoding schedules and enumerating tiles (1.3) live in `src/lays/formats/`, shared by
`lays.scheduler`, `tracer` and nocsim (including its default compute model,
`src/lays/nocsim/dense_model.py`).

### 1.2 Entry points

| Entry | Where | Notes |
|---|---|---|
| CLI `python -m lays.nocsim` | src/lays/nocsim/__main__.py:86 `main(argv=None) -> int`, run by :177-178 | Works from any cwd once the repo is installed with `pip install -e .` (`package-dir` `src`, pyproject.toml:10-11). Imports `lays.parser` (src/lays/nocsim/__main__.py:16-21), `lays.util` (:26) and, through `lays.nocsim.sim`, `lays.formats.shared_tiles` (src/lays/nocsim/sim.py:43), and `lays.formats.shared_constants` through `formats/sched_to_tracer_noc_decode.py` (src/lays/formats/sched_to_tracer_noc_decode.py:39). |
| `--schedule JSON` (required) | src/lays/nocsim/__main__.py:40 | Raw solver doc, or a `lays.formats.sched_to_tracer_noc_schedule.ScheduleArtifact` (src/lays/formats/sched_to_tracer_noc_schedule.py:24) that nests it under `"result"` (src/lays/nocsim/sim.py:55). |
| `--layer YAML` (required) | src/lays/nocsim/__main__.py:46 | Read by `lays.parser.layer.SNNProb`. Must match the layer used when solving. |
| `--arch YAML` (required) | src/lays/nocsim/__main__.py:52 | Read twice: `SNNArch` (for `single_node`) and `SNNBitwidths` (bit widths, `DRAM_LATENCY`). |
| `--out CSV` (default `$NEURO_CACHE_DATA/nocsim/tc.csv`, `<repo>/data` when unset, read when the arguments are parsed) | src/lays/nocsim/__main__.py:28, :58-59 | Suffix `.csv` or `.json` (src/lays/nocsim/core/generator.py:187-195). |
| `--weight-trace JSON_GZ` (optional) | src/lays/nocsim/__main__.py:64 | One per-step cycles `sample_NNNNN.json.gz` (written by `lays.formats.tracer_to_noc_step_cycles.save_step_cycles`, src/lays/formats/tracer_to_noc_step_cycles.py:27, which `python -m lays.tracer gen` calls at src/lays/tracer/generate.py:87, :205); loaded by `lays.formats.tracer_to_noc_step_cycles.load_step_cycles` (src/lays/formats/tracer_to_noc_step_cycles.py:142), giving per-step MAC cycles. |
| `--simulate` (flag) | src/lays/nocsim/__main__.py:75 | After writing the CSV, runs `src/lays/nocsim/eventsim/eventsim` and prints its 5 counters. |
| `run(x, prob, bitwidths, out_file, ...)` | src/lays/nocsim/sim.py:72 | Gurobi-variable path (`decode()`); no caller in src/, scripts/ or tests/. |
| `run_from_json(schedule_path, ...)` | src/lays/nocsim/sim.py:136 | JSON path used by the CLI. |
| `run_eventsim(csv_path, X, Y, dram_port, dram_latency, binary=None)` | src/lays/nocsim/eventsim.py:19 | subprocess to the C++ binary, parses one JSON line. |
| `eventsim <tc.csv> --X --Y --dram-port --dram-latency` | src/lays/nocsim/eventsim/main.cpp:24, :60 | All four flags required (src/lays/nocsim/eventsim/main.cpp:53). Build: `make` in src/lays/nocsim/eventsim (g++ -O2 -std=c++17, src/lays/nocsim/eventsim/Makefile:1-2; the target also depends on constants.h, src/lays/nocsim/eventsim/Makefile:11). |

Exit codes of the CLI: 0 ok; 2 on bad inputs, bad weight trace, failed
simulation, missing or failing eventsim (src/lays/nocsim/__main__.py:99, :113, :124,
:162, :165).

### 1.3 Who calls nocsim

- `src/lays/tracer/weight_trace.py:17-18` imports `schedule_from_strategy`,
  `iter_node_tiles` (weight-trace reconstruction, the input of both nocsim
  `--weight-trace` and the cache simulator's WCTS stream).
- `src/lays/scheduler/artifact.py:17` imports `schedule_from_strategy`.
- `src/lays/tracer/generate.py:19` imports `save_step_cycles` and
  `src/lays/tracer/stream.py:20` imports `schedule_from_strategy`.
- `src/lays/nocsim/dense_model.py:18` imports `Schedule`, and
  `src/lays/nocsim/combine.py:75` imports `DenseStaticComputeModel` from it
  (both inside nocsim).
- `scripts/pipeline.py` runs `python -m lays.nocsim ... --weight-trace ...
  --simulate` once per (layer, sample), on the arch YAML its `NOCSIM_ARCH`
  table names for the benchmark (only `loas`:
  `examples/arch/loas_inst16_node32kb.yaml`), parses the `total_cycles` line
  from stdout, and joins it with the cache simulator rows in `join_results`.
- The cache simulator's C++ apps accept `--arm spad_nocsim` only as a label
  for the `arm` column (src/lays/cachesim/native/apps/cli_args.h:53-59); no
  cachesim code calls nocsim.
- tests: see 2.7.

### 1.4 Data flow (CLI path)

1. **Inputs -> parsed objects** (src/lays/nocsim/__main__.py:94-96, weight trace :108-110):
   layer YAML -> `SNNProb`; arch YAML -> `SNNArch`, `SNNBitwidths`;
   optional weight trace -> `StepCycles.by_step: {(dram_i, noc_i): ComputeCycles}`.
2. **Schedule JSON -> `Schedule`** (src/lays/formats/sched_to_tracer_noc_decode.py:238):
   `strategy` dict -> spatial factors per dim, NoC and DRAM temporal
   `LoopItem` lists (one per prime factor, inner->outer), `data_size` per
   tensor (elements in one GB tile).
3. **`Schedule` -> `BufSpatial`** (src/lays/nocsim/buf_spatial.py:63):
   PE index tuples under the "Way-2" layout, per-tensor address tuples,
   K-chain and T-chain groups.
4. **`Schedule` -> `StepInfo`** (src/lays/formats/sched_to_tracer_noc_steps.py:55):
   first/last-K and first/last-T flags per `(dram_i, noc_i)`, "GB-free"/
   "DRAM-free" structural flags, `weight_changes()`.
5. **`combine()` -> `TC_Generator`** (src/lays/nocsim/combine.py:120): the nested
   DRAM x NoC loop calls the `transactions/*` builders, which call
   `TC_Generator.unicast/multicast/count`, which create `TC` objects and add
   to the three cost dicts.
6. **`TC_Generator.to_file()` -> `tc.csv`** (src/lays/nocsim/core/generator.py:179):
   two lines per TC: `# annotation` then `tc_id,actor_id,op,size,src,dest,dep`.
7. **(optional) `tc.csv` -> eventsim -> JSON** (src/lays/nocsim/eventsim/EventSim.h:54,
   keys printed at src/lays/nocsim/eventsim/main.cpp:68-73):
   `{"total_cycles","unicast_cycles","multicast_cycles","count_cycles","dram_cycles"}`.

### 1.5 Key abstractions

```
 Schedule ──► BufSpatial (who is where, which PEs share data)
    │   └───► StepInfo   (where in K / T each step is)
    │                         │
    └──────────► combine() ◄──┘   (+ SNNBitwidths, SNNArch.single_node,
                    │               cycle source: by_step | model)
                    ▼
     transactions/{weight,psum,vmem,compute,dram}.py
                    │  unicast / multicast / count
                    ▼
     TC_Generator ── NoC (X x Y mesh, gb_port, dram_port, XY routing)
          │  list[TC], unicast_hops, multicast_hops, dram_cost
          ▼
       tc.csv  ──►  eventsim (C++: NoC.h, Transaction.h, EventSim.h, constants.h)
```

Conventions that hold everywhere:
- Dims are `lays.parser.layer.DIM_*`: KH=0, KW=1, CIN=2, COUT=3, HO=4, WO=5, T=6
  (src/lays/parser/layer.py:35-41). K (reduction) dims = {KH, KW, CIN}.
- Tensor-dim relevance is `lays.formats.shared_constants._A` (src/lays/formats/shared_constants.py:76):
  weight uses KH,KW,CIN,COUT; psum uses COUT,HO,WO,T; vmem uses COUT,HO,WO
  (vmem size does not depend on T).
- Way-2 PE layout: X axis = T, WO, HO (inner->outer); Y axis = CIN, KW, KH,
  COUT; `pe_id = y*X + x` (src/lays/nocsim/combine.py:179-180,
  src/lays/nocsim/buf_spatial.py:54).
- Loop lists are always inner->outer; the strategy JSON stores temporal
  loops outer->inner and decode reverses them (src/lays/formats/sched_to_tracer_noc_decode.py:278, :282).
- A packet is 256 bits = 4 payload flits of 64 bits
  (src/lays/nocsim/core/transaction.py:36-38). The flit count has one source,
  src/lays/nocsim/eventsim/constants.h:5, which both the C++ build and the
  Python module read (see 2.3 and 2.6).

### 1.6 One run, step by step (`combine`, src/lays/nocsim/combine.py:120)

1. Mesh: `X = sf[T]*sf[WO]*sf[HO]`, `Y = sf[CIN]*sf[KW]*sf[KH]*sf[COUT]`;
   `TC_Generator(NoC(X, Y), dram_latency)` (:178-181).
2. Cycle source (:225-236), in priority order: `cycles_by_step` table (per
   step, from the weight trace) > single-node per-core model calls reduced by
   `max` per step (`tiles_by_step`) > one call of the model for the whole run.
   Default model is `DenseStaticComputeModel` (src/lays/nocsim/dense_model.py:32).
3. For each `dram_i` (src/lays/nocsim/combine.py:261):
   a. DRAM->GB loads (:273-298): weight always; psum unless first-K-at-DRAM
      or psum DRAM-free; vmem only if last-K-at-DRAM and not first-T-at-DRAM
      and not vmem DRAM-free. All skipped in single-node mode.
   b. For each `noc_i` (:325): (1) weight load if `weight_changes` (:376);
      (2) psum load to K-chain tail PEs (:410); (3) MAC COUNT on every PE
      (:426); (4) K-chain unicasts (:436); (5) psum store from K tails
      (:451); if not last-K, next step (:461). Else (6) vmem load to T-chain
      head PEs (:485); (7) LIF COUNT on every PE (:508); (8) T-chain
      (:516); (9) vmem store from T tails (:530).
   c. GB->DRAM stores for psum and vmem (:552-577), which also set the
      dependency the next `dram_i`'s DRAM loads wait on.
4. Dependency rules (module docstring :25-48, code :365-538): sequential GB
   weight sends (noc_i-1); node double buffer (MAC at noc_i-2); GB double
   buffer for psum (store at noc_i-2) and same-T data order (store at
   noc_i - T_noc_steps); vmem/LIF use 2-deep rings counted in "vmem steps"
   (last-K firings), not raw noc_i (:310-311).
5. "GB-free" flags force skips: if K dims are innermost in the integrated
   NoC+DRAM loop, psum never goes to GB (passed as `is_first_K=True`,
   `is_last_K=True`, :412, :453); same for vmem with T (:487, :532).
6. Single-node arch (`arch.single_node`, src/lays/parser/arch.py:172): there is
   no GB leg; loads/stores use `src_port/dest_port = dram_port` (src/lays/nocsim/combine.py:381, :415,
   :456, :490, :535), and RAW ordering across `dram_i` comes from the last
   NoC-step store (:558-560, :573-575).

---

## 2. Bottom-up

### 2.1 src/lays/nocsim/sim.py, eventsim.py, __main__.py; src/lays/formats/tracer_to_noc_step_cycles.py

**sim.py**

- `_solver_result(data: Dict) -> Dict` (src/lays/nocsim/sim.py:55): `data.get("result", data)`; accepts both schedule JSON shapes.
- `run(x, prob, bitwidths, out_file, y=None, arch=None, compute_model=None, trace=None, cycles_by_step=None) -> (unicast_hops, multicast_hops, dram_cost)` (src/lays/nocsim/sim.py:72): decode Gurobi vars -> combine -> write. `y` is unused (:77, :93).
- `run_from_json(schedule_path, prob, bitwidths, out_file, arch=None, compute_model=None, trace=None, cycles_by_step=None)` (src/lays/nocsim/sim.py:136): same via `schedule_from_strategy`; `ValueError` if `has_solution` is false (:182).
**eventsim.py**
- `_DEFAULT_EVENTSIM_BINARY` (src/lays/nocsim/eventsim.py:16): `<this dir>/eventsim/eventsim`.
- `run_eventsim(csv_path, X, Y, dram_port, dram_latency, binary=None) -> Dict[str,int]` (src/lays/nocsim/eventsim.py:19): `subprocess.run(check=True)`; `FileNotFoundError` if not built (:53-57).

**__main__.py**
- `_DEFAULT_OUT = "nocsim/tc.csv"` (src/lays/nocsim/__main__.py:28), relative to `data_root()` (:59).
- `_build_parser()` (src/lays/nocsim/__main__.py:31): flags in 1.2.
- `main(argv=None) -> int` (src/lays/nocsim/__main__.py:86): `lays.formats.tracer_to_noc_step_cycles` is imported inside `main` (:108); the comment above it (:105-107) says only the CLI reads the step-cycles file. TC count is re-read from the written file (:127-128). With `--simulate` it re-opens the JSON, rebuilds the Schedule and recomputes X, Y and `NoC(X,Y).dram_port` (:150-156) instead of getting them from combine.
- `python -m lays.nocsim` runs this `main` and exits with its return code (src/lays/nocsim/__main__.py:177-178).

**tracer_to_noc_step_cycles.py** (in src/lays/formats/; the per-step cycles file; module docstring :1-5: written by the weight-trace generator, read only by nocsim)
- `STEP_CYCLES_FORMAT = "step_cycles_v1"` (src/lays/formats/tracer_to_noc_step_cycles.py:24).
- `save_step_cycles(trace, path)` (src/lays/formats/tracer_to_noc_step_cycles.py:27): gzip JSON of the identity fields, the step counts and, per tile, `dram_i, noc_i, mac_cycles, lif_cycles` (:40-54); weight addresses are left out. Writes a sibling temp file and `os.replace`s it into place (:55-64), so an interrupted write leaves no partial file at `path`.
- `class StepCycles` (src/lays/formats/tracer_to_noc_step_cycles.py:68), frozen dataclass: `by_step: {(dram_i, noc_i): ComputeCycles}` plus `arch, trace_dir, layer_name, sample_idx, workload_dims, dram_num_steps, noc_num_steps` (:85-92). `check_against(artifact, schedule)` (:94) compares six fields and raises one `ValueError` naming every mismatch (:108-139); the workload dims are compared with `artifact.workload["problem"]` (:123). Only tests call it (finding 5).
- `load_step_cycles(path)` (src/lays/formats/tracer_to_noc_step_cycles.py:142): `.gz` through `gzip.open`, anything else as plain JSON (:159-161). Accepts `format: "step_cycles_v1"` or no `format` key (the full weight-trace form, whose `ticks` are ignored); any other value raises `ValueError` (:162-165). A duplicate `(dram_i, noc_i)` (:170-171) or a tile count other than `dram_num_steps * noc_num_steps` (:176-182) also raises.

### 2.2 src/lays/nocsim/combine.py

- `dim_totals(loops) -> Dict[int,int]`, imported from src/lays/formats/sched_to_tracer_noc_decode.py:314: product of factors per dim.
- `_vals(d) -> List[int]` (src/lays/nocsim/combine.py:103): dict values as list.
- `_chain_tails(chain_dict) -> List[int]` (src/lays/nocsim/combine.py:108): last link id per chain group; single-PE groups contribute nothing, so callers fall back to the COUNT ids (:444-445, :522-523).
- `combine(schedule, bs, si, prob, bitwidths, arch=None, compute_model=None, trace=None, cycles_by_step=None) -> TC_Generator` (src/lays/nocsim/combine.py:120): see 1.6. Details: a missing `(dram_i, noc_i)` key in `cycles_by_step` raises `KeyError` on purpose (:333-338). `lif_cycles=None` becomes 0 (:236, :340); traces reconstructed by `tracer` store `lif_cycles=None` (src/lays/tracer/weight_trace.py:151), so with `--weight-trace` every LIF COUNT is 0 cycles. `T_noc_steps` = product of T factors at NoC level (src/lays/nocsim/combine.py:252). `model` is built even when `cycles_by_step` makes it unused (:225). The one sparse per-dram_i history is `vs_hist` (:306).

### 2.3 src/lays/nocsim/core/

**noc.py**
- `Link` (src/lays/nocsim/core/noc.py:38): `((x0,y0),(x1,y1))`.
- `class NoC(X, Y, gb_port=None, dram_port=None)` (src/lays/nocsim/core/noc.py:41, `__init__` :59): `num_rports = 4XY - 2Y(X-1) - 2X(Y-1)` (:74), which equals `2X+2Y`; `num_ports = XY + num_rports` (:73, :75). Defaults: `gb_port = X*Y` (:78) -> coordinate (0, Y); `dram_port = num_ports-(X+Y) = XY+X+Y` (:79-82), chosen to match an external CoSA C++ backend (`testbench.cpp`, not in this repo). Both must lie in `[X*Y, num_ports)` and differ (src/lays/nocsim/core/noc.py:84-94).
- `get_xy(pe_id)` (src/lays/nocsim/core/noc.py:100): `(id % X, id // X)`, also used for ports past the grid.
- `_hops_single(src, dest)` (src/lays/nocsim/core/noc.py:111): XY route as list of links. Only caller is `count_hops` (:145).
- `count_hops(src, dests)` (src/lays/nocsim/core/noc.py:134): unique links over all dests. Not called anywhere.
- `manhattan(src, dest)` (src/lays/nocsim/core/noc.py:148): used for all hop metrics.
- `all_pe_ids()` (src/lays/nocsim/core/noc.py:158): not called anywhere.

**transaction.py**
- `UNICAST=0, MULTICAST=1, COUNT=2` (src/lays/nocsim/core/transaction.py:17-19).
- `_EVENTSIM_CONSTANTS_H` (src/lays/nocsim/core/transaction.py:24): path to `src/lays/nocsim/eventsim/constants.h`, found from `__file__`.
- `_read_flits_per_packet() -> int` (src/lays/nocsim/core/transaction.py:27): regex `^constexpr int FLITS_PER_PACKET = (\d+);` over the header; `RuntimeError` if the line is missing (:31-32). It runs at import time (:37), so importing `lays.nocsim.core.transaction` (and therefore `combine`, `sim`) needs the header on disk. `lays.nocsim.buf_spatial` does not import `core`, and `tracer` and `lays.scheduler` import nothing from nocsim, so they do not trigger this read.
- `FLIT_SIZE=64`, `FLITS_PER_PACKET` (read from the header, currently 4), `PACKET_SIZE = FLIT_SIZE*FLITS_PER_PACKET` = 256 bits (src/lays/nocsim/core/transaction.py:36-38).
- `class TC(tc_id, actor_id, op, deps, var_name, entries, datawidth, annotation="")` (src/lays/nocsim/core/transaction.py:44): `srcs` is always `[actor_id]`; `size` is packets (send) or cycles (COUNT). `create_unicast` :88, `create_multicast` :93, `create_count` :98, `_fmt` :107, `format_csv` :111 (columns `tc_id,actor_id,op,size,src,dest,dep`). `var_name/entries/datawidth` reach only the JSON output.
- `class TCEncoder(JSONEncoder)` (src/lays/nocsim/core/transaction.py:133): dumps `TC.__dict__`; used only by `to_file(.json)`.

**generator.py**
- `_TRAFFIC_VARS = ("weight","psum","vmem")` (src/lays/nocsim/core/generator.py:38).
- `class TC_Generator(noc, dram_latency=0.25)` (src/lays/nocsim/core/generator.py:41, `__init__` :53): owns the tc_id counter, `tcs`, and three cost dicts pre-seeded with all three keys. Labels reach only the CSV comment line.
- `_num_packets(size_bits)` (src/lays/nocsim/core/generator.py:75): ceil(size_bits/256). Note: 0 bits gives 0 packets.
- `_append(tc)` (src/lays/nocsim/core/generator.py:79): stores the TC and returns its id.
- `unicast(var_name, size_bits, datawidth, src, dest, deps, label) -> int` (src/lays/nocsim/core/generator.py:89): `unicast_hops += manhattan + 4*packets` only when `src == gb_port and dest != dram_port` (:114); `dram_cost += ceil(packets*dram_latency)` when either end is `dram_port` (:118-119). PE->GB stores and PE->PE chains add nothing to any metric.
- `multicast(...)` (src/lays/nocsim/core/generator.py:123): GB-sourced only: `multicast_hops += max manhattan + 4*packets` (:149-152, "farthest node"). No `dram_cost` branch.
- `count(cycles, node_id, deps, label)` (src/lays/nocsim/core/generator.py:156).
- `to_file(out_file)` (src/lays/nocsim/core/generator.py:179): `.csv` or `.json`, else `ValueError`.

### 2.4 Schedule code: src/lays/formats/ (decode, steps, tiles) and src/lays/nocsim/buf_spatial.py

**sched_to_tracer_noc_decode.py** (in `src/lays/formats/`)
- `class LoopItem(dim, dim_name, factor, level)` (src/lays/formats/sched_to_tracer_noc_decode.py:48): one prime factor; lower `level` = more inner.
- `class Schedule(spatial_factors, noc_temporal_loops, dram_temporal_loops, data_size, gb_start, dram_start, perm_levels)` (src/lays/formats/sched_to_tracer_noc_decode.py:65); `noc_num_steps` :92 and `dram_num_steps` :100 are products of factors.
- `decode(x, prob) -> Schedule` (src/lays/formats/sched_to_tracer_noc_decode.py:112): reads Gurobi `.X > 0.5` (:138). Levels: NoC slots `[1, 1+P)`, DRAM slots `[1+P, 1+2P)` with `P` = total prime-factor count and `SNN_GB_START_LEVEL = 1` (src/lays/formats/shared_constants.py:51). `data_size` multiplies every factor at levels below `dram_start` for dims relevant to the tensor (src/lays/formats/sched_to_tracer_noc_decode.py:181-191). Only reached from `sim.run` (src/lays/nocsim/sim.py:124).
- `_expand_loops(entries, name_to_idx, start_level)` (src/lays/formats/sched_to_tracer_noc_decode.py:208): splits each fused size into ascending primes (smallest = innermost, :231); synthetic level numbers.
- `schedule_from_strategy(strategy, prob) -> Schedule` (src/lays/formats/sched_to_tracer_noc_decode.py:238): reads `NoCLevel.spatial_splitting.loops` (sizes kept fused), and reverses `NoCLevel/DRAM.temporal_permutation.loops`. `data_size[v] = prod_{relevant j} total_j // dram_total_j` (:292-301), so NodeLevel factors are implied, not read.
- `dim_totals(loops) -> Dict[int,int]` (src/lays/formats/sched_to_tracer_noc_decode.py:314): product of factors per dim; the one definition, imported by combine.py, formats/sched_to_tracer_noc_steps.py, formats/shared_tiles.py and nocsim/dense_model.py.

**sched_to_tracer_noc_steps.py** (in `src/lays/formats/`)
- `_K_DIMS`, `_T_DIM`, `_WEIGHT_DIMS = {KH,KW,CIN,COUT}` (src/lays/formats/sched_to_tracer_noc_steps.py:50-52).
- `class StepInfo(schedule, _prob)` (src/lays/formats/sched_to_tracer_noc_steps.py:55, `__init__` :64): `prob` unused. Flags (:84-90): `is_psum_dram_free` / `is_vmem_dram_free` test the DRAM loop alone; `is_psum_gb_free` / `is_vmem_gb_free` test NoC+DRAM concatenated.
- `k_position(dram_i, noc_i)` :96, `t_position` :104: combined index `noc_idx + noc_total*dram_idx`; a dim absent from both levels counts as first and last.
- `dram_k_position(dram_i)` :117, `dram_t_position` :125: DRAM level only.
- `weight_changes(dram_i, noc_i) -> bool` (src/lays/formats/sched_to_tracer_noc_steps.py:133): True at (0,0); otherwise compares weight-dim indices against the previous step of the integrated loop, which at `noc_i==0` is `(dram_i-1, last noc)` (:158-161).
- `_integrated_idx(dram_i, noc_i, dim)` :169; `_combined_position` :184.
- `_is_dims_innermost(loops, target)` (src/lays/formats/sched_to_tracer_noc_steps.py:217): True if no non-target loop is inner to any target loop; absent target counts as True.
- `dim_totals` is imported from src/lays/formats/sched_to_tracer_noc_decode.py:314.
- `_decode_dim(step, loops, dim)` (src/lays/formats/sched_to_tracer_noc_steps.py:258): mixed-radix decode of a flat step for one dim, handling a dim split over several LoopItems.
- `_level_position(step, loops, totals, target)` :289.

**shared_tiles.py** (in `src/lays/formats/`; also holds `NodeTileSpec`, `ComputeCycles`, `ArchComputeModel`)
- `_CORE_ID_ORDER = [T, WO, HO, CIN, KW, KH, COUT]` (src/lays/formats/shared_tiles.py:58): same order as Way-2, so `core_id == pe_id`.
- `encode_core_id(idx, spatial_factors)` (src/lays/formats/shared_tiles.py:61): inverse of decode; no caller in src/, scripts/ or tests/.
- `decode_core_id(core_id, spatial_factors)` (src/lays/formats/shared_tiles.py:71): radix 1 for missing dims.
- `dim_totals` is imported from src/lays/formats/sched_to_tracer_noc_decode.py:314.
- `iter_node_tiles(schedule, prob) -> Iterator[NodeTileSpec]` (src/lays/formats/shared_tiles.py:98): one spec per `(dram_i, noc_i, core_id)`, nested in that order. `node_bound[j] = max(total_j // (dram_t*noc_t*spatial), 1)` (:131-132). `tile_offset[j]` = spatial slice + NoC offset + DRAM offset (:154-159), only for dims that vary. Builds its own `StepInfo` (:123) for `is_last_K`. Imports the private `steps._decode_dim` (:47).

**buf_spatial.py**
- `_WAY2_ORDER` (src/lays/nocsim/buf_spatial.py:54), `_K_DIMS` tuple (:57), `AddrGroups` (:60). This `_K_DIMS` duplicates src/lays/formats/sched_to_tracer_noc_steps.py:50.
- `class BufSpatial(schedule, prob)` (src/lays/nocsim/buf_spatial.py:63, `__init__` :76): only dims with `sf > 1` get a stride (:80); `num_pes` = their product, equal to X*Y. `weight/psum/vmem` are per-PE 7-tuples with irrelevant dims zeroed (`_make` :116).
- `addr_groups(buf)` (static, :134): address -> sorted pe_ids.
- `k_chain_groups()` :157: groups by psum address; ascending pe_id = ascending K (K dims are on Y). Cached.
- `k_max_pes()` :172: tail of each K-chain (receives psum loads, sends stores).
- `t_chain_groups()` :184: only PEs whose K indices are all at max (:197), grouped by vmem address, sorted by T index. Cached.
- `t_min_pes()` :215 (vmem load target), `t_max_pes()` :219 (vmem store source).

### 2.5 src/lays/nocsim/transactions/

All builders return `{addr_tuple: tc_id}` (or `{addr: [link ids]}` for
chains), iterate groups in `sorted()` order so output is deterministic, and
split the GB tile evenly: `size_bits = (data_size[t] // num_groups) * bw`
(integer division; remainder is dropped). Labels `<prefix>__<kind>_<pe>` are
used only in the CSV comment line.

- `mac_count(gen, node_ids, pe_cycles, deps, label_prefix)` (src/lays/nocsim/transactions/compute.py:26) and `lif_count(...)` (src/lays/nocsim/transactions/compute.py:61): one COUNT per PE with the same deps; identical bodies. LIF runs on all PEs, not only the K-max row.
- `load_from_dram(gen, var_name, data_size, datawidth, skip, deps, label_prefix) -> Optional[int]` (src/lays/nocsim/transactions/dram.py:44): DRAM->GB, whole tile; `None` when skipped. The module docstring skip table (:11-17) lists the single-node and `not is_last_K_dram` conditions combine passes.
- `store_to_dram(...)` (src/lays/nocsim/transactions/dram.py:82): GB->DRAM; actor is `gb_port`.
- `load_weight(gen, bs, data_size, bw_weight, weight_changes, deps, label_prefix, src_port=None)` (src/lays/nocsim/transactions/weight.py:45): `{}` if weight unchanged (:86); unicast for single-PE groups, multicast otherwise.
- `load_psum(..., is_first_K, deps, label_prefix, src_port=None)` (src/lays/nocsim/transactions/psum.py:31): GB -> each K-chain tail; `{}` if first K.
- `k_chain(gen, bs, data_size, bw_psum, deps, label_prefix)` (src/lays/nocsim/transactions/psum.py:86): link i+1 depends only on link i; first link on `deps`.
- `store_psum(..., is_last_K, deps, label_prefix, dest_port=None)` (src/lays/nocsim/transactions/psum.py:141): K tail -> GB; `{}` if last K.
- `load_vmem(..., is_first_T, ...)` (src/lays/nocsim/transactions/vmem.py:41): GB -> T-chain head.
- `t_chain(...)` (src/lays/nocsim/transactions/vmem.py:95): T head -> tail serial links.
- `store_vmem(..., is_last_T, ...)` (src/lays/nocsim/transactions/vmem.py:147): T tail -> GB.

### 2.6 src/lays/nocsim/eventsim/ (C++17)

- `constants.h`: `FLITS_PER_PACKET = 4` (src/lays/nocsim/eventsim/constants.h:5), the single definition for both languages. Its header comment (:1-2) says each value must stay on one `constexpr int NAME = N;` line because transaction.py parses it with a regex.
- `Link`, `struct NoC` (src/lays/nocsim/eventsim/NoC.h:15, :17): `get_xy` :22, `manhattan` :26, `hops_single` :34, copies of noc.py. No port defaults: `dram_port` comes from the CLI.
- `struct Transaction` (src/lays/nocsim/eventsim/Transaction.h:16); `parse_int_list` :26; `split_csv_line` :34; `parse_csv(path)` :49: skips empty and `#` lines; exactly 7 fields or throws.
- EventSim.h takes the flit count from `constants.h` (src/lays/nocsim/eventsim/EventSim.h:36).
- `struct SimResult` (src/lays/nocsim/eventsim/EventSim.h:38); `touches_dram(tc, dram_port)` :46.
- `simulate(tcs, noc, dram_port, dram_latency) -> SimResult` (src/lays/nocsim/eventsim/EventSim.h:54): list scheduler. A TC becomes ready when all deps have completed; ready ties go by ascending tc_id (:106). Start = max(dep finish times :130-133, actor free time, free time of every link on its route). Durations: COUNT = `size`; DRAM-touching send = `ceil(size*dram_latency)` with no links (:139-144); other sends = `hops + FLITS_PER_PACKET*size`, multicast routed only to its farthest dest (:160, :170). An actor runs one TC at a time, and only its last finish is kept (:175), so there is no backfilling into earlier gaps. Every GB-sourced send (and `store_to_dram`) has actor `gb_port`, so they serialize. `*_cycles` are sums of durations; `total_cycles` is the makespan. Unknown dep ids or a cycle throw (:74-77, :201-204).
- `struct Args`, `parse_args`, `main` (src/lays/nocsim/eventsim/main.cpp:17, :24, :60): prints one JSON line (:68-73).

### 2.7 Tests that touch nocsim (tests/)

All are pytest tests; `pip install -e .` (pyproject.toml:10-14) puts `src/`
packages on the import path.

- tests/test_nocsim_cli.py: `python -m lays.nocsim --help` exits 0 and lists `--weight-trace` (:18-21); `load_step_cycles` refuses a `format` other than `step_cycles_v1` (:24-31); `main` returns 2 with "error loading weight trace" for such a file (:34-46), run on the tracked `examples/schedules/loas/vgg16_T4_n5/layer_08_features_27.json`.
- tests/test_step_cycles.py: `save_step_cycles` then `load_step_cycles` round trip on a hand-built two-tile trace (:23-32); `StepCycles.check_against` names the mismatched field (:35-44).
- tests/test_weight_trace_gen_cli.py: `test_save_step_cycles_writes_only_what_nocsim_reads` (:122), the writer side of the same file.
- tests/test_flits_per_packet.py: `test_eventsim_uses_python_flits_per_packet` (:36). `_unicast_cycles(size, tmp_path)` (:26) writes a one-row CSV (a GB-free unicast, PE 0 -> PE 1 on a 4x4 mesh, `--dram-port 33`) and runs the built binary; the cycle difference between sizes 20 and 10, divided by 10, must equal Python's `FLITS_PER_PACKET`. This also catches a binary that is stale against constants.h. Skips if the binary is missing (tests/test_flits_per_packet.py:37-38).
- tests/test_eventsim_deps.py: hand-written CSVs check that deps delay successors across actors (:45), same-actor chains are unchanged (:53), independent sends overlap (:60), fan-in takes the max (:68), chains add up (:77). The whole module skips if the binary is missing (:29-30).
- tests/test_weight_resend.py: `StepInfo.weight_changes` sends equal the reloads the schedule calls for, over the tracked schedules under `examples/schedules/loas` (:37, `test_campaign` :55), plus a synthetic nest (`test_synthetic` :81).

---

## 3. Findings for cleanup (code evidence)

**Dead or unreachable code**
1. `NoC.count_hops` and `NoC.all_pe_ids` (src/lays/nocsim/core/noc.py:134, :158) have no callers; `NoC._hops_single` (:111) is called only by `count_hops` (:145).
2. `sim.run` and `decode()` (src/lays/nocsim/sim.py:72, src/lays/formats/sched_to_tracer_noc_decode.py:112): the Gurobi path has no caller in the tree; `y` arg is unused (src/lays/nocsim/sim.py:77).
3. `encode_core_id` (src/lays/formats/shared_tiles.py:61): no caller in src/, scripts/ or tests/.
4. `combine`'s `compute_model`/`trace` parameters (src/lays/nocsim/combine.py:127-128): no caller passes them (the CLI never does).
5. `StepCycles.check_against` (src/lays/formats/tracer_to_noc_step_cycles.py:94) has no caller outside tests/test_step_cycles.py:44. The CLI keeps only `.by_step` (src/lays/nocsim/__main__.py:110), so a step-cycles file from another layer or schedule is accepted whenever its `(dram_i, noc_i)` keys cover every step of this schedule; otherwise combine raises the `KeyError` of src/lays/nocsim/combine.py:333-338.

**Duplicated logic**
6. Dim-totals helper: one definition, `dim_totals` (src/lays/formats/sched_to_tracer_noc_decode.py:314), imported by src/lays/nocsim/combine.py, src/lays/formats/sched_to_tracer_noc_steps.py, src/lays/formats/shared_tiles.py and src/lays/nocsim/dense_model.py; an inline loop computes the same at src/lays/formats/sched_to_tracer_noc_decode.py:288-290.
7. Mesh X/Y formula in src/lays/nocsim/combine.py:179-180 and src/lays/nocsim/__main__.py:154-155; `--simulate` also re-reads and re-decodes the JSON (src/lays/nocsim/__main__.py:150-152).
8. `_K_DIMS` in src/lays/formats/sched_to_tracer_noc_steps.py:50 (frozenset) and src/lays/nocsim/buf_spatial.py:57 (tuple); Way-2 order in src/lays/nocsim/buf_spatial.py:54 and src/lays/formats/shared_tiles.py:58.
9. psum.py and vmem.py builders are the same three shapes (load/chain/store); `mac_count` and `lif_count` have identical bodies (src/lays/nocsim/transactions/compute.py:26, :61); `load_from_dram`/`store_to_dram` differ only in direction (src/lays/nocsim/transactions/dram.py:44, :82).
10. Values still kept equal by hand across languages or modules: XY routing (src/lays/nocsim/core/noc.py:111 vs src/lays/nocsim/eventsim/NoC.h:34); default `dram_latency=0.25` (src/lays/nocsim/core/generator.py:53 vs src/lays/parser/bitwidths.py:35).

**Config values written as literals**
12. `nocsim/tc.csv` default under `data_root()` (src/lays/nocsim/__main__.py:28, :59). Flit width 64 bits (src/lays/nocsim/core/transaction.py:36). Port placement formulas (src/lays/nocsim/core/noc.py:74-82).

**Comments and docstrings that point outside the code**
16. The comment at src/lays/nocsim/combine.py:212 cites src/lays/tracer/weight_trace.py:151 by line number; it matches today, but line-number citations in code break silently.
18. Code comments point at design and progress notes that are not in the repo (src/lays/nocsim/sim.py:66, :111, :155; src/lays/nocsim/eventsim.py:30; src/lays/formats/tracer_to_noc_step_cycles.py:75, :102; src/lays/nocsim/combine.py:143, :193, :215; src/lays/nocsim/core/generator.py:12; src/lays/nocsim/eventsim/EventSim.h:3) and at an external CoSA backend not in the repo (src/lays/nocsim/core/noc.py:19-30).

**Inconsistent conventions**
19. Metric asymmetry: `multicast` never adds `dram_cost` (src/lays/nocsim/core/generator.py:123-154), but eventsim treats any send touching `dram_port` as DRAM (src/lays/nocsim/eventsim/EventSim.h:127). In single-node mode a weight send with `src_port=dram_port` to a multi-PE group would be uncounted in Python and counted in eventsim (only matters if a single-node schedule has more than one PE).
20. Union syntax `int | None` (src/lays/nocsim/core/noc.py:63, src/lays/nocsim/transactions/weight.py:53) next to `Optional[...]` elsewhere; works only because of `from __future__ import annotations`.
21. `import math` placed after a relative import (src/lays/nocsim/core/generator.py:32-33).

**Build products and data in git**
22. No `__pycache__` or compiled binary is tracked (`git ls-files` clean); `src/lays/nocsim/eventsim/eventsim` is gitignored (`.gitignore:63`).

---

## 4. Reproducibility gaps (fresh machine, e.g. NCSA Delta)

- **Python.** `requires-python = ">=3.10"` (pyproject.toml:8); the tests need pytest.
- **Packages imported.** nocsim: `numpy` (src/lays/nocsim/sim.py:38), PyYAML through `parser` (src/lays/parser/layer.py:30), and `formats` for `ComputeCycles` (src/lays/nocsim/sim.py:43) and for the step-cycles file (src/lays/nocsim/__main__.py:108). No gurobipy is needed for the JSON path (src/lays/formats/shared_constants.py:16 says so); producing schedules upstream needs Gurobi.
- **Import path.** `pip install -e .` installs the `lays` package under `src/` (pyproject.toml:10-14), so `python -m lays.nocsim` runs from any cwd; `conftest.py:5` adds `scripts/` to `sys.path` for the tests.
- **Source files read at run time.** `import lays.nocsim.core.transaction` reads src/lays/nocsim/eventsim/constants.h (src/lays/nocsim/core/transaction.py:24, :37), so a copy of the Python package without the eventsim directory fails at import.
- **External binaries.** `src/lays/nocsim/eventsim/eventsim` (g++ with C++17, make) for `--simulate`. `scripts/pipeline.py` builds it with `make -C src/lays/nocsim/eventsim`; a direct `python -m lays.nocsim --simulate` fails with exit 2 until `make` is run (src/lays/nocsim/eventsim.py:53-57, src/lays/nocsim/__main__.py:158-162).
- **Inputs.** Tracked: 4 schedules under `examples/schedules/loas/{resnet19_T4_n5,vgg16_T4_n5}/`, the arch YAMLs under `examples/arch/`, and 33 files under `examples/input_trace/loas/` (31 `.npy` spike traces and their two `meta.json`). Not tracked: the layer YAML (`scripts/pipeline.py` writes one per layer from `meta.json`) and the per-step cycles file (written by `python -m lays.tracer gen`).
- **Data root.** `src/lays/util.py` `data_root()` ($NEURO_CACHE_DATA, default `<repo>/data`) is the base of the default `--out` (src/lays/nocsim/__main__.py:26, :59).
- **Hardcoded paths.** None absolute inside nocsim. Default output under `data_root()` (src/lays/nocsim/__main__.py:28, :59). `scripts/pipeline.py` fixes one arch YAML per benchmark in `NOCSIM_ARCH`.
- **Determinism.** nocsim and eventsim are deterministic (sorted groups; tc_id tie-break). Sample selection upstream uses seeded `random.Random` (src/lays/tracer/weight_trace.py:219, :225).

---

## 5. Open questions the code cannot answer

2. Is `sim.run` (Gurobi path) still meant to be called by lays.scheduler, or can it and `decode()` be deleted?
3. Is LIF time meant to be 0 under `--weight-trace` (traces store `lif_cycles=None`), given that the baseline runs all use that flag?
4. Should `store_to_dram` (actor `gb_port`) block GB->PE sends in eventsim, as it does now?
5. Is the GB/DRAM port placement, matched to an external CoSA `testbench.cpp`, still needed now that eventsim takes `dram_port` explicitly?
8. Which Python environment produced the reference baselines that `scripts/pipeline.py --verify-baseline` compares against (no version is recorded in the code)?
9. Is the `spad_nocsim` arm of the cache simulator meant to be filled from nocsim's `total_cycles`? `scripts/pipeline.py` passes `--arm cache` only.
