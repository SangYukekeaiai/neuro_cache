# Rulebook

> **About this file.** This is the rulebook of the code reconstruction, frozen into the repo as plan row R0
> asks. It is the "Rulebook" tab of the plan document, exported at revision 75 on 2026-12-10 and compared
> with the live tab rule by rule: 102 rules in 16 rule sets, none differing. The text below this note is the
> export as it came, with one change: an account name inside one quoted path (rule 8, "the case behind the
> rule") is written as `<project>/<account>`.
>
> Three things a reader should know:
>
> - **Where practice departed from a rule.** Rule 6 (work on a new branch `reconstruction`), rule 13.4 (a
>   re-solve reference before scheduler rows) and the archx rows of rule 11 were not followed as written.
>   `RECONSTRUCTION.md`, section 2.5, says what was done and why; section 2.2 lists the rows that were held.
> - **Rules whose stated facts turned out wrong.** Rule 15.28 (no script reads the Gill Sans files) and rule
>   15.18 (no test reads the dry-run data) are contradicted by the code; see `RECONSTRUCTION.md`, sections 4.2
>   and 6. The rules are kept as written; the decisions wait for the owner.
> - **The opening table is partly stale.** Its last column names rule ranges as they stood when each rule set
>   was first locked (for example "15.1 to 15.5"); the sections below hold the full sets (15.1 to 15.34).

Phase 2 opened on 2026-11-29. Gate 1 was taken as passed when the go-ahead was given that day. Two assumptions ride along until corrected: the reference layout is UnaryLab/archx, and the syn\_pnr parameter means the synthesis and place-and-route price tables.

Each answered question becomes one rule line in the table below. Questions are asked one at a time, each on a real file and line. At gate 2 the table is frozen into a single file in the repo, and no rule changes after that without a new question.

| # | Rule set | Question | Answer | Rule |
| --- | --- | --- | --- | --- |
| 1 | Layout | Do tests move beside the code they test, or stay in a top-level `tests/`? | 2026-11-29: keep the top-level `tests/` as archx and syndrilla do, combined with the split. Machine-specific tests must not sit in `tests/`. | Rules 1.1 to 1.5 below, locked 2026-11-29 |
| 2 | Layout | Where do the 27 files of docs/ go? | 2026-11-29: beside what they describe. docs/ disappears. | Rules 2.1 to 2.5 below, locked 2026-11-29 |
| 3 | Traces | How much of the 13.6 MB five-sample trace subset stays in git? | 2026-11-29: all of it for now, for local demo runs. Its removal is decided in the final clean-up step. | Rules 3.1 and 3.2 below, locked 2026-11-29 |
| 4 | Traces | Which store holds the large traces, given it must be reachable by everyone and mountable? | 2026-11-29: a public Hugging Face dataset repo. | Rules 4.1 to 4.4 below, chosen 2026-11-29; frozen once the mount trial passes |
| 5 | File-level | Is the repeated driver and bridge code of the five architecture folders merged? | 2026-11-30: no, do not merge. | Rules 5.1 and 5.2 below, locked 2026-11-30 |
| 6 | Timing | How is the reconstruction kept from breaking experiments that run from other checkouts? | 2026-11-30: a separate branch; the recommendation was accepted. | Rule 6.1 below, locked 2026-11-30 |
| 7 | Figure tasks | Where do result files over 1 MB live? | 2026-11-30: they stay in git for now and are cleared at the end. | Rules 7.1 and 7.2 below, locked 2026-11-30 |
| 8 | Figure tasks | How do scripts learn where things are on a machine? | 2026-11-30: environment variables. | Rules 8.1 to 8.4 below, locked 2026-11-30 |
| 9 | Module borders | What does "callable separately" mean for the four modules? | Shared folder lays/formats, with file names that show from which module to which module, in short form; module weight\_trace\_gen renamed to tracer (2026-12-01) | 9.1 to 9.5 below. Locked. |
| 10 | One-shot run | How do you tell the one-shot run what to run? | One small settings file per run in examples/runs/, as the glue of all parameters (2026-12-01) | 10.1 to 10.5 below. Locked. |
| 11 | archx | How should the repo carry archx? | Option 1: install archx at the pinned commit, move snn\_edp out to zoo/snn\_edp/ (2026-12-01) | 11.1 to 11.5 below. Locked. |
| 12 | Technology tables | How does a script choose its technology (synthesis and place-and-route) table? | Option 1: each table has a name, listed in one place (2026-12-01) | 12.1 to 12.5 below. Locked. |
| 13 | Reference results | Which machine and environment produce the reference results? | Option 1: this cluster; the user provides a Gurobi licence first (2026-12-01) | 13.1 to 13.5 below. Locked; the scheduler part waits for the licence. |
| 14 | Figure tasks | Where does code live that several figure tasks share? | Option 1: one shared folder zoo/common/ (2026-12-01) | 14.1 to 14.4 below. Locked. |
| 15 | Figure tasks | How much of every figure task's folder must look the same? | Option 1: strict shape, the same top level in every task (2026-12-08) | 15.1 to 15.5 below. Locked. |
| 16 | Examples | examples/cache/ and examples/cachesim/: one folder or two? | Option 2: two folders, cachesim/ renamed weight\_trace/ (2026-12-09) | 16.1 to 16.3 below. Locked. |

## Rule 1: where tests live

1. **1.1** A top-level `tests/` stays and is flat, as in archx and syndrilla. It holds only tests of `src/lays`, and each one runs on any machine where the package is built.
2. **1.2** Every test file is named `test_<module>_<subject>.py`, so a plain listing groups the tests by module.
3. **1.3** A test of zoo code (a figure task, a campaign, a cluster launcher) lives in the zoo folder of the code it tests, named `test_<subject>.py`. 36 test files in `zoo/` already follow this.
4. **1.4** `make test` runs `tests/` only. Zoo tests run on request, one task at a time (`pytest zoo/<task>`).
5. **1.5** Goldens and fixtures the tests read sit in `tests/data/`, as in syndrilla.

Locked together with the rule on 2026-11-29: the 43 C++ unit-test files stay in `src/lays/cachesim/native/tests/`, because the native Makefile builds one binary per file there. The file names in the tables below are the target names; no file is renamed before gate 4.

### What stays in tests/, by module

| Module | File after the clean-up | File today | What it checks | What it needs |
| --- | --- | --- | --- | --- |
| scheduler | `test_scheduler_cli.py` | same name | `solve-trace` skips layers already solved, solves again when the config hash changes, defaults to the 16-node arch, and applies `--layers` only to trace folders that have those layers | Nothing; it asserts Gurobi is never imported |
| tracer | `test_tracer_trace.py` | `test_trace.py` | The workload built from a layer's `meta.json` entry, and which layers the arch models can replay (stride 2 and unsupported kernels are refused with a reason) | `tests/data/trace_3x3.golden` and the tracked trace subset in `examples/input_trace/loas` |
| tracer | `test_tracer_bridge_offsets.py` | `test_native_bridge_offsets.py` | Each arch's native bridge packs a task correctly: missing output-tile offsets of a 1x1 schedule become zero, explicit 3x3 offsets are kept | Nothing |
| tracer | `test_tracer_cli.py` | same name | The `gen` command refuses a schedule solved for another workload or arch; `--stream` writes the recorded bytes; prosperity and gustavsnn replay their hand-worked examples in order | Built `loasgen` and `prosperitygen`, otherwise those cases skip |
| tracer | `test_tracer_stream_dump.py` | `test_stream_dump.py` | The dump written beside a stream is byte-identical to the stream, and a tile-limited dump is a valid short stream | A fixture loader it borrows today from another test by a path edit; the loader moves to `tests/conftest.py` |
| nocsim | `test_nocsim_cli.py` | same name | `python -m lays.nocsim` starts, and the `--weight-trace` reader refuses any format other than `step_cycles_v1` | Nothing |
| nocsim | `test_nocsim_step_cycles.py` | `test_step_cycles.py` | The step-cycles file that weight\_trace\_gen writes and nocsim reads survives a save and load, and a mismatch with the schedule raises | Nothing. Three step-cycles cases now inside `test_tracer_cli.py` join this file |
| nocsim | `test_nocsim_dram_bytes.py` | `test_dram_bytes.py` | DRAM payload bytes are counted apart from packet rounding and on-chip traffic, in both directions, for one node and for many | Nothing |
| nocsim | `test_nocsim_weight_dependencies.py` | `test_weight_dependencies.py` | Weight sends wait for their consumers, and every MAC waits for its resident weight tile | Nothing |
| nocsim | `test_nocsim_weight_resend.py` | `test_weight_resend.py` | A weight tile is sent once per reload the schedule calls for, on the four tracked schedules (V8, V9, R9, R16) and one synthetic case | `examples/schedules/loas` and the trace `meta.json` files |
| nocsim | `test_nocsim_eventsim_deps.py` | `test_eventsim_deps.py` | In the compiled event simulator a dependency delays the start of its successor: across actors, with fan-in, along a chain | The built eventsim binary, otherwise skipped |
| nocsim | `test_nocsim_eventsim_flits.py` | `test_flits_per_packet.py` | Python and the compiled event simulator use the same flits-per-packet value | The built eventsim binary, otherwise skipped |
| cachesim | `test_cachesim_grid.py` | same name | `python -m lays.cachesim grid` writes the three grid files, and they equal the demo grid | A reference grid under `data/demo` or `.baseline`; neither is in git, so the comparison skips on a fresh clone |
| cachesim | `test_cachesim_stream_writer.py` | `test_stream_writer.py` | The Python stream writer and the C++ reader agree on the byte layout; malformed streams are refused; a real fixture round-trips | One fixture file under `examples/` |
| pipeline | `test_pipeline.py` | same name | The pure parts of the one-shot run: the join of nocsim and cache results, the speedup, the per-config geomean, the input checks that refuse a run, `--layers all`, and the commands a run records | Today a path edit into `scripts/`; a plain `import lays.pipeline` once rule set 5 moves the file |

No test file targets `lays.parsers` on its own; the parsers are exercised only through the nocsim and weight\_trace\_gen tests.

### What leaves tests/

| File today | New home | What it checks |
| --- | --- | --- |
| `tests/test_wt500_gen_inputs.py` | `zoo/wt500_fig3cfg/test_gen_inputs.py` | The input generator of the 500-sample campaign: the gate on output offsets, and a schedule cache keyed on the content of the configs |
| `tests/test_wt500_slurm_harness.py` | `zoo/wt500_fig3cfg/slurm/test_harness.py` | The Slurm shard runner streams the missing samples concurrently and in order, and cancels queued work after a failure |
| `tests/test_wt500_stokes_sim_shard.py` | `zoo/wt500_fig3cfg/stokes/test_sim_shard.py` | The Stokes simulation shard refuses stream files nothing refers to, requires a geometry config, deletes consumed streams, and can be run twice |

All three run on any machine, because they fake the cluster. They leave `tests/` because the code they test is a cluster launcher, and after the move each one imports its target from the same folder with no path edit.

### Already beside their code, unchanged

| Where | Test files | What they cover |
| --- | --- | --- |
| `zoo/fig12_edp/` | 27 | Per-arch operation counts (5), the cluster runners for Delta, DeltaAI, Stokes and EC2 (14), the demo run (5), milestone collection (2), the task's nocsim step (1) |
| `zoo/fig1_energy_profiling/src/` | 8 | The task's contracts, ideal counts, price bank, archx stages and runtime bounds |
| `zoo/eval_scaling/` | 1 | Input hardening of the scaling task |
| `src/lays/cachesim/native/tests/` | 43 C++ files | Unit tests of the native cache simulator, built by its own Makefile |

Scripts named `check_*.py`, `verify_*.py` or `smoke_*.py` are task scripts, not tests, and stay where they are. `scripts/verify_gemm_replay.py` is settled with the `scripts/` folder.

## Rule 2: where documents live

1. **2.1** There is no top-level `docs/`. A document lives beside what it describes.
2. **2.2** Each module in `src/lays` has one `README.md` that states how the code is now. It names files and functions and never cites line numbers.
3. **2.3** A plan or note that belongs to a zoo task lives in that task's `docs/` folder.
4. **2.4** A plan of finished work on `src/lays` leaves the tree and stays in git history. A code comment that cited it states the rule itself.
5. **2.5** The top `README.md` carries the overview of how the modules fit and the steps to reproduce.

**2.6** (added 2026-12-09). All 18 files of `docs/plans/` go to the archive (rule 15.33), and `docs/plans/` does not exist on the reconstruction branch. For these 18 files this replaces rule 2.3: none of them moves into a task's `docs/`. The top `README.md` says in one line that the plans are at the archive tag. The case: the plans are dated 2026-10-26 to 2026-11-12, before the paper's results existed, and their status lines are stale; `2026-11-10-wt500-restart-plan.md` still reads "draft, awaiting user review" although the campaign it plans has run. Ten of the 18 are named by 24 files that stay. The 21 notes among them keep their text (rule 8.4). The two comments in cachesim sources (`replacement/pf_lru.h` line 3 and `tests/replacement/test_pf_lru.cpp` line 5) state the rule itself, as rule 2.4 requires, and name the tag. `zoo/wt500_fig3cfg/sweep_config.yaml` line 13 names the tag as well; whether that file is hashed by a manifest is checked in the row before the line is touched, and if it is, the line keeps its text.

The case behind the rule: `docs/atlas/README.md` line 79 places the `gen` command at `src/lays/weight_trace_gen/cli.py:353`, and that line is now a comment about dimension indices. The atlas holds 651 such citations and was stamped 9 commits before the current head.

| Today | New home |
| --- | --- |
| `docs/atlas/nocsim.md` | `src/lays/nocsim/README.md` |
| `docs/atlas/cachesim_native.md` | `src/lays/cachesim/README.md` |
| `docs/weight_trace_gen_archs.md` | `src/lays/tracer/README.md` |
| nothing | `src/lays/scheduler/README.md`, new and short |
| `docs/atlas/README.md`, `docs/atlas/pipeline.md`, `docs/REPRODUCE.md` | top `README.md` |
| `docs/plans/2026-11-11-fig12-edp-plan.md` | `zoo/fig12_edp/docs/`, where 7 files already name it as their parent plan |
| 5 plans of the 500-sample campaign | `zoo/wt500_fig3cfg/docs/` |
| `docs/plans/2026-11-11-sparseloop-validation-plan.md` | `zoo/sparseloop_validation/docs/` |
| `docs/plans/2026-11-12-stokes-small-experiments.md` | the task it serves, to be named in the plan |
| 10 plans of finished `src/lays` work, 2 artifact prompts, 1 snapshot note | git history only |

Three places cite a path that moves and are corrected in the same plan row as the move: the error text in `scripts/pipeline.py` that names `docs/REPRODUCE.md` (one test asserts that text), the comment at `src/lays/cachesim/stream.py:23`, and the header of `pf_lru.h` with its test.

## Rule 3: the small trace subset

1. **3.1** The five-sample subset in `examples/input_trace/loas` (31 arrays, 13.6 MB) stays tracked while the reconstruction runs, so `make demo` and `make test` work on a clone with no network.
2. **3.2** Whether it leaves git is decided in the last clean-up row of the plan, once the external store of rule 4 is in use.

Stated with the answer as requirements for rule 4: the large traces never enter the repo, the 25.8 GB captured so far will grow as more replays are captured, and their store must be reachable by everyone and friendly to mounting.

## Rule 4: the store for large traces

1. **4.1** Large traces live in one Hugging Face dataset repo, outside git. The repo keeps the folder layout the code reads today: `<bench>/<trace_dir>/meta.json` plus one `.npy` per layer.
2. **4.2** Code reaches traces only through `--trace-root` or the data root. No script names a cluster path for them.
3. **4.3** A reader mounts the repo with `hf-mount` where the machine allows it, and downloads only the folders a run needs where it does not.
4. **4.4** `examples/input_trace/README.md` names the repo and the revision the paper used. A Zenodo record may be added at submission as the citable frozen copy.

The repo is the public dataset `YYDS555125/neuro-cache-traces`. Checked on 2026-11-30 at revision `5293b07339fd79acdf9926e5ea1a4de8dd98fa01`: it holds the 500-sample Delta suite, 8 trace folders under `delta/<benchmark>/`, 157 arrays, 35.15 GB. Every array matches its `meta.json` in shape, type and size, and the server answered a byte-range request for each one, which is what mounting relies on. Decided on 2026-11-30: the 500-sample suite is the complete input set, and the 10,000-sample LoAS captures are not uploaded. The five-sample demo subset in git was drawn from those 10,000-sample captures, so it stays a small dataset of its own and cannot be rebuilt from the store. Still open before this rule is frozen: a dataset card with a licence, and a mount trial on a cluster.

## Rule 5: the architecture folders

1. **5.1** The five folders in `src/lays/weight_trace_gen` (`loas`, `prosperity`, `ptb`, `spinalflow`, `gustavsnn`) are independent by design. Each keeps its own model header, `main.cpp`, `native_bridge.py`, `Makefile` and `__init__.py`, and repetition between them is accepted.
2. **5.2** Each of those files gets only the safe pass: formatting, unused includes and imports, and comments that narrate history. No code moves between architecture folders.

**5.3** (added 2026-12-01). Each of the five folders moves whole to `src/lays/tracer/include/archmodels/<arch>/`, and `tick_output.h` moves to `src/lays/tracer/include/`. No file is split out of a folder, so each accelerator stays in one place. The Python path becomes `lays.tracer.include.archmodels.<arch>`. The move is its own row and changes no logic.

The case behind the rule: `ptb/main.cpp` and `spinalflow/main.cpp` share 134 of 145 lines, and their `native_bridge.py` files share 111 of 124. The merge was declined because this code produces the campaign numbers, and an architecture should stay readable and buildable on its own.

## Rule 6: where the reconstruction happens

1. **6.1** The reconstruction is committed to a new branch made from `ISCA_artifact`. The branch `ISCA_artifact` itself is not changed, so every cluster checkout that runs experiments from it keeps working. The two are joined only when the user says so.

**6.2** (added 2026-12-09). The new branch of rule 6.1 is named `reconstruction`. The name says what happens on the branch and does not say where the result ends up; that is decided when the rows are done, and rule 6.1 still holds: the branch is joined with another only when the user says so. `main` (at `8926544`) and `ISCA_artifact` (at `7272bb2`) are not changed. The branch is created with the first row, not before. The archive tag of rule 15.33 is named `archive-2026-12` unless the user gives another name; I proposed that name on 2026-12-09 and the user did not change it.

The case behind the rule: `zoo/fig12_edp/delta/production.sbatch` line 22 runs from a separate checkout on Delta that pulls from the same GitHub repo, so a change of layout on `ISCA_artifact` would reach running experiments.

## Rule 7: large result files

1. **7.1** Result files stay tracked in git while the reconstruction runs; none moves to an outside store. When a task is reshaped, its result files move unchanged into the place rule 15 gives them, and the scripts that read them get the new path in the same row. (Reworded 2026-12-09, because rule 15 moves result files into results/.)
2. **7.2** The final clean-up row decides, together with the trace subset of rule 3, whether data files over 1 MB move to the store under `results/<task>/`.

**7.3** (added 2026-12-09). Of the four dated result folders in `zoo/fig12_edp/stokes/`, the two that stand behind the paper stay: `results_asap7_20261116/` (the 23 samples repriced with ASAP7 at 1 GHz, and `table_power_area.tex`) and `full500_rows_fetch_20261116/` (the records of the 23-sample fetch that the repricing started from). The two superseded ones leave the new branch and stay on `ISCA_artifact`: `results_20261114/` (sample 0, dummy prices, 31 MB) and `results_ng45_20261114/` (NanGate45 interim prices, 44 MB). The case: no script reads the two older folders, and their own `README.md` files call the values dummy prices and interim. `zoo/roofline/fig_spad_cache_bars.py` line 35 and `zoo/cache_dse/fig_perlayer_v0_vs_spad.py` line 35 read `results_asap7_20261116`, which is the source of the paper's `fig/eval_spad_cache.pdf` and of its power and area table; `zoo/roofline/fig12_roofline.py` line 43 reads the rows of `full500_rows_fetch_20261116`. Found while checking: that `rows/` folder (1.7 GB) is ignored by git (`.gitignore` line 105) and is not on this cluster, although three scripts read it; this belongs to rule 8 and the final clean-up row.

The case behind the rule: `zoo/fig12_edp` tracks 140 MB, of which two result tables are 42 MB and 26 MB, and 18 data files in the repo are larger than 1 MB.

Found while measuring, for the final clean-up row: two PDFs of published papers are tracked (`zoo/fig12_edp/ref/gustavsnn_hpca26.pdf` and `zoo/sparseloop_validation/vendor/papers/loas.pdf`). A public artifact should link to such papers and not redistribute them.

## Rule 8: machine paths

1. **8.1** No script (`.py`, `.sh`, `.sbatch`) names a folder that exists only on one machine. A script asks the environment: `$NEURO_CACHE_TRACES` for the trace root and `$NEURO_CACHE_DATA` for outputs, each read through one helper in `lays.util`.
2. **8.2** The repo folder is worked out from the script's own location, as `zoo/cache_dse/stokes_kit/phase_a.sbatch` line 19 already does.
3. **8.3** When a variable a script needs is not set, the script stops with a message that names the variable.
4. **8.4** Files that record where a run happened (`.json`, `.csv`, `.log`, `.txt`, `.flag`) are never edited, paths included.

**8.5** (added 2026-12-01). A command that is given no output flag writes under the data folder, `$NEURO_CACHE_DATA` (default `<repo>/data`), in a subfolder named after its module: `scheduler/schedule.json`, `scheduler/enumeration.json`, `tracer/weight_traces/`, `nocsim/tc.csv`, and `demo/<bench>/` for the one-shot run as today. File names and file contents do not change, and a command that is given an output flag behaves as today. The case: `scheduler/cli.py` line 25 and `nocsim/sim.py` line 267 default to `outputs/...` under the folder the command is run from, `weight_trace_gen/cli.py` line 394 to `<repo>/outputs/weight_traces`, and the one-shot run to `$NEURO_CACHE_DATA/demo/<bench>`. This is the one place where the clean-up changes a default; it is its own row.

The case behind the rule: `zoo/fig12_edp/demo/run.py` line 24 sets `TRACE_ROOT = Path('/work/nvme/<project>/<account>/input_trace_delta')`, the same trace set that the store of rule 4 now serves. About 45 scripts carry a line of this kind; 128 record files carry such paths and stay as they are.

## Rule 9: what the modules share lives in `lays/formats`

1. **9.1** The code that describes a piece of data handed from one module to another (what the file looks like, how to write it, how to read it) lives in `src/lays/formats/`. The four modules import it from `lays.formats` and do not import each other.
2. **9.2** A file in `formats/` is named `<from>_to_<to>_<what>.py`, with short module names: `sched` for scheduler, `tracer`, `noc` for nocsim, `cache` for cachesim, and `input` for the input trace. Two receiving modules are written one after the other. A piece that is used in both directions starts with `shared_`. The short names are used only in these file names; the module folders keep their full names.
3. **9.3** `formats/` holds Python code only: definitions, writers and readers. It holds no solving, no simulation, and no result file. It imports none of the four modules.
4. **9.4** A move changes no logic. Each file moves whole where that is possible, and each move is checked against the reference results. An import between two modules that cannot be removed without moving real logic is listed in the reconstruction row list as an exception to decide there.
5. **9.5** The module `weight_trace_gen` is renamed `tracer`. The folder becomes `src/lays/tracer/`, the command becomes `python -m lays.tracer`, and its tests are named `test_tracer_<subject>.py`. The old name does not stay as a second name. The rename is one row of its own: the folder moves and the name is replaced, with no other edit in the same commit, and the result is checked against the reference results. Record files keep the old name, as rule 8.4 requires. Text in this rulebook that describes today's code still says `weight_trace_gen`.

**9.6** (added 2026-12-01) The module `parsers` is renamed `parser`, under the same conditions as 9.5: one row of its own, no second name, record files unchanged. The old name appears on 160 lines in 64 tracked files.

The case behind the rule: the step-cycles file is written by `weight_trace_gen` and read by `nocsim`, and its code is `src/lays/nocsim/step_cycles.py`. So `weight_trace_gen/cli.py` line 49 imports `nocsim` to write its own output, while `nocsim/step_cycles.py` line 17 imports `weight_trace_gen` to read it. Each module needs the other, and neither can be used or tested alone. In total 24 import lines cross from one module into another today.

The names below follow 9.2. They are a first proposal, and the final list is signed together with the reconstruction row list.

| File in `formats/` | From | To | What it holds | Where the code is today |
| --- | --- | --- | --- | --- |
| `sched_to_tracer_noc_schedule.py` | scheduler | tracer, nocsim | The schedule file, its reader, and its decoding into a `Schedule` | `scheduler/artifact.py` (the file part), `nocsim/schedule/decode.py` |
| `tracer_to_noc_step_cycles.py` | tracer | nocsim | The step-cycles file: writer and reader | `nocsim/step_cycles.py` |
| `tracer_to_cache_weight_stream.py` | tracer | cachesim | The weight-trace stream writer | `cachesim/stream.py` |
| `tracer_to_noc_cache_weight_trace.py` | tracer | nocsim, cachesim | The weight-trace data classes that both writers above take as input | `weight_trace_gen/weight_trace.py` (the classes) |
| `input_to_sched_tracer_workload.py` | input trace | scheduler, tracer | The workload built from a trace's `meta.json`, and the list of valid layers | `weight_trace_gen/trace.py` (two functions) |
| `shared_tiles.py` | tracer and nocsim, both directions | the same two | `NodeTileSpec`, `ComputeCycles`, `ArchComputeModel`, `iter_node_tiles` | `weight_trace_gen/__init__.py`, `nocsim/schedule/tiles.py` |
| `shared_constants.py` | scheduler | tracer, nocsim | The variable indices and the A matrix | `scheduler/constants.py` |

Two imports do not fit a hand-over file and go to the row list as exceptions under 9.4: `nocsim/combine.py` line 75 takes the dense compute model from `weight_trace_gen/dense.py`, which is a model and not a file description, and `scheduler/cli.py` line 16 takes the list of architecture names from `weight_trace_gen`.

The size of the rename in 9.5, counted on 2026-12-01: the name `weight_trace_gen` appears on 850 lines in 155 tracked files (73 Python files in `zoo/` and `src/`, 9 test files, 11 C++ sources and headers, 43 documents, the `Makefile`, and 11 `.json` record files in `zoo/` that stay as they are). The word `tracer` is not used anywhere in the repo today, so the new name collides with nothing.

The file-by-file plan refines the table above, see src/lays plan. It adds two files to `formats/`, `sched_to_tracer_noc_decode.py` and `sched_to_tracer_noc_steps.py`, because listing the tiles of a schedule needs the step logic that sits in `nocsim/schedule/steps.py` today. It also removes one of the two exceptions: `weight_trace_gen/dense.py` is used only by `nocsim/combine.py`, so it moves into `nocsim` as `dense_model.py`.

**9.7** (added 2026-12-01). The five accelerator names are written once, as `ARCH_NAMES` in `formats/shared_constants.py`. The tracer builds its name-to-bridge table from that list, and the scheduler and the one-shot run read the names from `lays.formats`. The built table must equal the table written by hand today. The case: `scheduler/cli.py` line 16 imports `ARCH_NATIVE_BRIDGES` from the tracer only to fill the choices of `--arch` on line 103. With this and the move of `dense.py`, both imports listed above as exceptions are gone.

## Rule 10: one settings file per one-shot run

1. **10.1** The one-shot run is `src/lays/pipeline.py`, started with `python -m lays.pipeline`. There is no top-level `scripts/` folder: `scripts/verify_gemm_replay.py` moves into the `zoo/` task it checks, and the root `conftest.py`, which exists only to make `scripts/` importable, is removed.
2. **10.2** A one-shot run is described by one file in `examples/runs/`. The file names the benchmark, the hardware description, the trace root, the layers, the samples, the cache grid and the output folder. It points to the existing files under `examples/` and copies none of their content.
3. **10.3** `make demo` reads `examples/runs/loas_demo.yaml` and gives the same results as today, checked against the reference results.
4. **10.4** Only the one-shot run reads these files. The four modules keep their own command lines, and the flags the one-shot run has today keep working; a flag given on the command line wins over the value in the file.
5. **10.5** A run file names no machine-only folder. It uses the variables of rule 8.

**10.6** (added 2026-12-01). Neither cachesim nor the one-shot run builds cache configurations. The one-shot run reads a list of configurations from the file its run file names; for the demo this is `examples/cache/khkw_grid.json`, the 48 configurations written out once. The builder that crosses `base.json` with `khkw_sweep.json` (today `src/lays/cachesim/grid.py`) moves to `zoo/common/cache_grid.py`, and the command `python -m lays.cachesim grid` no longer exists. The one-shot run keeps only the step that writes one file per line size, because the C++ program accepts one line size per file. `make demo` must give the same results, and a test keeps `khkw_grid.json` equal to the builder's output. The C++ engine is not changed. The case: `scripts/pipeline.py` line 33 imports `full_grid` and `write_grid` from cachesim, and line 304 builds the 48 configurations itself when no `--grid` file is given.

**10.7** (added 2026-12-01). Each of the four modules has one command file, `__main__.py`, the file Python runs for `python -m lays.<module>`. It holds the arguments and the commands, and there is no `cli.py`. The file ends with `if __name__ == "__main__": raise SystemExit(main())`, so a test can import `main` from it without starting a command. No command changes its name, its arguments or its output. The case: `scheduler/__main__.py` is two lines that only start `scheduler/cli.py` (430 lines), and `scheduler/cli.py` line 429 and `nocsim/sim.py` line 416 each carry a second start line that nothing in the repo uses.

**10.8** (added 2026-12-09). `scripts/verify_gemm_replay.py` goes to the archive (rule 15.33). This replaces the part of rule 10.1 that moved it into the `zoo/` task it checks: no such task exists, because the script checks the tracer module and not a figure. The case: its default input is a folder inside the checkout that git does not track (`neuro_cache_bench_trace/out_smoke_i/A07/spikinglm_t4_T4_n5`, line 32), so it fails on a plain clone; it writes to `outputs/t17/gemm`; and no other file, test or `Makefile` target names it. Told to the user: the reconstruction branch then has no check of the 1x1 replay on real data. Turning the script into a test that is skipped without the traces was the other choice, and it can be taken up later as new work.

The case behind the rule: in `scripts/pipeline.py`, line 41 fixes the trace folder to `examples/input_trace`, line 45 lists a hardware description for `loas` only, and line 49 lists the two five-sample workloads. So a one-shot run on the 500-sample traces from the store, or on any benchmark other than `loas`, needs an edit of the Python file, and nothing in the repo records which settings produced a result.

```yaml
# examples/runs/loas_demo.yaml
bench: loas
arch: examples/arch/loas_inst16_node32kb.yaml
trace_root: examples/input_trace
layers: [V8, V9, R9, R16]
samples: {start: 0, count: 5}
grid: default
```

The keys above are a first proposal; the exact keys are fixed in the reconstruction row that adds the file.

## Rule 11: archx is installed, and only our own model stays in the repo

1. **11.1** archx is an installed package, pinned to `github.com/UnaryLab/archx` at commit `49449c4fc1a023dd8b9c81a41720e53c1b61ba76` (version 0.1.1). The pin is written in one place, the environment file, and the top `README.md` gives the install line. The copy in `zoo/archx/` leaves the repo.
2. **11.2** Our own energy model `snn_edp` moves from `zoo/archx/zoo/snn_edp/` to `zoo/snn_edp/` and is laid out with the folder names of rule 15, with the package kept under its own name in src/ (rule 15.32, decided 2026-12-09). What `VENDOR.md` records about the source of archx goes into its `README.md`.
3. **11.3** No script names a path to archx. Scripts write `import archx`; the `PYTHONPATH` and `sys.path` lines that point into `zoo/archx/` are removed; a check that archx was loaded from `zoo/archx/src` becomes a check of the installed version.
4. **11.4** Before the row is signed, a trial install on a clean environment shows that the installed package carries its table folders and builds its CACTI binary, and that the energy results match the reference results. If the trial fails, the row is not started and the finding comes back to you.
5. **11.5** Record files that name `zoo/archx` keep that text, as rule 8.4 requires.

The case behind the rule: `zoo/cache_dse/stokes_kit/phase_b.sbatch` line 28 sets `PYTHONPATH="$REPO:$REPO/src:$REPO/zoo/archx/zoo:$REPO/zoo/archx/src"`, and 25 scripts carry a path into `zoo/archx/`. The copy holds 5,089 tracked files, 4,280 of them in one table folder. `VENDOR.json` records no change to archx itself (`backend_source_changes: []`); the additions are one CACTI binary for Linux and the 246 files of `snn_edp`.

Checked on 2026-12-01: the pinned commit is publicly reachable on `UnaryLab/archx`. The name `litsilicon/archx` is not publicly visible. Two points for the trial in 11.4: archx looks for its CACTI binary inside its own package folder and runs `make` there when the binary is missing (`cacti_fn.py` lines 148 to 156), and the copy ships a prebuilt Rust core for Linux that an install has to build.

## Rule 12: technology tables are chosen by name

1. **12.1** Every energy table has a name. The names and their files are listed in one file, `zoo/snn_edp/tables.yaml`.
2. **12.2** A script chooses a table by name through one function of `snn_edp`. No script spells the path of a table.
3. **12.3** Each script keeps the table it uses today. The row changes how a table is found and never which table is used, and it is checked against the reference results.
4. **12.4** A table file exists once in the repo. Where two identical copies exist, the row keeps one, unless the second copy is a record file under rule 8.4.
5. **12.5** A run settings file of rule 10 may name the table with `tech: <name>`.

The case behind the rule: inside one task, `zoo/fig12_edp/energy_driver.py` line 11 takes `energy_table.json` (ASAP7, with 47 entries marked `pending-ASAP7-synthesis`), while `zoo/fig12_edp/delta/run_node.py` line 227 spells the path of `energy_table_nangate45.json`. 21 scripts spell a table path this way, and nothing lists which tables exist.

| Proposed name | File today | Technology | Used by |
| --- | --- | --- | --- |
| to be named in the row | `snn_edp/energy_table.json` | ASAP7, partly pending | the default of `snn_edp`, `fig12_edp/energy_driver.py` |
| `nangate45` | `snn_edp/characterization/energy_table_nangate45.json` | NanGate 45 nm | fig12 production runs, `cache_dse` |
| `asap7_1ghz` | `snn_edp/characterization/energy_table_asap7_1ghz.json` | ASAP7 at 1 GHz | `fig12_edp/stokes/asap7_reprice.py` |
| `dummy` | `snn_edp/characterization/energy_table_dummy.json` | placeholder numbers | the fig12 demo |
| `asap7_syn` | `fig1_energy_profiling/archx_config/energy_table_asap7_syn.json` | ASAP7 from Genus synthesis | fig1 |

Found while counting: `zoo/sparseloop_validation/inputs/energy_table_asap7_syn.json` is byte-identical to the fig1 table (190,940 bytes, same hash). It sits beside a `table_manifest.json`, so the row first checks whether it is a record of what that task ingested before applying 12.4.

## Rule 13: the reference results come from this cluster

1. **13.1** The reference results are produced on this cluster (login node `alogin2`), in one conda environment named `lays` built from `requirements.txt`. The exact package list of that environment is saved beside the reference.
2. **13.2** The reference is taken from the untouched head of `ISCA_artifact` (`7272bb2`), as a SLURM job, because the login node allows one core and the demo peaks at 14 GB. It is run twice, and it counts as the reference only when both runs agree exactly.
3. **13.3** Every reconstruction row is checked on the same machine in the same environment.
4. **13.4** The reference of the scheduler (solve the tracked layers again and compare with `examples/schedules/`) needs a Gurobi licence. It is added when the licence file is in place, and no row that touches the solving code of `src/lays/scheduler` starts before it exists.
5. **13.5** The licence file stays on the cluster. Its path is given through `GRB_LICENSE_FILE`; its content is never written into the repo, a job log or this document.

The case behind the rule: `make demo` writes `data/demo/loas/results.csv` for four layers, five samples and 48 cache configurations, and the script can compare it with a saved reference (`--verify-baseline .baseline/after`). Neither `.baseline/` nor `data/demo/` exists on this machine, and no project environment exists yet (only the conda base).

What needs the licence and what does not, checked on 2026-12-01: `make demo` does not, because its four schedules are tracked; the tests in `tests/` do not, because none of them solves (two of them assert that `gurobipy` is not even loaded). The scheduler's own solving and 19 scripts in `zoo/` do. The cluster offers no Gurobi module, so the solver comes from the `gurobipy` package in the environment.

## Rule 14: what figure tasks share lives in `zoo/common`

1. **14.1** Code that two or more tasks in `zoo/` use lives in `zoo/common/`.
2. **14.2** A task imports from `lays`, from `zoo/common`, from installed packages and from itself. It does not import another task. The energy model `zoo/snn_edp` of rule 11 is shared by design and may be imported by any task.
3. **14.3** Only a piece that two or more tasks really use moves. Everything else stays in its task. For a file that another task reads as data (a manifest, a hardware or mapping file), the row list says per file whether it moves to `zoo/common/`, moves to `examples/`, or stays and is named as an input in the reading task's `README.md`.
4. **14.4** Each move is a row of its own, because these scripts stand behind paper figures, and it is checked against the reference results.

**14.5** (added 2026-12-09). The hardware settings of the 500-sample campaign live in `examples/`. `zoo/wt500_fig3cfg/arch.yaml` becomes `examples/arch/campaign.yaml`, and the five files of `zoo/wt500_fig3cfg/mapspaces/` become `examples/node_mapspace/campaign/<arch>.yaml`. Every task, `wt500_fig3cfg` included, reads them from there, and no task reads another task's folder for its hardware. `zoo/wt500_fig3cfg/` stays a task in the shape of rule 15, and its `sweep_config.yaml` stays with it under `inputs/`, because no other task reads it. Record files keep the old paths, as rule 8.4 requires. The case: `zoo/roofline/fig12_roofline.py` lines 40 and 46, `zoo/cache_dse/stokes_kit/make_phase_a_manifest.py` lines 237 and 238, `zoo/eval_scaling/make_configs.py` line 29 and `zoo/fig1_energy_profiling/src/prepare_arch.py` line 13 each take `arch.yaml` or `mapspaces/` from `zoo/wt500_fig3cfg/`. The files in `examples/arch/` and `examples/node_mapspace/` today are other versions with different content, so nothing is merged. Found while checking: `zoo/fig12_edp/demo/run.py` lines 22 and 55 read `zoo/wt500_fig3cfg/outputs/manifest.json` and `zoo/wt500_fig3cfg/stokes/shards/shards.json`, and neither file is tracked (`.gitignore` lines 16 and 23).

The case behind the rule: `zoo/fig1_energy_profiling/src/count_case.py` line 17 imports `zoo.fig12_edp.nocsim.driver`, and line 108 puts `zoo/fig12_edp/counts` on the import path. So a change inside the figure 12 task can change figure 1 without notice, and no task can be read, run or removed alone.

| Task | Borrows | From |
| --- | --- | --- |
| `fig1_energy_profiling` | the NoC driver, the energy counts, the layer scope, the count scripts | `fig12_edp` |
| `fig1_energy_profiling` | the input checks in `gen_inputs.py` | `wt500_fig3cfg` |
| `cache_dse` | the stage-1 worker and the cache simulator binary | `fig12_edp` |
| `cache_dse` | `arch.yaml` and `mapspaces/loas.yaml` | `wt500_fig3cfg` |
| `fig12_edp` | the input manifest, the shard list and a digest file | `wt500_fig3cfg` |
| `eval_scaling` | `gen_inputs.py`, through a thin wrapper | `wt500_fig3cfg` |

Found while counting: `zoo/sparseloop_validation/inputs/runtime/` holds byte-identical copies of 14 files of `fig12_edp` (the count scripts and the NoC driver). The folder name suggests a frozen copy of what that task ran with; the row list checks that before anything in it is touched.

## Rule 15: every figure task has the same top level

1. **15.1** Every task folder in `zoo/` has the same top level and nothing else: `README.md`, `run.py`, `plot.py`, `inputs/`, `src/`, `jobs/<machine>/`, `results/` and `docs/`. A task leaves out a folder it has nothing to put in.
2. **15.2** `README.md` says what the figure shows, how to run it and where the results land. `run.py` is the one entry that makes the numbers. `plot.py` is the one entry that makes the figure from `results/`.
3. **15.3** Every other script of the task lives in `src/`, with its test beside it (rule 1). No helper script stays at the top level.
4. **15.4** Input files the task reads live in `inputs/`. Cluster job files live in `jobs/<machine>/`. Numbers, figure files and provenance records live in `results/`, and rules 7 and 8.4 still hold for them. Notes live in `docs/`.
5. **15.5** Each task is reshaped in rows of its own. `make demo` and `tests/` do not run zoo tasks, so a row is checked by importing every moved script and by running the task's own tests, and the row states what that check does not cover.

**15.6** (added 2026-12-09). A machine folder is a complete runner and moves whole into `jobs/<machine>/`: its job files, its scripts and its tests stay together and keep their layout inside. Code in a machine folder does not move to `src/`, also when another machine uses it. The case: in `zoo/fig12_edp/`, `delta/run_node.py` line 15 adds `../stokes` to the import path and imports `stage1_worker`, `full500` and `stage2` from it, and `deltaai/job.sh` line 59 runs `delta/node.sh`. The four folders `stokes/`, `delta/`, `deltaai/` and `run_ec2/` become `jobs/stokes/`, `jobs/delta/`, `jobs/deltaai/` and `jobs/ec2/`. `run_node.py` line 15 keeps working unchanged because the folders move together; lines that spell the full path, such as `job.sh` line 59 and `delta/native_build.py` line 12, get the new folder name.

**15.7** (added 2026-12-09). Figure 5 of the paper lives in `zoo/fig5_reuse_distance/`. `zoo/cache_dse/analysis/reuse_distance.py` becomes its `run.py`, `zoo/cache_dse/analysis/fig_reuse_pdf.py` becomes its `plot.py`, and the 130 CSV files of `zoo/cache_dse/analysis/data/` and the two figure files move to its `results/`. A `README.md` is written. The outdated `zoo/fig5_reuse_distance/docs/plan.md` leaves the new branch and stays on `ISCA_artifact`. `zoo/cache_dse/` no longer has an `analysis/` folder. The row is checked by running `plot.py` on the moved CSV files. The case: the paper's `fig/reuse-distance.pdf` is byte-identical to `zoo/cache_dse/analysis/fig_reuse_pdf.pdf`, while `zoo/fig5_reuse_distance/` holds only a plan stamped "NOT IMPLEMENTED" that proposes a different figure (one curve per architecture, where the built figure has one curve per VGG16 layer). In the plot script, line 25 (`DATA = HERE / "data"`) and lines 120 to 121 (where the figure is saved) change. Found while checking: `reuse_distance.py` handles one trace per call, and no tracked script records the loop that ran it over the 130 traces.

**15.8** (added 2026-12-09). `zoo/sensitivity/` stays as a planned task, because the work it plans (the paper's RQ5, sensitivity to layer size and sparsity) is going to be implemented. Until then it holds only `docs/`, with `plan.md` and the three mock files, and it is the one task without `README.md`, `run.py` and `plot.py`. Its code is written directly in the shape of rule 15. Implementing it is new work and is not a reconstruction row; it is implemented after the reconstruction is complete, on the reconstructed branch and with the final names (decided 2026-12-09). The case: `zoo/sensitivity/docs/plan.md` (972 lines) is stamped "AWAITING REVIEW, nothing implemented" and lists the code to write (`gen_synth_inputs.py`, `build_corpus.py`, `mattson.py`, `aggregate.py`, `plot.py`) and nine open questions, Q4 to Q12. `docs/sensitivity_mock.py` draws invented curves and is a sketch of the figure, not a result. Found while checking: line 587 of the plan says no reuse-distance tool exists, which is no longer true since `zoo/cache_dse/analysis/reuse_distance.py` (rule 15.7).

**15.9** (added 2026-12-09). A result folder that sits inside a machine folder moves to the task's `results/`, not to `jobs/<machine>/`. In `zoo/fig12_edp/`, `stokes/results_asap7_20261116/` and `stokes/full500_rows_fetch_20261116/` become `results/results_asap7_20261116/` and `results/full500_rows_fetch_20261116/`, while the rest of `stokes/` becomes `jobs/stokes/` (rule 15.6). Four lines change: the two writers, `stokes/asap7_reprice.py` line 26 and `stokes/table_power_area.py` line 163, and the two readers, `zoo/roofline/fig_spad_cache_bars.py` line 35 and `zoo/cache_dse/fig_perlayer_v0_vs_spad.py` line 35. The readers are checked by running them again and comparing the figure, since they only read CSV files and draw.

**15.10** (added 2026-12-09). A task makes one figure. A folder whose scripts make several figures is split into one task per figure, as rule 15.7 does for Figure 5, and code those tasks share goes to `zoo/common/` (rule 14). A task that draws no figure has no `plot.py`. A script that is the only one of its kind in its task is renamed: `zoo/demo_l2pf/compare_l2pf.py` becomes `run.py`. The case: `zoo/roofline/` makes two paper figures. `fig_roofline_cacheA.py` draws `fig/roofline_spad_cache.pdf` and `fig_spad_cache_bars.py` draws `fig/eval_spad_cache.pdf`, and both import `fig12_roofline.py` (line 25 and line 30). It becomes two tasks, and `fig12_roofline.py` goes to `zoo/common/`. Not decided here: the names of the new tasks, and what happens to a plotting script whose figure is not in the paper.

**15.11** (added 2026-12-09). Figure 1 has one plotting script, and it draws the paper's figure. In `zoo/fig1_energy_profiling/`, `src/plot_energy_3bench.py` becomes `plot.py`. The three older versions (`src/plot_energy.py`, `src/fig1_redo.py`, `src/plot_energy_spikinglm.py`) leave the new branch and stay on `ISCA_artifact`. The SpikingLM panel is taken out of the script, because the paper's Figure 1 shows only ResNet19 and VGG16: the `spikinglm` entries of `PANEL_DEFS` (line 25), `SUFFIX` (line 30) and `CAPTION_PHRASES` (line 33) go, the default of `--panels` (line 52) becomes `resnet19 vgg16`, and the three-panel sizes (lines 72, 99 and 103) go with them. This changes what the script does, so it is a row of its own, separate from the move. Its check: drawn from the same two number files, the figure made by the old script with `--panels resnet19 vgg16` and the figure made by the new script with no argument carry the same labels and the same bar heights. `README.md` line 37, which still names `plot_energy.py`, is corrected. SpikingLM stays a benchmark everywhere else (the paper's evaluation and `tab:power-area` use it). The six other SpikingLM files of this task are covered by 15.12.

**15.12** (added 2026-12-09). The six files of `zoo/fig1_energy_profiling/` that only fed the SpikingLM panel leave the new branch and stay on `ISCA_artifact`: `src/spikinglm_ext.py`, `src/spikinglm_collect.py`, `archx_config/stage_ab_spikinglm.py`, `stokes/fig1_counts_spikinglm.sbatch`, `stokes/fig1_ideal_spikinglm.sbatch` and `stokes/fig1_stage_ab_spikinglm.sbatch`. The case: their only product is `outputs/spikinglm_fig1_numbers.csv`, which only the removed panel read; no script imports them and no test touches them. With `spikinglm_ext.py` two links to other tasks go (its lines 27 and 28 import from `zoo/wt500_fig3cfg` and `zoo/fig12_edp/demo/all_bench`). The comment in `src/resnet19_collect.py` line 3, which points to `spikinglm_collect.py`, is reworded in the same row. The row is checked by the task's own tests and by importing every remaining script of the task.

**15.13** (added 2026-12-09). The two studies in `zoo/eval_scaling/` become two tasks and both are kept: the scheduler-only study (`sched_scaling/`, the source of the paper's `fig/eval_scaling.pdf`) and the simulation study (the top-level scripts, the only one with the cache series). Code that both use goes to `zoo/common/`: `make_configs.py` and `wt_gen_inputs_snapshot.py`. The case: `sched_scaling/gen_inputs.py` line 16 imports `wt_gen_inputs_snapshot.py` from the top level, and `sched_scaling/make_configs.py` line 54 reads files the top-level `make_configs.py` writes. No longer on hold: rule 15.14 decided that the redesign is done after the reconstruction, so the two tasks are reconstructed as they are. The redesign has its own tab ("Scalability evaluation: redesign plan").

**15.14** (added 2026-12-09). The redesign of the scalability evaluation is done after the reconstruction, on the reconstructed branch, as rule 15.8 does for `zoo/sensitivity/`. It is new work and adds no reconstruction row. This lifts the hold in 15.13: the two existing studies are reconstructed as they are, under the names of the chosen option, `zoo/eval_scaling/` (the scheduler-only study behind the paper's figure) and `zoo/eval_scaling_sim/` (the simulation study). What is agreed about the redesign so far is kept in the tab "Scalability evaluation: redesign plan": experiment A as the user specified it, and the check of that design against the published comparisons. My reading of the user's sentence "Do the design after the code reconfiguration" is that both the remaining design decisions and the implementation wait.

**15.15** (added 2026-12-09). The per-layer comparison of scratchpad and cache becomes a task of its own, `zoo/sensitivity_perlayer/`. `zoo/cache_dse/fig_perlayer_v0_vs_spad.py` becomes its `plot.py`, and `zoo/cache_dse/results/fig_perlayer_v0_vs_spad.pdf`, `.png` and `.caption.md` move to its `results/`. A `README.md` is written. The task has no `run.py`: it reads the results of `zoo/fig12_edp/` (its line 35, which gets the path that rule 15.9 gives those results). The row is checked by running `plot.py` and comparing the numbers it prints with the caption file (for VGG16, 5.24 ms for the scratchpad against 3.70 ms for cache A). The case: the figure is not in the paper and is not an older version of another figure; it shows how latency changes from layer to layer on VGG16 (12 layers) and SpikingLM (48 layers), which the user places with the sensitivity question, and the planned study in `zoo/sensitivity/` needs per-layer performance for its first graph. The name puts it beside `zoo/sensitivity/`, which stays as rule 15.8 says. Found while checking: the caption file says the numbers are at a 500 MHz clock, while the paper says all designs run at 1 GHz; which one the data uses has not been checked. Also settled without a question: `zoo/cache_dse/stokes_kit/plot.py`, which draws the older ten-bar form of the cache study figure, moves with its machine folder (rule 15.6).

**15.16** (added 2026-12-09). A task that carries its own archx model keeps it whole in `archx_config/`, a ninth name allowed beside the eight of rule 15.1. The folder keeps its name and its layout inside, as a machine folder does under rule 15.6. The case: `zoo/fig1_energy_profiling/archx_config/` (402 files) holds 12 scripts, the energy table they build (`energy_table_asap7_syn.json`, `hardware.json`, `table_manifest.json`), the synthesis reports (`asap7_genus/`, 336 files), the CACTI reports (`memory/`, 35 files) and a local CACTI runner (`fn_cacti_runtime/`, `runtime/`). The scripts find each other by sitting together (`count.py` line 7 is `from model import *`; `stage_ab_resnet19.py` lines 19 to 23 add the folder to the import path and import `count` and `price`). The table names the folder inside itself (lines such as `"source_report": "archx_config/memory/psum_fixed/...cacti_fn.rpt"`), and rule 12.3 forbids changing a table. The layout matches the archx model `snn_edp` (`model.py`, `performance.py`, `hardware.json` and a table side by side). Unchanged by this rule: the eight lines in five files of `src/` that read the folder (`collect_energy.py` line 28, `collect_whole_run_bounds.py` line 34, `resnet19_collect.py` line 36, `test_archx_stages.py` lines 10 and 14, `test_price_bank.py` lines 7, 14 and 19). Changed only by rule 11: `model.py` lines 10 to 14, `build_table.py` line 10 and `build_memory_bank.py` line 13. `stage_ab_spikinglm.py` leaves, as rule 15.12 says.

**15.17** (added 2026-12-09). In `zoo/fig12_edp/`, the driver `demo/run.py` becomes the task's `run.py`, and `energy_driver.py`, `demo/test_run.py`, `demo/test_energy_driver.py` and `demo/test_cache_configs.py` go to `src/`. The name `demo` leaves the task, since it has nothing to do with `make demo`. The case: `demo/` (193 files) is three things: the driver that runs one case through the scratchpad and both caches and prices it (290 lines, with a `--smoke` mode), the one-sample run over all eight networks in `demo/all_bench/` (177 files), and an early dry run with placeholder prices in `demo/layer8_dummy/` (11 files); the last two are placed by rules of their own. Lines known to change: `demo/run.py` lines 18 to 21 (the repo root, the import path and the import of `energy_driver`) and line 235 (the default output folder); `demo/all_bench/common.py` lines 13 and 16 (it loads the driver from its parent folder); `demo/test_energy_driver.py` line 4; `run_ec2/config.py` line 66 (it lists `demo` as a protected folder); and the places that add `zoo/fig12_edp` to the import path to reach `energy_driver` (`run_ec2/config.py` line 104, `stokes/full500.py` line 449). `stokes/test_stage1_worker.py` line 76 checks that the Stokes runner never imports `demo.run`; that check gets the new module name. The row is checked by the task's own tests. To state in the task's `README.md`: the paper's numbers come from the 500-sample run in the Stokes folder, which does not use this driver, so `run.py` reproduces single cases and not the campaign. Record files that name `zoo/fig12_edp/demo/` keep that text (rule 8.4).

**15.18** (added 2026-12-09). In `zoo/fig12_edp/`, the code of `demo/all_bench/` moves to `src/all_bench/` and stays together, and the layer-8 dry run leaves the reconstruction branch and stays on `ISCA_artifact`.

- **The code.** `common.py`, `layer_scope.py`, `report.py`, `run.py`, `plot.py`, `receipt_fixture.py`, `launch.sh`, `README.md`, `test_all_bench.py` and `test_layer_scope.py`. They keep one folder because they import each other by bare name and one of them is also called `run.py`. The code is live: `stokes/stage2.py` lines 125 to 127 import `layer_scope` and `report` from it, and the driver imports `layer_scope` (lines 69, 127, 208 and 251). Lines that change with the move: those four, `stokes/stage1_worker.py` lines 92 and 160, `stokes/stage2.py` line 125, `demo/test_run.py` line 49. I stated this placement beside the question and the user did not object; it was not asked as a question of its own.
- **The dry run that leaves, 181 files and about 18 MB.** `demo/layer8_dummy/` (11 files), `demo/all_bench/cases/` (165 files, all for `layer_08_core_features_27` of VGG16), `demo/all_bench/results.csv` and `results.lock` (15 rows, sample 0), and `figures/layer8_dummy_edp.pdf`, `.png` and `.caption.txt`. `figures/` then has nothing left and disappears.
- **The case.** All 15 rows carry the hash of the dummy energy table, and the caption begins "DUMMY placeholder pending ASAP7 synthesis". The figure is not in the paper, the real ASAP7 results exist in `results_asap7_20261116/`, and no test reads the dry-run data (the tests of `all_bench/` build their inputs in a temporary folder). The new branch therefore carries no result priced with placeholder numbers.
- **Records.** The test inputs of `snn_edp` name `demo/all_bench/cases/` as their source and hold their own copies; they keep their text (rule 8.4).

**15.19** (added 2026-12-09). A PDF of a published paper that a task's notes refer to lives in that task's `docs/papers/`, with a manifest beside it that gives its link, SHA-256 and the sections or figures used. `zoo/fig12_edp/ref/gustavsnn_hpca26.pdf` (2.7 MB) becomes `zoo/fig12_edp/docs/papers/gustavsnn_hpca26.pdf`, and a manifest entry is written for it; `ref/` disappears. `zoo/sparseloop_validation/vendor/papers/loas.pdf` (1.8 MB) and `vendor/papers/manifest.json` become `zoo/sparseloop_validation/docs/papers/loas.pdf` and `docs/papers/manifest.json`. One line changes: `zoo/fig12_edp/docs/gustavsnn_energy.md` line 114 gets the new path. No script reads either PDF. Also recorded: `zoo/fig12_edp/counts/` (24 files) and `zoo/fig12_edp/nocsim/` (8 files) are code packages of the task that the driver imports, so under rule 15.3 they become `src/counts/` and `src/nocsim/` and keep their layout; I stated this beside the question and the user did not object. A point the user may want to weigh before the repo is released as an artifact: the two PDFs are other groups' published papers, and the branch redistributes them.

**15.20** (added 2026-12-09). The task `zoo/sparseloop_validation/` leaves the reconstruction branch whole: 616 tracked files, 11 MB. The user's words: "remove sparseloop\_validation right now. I do not need it currently." It stays on `ISCA_artifact`, so it can be brought back. Checked: no tracked file outside the folder names it, and the paper does not use it (Sparseloop appears only in the discussion as related work). What this settles: the part of rule 15.19 about `vendor/papers/loas.pdf` no longer applies; the question about the rest of `vendor/` (two pointers to other git repos with no `.gitmodules` file) is closed without an answer; and the copy of the Figure 1 energy table in `zoo/sparseloop_validation/inputs/` leaves with the task, so rule 12.4 has nothing to decide there. My reading of "right now": the task is taken out of the plan now. Nothing was deleted on disk or in git, because the reference run of rule 13.2 is taken from the untouched head of `ISCA_artifact` and no file changes before the row list is signed.

**15.21** (added 2026-12-09). The campaign schedules of `zoo/wt500_fig3cfg/` are tracked unpacked in the task's `results/`: `results/manifest.json`, `results/schedules/` (749 schedules) and `results/workloads/`, 4.6 MB in all. The packed file `release/s2_schedules.tar.gz` (152 KB), its checksum file and `release/` leave; what `release/README.md` says about the origin (packed on DeltaAI at repo commit `b1dc999` on 2026-11-11) goes into the task's `README.md`. The case: the schedules need the Gurobi licence and the full sweep to make again, and today a reader has to unpack them by hand into the untracked `zoo/wt500_fig3cfg/outputs/`, which four lines of `zoo/fig12_edp/` then read: `demo/run.py` line 22, `counts/prosperity_counts.py` line 102, `counts/validate_prosperity.py` line 29 and `stokes/test_stage1_worker.py` line 49. Those four lines change from `outputs/` to `results/`, and so does the default in `gen_inputs.py` line 54. The row is checked with the manifest itself: it carries a SHA-256 for each schedule, and all 749 must match after unpacking. Found while answering the user: the schedules are not for Figure 3. `zoo/fig3_design_space/` names the campaign nowhere and has its own inputs; the name `wt500_fig3cfg` records that the campaign's hardware file was derived from Figure 3's (4 processing elements per node in place of 32, 32,768 B and 2,097,152 B of weight memory). Code in `fig12_edp`, `fig1_energy_profiling`, `eval_scaling`, `cache_dse`, `roofline` and `sensitivity` names the task. Whether the task is renamed is a question of its own.

**15.22** (added 2026-12-09). `zoo/wt500_fig3cfg/` is renamed `zoo/wt500_campaign/` on the reconstruction branch. The half `fig3cfg` misled: it only records that the campaign's hardware file was derived from Figure 3's, and that fact stays in the table of differences in the task's `README.md`. The half `wt500` is kept so that a search still leads from `tests/test_wt500_*.py`, the five plans in `docs/plans/` and the old records to the folder. Counted on 2026-12-09: 29 lines in 20 code files outside the task change (six other tasks and three files of `tests/`), and the task's own files that spell their path change with them (86 lines in 19 files name the task, records among them). About 45 record files elsewhere keep the old name (rule 8.4), and the task's `README.md` states the old name once so they stay traceable. The rename is done in the same row as the move of rule 15.21. It is checked by a search that finds the old name only in record files, by importing every changed script, and by the three tests.

**15.23** (added 2026-12-09). `zoo/fig12_edp/milestones/` leaves the reconstruction branch and stays on `ISCA_artifact`: 8 files, about 46 KB (`watch.py`, `launch.sh`, `collect.py`, `plot.py`, `config.json`, `test_collect.py`, `test_watch.py`, `README.md`). The case: it is a watcher that ran during the 500-sample campaign, asked three clusters over SSH every ten minutes which samples were complete, copied the first 100 and drew three overview figures. No script outside the folder names it, none of its outputs are tracked, its figures are not in the paper, and it runs only with open SSH connections from one account to the three clusters. `config.json` holds personal account names, SSH socket paths and absolute paths, which should not travel into a released branch.

**15.24** (added 2026-12-09). The two roofline figures of the paper belong to two different tasks (user, restating rule 15.10), and the old three-panel figure is cut out of the shared file `fig12_roofline.py`, in a row of its own, with a holding copy kept until the cut is verified. The user's words: "option 2. You can store the result csv/old code in somewhere else, and after the verification, we then remove it."

- **What is cut.** In `zoo/roofline/fig12_roofline.py`: the function `plot` (lines 623 to 719), its call (line 918), the two helpers only it uses (`_workload_label`, lines 573 to 576, and `_rate_label`, lines 599 to 604), and the lines of the provenance text that name the old figure files (lines 872 to 873, with the sentence around line 864 if it only describes that figure). What stays: reading the raw rows into `extract.csv`, loading, aggregating, the roofs and their check, `roofline.csv` and the provenance file. The two paper scripts use only `load_extract`, `aggregate`, `_ci`, `_roof_config`, `validate_roofs`, `ARCHES` and three defaults, none of which is cut.
- **The holding copy.** My proposal for "somewhere else": a folder `zoo/common/pending_removal/` on the reconstruction branch, holding the file exactly as it is at `7272bb2` and, once they can be made, the `extract.csv` and `roofline.csv` it writes. Nothing imports from that folder.
- **The verification.** On the same raw rows, the old file and the cut file must write identical `extract.csv` and `roofline.csv`, and the two paper scripts must draw identical figures from both. This cannot be done on this cluster today: `outputs/` is git-ignored and absent here, and the raw rows are on another cluster, outside the repo (lines 41 to 44). Until the raw rows or an existing `outputs/extract.csv` are available here, the row is checked only by importing the cut file and the two paper scripts.
- **The removal.** After the verification passes and the user confirms, a last row deletes `zoo/common/pending_removal/`.
- **Found while checking.** The file has no tests. `zoo/roofline/docs/fig12_provenance.md` is written by this file and names the old figure files; as a record it keeps its text (rule 8.4).

**15.25** (added 2026-12-09). After `zoo/roofline/` is split, each of the two tasks builds its own copy of the summary file: each gets a small `run.py` that calls the shared code in `zoo/common/fig12_roofline.py` and writes `results/extract.csv`, and its `plot.py` reads that file from its own `results/`. The two tasks share code through `zoo/common/` and share no data. The case: today both scripts read one file from one folder (`fig_roofline_cacheA.py` lines 28 and 54, `fig_spad_cache_bars.py` lines 33 and 106, both `OUT = HERE / "outputs"` and `OUT / "extract.csv"`). Lines that change: lines 28 and 33 (`outputs` becomes `results`). What is new: the two `run.py` files, a few lines each, which pass their task's `results/` as `--output-dir` and a file in it as `--provenance` (rule 15.4 puts provenance records in `results/`); they are the only new code of these rows. Known cost, accepted by the user's choice: the same summary exists twice, and each task needs the raw campaign rows to run. Stated without a question: `zoo/roofline/docs/plan.md` and the three `roofline_mock` files go to the `docs/` of the roofline task, and the existing `docs/fig12_provenance.md` goes there as a record.

**15.26** (added 2026-12-09). The two tasks that `zoo/roofline/` becomes are named after the paper's labels: `zoo/eval_roofline/` (label `fig:eval-roofline`; its `plot.py` is today's `fig_roofline_cacheA.py`) and `zoo/eval_spad_cache/` (label `fig:eval-spad-cache`; its `plot.py` is today's `fig_spad_cache_bars.py`). They sit beside `zoo/eval_scaling/` and `zoo/eval_scaling_sim/`, and a label does not change when figures are added or reordered. `zoo/roofline/` no longer exists on the reconstruction branch. Noted: `zoo/fig12_edp/` is the campaign that produces the results, not the task that draws the paper's EDP figure; by a count of the labels in the paper source that figure is the one `zoo/eval_spad_cache/` draws.

**15.27** (added 2026-12-09). A job folder written for no particular machine is named after its scheduler: `zoo/wt500_fig3cfg/slurm/` (7 files, a complete runner whose `README.md` says it has no DeltaAI or Stokes path baked in, tested by `tests/test_wt500_slurm_harness.py`) becomes `jobs/slurm/` of the campaign task and moves whole, as rule 15.6 does for machine folders. Rule 15.4 is read with this addition: a runner that works on any Slurm cluster is named `slurm`. Only the lines that spell the full path change, in the test and in the `README.md`. Placed without a question, because the files name their cluster in their own paths, and stated to the user: `zoo/fig2_hw_n_sweep/slurm/` (7 files; `run_array.sbatch` lines 7 to 13 use Stokes paths) becomes `zoo/fig2_hw_n_sweep/jobs/stokes/`; `zoo/eval_scaling/run_array.sbatch` (line 19, a Stokes path) becomes `zoo/eval_scaling_sim/jobs/stokes/run_array.sbatch`; `zoo/eval_scaling/run_parallel.sh` (line 9, a Delta default) becomes `zoo/eval_scaling_sim/jobs/delta/run_parallel.sh`; `zoo/fig12_edp/counts/run_counts.sbatch` (lines 3, 12 and 19, Delta) becomes `zoo/fig12_edp/jobs/delta/run_counts.sbatch`. Checked: the `slurm/` folders of Figure 2 and of the campaign share six file names but every file differs (`harness.py` is 177 lines in one and 661 in the other), so they are two runners and stay separate.

**15.28** (added 2026-12-09). In `zoo/fig2_hw_n_sweep/`, the seven Gill Sans MT font files leave the reconstruction branch and stay on `ISCA_artifact`: `GIL_____.TTF`, `GILB____.TTF`, `GILI____.TTF`, `GILBI___.TTF`, `GILC____.TTF`, `GILLUBCD.TTF` and `GILSANUB.TTF`, 482 KB together. `DIGITS.ttf` (749 KB) becomes `inputs/DIGITS.ttf` and `make_digit_font.py` goes to `src/`; two lines change, `plot.py` line 62 and `make_digit_font.py` line 15. The task's `README.md` says that the paper's look needs Gill Sans MT installed on the machine. The case: the seven files carry the notice "Digitized data copyright The Monotype Corporation 1991-1995. All rights reserved", and no script reads them: `plot.py` line 54 only asks for the family name `"Gill Sans MT"`. `DIGITS.ttf` is read (`plot.py` lines 62 to 65) and is derived from DejaVu Sans, which has an open licence. The other plotting scripts fall back from Gill Sans to Lato, Source Sans Pro and DejaVu Sans. A limit told to the user: the seven files remain in the git history, so this rule alone does not clean a repo that is made public.

**15.29** (added 2026-12-09). The task `zoo/set_utilization/` leaves the reconstruction branch whole and stays on `ISCA_artifact`: `compute.py`, `ways_sweep.py`, `RESULTS.md` (80 KB) and `WAYS_COVERAGE_16B.md`, `_32B.md` and `_64B.md`. The case: it is a study of the cache layout with no figure, nothing in the paper cites its results, and both scripts read their layer shapes from a folder outside the repo (`compute.py` line 10, a sibling folder of the repo; `ways_sweep.py` line 17, an absolute home path on Stokes), so neither runs from a plain clone. Notes elsewhere that mention the task (`zoo/cache_dse/docs/plan.md` line 506 and a plan in `docs/plans/`) keep their text.

**15.30** (added 2026-12-09). The task `zoo/concat_vs_khkw/` leaves the reconstruction branch whole and stays on `ISCA_artifact`: `run.py`, six `config_*.json` files, `COMPARISON.md`, `results.csv` and `provenance.json`. The case: it is a study from 2026-11-04 comparing the cache layouts `cin_khkw_concat` and `khkw_split` over 120 simulations, committed together with the set-utilization study of rule 15.29. `run.py` line 23 reads its input from `.baseline/wcache/streams`, which is not tracked and not on this cluster, and `COMPARISON.md` says those streams are in an older format that needs the flag `--allow-v1-cout`. The paper does not cite it. What it records, and what a reader finds on `ISCA_artifact`: why `examples/cache/base.json` uses `khkw_split`. The two `.gitignore` lines that re-include its JSON files (line 59) go with it. Also closed on this date without a question: paths that point outside the repo are covered by rule 8.1; counted for the tasks that remain, 86 lines in 39 code files of `zoo/` carry such a path, and they are handled by the rows of rule 8. `zoo/demo_l2pf/` stays (rule 15.10).

**15.31** (added 2026-12-09). When a task's numbers are made in several steps and no script drives them, the steps go to `src/` under their own names and a short new `run.py` calls them in the order the task already documents. The `run.py` holds no logic of its own. It applies to every task whose numbers need more than one step. The case: Figure 3 is made by `enumerate.py` (writes `outputs/schedules.csv`), `run_baselines.py` (writes `outputs/baselines.json`) and `check_consistency.py` (a check), and the order is written only in `zoo/fig3_design_space/plot.py` lines 229 to 231. Figure 1 is the same kind of case with four steps listed in its `README.md` (count, price, collect, plot). The new file is new code, as the two `run.py` files of rule 15.25 are; the row is checked by comparing the commands in `run.py` with the documented ones, and, where the reference run of rule 13 covers the task, by its results.

**15.32** (added 2026-12-09; decided against my recommendation). `zoo/snn_edp/` is reshaped to the eight names of rule 15.1 and does not keep the layout it has as `zoo/archx/zoo/snn_edp/`. The user added: "The previous code and the data can be moved to the archive." What "the archive" is, and which code and data that sentence covers, is not settled yet; the tree below is my proposal and is not agreed.

- **Facts.** The folder is a Python package: 17 lines in 7 files outside it import `snn_edp.model`, `snn_edp.run`, `snn_edp.pricing` or `snn_edp.verify`, and its own files import each other with `from .model import *`. `zoo/fig1_energy_profiling/archx_config/` has files of its own named `model.py` and `performance.py`, so the package's modules cannot lie loose in a `src/` that shares an import path with them.
- **Proposed tree.** `README.md`; `src/snn_edp/` holding the package under its own name (`__init__.py`, `model.py`, `run.py`, `pricing.py`, `verify.py`, `performance.py`, `example.py`, `designs/`, `interfaces/`, `runtime/` and the six tests); `inputs/` holding what the code reads (`hardware.json`, `energy_table.json`, `characterization/`, `fixtures/`, the JSON files of `provenance/`); `results/` holding what it writes or checks against (`validation.json`, `reference_t84_results.csv`); `docs/` holding `CONFIGURATION.md`, `WORKED_EXAMPLE.md`, `docs/manual_check_map.md` and the notes of `provenance/`. With the package under its own name in `src/`, the 17 import lines stay as they are and only the import path that leads to them changes.
- **Code that changes.** About 16 lines inside the package build a path from the package folder to its data (`model.py` lines 76 and 148 to 151, `performance.py` line 42, `pricing.py` line 20, `run.py` line 72, `example.py` lines 14 to 15, `verify.py` lines 23, 43, 60, 76, 77, 80, 85, 88 and 112). Two files outside use the package folder to find data: `zoo/fig12_edp/delta/run_node.py` lines 35 to 65 and `zoo/fig12_edp/stokes/stage1_worker.py` lines 166 to 167. `script.sh` and `README.md` lines 80 to 161 spell commands and paths.
- **A consequence to know.** The model puts the hash of its own files into the fingerprint of every count (`model.py` lines 148 to 151 for eight files, `pricing.py` line 29 and `__init__.py` for two). Any edit to those files changes every fingerprint, so counts and receipts saved before the change no longer validate against the new code; the energy values themselves must still match. This already follows from rule 11.3, which edits `__init__.py`.
- **The check.** The package's six tests, `python -m snn_edp.verify`, and the reference run of rule 13 for the energy values.

**15.33** (added 2026-12-09). "The archive" is the old branch `ISCA_artifact`, fixed with a git tag on its commit `7272bb2`. "Moved to the archive" means the same as "leaves the reconstruction branch" in rules 15.7 to 15.30: the files stay readable there and are not copied anywhere. The tag makes the archive permanent if the branch is ever changed. The tag name is not decided; my example was `archive-2026-12`. The tag is a git write, so it is created only when the user asks, with the first row. The task `README.md` files that mention something that left name the tag, so a reader knows where to look.

**15.34** (added 2026-12-09). Which files of the energy model go to the archive is decided by use, and the use is measured. All checks are run once with a recorder that logs every file opened: the model's six tests, the tests in `characterization/`, `python -m snn_edp.verify`, the tests of `zoo/fig12_edp/` and of Figure 1, and the reference run of rule 13. A file that was opened stays; a file of the model that was never opened goes to the archive (rule 15.33). The resulting list comes back to the user before the row is signed, and nothing leaves without the user's yes. The recorder is a few lines kept outside the repo. The case: the model has 246 files, and reading the code cannot give the list, because file names are built while the code runs. `characterization/nangate45_memory/` (56 files), `characterization/asap7_500mhz/` (43 files) and `characterization/rtl_tops/` (36 files) look older than the paper's ASAP7 at 1 GHz, yet `characterization/build_nangate45.py` line 157 reads `nangate45_memory/memory_prices.json` and `zoo/fig12_edp/stokes/full500.py` line 428 prices the campaign with the NanGate45 table before it is repriced. A limit of the method: a file used only by a path that no check exercises would be listed as unused, which is why the list is reviewed by the user and not applied automatically.

The case behind it: the same job has a different name from task to task. `zoo/fig2_hw_n_sweep/` keeps `run.py`, `plot.py` and four helper scripts at its top level, results in `outputs/` and job files in `slurm/`. `zoo/fig1_energy_profiling/` keeps its scripts in `src/` and its job files in `stokes/`. `zoo/cache_dse/` uses `analysis/`, `results/` and `stokes_kit/`. Only 4 of the 14 tasks have a `README.md`.

The target for `zoo/fig2_hw_n_sweep/`:

```
zoo/fig2_hw_n_sweep/
  README.md  run.py  plot.py
  inputs/       arch files and schedules, as today
  src/          gen_inputs.py  check_replay.py  record_provenance.py  make_digit_font.py
  jobs/stokes/  today slurm/
  results/      results.csv  summary.csv  the two figure files  provenance.json   (today outputs/ and the top level)
  docs/         T1_perf_report.md
```

The cost that was accepted with this choice: files name each other by position, so imports and paths change in every task. In `fig2_hw_n_sweep`, `run.py` line 15 is `from gen_inputs import (` and changes when `gen_inputs.py` moves into `src/`; `slurm/run_array.sbatch` line 14 names `outputs/slurm/cases`. In `fig12_edp`, 40 Python files outside the machine folders (`counts/`, `demo/`, `nocsim/`, `milestones/` and `energy_driver.py`) move under `src/`.

Not decided by this rule, and set later:

- Which script becomes `run.py` in a task whose main script has another name today, for example `src/run_task.py` in `fig1_energy_profiling`. This is set per task in the file-level plan.
- Where the eight font files at the top of `fig2_hw_n_sweep/` go. `fig3_design_space/plot.py` line 34 reads them from that folder.
- Which files of zoo/fig12\_edp/figures/ and zoo/fig12\_edp/demo/ count as results; this is set per file in the file-level plan.

## Rule 16: a folder in examples/ is named after what it holds

1. **16.1** `examples/cache/` holds cache configurations: `base.json`, `khkw_sweep.json` and `khkw_grid.json` (rule 10.6).
2. **16.2** `examples/cachesim/` is renamed `examples/weight_trace/`. It holds the five slices of real weight traces, `manifest.json`, `to_stream.py` and its `README.md`. The slices stay in `examples/` although only tests read them today, so that a small input exists for running the cache simulator alone; this is a stated exception to rule 1.5.
3. **16.3** The lines that name the folder change in the same row: 14 lines in four shell tests of `src/lays/cachesim/native/tests/` (`cout_golden.sh`, `run_cli.sh`, `sweep_cli.sh`, `v1_pipe.sh`), `tests/test_stream_writer.py` line 21 and `README.md` line 24. The row is checked by those tests, since they read the files.

The case behind it: the two folders have nearly the same name and hold different kinds of things, settings in one and trace slices in the other. Every other folder of `examples/` is named after what it holds (`arch/`, `schedules/`, `workloads/`, `input_trace/`); `cachesim/` is the only one named after a module. `src/lays/cachesim/native/tests/run_cli.sh` lines 14 and 15 run `examples/cachesim/to_stream.py` on `examples/cachesim/loas_vgg16_layer01_v2.json`.
