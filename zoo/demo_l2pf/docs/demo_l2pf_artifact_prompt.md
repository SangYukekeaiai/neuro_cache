# Artifact-setup prompt: the loas L2 distance-aware prefetch comparison

This file is a self-contained prompt. Hand everything below the rule to an
agent on another machine; it carries the repo coordinates, the build, the run,
the expected output, the gates that decide whether the run is valid, and the
figures the artifact should present.

Scope note for the dispatcher: this document is the deliverable. It is a prompt
to be executed elsewhere, not an artifact and not a runner script.

---

## Task

Set up, run, and present the loas L2-prefetch comparison from the
`neuro_cache` repository.

### 1. Repository and revision

```
git clone git@github.com:SangYukekeaiai/neuro_cache.git
cd neuro_cache
git checkout wcache-rebuild-phase-a
```

**Citation scope.** This prompt was re-pinned from `1934fd4` to `0c55f2f` for the
src-layout, `examples/`/`zoo/` and policy-rename commits; its paths, policy
names and driver line numbers are true at `0c55f2f`. Four of its code
citations have cited text that changed in the feature commits between `1934fd4`
and `b2c4a88` - measured by comparing the text at each cited line number in those
two commits, so it covers a line rewritten in place as well as one that moved -
and are NOT re-verified here: two into
`src/lays/cachesim/native/src/instrument/stats.cpp` (`:428-433`, `:201-203`) and
two into `src/lays/cachesim/native/src/core/engine.cpp` (`:551-554`, `:719-721`). The engine one is known stale -
`src/lays/cachesim/native/src/core/engine.cpp:551-554` was the MSHR
primary-target prefetch test at `1934fd4` and
is a `TriageOutcome::Hit` comment at `0c55f2f`. The prose around them describes
behaviour that still holds; only the line numbers are untrustworthy.

Use commit **`0c55f2f`**, which is the revision this prompt describes:

```
git checkout 0c55f2f
```

**The commit must be pushed before you can clone it.** `origin` is behind the
machine this prompt was written on, so if `git checkout 0c55f2f` fails with an
unknown revision, the push has not happened yet — stop and ask for it rather
than running against a different revision.

Confirm both files exist before going further:

```
ls zoo/demo_l2pf/compare_l2pf.py src/lays/cachesim/native/src/prefetch/distance_aware.cpp
```

If either is missing you are on the wrong revision; stop and report that rather
than running anything.

### 2. Environment and build

From the repo root (`docs/REPRODUCE.md:6-13`):

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
pip install -e .
make build
```

- `make build` compiles the cache simulator, the NoC event simulator, and the
  loas replay binary (`Makefile:5-8`).
- **Gurobi is not needed.** It is required only to *solve* a schedule, and all
  four layers this run uses have tracked schedules under
  `examples/schedules/loas/` (`docs/REPRODUCE.md:22-27`). Do not set up a
  license.
- Input traces are committed (`examples/input_trace/loas/vgg16_T4_n5/`,
  `examples/input_trace/loas/resnet19_T4_n5/`), so nothing has to be downloaded.
- `NEURO_CACHE_DATA` sets the output root and defaults to `data/`
  (`docs/REPRODUCE.md:28-30`). Leave it unset unless you need the outputs
  elsewhere.

Optional sanity check before the run:

```
python -m lays.pipeline --check-bench loas
```

It exits 0 when the input contract holds (`docs/REPRODUCE.md:56-59`).

### 3. The run

```
python zoo/demo_l2pf/compare_l2pf.py
```

Defaults are already the intended configuration, so pass no flags:
benchmark `loas`; layers `V8 V9 R9 R16` (the four with tracked schedules,
`examples/runs/loas_demo.yaml:11`); samples 5 starting at 0; grid
`zoo/demo_l2pf/l2pf_demo.json` (`zoo/demo_l2pf/compare_l2pf.py:279-287`).

The grid is 2 x 2 x 1 = 4 configs — L1 prefetch `none/0` vs `next_access/1`,
crossed with L2 prefetch `none` vs `distance_aware/1`, L2 banks pinned to 1, line
size 64 B only (`zoo/demo_l2pf/l2pf_demo.json`). Config names are assigned in
grid order as `l2pf_demo_00 .. l2pf_demo_03`
(`zoo/demo_l2pf/compare_l2pf.py:214`), expanded banks-slowest then L2 prefetch then
L1 prefetch (`src/lays/cachesim/grid.py:36-41`):

| config | L2 prefetch | L1 prefetch | role |
|---|---|---|---|
| `l2pf_demo_00` | `none` | `none/0` | baseline |
| `l2pf_demo_01` | `none` | `next_access/1` | baseline |
| `l2pf_demo_02` | `distance_aware/1` | `none/0` | enhanced |
| `l2pf_demo_03` | `distance_aware/1` | `next_access/1` | enhanced |

This mapping is confirmed against a completed run of the driver, not inferred
from the grid code alone.

### 4. Expected output

`zoo/demo_l2pf/results/loas/results.csv` — one row per (trace_dir, layer, sample,
config), so **exactly 80 data rows** plus the header: 4 layers x 5 samples x 4
configs. The driver prints the row count and the path when it finishes
(`zoo/demo_l2pf/compare_l2pf.py:273`).

**Policy names in this data predate the rename.** The committed results were
produced before the prefetch policies were renamed, so the `prefetch_policy`
and `l2_prefetch_policy` columns of `results.csv`, and every policy name in
`summary.md`, still carry the old spellings. The mapping is `next_burst` ->
`next_access` and `next_tile` -> `distance_aware` (in C++, `NextBurst` ->
`NextAccess` and `NextTile` -> `DistanceAware`). A fresh run at this revision
writes the NEW names, so a diff against the committed CSV shows those two
columns changing even when every number matches.

Its 32 columns, in order (`zoo/demo_l2pf/compare_l2pf.py:28-37`):

| Group | Columns |
|---|---|
| Keys | `bench, trace_dir, layer, sample, config` |
| Config echo | `layout, line_size_bytes, l2_banks, prefetch_policy, prefetch_distance, l2_prefetch_policy, l2_prefetch_distance` |
| Latency | `nocsim_total_cycles, wcache_total_cycles, speedup_vs_nocsim, stall_total, fetch_latency_sum, hidden_latency, hidden_fraction` |
| Hit rate | `l1_hits, l1_accesses, l1_hit_rate, l2_hits, l2_accesses, l2_hit_rate, dram_accesses, dram_bytes` |
| L2 prefetch outcomes | `l2_pf_issued, l2_pf_timely, l2_pf_late, l2_pf_wasted, l2_pf_coverage` |

Alongside it, `zoo/demo_l2pf/results/loas/summary.md` holds a per-(layer, L1 prefetch,
banks) table: baseline vs enhanced cycles, the cycle delta, both L2 hit rates
and their delta, and both speedups vs nocsim as geomeans
(`zoo/demo_l2pf/compare_l2pf.py:97-129`).

### 5. Validity gates

Both must pass before you present any number.

**Gate 1 — the baseline arm reproduces the previous demo exactly.** The two
`l2_prefetch=none` configs are, by construction, the previous 48-point demo's
64 B / banks-1 / L1-`none` and L1-`next_access/1` points, which that demo named
`khkw_32` and `khkw_33`. Their `wcache_total_cycles` must match it on all 40
baseline rows (20 rows per config). This is the gate that proves the original
cache and nocsim settings were not disturbed.

> **Read this before attempting Gate 1.** `data/` is **not** tracked in git —
> a fresh clone has no `data/demo/loas/results.csv` to compare against. You
> must first generate it with `make demo`, which runs the full previous sweep
> (960 rows) and takes considerably longer than the 80-row comparison. If you
> cannot afford that run, say so and report Gate 1 as **not performed** rather
> than skipping it silently. Do not substitute a different baseline.

With `data/demo/loas/results.csv` present, match on the key
(`trace_dir, layer, sample`) and compare `wcache_total_cycles`:
`l2pf_demo_00` against `khkw_32`, `l2pf_demo_01` against `khkw_33`. Every one
of the 40 pairs must be equal. Report any mismatch with its key and both
values; a single mismatch invalidates the comparison.

**Gate 2 — the enhanced arm actually prefetched.** Every row with
`l2_prefetch_policy = distance_aware` (the 40 rows of `l2pf_demo_02` and
`l2pf_demo_03`) must have `l2_pf_issued > 0`. A zero means the policy was
selected but never fired, which makes the enhanced arm meaningless even if its
cycle counts look reasonable.

### 6. What the artifact should show

Three presentations, all from `results.csv`:

1. **Per-layer latency bars**, three bars per layer (V8, V9, R9, R16): nocsim
   (`nocsim_total_cycles`), cache baseline and cache `distance_aware`
   (`wcache_total_cycles`). Mean over the 5 samples; hold L1 prefetch fixed per
   panel, or show both L1 settings as grouped bars.
2. **Hit-rate bars**, baseline vs enhanced, for L1 (`l1_hit_rate`) and L2
   (`l2_hit_rate`), per layer.
3. **An L2 prefetch outcome table** over `l2_pf_issued, l2_pf_timely,
   l2_pf_late, l2_pf_wasted, l2_pf_coverage` for the `distance_aware` rows. Read the
   third and fourth bullets of §7 before captioning it: these columns belong to
   the L2 policy alone, but they do not sum to `l2_pf_issued`.

For orientation, the reference run on the authoring machine produced
`l2_pf_timely` exactly equal to `l2_hits` (403200 for `l2pf_demo_02`, 5760 for
`l2pf_demo_03`) and `l2_pf_late = 0` throughout. Treat those as a shape to
expect, not as values to reproduce.

### 7. Honest limits — state these, do not work around them

- **nocsim has no hit rate.** It prints cycle counts only
  (`src/lays/nocsim/__main__.py:168-172`). The hit-rate comparison is therefore
  cache-baseline vs cache-enhanced, two bars, with nocsim absent by
  construction. Leave it out of that figure; do not impute a value.
- **"Latency" is `total_cycles`.** There is no per-level latency column in
  either simulator, so total cycles is the latency metric across all three
  arms. `stall_total`, `fetch_latency_sum`, `hidden_latency` and
  `hidden_fraction` come along as supporting columns, not as a latency
  breakdown.
- **The L2 outcome columns belong to the L2 policy, but they do not sum to
  `l2_pf_issued`.** They are bounded by it from one side only. L2 lines still
  tagged as prefetched when the run ends are never charged to `l2_pf_wasted`
  (`src/lays/cachesim/native/src/core/engine.cpp:719-721`), so the outcomes plus
  drops can sum to *less* than issued; they can never sum to more, and
  `check_invariants` throws "H4 violated" if they do
  (`src/lays/cachesim/native/src/instrument/stats.cpp:428-433`). The counters are
  scoped at the L2 fill: the prefetched tag goes in only when the MSHR's primary
  target is a prefetch at issue
  (`src/lays/cachesim/native/src/core/engine.cpp:551-554`, line numbers stale:
  see Citation scope), and an L1 prefetch keeps
  its L1 entry, so the L2 fill it causes on the way through charges nothing
  here. With L2 `none` (`l2pf_demo_01`) every `l2_pf_*` column is therefore 0:
  nothing is issued and no L1 prefetch can charge them. Do not present these
  columns as percentages of issued that add to 100.
- **The invariant is not checkable on `results.csv`.** Its 32 columns carry
  `l2_pf_issued`, `l2_pf_timely`, `l2_pf_late`, `l2_pf_wasted` and
  `l2_pf_coverage` only (`zoo/demo_l2pf/compare_l2pf.py:28-37`); the four
  `l2_pf_dropped_*` columns exist in the simulator's own per-run CSV
  (`src/lays/cachesim/native/src/instrument/stats.cpp:201-203`), not here. If you
  want to state that outcomes plus drops stay within issued, say which surface
  you checked it on, and do not infer the drops from `results.csv`.

- **The L2 baseline hit rate is identically zero, and that is a real zero.** In
  the reference run both baseline configs have `l2_hits = 0` against
  `l2_accesses = 1213440` (`l2pf_demo_00`) and `18560` (`l2pf_demo_01`) — the
  weight stream has no L2 reuse of its own, so it is not a divide-by-zero
  artifact. Consequence for figure 2: the L2 baseline bar is flat zero for
  every layer, and **every** L2 hit in the enhanced arm is one `distance_aware`
  created. Say that rather than letting a reader think the bar is missing.

- **`distance_aware` buys L2 hits at the cost of DRAM traffic, and is not a win
  everywhere.** In the reference run `dram_accesses` rises from 1213440
  (`l2pf_demo_00`) to 2005011 (`l2pf_demo_02`), about +65%, with 732211 of
  1203600 issued prefetches charged wasted. Mean cycles accordingly move the
  wrong way in two of the eight (layer, L1-prefetch) groups. Present the cycle
  deltas with their sign, per group, and do not summarize the policy as a
  speedup.
- **One benchmark only.** loas is the only benchmark with a nocsim arch, input
  traces, and tracked schedules in this tree (`examples/runs/loas_demo.yaml:5-6`); ptb
  and spinalflow are out of scope and cannot run here.
- **Four layers only**, the four with tracked schedules. Running others would
  require Gurobi to solve a schedule first.

### 8. Reporting back

Report: the revision you ran (`git rev-parse HEAD`), the row count, the
outcome of both gates with evidence, the three presentations, and anything in
§7 you could not satisfy. If a gate fails, report the failure and stop — do not
present the comparison as valid.
