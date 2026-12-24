# neuro_cache: the staged plan (Part 2) and a record of Part 1

Written 2026-12-10 by Claude, the manager of the reconstruction, from the sources of section 1.2. Writing this file applied nothing to the repository. "I" and "my" in this file mean the writer. Paths outside the repository are written with `<account>` in place of the account name.

## 1. What this file is

This file writes down the work that was split off from the reconstruction of the `neuro_cache` repository because it would change a result in the paper, or because it could not be applied yet. It also keeps a record of the part that is applied on this branch. It is written so that someone who opens the repository on a new branch months from now can continue without the chat history.

The owner split the planned work in two.

- **Part 1** is applied on the branch `ISCA_artifact`. It moves, renames and tidies code and must not change any result in the paper.
- **Part 2** is staged. It holds everything that would change a result and everything that could not be applied yet. The owner's words: "Stage the other plan, write it back into a document (markdown file). I will later be done on a different branch."

Section 2 records Part 1. Section 3 is Part 2, one subsection per staged item. Section 4 lists the decisions that wait for the owner. Section 5 says how to resume. Section 6 lists the places where the sources disagree with each other.

### 1.1 Short names used in this file

| Name | Meaning |
|---|---|
| `lays` | The Python package of the repository, in `src/lays`. It holds four modules: the scheduler, the tracer, `nocsim` and `cachesim`. |
| scheduler | The module that searches a schedule for one layer with the Gurobi solver. |
| tracer | The module that replays a schedule on recorded input spikes and writes the weight accesses. It was named `weight_trace_gen` before Part 1. |
| NoC | Network on chip: the mesh of links and routers between the nodes of the accelerator. |
| `nocsim` | The NoC simulator of the repository. It times the scratchpad design. |
| `cachesim` | The weight-cache simulator of the repository. Its engine is C++ in `src/lays/cachesim/native/`. It times the cache designs. |
| node | One accelerator instance on the mesh. The evaluation hardware has 16 nodes on a 4 by 4 mesh. |
| scratchpad design | The design without a cache: each node has a local weight buffer, and one shared global buffer pushes whole weight tiles to the nodes over the mesh. |
| global buffer | The shared weight buffer of the scratchpad design. In `nocsim` it sits at a port one step outside the mesh grid. |
| L1, L2 | In the cache designs, L1 is the private weight cache of a node and L2 is the one shared weight cache. |
| cache A, cache B | The two cache designs of the evaluation. Both have a 16 KiB L1 per node and a 512 KiB L2. Cache A uses next-access and distance-aware prefetch with prefetch-aware replacement; cache B uses next-line prefetch and LRU. |
| DRAM | The off-chip memory behind the global buffer or the L2. |
| miss register | A register that holds one miss in flight until its fill arrives. The literature calls it an MSHR. |
| gem5, ZSim | Two open-source architecture simulators. The NoC plan takes its structure from gem5. Five of the surveyed papers are built on ZSim. |
| CACTI | A tool that estimates the delay, energy and area of a memory. |
| hop | One link of the mesh on the route of a message. |
| flit, packet | A flit is what one link carries in one cycle, 8 bytes in `nocsim`. A packet is 4 flits, 32 bytes. |
| `zoo/` | The folder of figure tasks. One task makes the numbers and the plot of one figure. |
| campaign | The run of every accelerator on every benchmark with the three weight-memory designs, in `zoo/fig12_edp/`, planned for 500 input samples. |
| Stokes, Delta, DeltaAI | The three other clusters on which the campaign and the cache study ran. |
| row | One small change of the reconstruction plan with its own commit and its own check. Rows are named by a letter and a number, for example D4 or Z6. |
| record file | A file that records where and how a past run happened (`.json`, `.csv`, `.log`, `.txt`, `.flag`). Rule 8.4 of the rulebook says such files are never edited. |
| archive | The untouched old state of the branch `ISCA_artifact`, fixed by the git tag `archive-2026-12` on commit `7272bb2`. "Leaves the branch" means "stays readable at the archive tag". |
| archx | An external energy-modelling package (github.com/UnaryLab/archx). Until Z6 the repository carried a copy in `zoo/archx/`; since Z6 (`b6d9c7f`) archx is an installed package, pinned in `zoo/snn_edp/requirements.txt`. |
| `snn_edp` | The repository's own energy model, built on archx. It sat inside the archx copy at `zoo/archx/zoo/snn_edp/` and is at `zoo/snn_edp/` since Z4. |
| the preview | A throwaway trial of the whole reconstruction in a scratch tree. Its results are used here as findings only. |
| the reconstruction cluster | The cluster on which Part 1 is applied and checked (login node `alogin2`, rule 13.1). |

### 1.2 Where the sources live

| Source | Place | How it was used here |
|---|---|---|
| The plan document | Claude Doc `https://claude.ai/artifact/NyVQ3BXxAp63zFEfYeCey5` | Read live on 2026-12-10, not from the older plain-text copies. Tabs used: "cachesim: NoC timing plan" (revision 8), "Scalability evaluation: redesign plan" (revision 7), "Experiment setups: figure by figure" (revision 3), and the row table of "src/lays plan" (revision 16). |
| The locked rules and the row lists | `/scratch/user/<account>/nc/team/rulebook.md`, `srclays_rows.md`, `rest.md`, `zoo.md` | Rules are cited as "rule 15.21". Rows are cited by their label. |
| The literature survey on shared-cache timing | `/home/<account>/survey-output/multicore-cache-latency/phase6_report/report.md` and `/home/<account>/survey-output/multicore-cache-latency/round2_multicore/master_table_multicore.md` | Numbers and page citations are taken from these two files as they stand. The survey was produced by automated readers, see section 3.1.12. |
| The survey on scalability evaluations | `/home/<account>/survey-output/scalability-evaluation` (named by the plan document) | Not read for this file. What section 3.2 says about it is what the plan tab says. |
| The deferred notes of the preview | `/scratch/user/<account>/nc/tmpproj/deferred/A.md` to `F.md` | Findings only. |
| The logs of the archx trial install | `/scratch/user/<account>/nc/archx_trial/logs/` | Read: `30_compare_model_outputs.txt`, `04_pip_install_rust_module.log`, `step5_direct_lines.txt`, `step5_direct_files.txt`, the `1x_strict_*.log` files, `40_site_cacti_query.log`, and `attempt1_vendored_prebuilt_core/01_verify.log`. |
| The plan of the sensitivity study | `zoo/sensitivity/docs/plan.md` at commit `7272bb2` | Read from the reference checkout `/scratch/user/<account>/nc/ref`. |
| Status and session facts | Given by the manager of the reconstruction on 2026-12-10 | Marked "(session fact)" where no file backs them. |

The folders under `/scratch/user/<account>/` and `/home/<account>/survey-output/` are outside the repository. Anything in them that a later reader needs must be copied into the repository or recreated.

Where a source does not say something, this file writes "not decided" or "not recorded". Where a statement is my own conclusion and not a statement of a source, it is marked "(my inference)".

## 2. Part 1 in one page

**Decided.** All 65 rows of the reconstruction plan are meant to keep every result unchanged. They are applied on `ISCA_artifact`, each reviewed by a second agent and checked against a reference run. On 2026-12-16 the owner settled every held row (sections 2.2 and 4.0), and the last rows were applied on 2026-12-24. **Open.** No row. What waits for the owner is listed in section 4.5.

### 2.1 The classification

| Part of the repo | Rows | Count | What the rows do |
|---|---|---|---|
| `src/lays` | A1, A2, B1 to B7, C1 to C3, D1 to D10, E1 to E7, F1, F1a, F1b, F1c, F2, F3 | 35 | The reference run and the branch (A); a safe pass over comments and unused imports (B); the renames `parsers` to `parser` and `weight_trace_gen` to `tracer`, and the move of the accelerator models (C); the new package `src/lays/formats/` for the data one module hands to another (D); file splits, one `__main__.py` per module and no `cli.py` (E); the one-shot run as `python -m lays.pipeline`, the test renames and the module READMEs (F). |
| The rest of the repo | R0 to R7 | 8 | The rulebook file, `examples/`, `docs/`, `scripts/`, the root files, the five-sample demo traces and the root README. |
| `zoo/` | Z0 to Z21 | 22 | The archive tag, the removal of three tasks, `zoo/common/`, the energy model and its tables, archx, and one layout row per figure task. |
| Total | | 65 | |

The row lists are in `srclays_rows.md`, `rest.md` and `zoo.md` in `/scratch/user/<account>/nc/team/`. The condensed file `srclays_rows.md` lists 33 rows (B1 to F3); rows A1 and A2 are in the plan document only and edit no file.

**Applied and committed by 2026-12-11.** The table of section 2.3 gives every row with its commit. In short: the archive tag; the removal of three whole zoo tasks; the removal of old plans and notes; and every row of `src/lays`: the safe pass, the two package renames, the new package `formats/`, the file splits, the one-shot run with its run file and grid file, the test renames and the module READMEs. The folders `docs/` and `scripts/` and the root `conftest.py` are gone. After `src/lays`: the root README, the root files, the rename of `examples/cachesim/`, the rulebook file, and the eight zoo rows that need no decision (`zoo/common/`, Figure 3, Figure 5, the per-layer sensitivity figure, `cache_dse`, the two scaling studies, the two roofline tasks, the L2 prefetch demo). After the owner's decisions of 2026-12-11: the campaign's rename with the second half of R1, and the layouts of Figure 2, Figure 1 and Figure 12 (in three commits).

**The state of `src/lays` after these rows.** Each of the four modules has one `__main__.py` and no `cli.py`, and no module imports another: scheduler, tracer, `nocsim` and `cachesim` import only `lays.formats`, `lays.parser`, `lays.util` and themselves. The one-shot run is `python -m lays.pipeline`; it reads `examples/runs/loas_demo.yaml` and imports only `lays.formats` and `lays.util`.

**State of 2026-12-24.** Of the 65 rows, 62 are applied and three are closed by a decision without a change (Z12, R6, Z21). No row waits. Z20, the machine paths, is applied for the Python scripts; its cluster job files are staged as item (g) of Part 2. Beside the rows there are small changes that are not rows of the plan (sections 4.0 and 4.5); their commits are listed below the table of section 2.3.

### 2.2 The rows that were held, and what the owner decided

Seven rows were held until 2026-12-16. Each is described with its concrete file in section 4.1; the owner's decisions are in section 4.0.

| Row | What it would do | Why it was held | Decided on 2026-12-16 |
|---|---|---|---|
| Z6 | Use an installed archx and remove the copy in `zoo/archx/` | The trial install of rule 11.4 did not pass | It runs on this branch after Z4 and Z5, with the `cacti7` folder kept in the repository and registered into the installed archx. A new trial came first and passed; the owner saw its result and gave the go-ahead on 2026-12-16. Applied as `b6d9c7f` |
| Z7 | Remove the files of the energy model that nothing uses | The owner has to review a measured list first (rule 15.34) | Unchanged: the list is measured after Z4 and comes to the owner |
| Z10 | Cut the old three-panel plot out of the roofline script | Its check needs the raw campaign rows, which were on another cluster | The owner copies the rows to the reconstruction cluster; the row waits for them and is then applied with its full check. The rows arrived on 2026-12-24 (230 files, every sha256 equal to `source_manifest.json`; 23 samples, 38,571 rows), and the row is applied as `b571736` |
| Z21 | Delete the holding copy that Z10 keeps | It follows Z10 | Follows Z10. Not needed: no holding copy was made, because the cut was tried and compared on the raw rows before it was applied (decided by the manager and told to the owner on 2026-12-24) |
| Z12 | Take the SpikingLM panel out of the Figure 1 plot script | It changes what a script draws | Not applied. The script keeps its three panels; the paper figure is drawn with `--panels resnet19 vgg16` |
| R6 | Decide about the five-sample demo traces in `examples/input_trace/loas/` | Not decided | They stay in git, so a fresh clone runs the demo and the tests without a download |
| Z20 | Replace machine paths by environment variables | Cluster jobs would stop until the variables are set on each cluster | Decided on 2026-12-16 for this branch, and narrowed on 2026-12-17 after the inventory: the Python scripts outside `jobs/` and `results/` are applied here (`c49b4f5`, `8daf3be`, `438405a`); the cluster job files keep every line and are item (g) of Part 2 (section 3.7) |

Rows Z4 and Z5 (move the energy model to `zoo/snn_edp/`, find energy tables by name through `zoo/snn_edp/tables.yaml`) follow, in the preview, the choice the owner made after the archx trial failed: the model moves, the tables get names, and `zoo/archx/` stays as a copy in the repository. For the real branch the owner said on 2026-12-11 to keep `zoo/archx/` for now, and the manager read this as: nothing under `zoo/archx/` moves yet. On 2026-12-16 the owner lifted this: the full plan runs on this branch (section 4.0). Z4 is applied (`3b3251b`).

### 2.3 Status of every row

State on 2026-12-24. "Identical" means: the cluster job of section 2.4 at that commit gave a `results.csv` byte-identical to the reference and the same outcome for every test that exists on both sides. From F1 on the test list also holds the tests a row added, from F1c on it no longer holds the three tests that left `tests/`, and from Z3 on it no longer holds the nine campaign tests, which moved to `zoo/wt500_campaign/` (among them two of the three tests that fail in the reference); each such difference was read by hand. From Z3 on the test line of the job reads 119 passed, 10 skipped, 1 failed, 1 error, and from the bug fix `f859c77` on 120 passed, with its new test. A commit without its own job is covered by the job of the next commit that has one, which is named. The ids T28 and so on are the team's own task ids, used where the plan has no row label.

| Row | What | Commit | Cluster check |
|---|---|---|---|
| A1, A2 | The reference run and the branch. No file is edited | none | The reference itself |
| Z0 | The archive tag `archive-2026-12` on `7272bb2` | tag, pushed on 2026-12-16 | not applicable |
| Z1 | The three zoo tasks that leave whole | `b991bd6` | identical, at `fcac3a3` |
| R3, R4 | Old plans and notes leave `docs/` and `scripts/` | `9daca55` | identical, at `fcac3a3` |
| B7 | `scheduler/analysis/` removed | `fcac3a3` | identical |
| B1, B2, B6 | Safe pass on `parsers`, `cachesim`, `util.py`, the one-shot script | `a20335a` | identical, at `65e49e0` |
| B3 | Safe pass on `nocsim` | `d8f353b` | identical, at `65e49e0` |
| B4 | Safe pass on `weight_trace_gen` | `ff5077f` | identical, at `65e49e0` |
| B5 | Safe pass on the scheduler | `65e49e0` | identical |
| C1 | `parsers` renamed `parser` | `a769d33` | identical |
| C2 | `weight_trace_gen` renamed `tracer` | `25fb6fc` | identical |
| C3 | Accelerator models to `tracer/include/archmodels/<arch>/` | `70ef207` | identical |
| D1 | New package `formats/`; `scheduler/constants.py` becomes `formats/shared_constants.py` | `11c7a4a` | identical |
| D2 | `tracer/trace.py` becomes `formats/input_to_sched_tracer_workload.py` | `394106d` | identical |
| D3 | `ScheduleArtifact`, `sha256_file`, `read_artifact`, `check_schedule_matches_trace` to `formats/sched_to_tracer_noc_schedule.py` | `fb4a64d` | identical |
| D4 | `nocsim/schedule/decode.py` becomes `formats/sched_to_tracer_noc_decode.py`; one `dim_totals` | `45c694d` | identical |
| D5 | `nocsim/schedule/steps.py` becomes `formats/sched_to_tracer_noc_steps.py` | `22f448b` | identical |
| D6 | `nocsim/schedule/tiles.py` becomes `formats/shared_tiles.py`, with the three tile classes of the tracer | `8154de0` | identical |
| D7 | The four weight-trace data classes to `formats/tracer_to_noc_cache_weight_trace.py` | `ad1832b` | identical |
| D8 | `nocsim/step_cycles.py` becomes `formats/tracer_to_noc_step_cycles.py` | `f3575bd` | identical |
| D9 | `cachesim/stream.py` becomes `formats/tracer_to_cache_weight_stream.py` | `8bb763f` | identical |
| D10 | `ARCH_NAMES` in `formats/shared_constants.py` | `33bb5cf` | identical |
| T28 (not in the plan) | `_prob_from_workload` and `_dump_workload_path` move from `scheduler/artifact.py` to `formats/sched_to_tracer_noc_schedule.py`, which removes the last import of the scheduler by the tracer | `7b11d11` | identical |
| E1 | `util.py` keeps the path helpers (`data_root`, new `repo_root`, new `trace_root`); the strategy formatter moves to `scheduler/strategy.py` | `c00d67f` | identical |
| E2 | `nocsim/sim.py` splits into `sim.py`, `eventsim.py`, `__main__.py`; `tracer/dense.py` becomes `nocsim/dense_model.py`; `nocsim/schedule/` is gone | `99524c6` | identical |
| E3 | `tracer/cli.py` splits into `__main__.py`, `generate.py`, `stream.py` | `842693f` | identical |
| E4 | `scheduler/cli.py` splits into `__main__.py` and `report.py` | `69b1f38` | identical |
| E5 | `scheduler/schedule.py` renamed `schedule_vars.py` | `2590a55` | identical |
| E6 | Default output places move under the data folder (the one decided change of behaviour in `src/lays`) | `52c4ca9` | identical |
| E7 | `cachesim/cli.py` becomes `cachesim/__main__.py` | `a32a196` | identical |
| F1 | `scripts/pipeline.py` becomes `src/lays/pipeline.py`, started as `python -m lays.pipeline`, and reads `examples/runs/loas_demo.yaml`; `scripts/` and the root `conftest.py` are gone | `5afd53d` | identical; two new tests pass |
| F1a | `examples/cache/khkw_grid.json`, the 48 cache configurations of the demo, with a test | `9703e02` | identical, at `f6f5206` |
| F1b | The one-shot run reads its configurations from that file; new run-file key `grid_name` | `f6f5206` | identical; five new tests pass |
| F1c | `cachesim/grid.py` moves to `zoo/common/cache_grid.py` with its tests; the `grid` command leaves `python -m lays.cachesim` | `409a47f` | identical; three tests left `tests/` |
| F2 | Tests renamed `test_<module>_<subject>.py`; the golden file moves to `tests/data/` | `b3ac2d2` | identical, ids mapped by the rename table |
| F3 | One `README.md` per module; three documents leave `docs/` | `aff0b8a` | identical |
| R2 | The root `README.md` absorbs `docs/REPRODUCE.md` and the data flow of `docs/atlas/pipeline.md`; `docs/` is gone | `4bec44c` | identical |
| R5 | Root files: the tracked copy of an old task board leaves; one dead `.gitignore` line; `Makefile`, `pyproject.toml` and `requirements.txt` checked and unchanged | `0b59782` | identical, at `2432146` |
| R1 (first half) | `examples/cachesim/` renamed `examples/weight_trace/`; a dead link (`examples/input_trace/delta`) removed | `2432146` | identical |
| R0 | The rulebook, frozen into the repository as `RULEBOOK.md` (the document's export, 102 rules in 16 sets, compared with the live document) | `0bcd9eb` | a document; no job |
| Z2 | `zoo/common/` gains `make_configs.py`, `wt_gen_inputs_snapshot.py` and `fig12_roofline.py`, path lines only, and a `README.md` | `0679ec1` | identical |
| Z15 | `zoo/fig5_reuse_distance/` made from `zoo/cache_dse/analysis/`; an outdated plan leaves | `2b723f0` | identical |
| Z16 | `zoo/sensitivity_perlayer/` made from the per-layer script of `zoo/cache_dse/` | `aa40a8d` | identical |
| Z17 | What remains of `zoo/cache_dse/` laid out: `plot.py`, `jobs/stokes/`, `results/`, `docs/` | `693580d` | identical |
| Z14 | `zoo/fig3_design_space/` laid out: `inputs/`, `src/`, `results/`, a new `run.py` | `68c94ff` | identical |
| Z18 | `zoo/eval_scaling/` split into `eval_scaling/` (scheduler only) and `eval_scaling_sim/` (simulation), each with a new `run.py` | `9a5e19e` | identical |
| Z9 | `zoo/roofline/` split into `zoo/eval_roofline/` and `zoo/eval_spad_cache/`, each with a new `run.py` | `beb252d` | identical |
| Z19 | `zoo/demo_l2pf/` laid out: `compare_l2pf.py` becomes `run.py`, the grid file goes to `inputs/` | `3d1ee84` | identical; the task's own full run gives a byte-identical `results.csv` (80 rows) at `7272bb2`, at `beb252d` and at `3d1ee84` |
| Z3 with R1 (second half) | `zoo/wt500_fig3cfg/` becomes `zoo/wt500_campaign/` (`run.py`, `inputs/`, `jobs/slurm/`, `jobs/stokes/`, `docs/`, tracked `results/`). The campaign's hardware file goes to `examples/arch/campaign.yaml` and its five map spaces to `examples/node_mapspace/campaign/`, byte-identical. New `zoo/common/bridge_check.py`. Three test files move from `tests/` to the task | `5ca7abc` | identical; the nine moved test ids keep their outcome at the new place |
| Z13 | `zoo/fig2_hw_n_sweep/` laid out: `src/`, `jobs/stokes/`, `results/`, `docs/`, `inputs/`. The seven Gill Sans files leave | `8370ce7` | identical |
| Z11 | `zoo/fig1_energy_profiling/` laid out: `plot.py`, `inputs/configs/`, `jobs/stokes/`, a new `run.py` of five steps. `outputs/` and `arch/` keep their names. Three superseded plot scripts leave | `6568423` | identical |
| Z8 (part 1) | What leaves `zoo/fig12_edp/`: `milestones/`, the two superseded result folders, `figures/`, and two generated files of `demo/all_bench/` (47 files) | `493a979` | identical |
| Z8 (part 2) | The two paper result folders of Figure 12 go to `results/`; the reference paper goes to `docs/papers/` with a manifest; the task's own `.gitignore` leaves | `8008090` | identical |
| Z8 (part 3) | The code and job folders of Figure 12: `run.py`, `src/` (`all_bench/`, `counts/`, `nocsim/`), `jobs/` (`stokes/`, `delta/`, `deltaai/`, `ec2/`), 114 files | `6c22a1b` | identical |
| Z12 | The SpikingLM panel of the Figure 1 plot | not applied, by the owner's decision of 2026-12-16 | not applicable |
| R6 | The five-sample demo traces | stay in git, by the owner's decision of 2026-12-16; no change | not applicable |
| Z4 | The energy model, the 246 files of `zoo/archx/zoo/snn_edp/`, moves to `zoo/snn_edp/` and is laid out as rule 15.32 says: `src/snn_edp/` (the package), `inputs/`, `results/`, `docs/`. The archx copy stays in use | `3b3251b` | identical |
| Z5 | Energy tables are found by name: `zoo/snn_edp/tables.yaml` lists five tables with file and sha256, `zoo/common/energy_tables.py` returns the path for a name, and 18 scripts that spelled a table path take it by name. No file of the model package changes | `8e147ac` | identical |
| Z6 | The energy model runs on archx installed from the pin (`github.com/UnaryLab/archx` at `49449c4`, version 0.1.1); `zoo/archx/` (4,767 tracked files besides `cacti7`) leaves; the 74 source files of `cacti7` are kept at `zoo/snn_edp/src/cacti7/` and are copied into the installed package with `archx -ireg -iname cacti7 -idir zoo/snn_edp/src/cacti7`; its two prebuilt binaries leave; the model's guard checks the installed version instead of the path; 21 code lines in 17 files, two more that the trial's list missed, and the current documents follow | applied, `b6d9c7f`; follow-ups `86f727d` and `e941d60` | Trial (T58) and row (T59), model run on the copy against the installed archx: 68,045 output numbers in 682 file pairs equal except one run time; seven harvests, 986 numbers equal, the 20 DDR4 numbers through `cacti7` included; nine NanGate45 memory queries, 1,428 numbers equal to the retained prices; a CACTI built from source reproduces the tracked `energy_table.json` (986 of 986); the NanGate45 table rebuilds byte-identical; every test id keeps its outcome in two environments (one renamed). Cluster: identical |
| Z7 | Rule 15.34: every check is run once under a recorder that logs each file opened, child processes included. Of the 322 tracked files of `zoo/snn_edp/`, 177 are read, 26 only listed, 1 written only, 77 named by a tracked file but never opened, 41 neither. By the owner's decision on that list, 65 files leave: `inputs/characterization/asap7_500mhz/` (43 files, the ASAP7 pilots at 500 MHz; no table takes a number from it) and 22 leftovers of `nangate45_memory/` (the `query.cfg.out` summary and the `tech_params` link beside each of the nine retained reports, and `probe/`). `rtl_tops/` stays. The characterization README gains "Not kept on this branch" | applied, `2285809` | The 133 recorded checks give the same exit code without the 65 files, and 912 test ids the same outcome; `nangate45_memory.py --check` and `--recheck` exit 0; the NanGate45 table rebuilds byte-identical; all 65 files have the same content at the tag. The reference run opens no model file: the demo is identical on a copy without `zoo/snn_edp/`. Cluster: identical |
| Z20 | Machine paths (rule 8). An inventory first: 194 machine-specific lines in 77 files, all under `zoo/`; 130 of them in `jobs/` folders, 18 in script copies kept inside a run record. Applied to the Python scripts outside `jobs/` and `results/`, in three parts: `zoo/common`, the energy model and Figure 1 (10 lines); Figure 12 (5 lines, three root ignore lines, and two trace tests that skip when `NEURO_CACHE_TRACES` is unset, where they failed); `wt500_campaign` and `fig2_hw_n_sweep` (2 lines). The trace root comes from `lays.util.trace_root()` and a data place from `data_root()`, leaf names kept; the helper is imported where a default is resolved, so a script given an explicit path needs neither `lays` nor a variable. Every `jobs/<cluster>/` folder states in its README what its jobs assume | applied for the Python scripts, `c49b4f5`, `8daf3be`, `438405a`; job files: section 3.7 | With the variables set to the old values every changed line resolves the same string as before; `--help`, imports and test collection work with both unset; test ids keep their outcome in two environments, except the two trace tests. Cluster: identical for all three |
| Z10 | The old three-panel plot leaves `zoo/common/fig12_roofline.py`: 112 lines, which are the functions `_workload_label`, `_rate_label` and `plot`, the call of `plot`, and two lines of the provenance text. `fig12_roofline.png` and `fig12_roofline.pdf` are no longer written | applied, `b571736` | On the raw rows, `7272bb2` against the tree before the cut, and that tree against the cut one, each with and without scipy: `extract.csv`, `roofline.csv` and the PNGs of the two paper figures byte-identical, their PDFs equal except the creation date; the provenance note differs only in lines changed on purpose. Cluster: identical |
| Z21 | The holding copy that Z10 was to keep | not needed: no copy was made (section 2.2) | not applicable |
| R7 | The READMEs against the code. An audit without edits gave 53 findings. They were applied in four parts (Figure 1 and the energy model; Figure 12 and the two figures drawn from it; `examples/` and `src/lays`; the other figure tasks), then in the root README, which gains the figure tasks, the traces, the environments and the tag. Text only | applied, `8e06273`, `fb8431c`, `20e4793`, `5ba249d`; root README `f83f40f` | identical at `6f8b20c`, which covers the four parts, and at `b571736`; `f83f40f` changes three README files and had no job of its own |

Commits of 2026-12-16, 2026-12-17 and 2026-12-24 that are not rows of the plan. Those of the first two days were each decided by the owner (section 4.0); for those of 2026-12-24 see section 4.5:

| What | Commit | Cluster check |
|---|---|---|
| Data refresh: the tracked result of `zoo/demo_l2pf/` is replaced by a fresh cluster run | `9e489aa` | data only; covered by the job at `8e147ac`, identical |
| Bug fix: `gen --all-layers` no longer stops when its first layer finishes; one line and one test | `f859c77` | identical; the new test passes, and eleven skip messages of the same test file report line numbers 20 higher |
| Three test files take the rulebook's names | `5c63104` | identical; the 18 renamed test ids pass under their new names |
| The PDF of the GustavSNN paper leaves the branch | `2f58252` | a document and a removal; no job of its own |
| The comment of `zoo/snn_edp/tables.yaml` gives exact counts (of 98 entries, 48 with the placeholder marker) | `5f11388` | a comment; no job of its own |
| The archx pin lives in `zoo/snn_edp/requirements.txt`, so that the demo and the tests install without Rust and Cargo; four scripts say plainly when archx is missing | `86f727d` | identical |
| The same plain message at the last two lookups of the installed archx (`energy_harvest.py`, `test_cache_configs.py`) | `e941d60` | identical |
| `nangate45_memory.py` builds CACTI 7 when it is missing; `--check` compares numbers and source files, not the binary (a change of behaviour) | `354f702` | identical |
| `requirements.txt` lists scipy, from which three zoo scripts take the Student-t factor of their intervals (the owner's decision) | `6f8b20c` | identical |
| The README of Figure 2 describes the plot that the code draws: a linear y axis from zero | `db6abaf` | text only; covered by the job at `b571736`, identical |
| The provenance note of `zoo/common/fig12_roofline.py` lists `roofline.csv` in the folder it was written to (a change of what the note says, section 2.8) | `3b39e80` | identical, at `10a2271` |
| Two READMEs state what the public trace store holds, checked against its file listing | `10a2271` | text only; identical |
| The root README says why it asks for Python 3.12 while `pyproject.toml` declares 3.10 | `86a9ee0` | text only; identical, at `438d8e5` |
| The interval columns of the three tracked summaries of `zoo/cache_dse/` use the Student-t factor (the owner's decision, section 2.8). Beside the data refresh `9e489aa`, this is the only commit that changes numbers in tracked result files. With the old factor 1.96 the same computation gives the old files byte for byte; with the new one only 18 cells per file differ | `438d8e5` | identical |
| Three input files of Figure 12 enter the repository: the two production cache settings and the `shards.json` of the campaign (section 2.8). Three READMEs follow | `af05fc7` | identical |
| The ten-bar figure of `zoo/cache_dse/` (`cache_dse.pdf` and `.png`) is redrawn from the remade `summary_asap7.csv` by the unchanged script (the owner's decision, section 2.8). The README follows. The values of all bars are equal; every error bar that is not zero is 15.4% longer | `8d10480` | identical |

A cluster check of a zoo row shows only that the row broke nothing in `src/lays`, the tests and the demo: `make demo` and `tests/` do not run zoo tasks. What each zoo row itself was checked with is in its commit message, and section 2.9 gives the pattern.

**Pushed.** On 2026-12-16 the owner set the condition for the push: the branch must replay exactly the results of the commit it started from. With every checked commit identical to the reference, the branch was pushed to the remote `ISCA_artifact` (first at `6c22a1b`, a fast-forward from `7272bb2`) together with the tag `archive-2026-12`. Each later commit is pushed after its own cluster check or that of the next commit that has one; `f83f40f`, which changes only READMEs, was pushed without a job. On 2026-12-24 the branch was pushed up to `8d10480`. What the condition rests on, and what could not be replayed by a run, is in sections 2.4 and 2.9. A campaign that was paused before the push has to be finished from the tag (section 2.6).

Every row was done by one agent and reviewed by a second one before its commit. Beside the cluster job, each row has its own note with a proof that every moved definition is text-identical, the tests on the login node, the scheduler model check, and a start of the four module commands.

### 2.4 How Part 1 is checked

Every commit must give the same results as a reference run of the untouched commit.

- **The reference.** Commit `7272bb2` was run on a compute node of the reconstruction cluster: the build, the test suite, and the demo (`make demo`) twice. The test suite gives 124 passed, 11 skipped and 3 failed; the 3 fail before any edit. They are `tests/test_tracer_cli.py::test_worker_initializer_receives_a_parent_resident_trace` (the file was `tests/test_weight_trace_gen_cli.py` before row F2) and two tests of `tests/test_wt500_gen_inputs.py` (`test_schedule_cache_uses_config_content_hashes`, `test_solve_pair_caches_unchanged_configs_and_resolves_after_edit`), as listed in `nc/out/ref/test_outcomes.txt`. The two demo runs wrote a byte-identical `results.csv` of 960 rows (4 layers, 5 samples, 48 cache configurations).
- **After every commit.** A cluster job repeats the build, the tests and the demo, and compares `results.csv` and the outcome of every single test with the reference. Every commit so far is identical (session fact).
- **The scheduler.** While the rows were applied the scheduler could not be solved again, because the Gurobi licence had expired. Rows that touch the scheduler were therefore checked by writing out the model that the scheduler would hand to the solver and comparing it byte for byte with the reference. This covers 18 models: 1 of the default solve, 13 of the enumeration and 4 of the demo layers. On 2026-12-24 the licence worked again, and the reference solve was made: the four demo schedules are the same at `7272bb2` and at `7521a50` (section 3.6).

The tools live outside the repository, under `/scratch/user/<account>/`. They would need to be copied into the repository or recreated, and they contain absolute paths to this user's home and scratch folders.

| Tool | What it does |
|---|---|
| `nc/verify.sbatch` | The cluster job: build, tests, demo, and optionally a scheduler solve. It writes to `nc/out/<label>/`. |
| `nc/l2pf.sbatch` | The cluster job for the full run of `zoo/demo_l2pf/` on one checkout; the login node has too little memory for it. It writes to `nc/out/<label>/`. |
| `nc/tools/verify_commit.sh` | Clones the repository at one commit into scratch (until Z6 without `zoo/archx/`, because scratch has a limit of 250,000 files) and submits the job. |
| `nc/tools/compare.sh` | Compares a finished job with the reference: `results.csv` byte for byte, and the outcome of every test. Test ids are mapped through the renames of row F2 and, from `5c63104` on, through the three later renames. |
| `nc/tools/sched_ref.sh` | Writes the solver models of the default solve, the default enumeration, and `solve-trace` on the four tracked demo layers. No solve happens. |
| `nc/tools/dump_lp.py` | The helper that replaces the solve by writing the model to a file. |
| `nc/out/ref/` | The reference outputs: `commit.txt`, `pip_freeze.txt`, `build.log`, `test.log`, `test_outcomes.txt`, `demo1.log`, `demo2.log`, `run1/`, `run2/`. |
| `nc/out/ref_sched/` | The reference solver models. |

What this check does not cover: `make demo` and `tests/` do not run zoo tasks (rule 15.5), so a zoo row is checked by importing every moved script and by the task's own tests, and each row states what that leaves uncovered.

### 2.5 Deviations from the rulebook

| Rule | What the rule says | What was done | Why |
|---|---|---|---|
| 6.1, 6.2 | The reconstruction is committed to a new branch named `reconstruction`, and `ISCA_artifact` is not changed. | The rows are applied on `ISCA_artifact`. | The owner's instruction (session fact). The old state is kept by the tag `archive-2026-12`. |
| 13.4 | No row that touches the solving code of the scheduler starts before a reference exists that solves the tracked layers again. | Scheduler rows are checked by comparing the solver model byte for byte (18 models), without a solve. | The Gurobi licence had expired when the rows were applied. The reference was made afterwards, on 2026-12-24: the tag `7272bb2` and the head `7521a50` solve the four tracked layers to the same schedules, and these are the tracked ones (section 3.6). |
| Row D4 | The plan counted three copies of `dim_totals` and merged them into one. | Four identical copies existed, and all four were merged into `src/lays/formats/sched_to_tracer_noc_decode.py`. | The plan's count was one short. Three were named `_dim_totals` (`nocsim/combine.py`, `nocsim/schedule/tiles.py`, `tracer/dense.py`); the fourth was `_compute_totals` in `nocsim/schedule/steps.py`. Nine call sites were renamed. |
| 11.1 | archx is pinned in the environment file. | The pin is in `zoo/snn_edp/requirements.txt`, not in the root `requirements.txt` (`86f727d`). | The owner's decision of 2026-12-16: pip builds archx's Rust core, and a reader who wants only the demo and the tests must be able to install without Rust and Cargo. The pin is still in one place. |
| The owner's decision of 2026-12-16 (section 4.0), not a rule | The owner chose that the record `memory_prices.json` is regenerated once with repository-relative source keys. | The record keeps its bytes; `--check` normalises its keys before comparing (`354f702`). | `build_nangate45.py` lines 126 and 127 copy each memory row's source list into the committed `energy_table_nangate45.json`. Regenerating the record would change that table in 39 rows and its hash in `tables.yaml`, with no number changing, and every price output that records the table's hash would differ from the reference runs. The regenerated record fits the later branch. |

Row R0 says the rulebook is written into the repository as the first commit on the branch `reconstruction`. It is committed on `ISCA_artifact` as `0bcd9eb` (section 2.3), after the rows of `src/lays` and not first.

### 2.6 A side effect the plan did not state: source fingerprints

Code in `zoo/fig12_edp` takes a fingerprint of source files of `src/lays` by path and content. The places are `nocsim/driver.py` (`_source_hash`), `demo/all_bench/common.py`, `run_ec2/config.py` and `delta/native_build.py`. Every change under `src/lays` changes those fingerprints, even a comment or a rename.

- No result value changes.
- Receipts and resume folders that were saved before a change stop validating.
- A resume with a changed hash raises an error.
- A campaign that is part of the way through on another cluster cannot resume after it pulls the branch.

The preview found the same effect for the moves inside `zoo/fig12_edp/` (`run.code_digest()` in the driver, the `inputs` source list of `stokes/stage1_worker.py`, `scientific_inputs` in `run_ec2/config.py`) and for the energy model, whose count and price checkpoints carry the hash of the model's own files (rule 15.32 states this for the model). This matters for section 3.5: unfinished samples of the campaign should either be finished from the archive tag or be started again after the branch is pulled.

### 2.7 Places where a Part 1 row did more than move text

Four rows changed something beyond import lines and paths. None changes a result; each is listed so that nobody has to find it in the history.

| Row | What changed beyond the move | Why results stay the same |
|---|---|---|
| D4 (`45c694d`) | Four identical copies of one function became one public `dim_totals` | The four bodies were compared and were the same; the scheduler models and `results.csv` are identical |
| D7 (`ad1832b`) | `examples/cachesim/to_stream.py` lost a stand-in module that let it run without numpy. After the move nothing it imports reaches numpy, so the stand-in could no longer be reached and its comment had become false | The script was run on the four tracked example traces before and after, with numpy available and with numpy blocked: the four streams per trace are byte-identical |
| D9 (`8bb763f`) | The C++ stream reader's error for an unsupported format version names the Python file that defines the format, so the message text now gives the new path. The unit test that asserts the message changed with it | No valid stream reaches that message. The native test suite gives the outcome it gave before any edit (1 of 370 checks in `test_config` fails before and after; `test_stream_format` passes 66 of 66) |
| T28 (`7b11d11`) | A row the plan did not have. After D10, one import still crossed from the tracer to the scheduler: `tracer/weight_trace.py` line 22 imports the private helper `_prob_from_workload` from `scheduler/artifact.py`. Rule 9 decides it: the helper and the one it calls move text-identical to `formats/` | A move of two functions, with the same proof as the other D rows and the scheduler model check |

| E6 (`52c4ca9`) | The one decided change of behaviour: a command run without its output flag writes under the data folder (`$NEURO_CACHE_DATA`, default `<repo>/data`) and no longer under `./outputs`: `scheduler/schedule.json`, `scheduler/enumeration.json`, `tracer/weight_traces/`, `nocsim/tc.csv` | A command given its output flag writes where it did before, and no caller in the repository relied on an old default: the one-shot run, the tests, the examples and every zoo runner pass the flag or use stream mode |
| F1 (`5afd53d`), F1b (`f6f5206`) | The demo's settings moved from code into the run file `examples/runs/loas_demo.yaml`, and its 48 cache configurations into `examples/cache/khkw_grid.json`. A run file is strict: an unknown key, a missing key or an unset variable in a path stops the run. The key `grid_name: khkw` exists because the file's stem would otherwise have renamed every configuration to `khkw_grid_NN` | With only the command starter patched, the run with no argument starts the same 107 commands with the same arguments in the same order and writes the same files, before and after. The cluster job then ran the real demo: `results.csv` is identical |
| F1c (`409a47f`) | The one planned removal of a command: `python -m lays.cachesim grid` is gone. The builder is a zoo tool now (`zoo/common/cache_grid.py`) | The demo reads the grid file; a test in `zoo/common/` pins the file to the builder's output. `make test` runs `tests/` only and so no longer runs that test: `PYTHONPATH=src python -m pytest zoo/common` does |
| F2 (`b3ac2d2`) | Where the rulebook's table under rule 1 and the plan's target tree give different names for three test files, the target tree's names were used (`test_formats_step_cycles.py`, `test_formats_weight_stream.py`, `test_nocsim_flits_per_packet.py`), because those files test code that now lives in `formats/`. This was the manager's choice. The owner chose the rulebook's names on 2026-12-16, and the three files were renamed again in `5c63104` (`test_nocsim_step_cycles.py`, `test_cachesim_stream_writer.py`, `test_nocsim_eventsim_flits.py`) | Mapped by the rename table, all 139 test ids have the same outcome |
| F3 (`aff0b8a`), R2 (`4bec44c`) | The READMEs replace five documents of `docs/`. Audit findings, open questions and numbers measured in past runs were not carried over; they stay readable at the tag (`git show archive-2026-12:docs/atlas/nocsim.md` and so on). Ten statements of the old documents that the code contradicts were corrected to the code. One help sentence of `gen --help` and three message texts of the one-shot run (which named `docs/REPRODUCE.md`) changed | Documents and message texts only |
| Z3 (`5ca7abc`) | Three things beyond the rename. (1) The 749 campaign schedules, 151 workloads and the manifest, which were tracked inside one tarball, are tracked as 901 files in `zoo/wt500_campaign/results/`; the tarball leaves and stays at the tag. (2) By the owner's decision the generator's default output is `$NEURO_CACHE_DATA/wt500_campaign/`, so a run without `--output-dir` cannot overwrite the tracked schedules. (3) A new shared file `zoo/common/bridge_check.py` holds the campaign's bridge check, moved out of the generator text-identical, because the schedule scripts of Figure 1 use it as well | The 749 schedules match the manifest with 0 mismatches; 21 moved definitions are text-identical; the nine moved test ids keep their outcome. One Figure 12 test (`test_full_559_scope_and_explicit_mini`) changed from failed to passed, because the manifest it reads is a tracked file now |
| Z13 (`8370ce7`) | The seven Gill Sans files leave by the owner's decision; four scripts look for the fonts in `zoo/fig2_hw_n_sweep/inputs/fonts/` (git-ignored) and fall back to DejaVu Sans. Two guard lines (`is_dir`) were added, in `plot.py` and `src/record_provenance.py`, so that a missing font folder is not an error. The plot reads the tracked `results/`; `run.py` and the job scripts write a rerun to the untracked `outputs/` | With the fonts copied in, the redraw of Figure 2 and Figure 3 is byte-identical before and after; without them the scripts run and warn. The owner confirmed the split of `results/` and `outputs/` on 2026-12-16 |
| Z11 (`6568423`) | Three superseded plot scripts leave (`plot_energy.py`, `fig1_redo.py`, `plot_energy_spikinglm.py`). The new `run.py` runs five steps and leaves the plot out, because the plot needs a second conda environment. Two folders keep their names against rule 15.1: `outputs/` (the case list holds 1,440 paths that begin with it and is covered by a recorded hash) and `arch/` (a manifest and the retained manifests on Stokes store `arch/<name>.yaml`) | 28 test ids keep their outcome; 13 data files keep their sha256 |
| Z8 (`493a979`, `8008090`, `6c22a1b`) | The lists of hashed source files follow the moved files (`run.py code_digest`, the Stokes worker's `inputs()`, the EC2 `scientific_inputs`), so every digest value changes. The EC2 guard protects `demo/` and `src/`. Twelve root ignore lines cover what reruns write into the tree. `configs/`, `demo/native_build/`, `demo/layer8_dummy/` and the case folders of `demo/all_bench/` keep their paths, and the driver still writes to `demo/` | The hashed lists cover the same files before and after (29, 40, 195 and 214 files). 229 test ids of Figure 12 and Figure 1 keep their outcome. Stored digests already failed to validate before these commits, since the first change under `src/lays` |
| Z4 (`3b3251b`) | Inside the package, the paths to its data go through two new names, `INPUTS` and `RESULTS`. They are defined on the existing `ROOT` line of `model.py`, three statements on one line, so that the 106 line anchors of `docs/manual_check_map.md` keep their numbers. The count fingerprint and the Stokes worker's source list take `hardware.json` from `inputs/` through a conditional that keeps the key set and the order. The count and price fingerprints hash six files this row edits, so checkpoints saved before it no longer validate | The model was run before and after from scratch trees, with an archx core built from the same sources: 49 test ids keep their outcome, and 66,763 numbers in 695 output file pairs are identical. Not runnable on this cluster, before or after: everything that needs the prebuilt CACTI binary |
| Z5 (`8e147ac`) | This row adds code: the lookup file with its test, and in each converted script the import lines for `zoo/common`. Two deviations from the wording of rule 12.2, by the owner's decision: the lookup lives outside the model package, and the package keeps its own default spelled. One edge: two Figure 12 scripts find the table under the repository that holds the folder named by `SNN_EDP_MODEL_ROOT`; an override that is not `<repo>/zoo/snn_edp` would look under that repository's `zoo/snn_edp/inputs`. Nothing sets the variable | Every converted line resolves the same file as before, shown with sha256. The tests of Figure 12, Figure 1 and `zoo/common` keep their outcome per id in two environments; two parametrized ids are renamed with the table names |

After row E2 no import crosses between the four modules.

### 2.8 Found on the way, present before the reconstruction and left unchanged

None of these was caused by a row; each is behaviour, so Part 1 does not change it. Each is stated as a known limit in the README of its module. The last nine rows were added on 2026-12-24. They are findings of that day's checks; some are missing files or facts and not behaviour, and not all are stated in a README.

| What | Where | Effect | What would fix it |
|---|---|---|---|
| `gen --all-layers` stops with an error | `_run_pass` in `src/lays/tracer/generate.py` unpacks 7 names from tasks that have had 8 fields since `chunk_size` was added | `python -m lays.tracer gen --all-layers` raises `ValueError: too many values to unpack (expected 7)` when the first layer finishes. The pool still writes every layer of the first pass; no per-layer line is printed, the second pass never runs, and the exit code is 1. If any result came from this command, its second pass did not run | Fixed on the owner's decision of 2026-12-16 in a commit of its own, a bug fix and not a reconstruction row (`f859c77`): the unpack takes 8 fields and reads the folder and layer names from positions 4 and 5, with a test |
| `gen --all-layers` cannot run on the demo traces | The command draws the canonical 100 of 10,000 samples; the tracked demo traces hold 5 | `ValueError: Sample larger than population` | Not a bug of the demo; stated in the tracer README |
| No scheduler command runs without a Gurobi licence, not even on the tracked layers | The four tracked schedules in `examples/schedules/loas/` carry no digest of the hardware file or the map space, so `solve-trace` cannot recognise them as up to date and solves them again | A reader without a licence can run the whole demo (the one-shot run reads the schedule files directly and checks only that they exist) but cannot run `solve`, `enumerate` or `solve-trace` | Regenerating the tracked schedules with digests needs the licence (section 3.6) |
| One native check fails | `src/lays/cachesim/native/tests/` `test_config.cpp` opens `zoo/fig12_edp/configs/production_cache_b.json`, which was not in the tree | 1 of 370 checks of `test_config` failed in every native test run, before and after every row | Closed by `af05fc7`: the file is tracked, and `test_config` passes all 386 checks. The 16 more are those that the failure skipped |
| `lays` is not installed in the conda environment | The environment `lays` holds no install of the package | Every command needs `PYTHONPATH=src` or `pip install -e .`; the README says so | Nothing to fix; stated for the reader |
| Notes under `zoo/` cite documents that left | Four energy notes of `zoo/fig12_edp/docs/`, `zoo/cache_dse/docs/plan.md`, `zoo/sensitivity/docs/plan.md` (which also names the old `tracer/cli.py`) | They are dated plans and were left as written. Two citations point at measured numbers that no README carries; those are readable at the tag only | The owner decides when the rows of those tasks are reached |
| A shared figure script needs Python 3.12 | `zoo/common/fig12_roofline.py` nests quotes of the same kind inside an f-string, near line 820 | Under Python 3.11 the file is a `SyntaxError`, and with it the two roofline tasks that import it | The root README asks for Python 3.12 since `f83f40f`; the pins of `requirements.txt` need it too (scipy 1.18.1 needs 3.12, numpy 2.4.6 needs 3.11). Decided on 2026-12-24, the owner left it to the manager: `pyproject.toml` keeps `requires-python >=3.10`, because it describes `lays` alone, and the root README says why the two differ (`86a9ee0`) |
| A docstring that the code contradicts | `zoo/fig5_reuse_distance/plot.py`, line 7, says the plot has a min-max band | The code draws the mean alone, as its own comment says | One docstring line. It stands: R7 did not touch it; the task's README describes the code |
| A second docstring that the code contradicts | `zoo/eval_spad_cache/plot.py` says cacheB is excluded | The code draws cacheB, hatched. The task's README describes the code | One docstring line, or the owner's word on which is meant. It stands: R7 did not touch it |
| A fallback path that points one level too high | `zoo/cache_dse/jobs/stokes/run_cache_case.py`: the fallback for the repository root resolves to `<repo>/zoo` | Used only when a manifest has no `repo` field; all three manifest writers set it | One path level |
| The provenance note names one folder whatever it is told | `zoo/common/fig12_roofline.py` wrote a list of generated files with a fixed folder (`zoo/eval_roofline/results/`), not the folder given by `--output-dir` | The note written by `zoo/eval_spad_cache/run.py` named the other task's folder | Closed by `3b39e80`: the list names the folder the files are written to. The one tracked note, `zoo/eval_roofline/docs/fig12_provenance.md`, is a record of an older run and is not edited; its lines 90 to 93 name `zoo/roofline/outputs/` and the two files of the plot that Z10 cut |
| A tracked result that a fresh run will not match | `zoo/demo_l2pf/results/loas/results.csv` | It uses the policy names `next_burst` and `next_tile` for what the code calls `next_access` and `distance_aware`, and it predates three cachesim commits that change prefetch behaviour (`05b9832`, `a7d0234`, `08f7369`). Measured: the full run at the untouched commit `7272bb2` already differs from the tracked file in all 80 rows. The NoC baseline cycles are 10% to 15% higher in every row, and the cache cycles are between 0.52 and 2.37 times the tracked value. The same run after row Z19 is byte-identical to the one at `7272bb2`, so no row of the reconstruction caused the difference | Done on the owner's decision of 2026-12-16: both files are replaced by the cluster run's output (`9e489aa`, a data refresh, not a reconstruction row). The old files are readable at the tag |
| Figures cannot be reproduced byte for byte on the reconstruction cluster | The plot scripts ask for Gill Sans and fall back to DejaVu Sans here | A redraw differs from every tracked PNG and PDF. Rows compare a redraw before the move with a redraw after it, and leave the tracked figures as they are | Nothing to fix; stated for the reader |
| The README of Figure 1 and its plot script disagree | `zoo/fig1_energy_profiling/README.md` named the conda environment `gurobi` for the plot; the docstring of `plot.py` said `base`. The README's opening described an older figure (VGG16 on three accelerators) | A reader could not tell which environment draws the figure | Closed in row R7 by `8e06273`: both name the environment of the root README's Installation, and the README opens with what `plot.py` draws |
| Three comments name a file that does not exist | `src/lays/cachesim/native/tests/run_cli.sh` line 4, `sweep_cli.sh` line 5, `v1_pipe.sh` line 7 named `examples/to_stream.py` | Comments only | Closed in row R7 by `20e4793`: they name `examples/weight_trace/to_stream.py` |
| Fixture tests of Figure 12 that cannot pass | Tests that read `receipt_fixture.json`, a file that was never tracked | They fail before and after every row | Track a fixture or remove the tests; the owner decides |
| The Delta count job writes beside the code | `zoo/fig12_edp/jobs/delta/run_counts.sbatch` writes its log and CSV to `zoo/fig12_edp/src/counts/`, the mechanical follow of its old folder | Output lands in a source folder | The job file is unchanged on this branch; see finding 5 of section 3.7 |
| A rerun output that nothing ignores | `zoo/fig12_edp/run.py` with its default output writes `zoo/fig12_edp/demo/cases/` | Untracked files appear in `git status` after a rerun | Closed: three root ignore lines (`8daf3be`), which also cover `demo/selection_*.json` and `demo/results.csv.part` |
| Five links from the energy model to Figure 12 | `zoo/archx/zoo/snn_edp/docs/manual_check_map.md` links to `fig12_edp/counts/*.py`, which moved in Z8 while `zoo/archx/` was not to be touched | Broken from `6c22a1b` until row Z4, which rewrites them | Fixed by Z4 |
| A self-check of the energy model that passes only on one machine | `zoo/snn_edp/inputs/characterization/nangate45_memory.py --check` compares against `memory_prices.json`, which keys the CACTI source hashes by the absolute path of the checkout it was made in | The check fails in every other checkout, before and after Z4. With that prefix mapped, all 4,692 values match before Z4; after Z4 one differs, the script's own hash, because its path line to `cacti7` changed | Closed by `354f702` (owner's decision of 2026-12-16): the script may build CACTI 7, and `--check` compares every number and every source file hash, reading the record's keys by their path in the `cacti7` folder and without the binary. It exits 0 on any checkout. The record itself keeps its bytes, see section 2.5 |
| Wording about archx that is no longer exact | The model README's "its containing archx tree must include the backend alongside `zoo/`" and a column title; the help text and docstring of `zoo/common/fig12_roofline.py` ("vendored archx") | Text only | Rewritten in Z6 (`b6d9c7f`). One generated document, `zoo/eval_roofline/docs/fig12_provenance.md` line 72, keeps "reads the vendored archx" until it is regenerated |
| Confidence intervals fall back to 1.96 without a word | `_ci` in `zoo/common/fig12_roofline.py`; the same branch is in `zoo/eval_scaling_sim/src/aggregate.py` and `zoo/cache_dse/jobs/stokes/aggregate.py` | When scipy is missing, the factor is 1.96 in place of Student-t (2.074 at n = 23), and no message says so. The means do not change | scipy is in `requirements.txt` since `6f8b20c`. The fallback itself stands |
| Tracked summaries made without scipy | `zoo/cache_dse/results/`: `summary.csv`, `summary_asap7.csv` and the summary rows of `cache_dse_asap7.csv` | Their intervals used 1.96 at n = 10, where Student-t gives 2.262, so the error bars of `cache_dse.pdf` and `cache_dse.png` were about 13% too narrow. The tornado figure is not affected: its script has its own constant, 2.262 | The summaries are remade on the owner's decision of 2026-12-24 (`438d8e5`): 18 interval cells per file, each multiplied by 2.262/1.96, computed from the per-sample columns because the raw rows are not tracked. The old files are readable at `f97ff4e` and at the tag. Closed by `8d10480`: the ten-bar figure `cache_dse.pdf` and `cache_dse.png` is redrawn from the remade `summary_asap7.csv`, and its error bars are 15.4% longer. The upper limit of each axis follows the longer error bars, so the bars move by at most 0.04 pt on the page; their values are the same |
| The Figure 2 README called the y axis logarithmic | `zoo/fig2_hw_n_sweep/README.md` | The code draws a linear axis from zero | Closed by `db6abaf`. The owner confirmed on 2026-12-24 that the axis is linear |
| One capture of Figure 2 is not in the public trace store | `A04/sdt_2_512_T4_n500`, compared by sha256 with the dataset's file listing at revision `5293b07339fd79acdf9926e5ea1a4de8dd98fa01` | None of its 16 arrays is there, so the SDT series cannot be remade from the store. The store's `A04` folder holds `sdt_2_512_cifar100_T4_n500`: 16 arrays, the same total size, other hashes. All arrays read for the other three networks are there (ResNet19 15, VGG16 13, VGG8-DVS 6) | Stated in two READMEs (`10a2271`). The capture was not found on Delta on 2026-12-24; the tracked `provenance.json` of the figure records it at a path on Stokes. Open for the owner: upload the capture, or leave the statement |
| Six files that code reads were on no branch or tag; three are left | Figure 12: `zoo/fig12_edp/configs/production_cache_a.json`, `production_cache_b.json`, and `zoo/wt500_campaign/jobs/stokes/shards/shards.json`. Figure 1, in `zoo/fig1_energy_profiling/outputs/`: `fig1_numbers.csv`, `resnet19_fig1_numbers.csv`, `resnet19_energy_validation.json` | `zoo/fig12_edp/run.py` stopped without the first three; the plot of Figure 1 cannot be drawn without the other three | The three of Figure 12 are tracked since `af05fc7`; `run.py` now stops at the 500-sample traces, which are not in git. The three of Figure 1 are still on no branch or tag, and the README states it. `fig1_numbers.csv` (VGG16) was found on Delta and copied to the reconstruction cluster on 2026-12-24, outside the repository; the two ResNet19 files were not found on Delta. Open for the owner: the two ResNet19 files, and whether the three enter the repository |
| No tracked file gives the paper's title or venue | The root README | It says "the paper" without a name. It also says "number not stated" for four figures (`eval_scaling`, `cache_dse`, `eval_spad_cache`, `eval_roofline`) and for the power and area table | Open for the owner: the title, the venue and the numbers |
| No licence file | The repository | A reader finds no licence file that says how the code may be used | Open for the owner |
| The name `demo` is still inside `zoo/fig12_edp/` | `demo/all_bench/`, `demo/layer8_dummy/`, and the default output `demo/` of `run.py` | Rule 15.17 says the name leaves the task; the rename is not applied. The first two paths were kept by the owner's decision of 2026-12-11 (section 4.0) | Open for the owner: rename, or keep the name |
| A record names another hash for the setting of cache B | `zoo/snn_edp/inputs/characterization/STRUCTURAL_AUDIT.json` gives a sha256 that starts with `fb4519d0` for `production_cache_b.json`; the tracked file has `4d89ff61` | None on a result: every accounting record of the 23 samples carries the hash of the tracked file. The audit is an older snapshot. Its hashes of three `cachesim` source files are those of the commit before `81ee1e5`, which added the next-line prefetch that cache B uses. The content of the earlier file is not known | Nothing to fix; a record file is not edited |

### 2.9 How a zoo row is checked

A zoo row moves files with `git mv` and changes path lines only: a path constant, an import path, a default folder. A new `run.py` only starts the task's existing steps in the order the task already documents. Each row was checked on the login node, before and after, with what the task allows:

- every Python file compiles, every shell file passes `bash -n`, and every script with a main guard imports;
- the task's own tests give the same outcome per test id;
- every moved data file has the same sha256;
- where the task's inputs are tracked, the plot script is run on a scratch copy before and after the move: the printed text and the PNG are byte-identical, and the PDF differs only in its creation date;
- every default folder of a moved script is listed before and after, and resolves to the same files.

What no row could check here:

| Task | Not checked | Why |
|---|---|---|
| `zoo/eval_roofline/`, `zoo/eval_spad_cache/` | Any redraw, until 2026-12-24 | The raw campaign rows were on another cluster, and no extract is tracked. In place of a redraw: both scripts stopped at the same missing file before and after, and the EDP ratios over the 23 tracked Figure 12 files are identical. Closed on 2026-12-24: on the raw rows, `7272bb2` and `18e1096` give the same figures (section 2.3, row Z10) |
| `zoo/eval_scaling/` | The rewrite of `sched_scaling.csv` by `plot.py` | It needs the solved schedules, which need the Gurobi licence. In place of it: the redraw from the tracked CSV is byte-identical, and the CSV's normalized columns recomputed with `plot.py`'s formulas match on all 30 rows |
| `zoo/fig3_design_space/` | `run.py` as a whole, the baselines, the consistency check | Gurobi licence. The first step (`enumerate.py`) was rerun and rewrites `schedules.csv` byte-identically |
| `zoo/cache_dse/jobs/stokes/`, `zoo/eval_scaling_sim/jobs/` | Any job | Job code for other clusters: syntax and import checks only |
| `zoo/fig5_reuse_distance/` | `run.py` | No trace on this cluster; the loop that made the 130 CSV files is recorded by no tracked script |
| `zoo/wt500_campaign/` | The generator itself | Gurobi licence. In place of it: the 749 tracked schedules match the manifest with 0 mismatches, and the moved hardware file and the five map spaces are byte-identical |
| `zoo/fig1_energy_profiling/` | Any step and the figure | The number files are on another cluster, and 6 of 28 tests need native binaries that are not built here. `run.py` was checked with stubbed commands: five commands in the documented order |
| `zoo/fig12_edp/` | Any case of the campaign | Traces and the energy model's backend are not usable on this cluster. In place of it: every script compiles and imports as before, 229 test ids keep their outcome (155 pass, 39 fail, 35 error, the same before and after), and the lists of hashed files cover the same files |

Three choices the manager made in these rows, open to the owner: no root `.gitignore` line hides new files in `zoo/fig3_design_space/results/` (the folder holds tracked results); the notes `rq2_rewrite.md` and `scaling_mock.*` went with `zoo/eval_scaling_sim/`; hand-written captions and records of past runs keep their text, including old paths.

## 3. Part 2: the staged work

Seven items are staged. Items (a) to (c) are new work that changes results on purpose. Item (d) is a list of parameter questions. Items (e) and (f) are things that could not be done from the reconstruction cluster; (f) is done since 2026-12-24. Item (g) is the part of row Z20 that cannot be tried from the reconstruction cluster: the cluster job files (section 3.7).

| Item | What | Changes paper results | Needs |
|---|---|---|---|
| (a) | The NoC timing of `cachesim` | Yes: latency of the cache designs, and their energy if fill hops are charged | Decisions 1 to 8 of section 3.1.9 |
| (b) | The redesign of the scalability evaluation | Yes: it replaces the study behind the scaling figure | The Gurobi licence, new schedules, the trace store |
| (c) | The sensitivity study | It adds a result that does not exist yet | Its open questions Q4 to Q12 |
| (d) | Open parameter questions | Yes, each one | The owner's and the supervisor's decision |
| (e) | The 500-sample runs | Yes: every evaluation number moves from 23 or 10 samples to 500 | Stokes, Delta, DeltaAI |
| (f) | The Gurobi licence: it works again since 2026-12-24, and the reference solve is made | No | Nothing more |
| (g) | The cluster job files and rule 8 | No result; it changes which checkout a job runs and where it reads and writes | A first job on each cluster to test it; the owner's decisions on the Stokes stage folder and the three trace sets |

### 3.1 (a) The NoC timing of cachesim

**Decided.** The change is new work after the reconstruction and is not a reconstruction row, because it produces new numbers on purpose. The structure is taken from gem5 and the numbers from `nocsim`. Steps 1 and 2 below are built whichever way decision 1 goes. The cost of the request trip is one setting, and until it is discussed its default follows the owner's preference (the request is free). Flit-level detail (virtual channels, credits) is not planned.

**Open.** Decision 1 (distance only, or distance and shared links) is left to the supervisor; the owner prefers distance only. Decision 3 (does the request trip cost time) is pending; the owner prefers that it is free. Decisions 2, 4, 5, 6 and 8 have a recommendation in the plan and no recorded answer. Decision 7 (when) is answered in part by the owner's instruction to stage this work for a later branch; that it should be the first new work, before the 500-sample runs, is the plan's recommendation.

The plan was started on 2026-12-09 from a reading of the code at `7272bb2`. Nothing in the repository was edited by it. Paths in this section are inside `src/lays/cachesim/native/` unless they start with another folder. Line numbers are those of `7272bb2`.

#### 3.1.1 What cachesim models today

The engine already models time. It is a discrete-event simulator, not a hit-and-miss counter. It has an event queue (`src/core/engine.cpp` lines 148 to 174), ports with a latency and a minimum spacing between two accepts (`src/core/port.cpp` lines 55 to 59), miss registers that are released only when a fill event arrives, and a core model in which a late fill delays the next access. So the change is not "add timing". It is "make the existing timing depend on where a node sits and on what else uses the network".

How a weight fetch is timed today. All values are in cycles and are the same for every node.

| Step | Delay today | Where |
|---|---|---|
| The core asks its L1 | `l1_latency` = 0 | `src/core/engine_core.cpp` lines 214 to 219 |
| An L1 miss travels to the shared L2 | wait for the one L2 port, then `l2_latency` = 2 | `src/core/engine.cpp` lines 351 to 359 |
| An L2 hit returns to the L1 | `l2_to_l1_latency` = 0 | `src/core/engine.cpp` line 555 |
| An L2 miss goes to DRAM | wait for the one DRAM port, then `l2_miss_latency` = 24 | `src/core/engine.cpp` lines 576 to 578 |
| A DRAM fill returns to every waiting L1 | `l2_to_l1_latency` = 0 | `src/core/engine.cpp` line 677 |

The values 0, 2, 24 and 0 are those of `examples/cache/base.json`. The plan found no derivation of them from the NoC or from the DRAM model; the only source named is a plan document.

What `nocsim` does for the same weights without a cache. In `src/lays/nocsim/eventsim/EventSim.h` a weight transfer from the global buffer to a node takes (hops + 4 x packets) cycles (line 171). It holds every link of its route for that whole time, and all transfers from the global buffer go one after another. A transfer that touches DRAM takes ceil(packets x 0.25) cycles and no hops (lines 141 to 145).

The two simulators never meet. `nocsim` never reads the cache result, and `cachesim` never reads the NoC transactions. A search for "NoC" or "hop" in the C++ engine finds nothing. In the results, the cycle count of a cache design is the `cachesim` `total_cycles` alone, and that of the scratchpad design is the `nocsim` `total_cycles` alone (`zoo/archx/zoo/snn_edp/run.py` line 57).

The plan could not check the two production cache settings `zoo/fig12_edp/configs/production_cache_a.json` and `production_cache_b.json`, which were not on the branch then. They are since `af05fc7`. Both set `l1_latency` 0, `l2_latency` 2 and `l2_miss_latency` 24, the values of `base.json`; the tracked demo rows show the same values.

#### 3.1.2 Where the NoC is missing

| # | Gap | Today | What the NoC model says |
|---|---|---|---|
| 1 | Distance | Every node reaches the L2 in 2 cycles | In the 16-node LoAS layer, the global buffer is 1 to 16 hops away, depending on the node |
| 2 | Line transfer time | The L2 hands one 64-byte line per cycle to any node | A 64-byte line is 2 packets of 4 flits: 8 cycles on a link, plus the hops |
| 3 | Contention between nodes | Fills of different nodes share only the L2 port and the DRAM port | They share mesh links, and the global buffer sends one transfer at a time |
| 4 | Other traffic | Not present | Partial sums and membrane potentials use the same links |
| 5 | Return path | 0 cycles | The fill travels back over the same hops |
| 6 | DRAM path | 24 cycles fixed, one line per cycle | 0.25 cycles per 32-byte packet, no fixed part; the two models disagree |
| 7 | Prefetch timeliness | Judged against the delays above | A prefetch that is on time at 2 cycles can be late at 2 + hops + 8 |
| 8 | Energy | Cache designs are charged no weight hops (`zoo/archx/zoo/snn_edp/model.py` lines 84 to 85) | Every line that moves from the L2 to an L1 crosses routers and links |

Gaps 1, 2, 3, 5 and 7 change the latency of the cache designs. Gap 8 changes their energy. Gaps 4 and 6 are about consistency between the two simulators.

#### 3.1.3 The method: structure from gem5, numbers from nocsim

The plan read the public gem5 repository on 2026-12-09 (branch `stable`, commit `9d368896`, version 26.0; only `src/mem`, the testers and the topology files; nothing was built or run). The plan's author checked the quoted lines against the source; the rest is a reading pass. Paths in this subsection are inside the gem5 tree.

The main lesson: gem5 never computes a miss latency with a formula. A miss is a chain of timed events, and its latency is the time between the request and the event that completes it. The network adds delay to the events on the way, and a busy link makes a later message wait. `cachesim` is already built this way, so gem5's method fits it without a redesign.

gem5 offers three levels of network detail.

| Level | What a transfer costs | What makes transfers wait | What it ignores |
|---|---|---|---|
| Classic crossbar (`src/mem/xbar.cc`) | A fixed delay written onto the packet, plus ceil(bytes / width) cycles for the payload (lines 121 and 137 to 139) | One packet at a time per destination; the path is held until the packet is through (`occupyLayer`, lines 168 to 181) | Distance. Every cache is equally far from the next level |
| Ruby with the simple network (`src/mem/ruby/network/simple/`) | Router delay plus link delay for every hop of the route | A byte budget per link and cycle; a large message uses the budget of the following cycles (`Throttle.cc` lines 196 to 241) | Flits, buffers inside routers |
| Ruby with Garnet (`src/mem/ruby/network/garnet/`) | The message is cut into flits, ceil(bytes / flit size) (`NetworkInterface.cc` lines 386 to 387); each flit passes each router's pipeline | Virtual channels, credits, switch arbitration | Little; about 4,000 lines of C++ |

Six mechanisms carry the timing in gem5. `cachesim` already has four of them.

| # | gem5 mechanism | Where in gem5 | In cachesim today |
|---|---|---|---|
| 1 | Each miss in flight has a ready time; a second access to the same line waits for the rest of it | `src/mem/cache/queue_entry.hh` lines 74 and 90 to 91; `cache.cc` lines 819 to 820 | Yes. Miss registers are released by fill events |
| 2 | Messages come in two sizes: control (8 bytes) and data (the line plus 8 bytes) | `src/mem/ruby/network/Network.cc` lines 66 and 166 to 187 | No. A request and a fill are not messages and have no size |
| 3 | A message pays per hop over a real topology; a mesh uses X-then-Y routing | `configs/topologies/Mesh_XY.py` lines 149 to 212; `garnet/RoutingUnit.cc` lines 235 to 285 | No. This is gap 1 |
| 4 | A link or path that is busy delays the next message | `xbar.cc` lines 168 to 216; `Throttle.cc` lines 189 to 244 | Only for the L2 port and the DRAM port. This is gap 3 |
| 5 | A prefetch is a miss in flight like any other; a demand access that arrives before it lands waits for the rest and is counted as late | `src/mem/cache/base.cc` line 400; `prefetch/base.cc` line 163 | Yes (`pf_timely`, `pf_late`). It becomes correct by itself once the delays are right |
| 6 | When the miss registers are full, the requester is held back; a trace is replayed with its later accesses shifted by the stall | `base.hh` lines 1175 to 1191; `src/cpu/testers/traffic_gen/trace_gen.cc` lines 110 to 114 | Yes. The next access of a core is issued after the previous one is served |

So two mechanisms are missing (2 and 3) and one is incomplete (4).

Two more things gem5 does that the plan wants to copy:

- It separates travel time from waiting time. Garnet reports the delay in the network and the delay in queues as two numbers (`NetworkInterface.cc` lines 161 to 166). The same split tells us here whether distance or sharing costs more.
- It keeps the delay parameters of the protocol apart from those of the network. The cache protocol has its own small delays (`l1_request_latency := 2`, `to_l2_latency := 1` in `MESI_Two_Level-L1cache.sm` lines 47 to 49), and the network adds its own. `cachesim`'s `l2_latency` and `l2_to_l1_latency` can keep the first role.

**The idea in one paragraph.** From gem5: a request and a fill become messages with a size, each travels a route of hops, and a busy link delays the next message. From `nocsim`: the mesh shape, the X-then-Y route, the position of the global buffer, the cost of a transfer (hops + 4 x packets cycles) and the rule for a busy link. The second half matters as much as the first. The scratchpad design is timed by `nocsim`, so a cache design timed by different network rules would not be comparable with it. The L2 takes the place of the global buffer, at the same port of the mesh. DRAM stays behind it with no hops, as in `nocsim`.

The pieces needed are already in the code. Each core of the weight stream is one mesh position, and the stream header carries the mesh shape. A comment in `src/lays/nocsim/schedule/tiles.py` (lines 54 to 58 at `7272bb2`; after Part 1 the file is `src/lays/formats/shared_tiles.py`) says the core order was chosen "if a later stage wants NoC-hop consistency".

#### 3.1.4 What a weight fetch costs after the change

For the 16-node LoAS example, with `nocsim`'s rule and a 64-byte line (2 packets):

| Step | Today | After, nearest node (1 hop) | After, farthest node (16 hops) |
|---|---|---|---|
| Request from the L1 to the L2 | 0 | 1 + 4 = 5 | 16 + 4 = 20 |
| L2 lookup | 2 | 2 | 2 |
| Fill from the L2 to the L1 | 0 | 1 + 8 = 9 | 16 + 8 = 24 |
| L2 hit, total | 2 | 16 | 46 |

These are the delays with an empty network; waiting for busy links comes on top. The request row assumes that the request is charged (reading B of section 3.1.11). The farthest node is 16 hops away because this layer's mesh is a chain of 1 by 16, see section 3.1.6. How much the change moves whole-model latency depends on how many accesses miss in the L1 and how many of those the prefetcher hides. That is measured in step 2 and not guessed in the plan.

#### 3.1.5 How the numbers are built

- **Flit.** What one link carries in one cycle: 64 bits, 8 bytes (`src/lays/nocsim/core/transaction.py` line 36).
- **Packet.** 4 flits, 32 bytes (`src/lays/nocsim/eventsim/constants.h` line 5). Data is rounded up to whole packets. `nocsim` leaves the header flit of a packet out of its timing.
- **Cost of a transfer.** The links on the route, plus 4 cycles per packet (`eventsim/EventSim.h` line 171). A 64-byte line is 2 packets: hops + 8. A request is 1 packet: hops + 4.
- **Where the L2 sits.** At the global buffer's port, which is one step outside the grid, below one corner: port X * Y, position (0, Y) (`core/noc.py` line 78, `eventsim/NoC.h` line 23). On a 4 by 4 mesh the nearest node is 1 hop away and the farthest 7.
- **The 2 cycles of the L2.** The plan keeps `l2_latency` = 2 as the L2's own lookup time and adds travel around it. This is the plan author's assumption. Today the 2 is the only delay between an L1 miss and its fill, and no record says whether it was meant to include travel. If it was, the lookup must become smaller once travel is modelled, or part of the path is counted twice.

#### 3.1.6 The mesh is not always 4 by 4

`nocsim` builds the mesh shape from the schedule of each layer: X = T x WO x HO and Y = CIN x KW x KH x COUT of the spatial factors (`src/lays/nocsim/sim.py` lines 393 to 394). A schedule that spreads only the output channels over the 16 nodes gives a chain of 1 by 16, where the farthest node is 16 hops from the global buffer. The paper says the system is a 4 by 4 mesh. Not checked yet: how many of the 749 campaign schedules give a chain and how many a square. `cachesim` reads the shape from the weight stream, so it will use the same shape as `nocsim` for each layer, whatever that is.

#### 3.1.7 The three steps

Each step is checked on its own.

| Step | What it adds | gem5 counterpart | Size |
|---|---|---|---|
| 1 | A switch `noc_model` with the value `none`. Nothing else changes | none | Small. Proves that the switch itself changes no number |
| 2 | `noc_model = distance`: a request and a fill pay hops and transfer time, per node, on an empty network | Classic crossbar delays, plus the topology of the mesh files | About 150 lines of C++ and its tests |
| 3 | `noc_model = links`: every link has a busy-until time, and the L2 sends one fill at a time, as the global buffer does in `nocsim` | The simple network's link sharing | About 250 lines and its tests |

Garnet's level (flits, virtual channels, credits) is not planned. `nocsim` does not model them either, so it would make the cache design more detailed than the design it is compared with.

#### 3.1.8 Files and checks

Files inside `src/lays/cachesim/native/`:

| File | Change |
|---|---|
| `include/cachesim/config.h`, `src/config.cpp` | New settings: `noc_model` (`none`, `distance`, `links`), `noc_hop_latency`, `noc_flit_bytes`, `noc_flits_per_packet`, `noc_request_bytes`. The mesh shape is read from the stream header. With `none`, every result is the same as today |
| `include/cachesim/core/noc.h`, `src/core/noc.cpp` (new) | The mesh: position of a core, the X-then-Y route to the L2's port, the transfer time of a message, and in step 3 the busy-until time of each link |
| `src/core/engine.cpp` | Three places schedule an event with a fixed delay and get the network delay added: line 357 (request to the L2), line 555 (fill after an L2 hit), line 677 (fill after a DRAM fetch). Prefetch requests take the same path |
| `include/cachesim/core/request.h` | A new stall cause `Noc`, so that every stalled cycle still has exactly one cause |
| `src/instrument/stats.cpp` | New result columns: `noc_request_hops`, `noc_fill_packet_hops`, `noc_travel_cycles`, `noc_wait_cycles`, `stall_noc`, and the echo of the new settings |
| `tests/core/test_noc.cpp` (new), `tests/core/test_engine.cpp` | See the checks below |

The plan names the request setting `noc_request_bytes` in this table and `noc_request_packets` in its section on the request trip (section 3.1.11). Which name is used is not decided.

Files outside the engine:

| File | Change |
|---|---|
| `src/lays/nocsim/eventsim/constants.h` | Stays the one place for `FLITS_PER_PACKET`. `cachesim` reads the value from its settings, and one test asserts that the default equals this file |
| `examples/cache/base.json` and the grid files | Gain `noc_model`; which value is the default is the owner's decision (decision 8). After Part 1 the grid files include `examples/cache/khkw_grid.json` (my inference from row F1a) |
| `zoo/snn_edp/model.py`, lines 84 to 85 today (today the file is `zoo/archx/zoo/snn_edp/model.py`; the preview put it at `zoo/snn_edp/src/snn_edp/model.py`) | The cache designs are charged the hops of their fills, from the new column. The energy tables do not change (rule 12.3); only the count does |
| `src/lays/cachesim/README.md` | States the network model, its numbers and what it leaves out |

Not changed: the weight stream format, the tracer, the `nocsim` simulator, the command lines.

Checks:

| Check | What it proves |
|---|---|
| With `noc_model = none`, `make demo` gives the same `results.csv` as the reference run, and all 43 C++ test files pass unchanged | The change is invisible until it is switched on |
| With `distance` and all network numbers set to 0, the results equal those of `none` | The new code path adds nothing by itself |
| A 1 by 4 mesh with one access per core: each core's latency equals the value computed by hand | Distance and transfer time are right |
| Two cores miss in the same cycle and share a link: the second fill arrives later by exactly the first one's transfer time | Link sharing is right |
| The same prefetch is counted on time for the nearest node and late for the farthest | Prefetch timeliness follows the network |
| For a stream in which every access misses the L1 and hits the L2, the cycles spent on the network equal what `nocsim`'s simulator gives for the same list of transfers | The two simulators use the same network rules |
| Every stalled cycle has one cause, and the causes add up to the total stall | The accounting stays closed |

The first check can reuse the Part 1 tools of section 2.4 unchanged (my inference). Any edit under `src/lays/cachesim` also changes the source fingerprints of section 2.6 (my inference).

What the plan leaves out:

- **Other traffic on the same links.** Partial sums and membrane potentials share the mesh with the weights. `cachesim` does not know about them, and the plan does not add them. This is gap 4.
- **The DRAM path.** `cachesim` charges 24 cycles per line; `nocsim` charges 0.25 cycles per 32-byte packet. The plan does not pick one. This is gap 6, and section 3.4.
- **The two total cycle counts.** A project note says the cycle counts of the cache designs and of the scratchpad design "are not two measurements of one quantity" (`zoo/eval_scaling/docs/plan.md` lines 400 to 405). The note says the first covers the weight path only and the second covers the whole node, with partial sums, membrane potentials and the neuron update, and it concludes that a ratio between them is not a speedup. The headline results of the evaluation are such ratios. The NoC plan makes the weight path comparable. It does not make the totals comparable, and that is a separate point for the owner's decision.

#### 3.1.9 The eight decisions

The plan asks them one at a time, each on a concrete case. The third column is the recommendation of the plan's author. The fourth is the state recorded in the plan on 2026-12-09.

| # | Decision | Recommendation of the plan | State |
|---|---|---|---|
| 1 | How detailed: distance only (step 2), or also shared links (step 3)? | Both, built in this order | Open for the supervisor. The owner prefers distance only |
| 2 | Whose rule for a busy link: `nocsim`'s (a transfer holds its whole route for its whole duration) or gem5's (a byte budget per link and cycle)? | `nocsim`'s, so that both designs are timed by the same rule | Not decided. Asked only if decision 1 includes shared links |
| 3 | Does a miss request cost network time? In gem5 it does: a control message of 8 bytes. In `nocsim` there are no requests, because the global buffer pushes the weights | Yes, as one packet | Pending. The owner prefers the request to be free and wants it discussed later |
| 4 | Do the cache designs get charged energy for the hops of their fills? | Yes. Today they are charged none, which favours them | Not decided |
| 5 | The DRAM path: keep 24 cycles per line, or take `nocsim`'s rate? | Take `nocsim`'s, for the same reason as decision 2. It is a separate change with its own check | Not decided |
| 6 | Other traffic on the links (partial sums, membrane potentials): leave out, or add? | Leave out for now and state it. Adding it means that one simulator must see both kinds of traffic, which is a larger design | Not decided |
| 7 | When: before or after the reconstruction? | After it, as the first new work, and before the 500-sample runs | "After" follows from the owner's instruction to stage Part 2. The rest is not decided |
| 8 | Is `noc_model = links` the default once it exists, so that the demo's reference results change? | Yes, with the old numbers kept reproducible through `noc_model = none` | Not decided |

#### 3.1.10 Open for the supervisor: distance only, or distance and shared links

Recorded 2026-12-09. The owner prefers distance only and asked that the decision be left to the supervisor. The plan moves forward on the part both choices share: steps 1 and 2 are the same either way, and step 3 is built only if the supervisor chooses shared links. Nothing done for steps 1 and 2 is wasted by either answer.

Both choices make a far node wait longer than a near one. They differ only when two fetches are on the network at the same time.

- **Distance only.** The two fetches do not affect each other. Each takes the time it would take alone.
- **Distance and shared links.** A link carries one transfer at a time, so the second fetch waits until the first has left the links both need.

One example. Four nodes in a row with the L2 at the right end. Nodes A (4 hops away) and B (3 hops away) ask for a 64-byte line in the same cycle. A link carries 8 bytes per cycle, so a line takes its hops plus 8 cycles.

| | B's line arrives | A's line arrives |
|---|---|---|
| Today | cycle 2 | cycle 2 |
| Distance only | cycle 11 | cycle 12 |
| Distance and shared links | cycle 11 | cycle 23 |

What each choice means:

| | Distance only | Distance and shared links |
|---|---|---|
| A far node is slower than a near one | yes | yes |
| Many misses at once slow every node down | no | yes |
| Same network rules as the scratchpad design, which `nocsim` times with busy links | no | yes |
| When the cache rarely misses | same result | same result |
| When the cache misses often (a small L1, a weak prefetcher) | too favourable to the cache | realistic |
| Work | about half | all of it |

The argument for distance only (the owner's preference): it is the smaller change, it removes the largest error (every node 2 cycles from the L2), and the owner expects the effect on the final results to be small.

The argument for adding shared links (the plan author's recommendation): the two choices differ exactly where a cache looks worst, under heavy miss traffic, and the paper's cache study contains such cases on purpose, for example the variant with the L1 halved to 8 KiB. A reviewer can also ask why the scratchpad design waits for busy links and the cache design does not.

A way to decide with data: after step 2, step 3 can be run on the demo and on one variant with a small L1. If the cycle counts differ by less than a threshold the supervisor names, distance only is enough and the paper can say so with the number.

#### 3.1.11 Pending: is the request trip free

Recorded 2026-12-09. The owner's words: "I prefer reading A, the request is free. But also need to be discussed later. Pending the decision." The owner's principle is that `cachesim`'s network timing should align with `nocsim`.

A weight fetch has two trips: the request from the node to the L2, and the fill back. `nocsim` has no requests, because the global buffer pushes the weights. There are two readings of "align with nocsim":

- **Reading A (the owner's preference).** The request is free; only the fill costs time.
- **Reading B (the plan author's recommendation).** The request travels and is priced by `nocsim`'s rule as one packet.

For a 4 by 4 mesh and a 64-byte line, one access that misses the L1 and hits the L2:

| | Request | L2 lookup | Fill | Total |
|---|---|---|---|---|
| Today, every node | 0 | 2 | 0 | 2 cycles |
| Reading A, nearest node (1 hop) | 0 | 2 | 1 + 8 = 9 | 11 cycles |
| Reading A, farthest node (7 hops) | 0 | 2 | 7 + 8 = 15 | 17 cycles |
| Reading B, nearest node | 1 + 4 = 5 | 2 | 9 | 16 cycles |
| Reading B, farthest node | 7 + 4 = 11 | 2 | 15 | 28 cycles |

How the plan stays open: the cost of a request is one setting, `noc_request_packets`. The value 0 makes the request free and 1 charges one packet. Both readings are then one value apart, and no code depends on which is chosen. Until the discussion, the plan's default follows the owner's preference, 0.

#### 3.1.12 What the literature survey adds

The survey (`report.md`, dated 2026-12-10) answers seven timing questions from 15 papers whose evaluated systems have several independently computing cores or nodes that share a cache or memory over a network with distance. It was produced by automated readers: language-model agents read each PDF, and released code as text without running it, and a lead agent compiled the tables. Several answers come from code that is newer than the paper, which the survey marks "(code, newer)". Page numbers below are cited as the survey cites them ("PDF p." is a page of the author copy). No number below was checked against a PDF for this file; that check should come before any of them is cited in the paper (my recommendation).

Counts over the 15 papers of the core set:

| Question | What the 15 papers do | Values, with the survey's citations |
|---|---|---|
| Is distance to the shared cache charged? | All 15 charge it. 14 charge or measure it per hop; MemPool charges per hierarchy level | Simulated papers state 1 to 6 cycles per hop, most often 3 (4 papers: Jenga, PDF p. 9; Victim Replication, p. 339; Jumanji, p. 674; R-NUCA, p. 3). 1 cycle: ZSim (PDF pp. 8, 9), HammerBlade (RTL), OpenPiton (spec p. 42). 2: LAD (p. 6). 4: Jigsaw (p. 8). 5: Whirlpool (p. 12). 6: Stream Floating (p. 8). Simba measures about 10 ns per hop on silicon (PDF p. 5) |
| Link contention, or distance only? | 10 model link contention. The 5 that do not are all built on ZSim (ZSim, Jenga, Jumanji, Jigsaw, Whirlpool) | Contention reached 26% of L2 hit latency in Beckmann and Wood (p. 328); HammerBlade's bisection links "could be stalled as much as 50% of the time" (p. 9); MemPool's average round trip rises from 5 to about 6 cycles at 0.35 requests per core per cycle (p. 5) |
| Is the request trip charged as well as the data trip? | 14 of 15 charge both. Simba is the exception, because its shared buffer pushes data and nothing requests it | Stated in the paper by 7, inferred from the paper for 3, from code only for 4. LAD sends a 1-flit request and a header plus 8 flits for a 64-byte line (p. 6) |
| Contention at the shared cache itself? | 6 model a named mechanism (ports, banks, miss registers), 3 only a limit, 6 state none | ZSim: ports and 16 miss registers at the L3 (PDF pp. 7, 8). OpenPiton: 8 per slice (spec pp. 32 to 34). Simba: the shared buffer caps scaling at 8 processing elements (PDF p. 6) |
| The path from the shared cache to DRAM? | 5 use a fixed latency plus a bandwidth, 4 a DRAM timing model or simulator, 2 a fixed latency only, 1 states a bandwidth only, 3 have no DRAM | Fixed latencies run from 75 cycles (LAD, 75 ns at 1 GHz, p. 6) to 260 cycles (Beckmann and Wood, p. 321); Jigsaw and Whirlpool use 120 cycles plus 12.8 GB/s per channel (p. 8; p. 12) |
| Interconnect energy for fills and misses? | 8 charge it per transfer, 1 charges a flat power, 5 charge none, 1 states it in code only | Jenga: 63/71 pJ per router/link flit (PDF p. 9). MemPool: a remote load costs 12.71 pJ against 6.98 pJ local, of which 6.4 pJ is the interconnect (p. 12) |
| Where does the hit latency of the shared cache come from? | 7 give no source; only Jenga cites CACTI | Stated hit latencies run from 6 cycles (Beckmann and Wood, Victim Replication) to 20 cycles (Stream Floating, p. 8), most often 9. This project's L2 lookup is 2 cycles |

How this bears on the eight decisions of section 3.1.9:

| Decision | What the survey says |
|---|---|
| 1 (distance only, or shared links) | The split in the literature follows the simulator, not the year: every paper on ZSim charges distance only, and every paper on another simulator, RTL or silicon models contention. The survey recommends modelling contention at least on the links into the L2 node, and keeping a zero-load run as the ablation. |
| 2 (whose rule for a busy link) | The cheapest cited method is LAD's: a queue per router output port, with the packet's flit count as its service time (p. 6). The survey does not discuss `nocsim`'s rule, in which a transfer holds its whole route (my observation). |
| 3 (is the request free) | The survey says: "A free request has no precedent for demand misses, because Simba's push argument applies only to data that is pushed." It recommends a request of one header flit and a reply of a header plus the data flits. |
| 4 (energy for fill hops) | Eight of 15 charge interconnect energy per transfer. The survey recommends charging request and data flits per hop from the same energy table as the scratchpad design. |
| 5 (the DRAM path) | The survey recommends a fixed latency plus a per-channel bandwidth queue, quoted in ns and GB/s and tied to a named memory. See section 3.4. |
| 6 (other traffic) | Not addressed by the survey. |
| 7, 8 (when, and the default) | Not addressed by the survey. |

Three points of the survey go beyond the plan's eight decisions:

- **A single L2 has no precedent.** In 13 of the 15 papers the shared cache is split into banks or slices spread over the network, so misses of different cores go to different places. In this project all 16 nodes converge on one L2. The survey says that precedents for a distance-only network or an uncontended cache "were set under spread traffic" and carry over only with that caveat, and it lists "no single-endpoint precedent" as an open problem.
- **The per-hop value.** The plan takes `nocsim`'s cost, which is 1 cycle per hop plus 4 cycles per packet. The survey recommends 3 cycles per hop as the default and a sweep of 1 to 6. This is an open parameter question, see section 3.4.
- **The L2 lookup of 2 cycles** is below every stated value for a cache of megabyte scale in the set; only LAD's 256 KB slice, with a 2-cycle tag and a 4-cycle data access, comes close (p. 6). The survey recommends deriving the value with CACTI and stating that it excludes the mesh trip. This meets the plan's own caution about the 2 cycles (section 3.1.5).

The survey also computes a zero-load floor for a 4 by 4 mesh with 3 cycles per hop and LAD-style flits: 22 cycles of network time for an average node when the L2 sits at a central node and 28 when it sits at a corner, with 34 and 46 for the worst node, plus the L2 hit. The survey places the L2 at a node of the mesh (at most 6 hops from a corner); `nocsim` places the global buffer one step outside the grid (1 to 7 hops). The two sets of numbers are therefore not directly comparable (my observation).

Context only: the first round of the survey read 16 papers in full, and 12 of them are single accelerators whose processing elements sit next to one banked cache. They are kept out of every count above. Avalanche (ISCA 2025), the paper the owner named, is one of the 12. By the survey's reading it states no hit latency, describes no interconnect between its lanes and its cache banks, and models no contention other than a read-after-write conflict on the same output row (p. 1753). Its only timing facts are "128 GB/s, 16 x 64-bits HBM channel" (p. 1754) and a 1 GHz clock (p. 1755). It therefore adds no precedent for or against any of the decisions.

#### 3.1.13 Where it sits in the order of work

- The reconstruction keeps the C++ engine unchanged, and every row is checked by getting the same numbers. This change produces new numbers on purpose, so it is new work and not a reconstruction row.
- The plan says it should be done before the evaluation is rerun with 500 samples. Otherwise the long runs are made with the old timing and have to be repeated.

### 3.2 (b) The redesign of the scalability evaluation

**Decided.** The redesign is carried out after the reconstruction, on the reconstructed branch (owner, 2026-12-09; rule 15.14). It is new work and adds no reconstruction row. The two existing studies in `zoo/eval_scaling/` are reconstructed as they are, as `zoo/eval_scaling/` (the scheduler-only study behind the paper's figure) and `zoo/eval_scaling_sim/` (the simulation study) (rule 15.13). Experiment A is specified by the owner: four steps, equal compute and equal weight memory on both sides, up to 64 nodes and 4 MiB.

**Open.** Which claims the section makes, which networks, which platform gives the numbers, what the heuristic schedule is, and how much room the paper gives (questions 1, 4, 5, 6 and 8 of section 3.2.8). For experiment A: whether the scale-out side is drawn with scratchpad and with cache, the accelerators, and the sample count. Experiments B and C are proposals and are not decided. The task names are placeholders.

The plan's own status line (2026-12-09): draft for discussion; the literature search is complete (72 papers, 13 read in full).

#### 3.2.1 What the paper has today

Five pieces of the paper and the repository are about scaling. Two are in the paper, one was in it for a day, and two are planned and not built. Paths are those of `7272bb2`.

| Piece | Where | What it sweeps | State |
|---|---|---|---|
| Node scale-up | Paper `fig:spinalflow-saturation`; `zoo/fig2_hw_n_sweep/` | SpinalFlow only, node-level size N over 32, 64, 128, 256 and 512, on four networks | In the paper (motivation) |
| Memory scale-up against scale-out, scheduler only | Paper `fig:eval-scaling`; `zoo/eval_scaling/sched_scaling/` | Total weight memory over 128, 256 and 512 KiB; one node with a bigger scratchpad, or 1, 2 and 4 nodes; five architectures; VGG16 | In the paper (evaluation) |
| The same question, simulated, with a cache series | `zoo/eval_scaling/` top level | 1x, 2x and 4x memory; single node, 16 nodes with scratchpad, 16 nodes with cache | In the paper for one day, then replaced; results not in git |
| Searched schedule against a heuristic one | `zoo/eval_scaling/docs/rq2_rewrite.md`; a commented `\todo` in `08_evaluation.tex` | A time-batched order in the style of STEMS, run on the same hardware | Planned, not built |
| Sensitivity to layer size and sparsity | `zoo/sensitivity/docs/plan.md` | Synthetic layers | Planned, not built (rule 15.8; section 3.3) |

The numbers behind `fig:eval-scaling`, from `zoo/eval_scaling/sched_scaling/outputs/sched_scaling.csv`:

| Architecture | Speedup at 1, 2, 4 nodes | DRAM weight traffic at 1, 2, 4 nodes, relative to one node at 128 KiB | Single node at 128, 256, 512 KiB |
|---|---|---|---|
| SpinalFlow | 1.00, 2.00, 4.00 | 1.48, 1.00, 1.31 | flat at 1.00 in both |
| PTB | 1.00, 2.00, 4.00 | 1.48, 1.00, 1.31 | flat at 1.00 in both |
| LoAS | 1.00, 2.00, 4.00 | 1.50, 1.00, 1.02 | flat at 1.00 in both |
| Prosperity | 1.00, 2.00, 4.00 | 3.24, 2.04, 0.63 | flat at 1.00 in both |
| GustavSNN | 1.00, 2.00, 4.00 | 1.00, 1.00, 1.00 | flat at 1.00 in both |

The figure's sweep in detail (from the plan tab "Experiment setups"): 5 accelerators, 2 ways of scaling, 3 steps, so 30 points, each solved for 13 VGG16 layers, 390 schedules, no input samples.

| Step | One node, scratchpad | Several nodes |
|---|---|---|
| x1 | 128 KiB | 1 node of 64 KiB, global buffer 64 KiB |
| x2 | 256 KiB | 2 nodes of 64 KiB, global buffer 128 KiB |
| x4 | 512 KiB | 4 nodes of 64 KiB, global buffer 256 KiB |

#### 3.2.2 Weak points the plan sees in today's figure

These are the plan author's reading of the numbers, not yet anything a reviewer said.

- **The speedup is the node count.** The single-node delay is the same number, 311,437,312, for all five architectures, and the multi-node delay is that number divided by the node count to four digits. The figure shows that the analytic model divides the work by the number of nodes; it shows no cost of communication, contention or imbalance.
- **The single-node line does not move.** Both metrics are identical at 128, 256 and 512 KiB for every architecture. The earlier plan (`docs/plan.md` section 3) measured the same on another grid and traced it to a capacity limit that never binds. Whether that is also the reason on this grid has not been checked.
- **Three points, and at most four nodes.** The hardware setup of the paper is a 4 by 4 mesh of 16 nodes, and the figure stops at 4.
- **One network.** Only VGG16 is scheduled.
- **No simulation and no cache.** The figure's own placeholder text names a multi-node cache series; the data has two series and comes from the scheduler alone.
- **No baseline schedule.** Nothing shows what the search adds over a simple schedule as the system grows.
- **One sentence does not match the data.** The text says scale-out "falls back to parity at 256 KiB"; Prosperity is at 2.04 times there.

#### 3.2.3 How other papers evaluate scalability

The search followed the paper-survey workflow. It found 963 records, 640 after removing duplicates, and kept 72. Thirteen were read in full, one reader per paper. The report, the notes and the search record are in `/home/<account>/survey-output/scalability-evaluation` (`phase6_report/report.md`, `phase3_deep_dive/notes/`, `search_log.md`). The plan says every citation link in the report was checked against the paper list and passed. That folder was not read for this file.

| Paper | What grows | What is fixed | Range and points | Workloads | How the limit is explained |
|---|---|---|---|---|---|
| DaDianNao, MICRO 2014 | Chips | Per-chip design, workload | 1, 4, 16, 64 | 10 layers and one network | Time split into communication and computation; a per-layer table |
| SCALE-Sim, 2018 and ISPASS 2020 | One big array, or many 8 by 8 arrays | Total processing elements | 64 to 16384, 5 points | 7 networks | Not explained |
| Tangram, ASPLOS 2019 | Tiles | 16384 elements and 8 MB in the main comparison | 16 to 1024 engines, 4 points | 8 networks; the sweep on one | Energy split by component |
| Simba, MICRO 2019 | Chiplets | Per-chiplet design | 1 to 32 | 53 layers of ResNet-50, and DriveNet | One cause at a time, measured on silicon |
| Eyeriss v2, JETCAS 2019 | Processing elements | Workload | 256, 1024, 16384 | 3 networks | Network bandwidth, in prose |
| Gamma, ASPLOS 2021 | Processing elements; cache size | Other parameters | 8 to 128; 0.75 to 12 MB; 5 points each | 37 matrices | Traffic split by cause against a lower bound; bandwidth use |
| CoSA, ISCA 2021 | (scheduler paper) | Hardware | 4 by 4 and 8 by 8 | 65 layers of 4 networks | Second simulator; time per layer |
| Gemini, HPCA 2024 | Number of chiplets and cores | Total compute | 1 to 64 chiplets at 3 compute levels | 5 networks | DRAM access per step; cost reported |
| Cocco, ASPLOS 2024 | Buffer capacity; cores | Workload | 128 to 3072 KB in 64 KB steps; 1, 2, 4 cores | 9 networks | Asserted |
| SoMa, HPCA 2025 | Buffer and DRAM bandwidth | Compute | A grid of 332 points | 6 workloads | A bound marked on every bar |
| Prosperity, HPCA 2025 | Tile size only | One unit of 128 elements | 6 to 7 points | 16 network and dataset pairs | No scaling experiment |
| STEMS, IEEE TC 2025 | Memory on one core | Workload | 3 sizes | 3 networks | Traffic by data type; the floor is stated |
| Hoefler and Belli, SC 2015 | (reporting rules) | | | | Bounds must be shown |

Six things the strong evaluations share:

1. They say what is fixed and name the kind of scaling. Eyeriss v2 names strong scaling "for the same problem size". Simba names weak scaling. SCALE-Sim's caption fixes the total number of processing elements.
2. They sweep until scaling bends. The ranges are 64 times (DaDianNao, Eyeriss v2, Tangram), 256 times (SCALE-Sim), 32 times (Simba) and 16 times (Gamma), mostly with four or five points.
3. They use several networks, and the answer changes with the network. SCALE-Sim's preference flips for one of seven networks. Simba's 53 layers fall into three classes: 24 improve up to 32 chiplets, 12 stop at 8, and 17 get worse at 32.
4. They explain the bend with a breakdown. DaDianNao splits time into communication and computation. Gamma splits traffic by cause and reports how much of the memory bandwidth is used.
5. They compare with a bound. Gamma's traffic is 7% above the traffic that unlimited on-chip memory would need. SoMa is 3.1% from its bound on average. STEMS states the DRAM floor.
6. Scheduler papers report search cost and a second platform. CoSA needs 4.2 s per layer against 379.9 s for the search baseline. Re-scored on a cycle-exact simulator, that baseline's lead over random search falls from 3.5 times to 1.3 times.

Three things nobody has done:

1. Scale-up against scale-out at equal total memory. SCALE-Sim fixes processing elements and leaves memory undefined.
2. Any multi-node scaling result for SNN accelerators. Prosperity has one untested sentence; STEMS is single core.
3. A cache evaluated as the thing that changes how a design scales. Gamma sweeps cache size and unit count separately.

Limits of the search: 13 of 72 papers were read in full, from text without figures. The multi-core SNN designs (Cactus, DISTIL) and the neuromorphic manycore chips (Loihi, TrueNorth, SpiNNaker) were not read in full, so point 2 is checked only for the five node architectures and STEMS.

#### 3.2.4 What this means for the evaluation

A reviewer who knows these papers will look for seven things.

| Expectation | Today | Needed |
|---|---|---|
| The kind of scaling is named and the budget is stated | Total weight memory is equal. Compute is not stated: `sched_scaling/make_configs.py` sets one node on the scale-up side and 1, 2, 4 nodes on the scale-out side, so compute grows with the node count on one side only | Say what is equal (memory, compute, both) and what grows |
| The sweep reaches the bend | 3 points, 4 times | 5 or more points; node counts up to the paper's own 16 nodes or past them; memory starting below the point where the scratchpad stops helping |
| Several networks, with per-layer results | VGG16, whole network only | 3 or more of the 8 captured networks, and per-layer curves |
| A breakdown explains the bend | None; the curves do not bend | Time split into compute, DRAM and links between nodes at every point |
| A bound is shown | None | The ideal line for speedup; for traffic, each weight fetched once (Figure 1 already has this "Ideal") |
| The scheduler is evaluated as a scheduler | Not in the paper | Searched schedule against a heuristic at every size; solve time and gap |
| The model is checked on a second platform | Analytic model only | The same points on the event-driven simulator, with the difference reported |

What the paper already has that the literature lacks: the comparison at equal total memory, and the cache. The plan says both should stay at the centre.

#### 3.2.5 Experiment A: one budget, split into more nodes (working name `scaling_partition`)

Specified by the owner on 2026-12-09. It replaces the plan author's first draft of experiment A, and it replaces the study behind `fig:eval-scaling`. Compute and weight memory both grow four times per step, and at every step the two sides have the same totals.

| Step | Total compute | Total weight memory | Scale-up: one node | Scale-out: nodes |
|---|---|---|---|---|
| 1 | 8 | 64 KiB | spatial 8, 64 KiB | 1 node, the same configuration as the single node (spatial 8, 64 KiB). The two series share this point |
| 2 | 32 | 256 KiB | spatial 32, 256 KiB | 4 nodes: global buffer 128 KiB, local buffer 32 KiB in each of 4 |
| 3 | 128 | 1024 KiB | spatial 128, 1024 KiB | 16 nodes: global buffer 512 KiB, local buffer 32 KiB in each of 16 |
| 4 | 512 | 4 MiB | spatial 512, 4 MiB | 64 nodes: global buffer 2 MiB, local buffer 32 KiB in each of 64 |

"Spatial N" is the number of parallel processing elements of a node (my reading; the plan says the campaign mapspaces are "spatial 4 per node", and the campaign hardware has 4 processing elements per node).

- **Workload.** A full model with all its selected layers; results are whole-model.
- **Confirmed by the owner on 2026-12-09.** Each scale-out node is spatial 8, which makes total compute equal on both sides (8 times 1, 4, 16, 64). The sizes are powers of two (32 KiB is 32,768 bytes, as in the campaign files).
- **What this design gives.** It is the equal-budget form of SCALE-Sim (which uses 64 to 16384 processing elements in five steps) with memory added to the budget, over a range of 64 times. The scale-out series alone is also a node sweep from 1 to 64 nodes of one design on a fixed workload, so it covers most of experiment B.
- **The single node crosses the knee.** The earlier plan measured a largest weight working set of 288 KiB on LoAS VGG16. Steps 1 and 2 are below it and steps 3 and 4 above, so the scale-up line should move, unlike today.
- **To prepare.** The campaign mapspaces are spatial 4 per node (`zoo/wt500_fig3cfg/mapspaces/`; GustavSNN is 2 by 2), so all five architectures need a spatial 8 node mapspace and single-node mapspaces at 8, 32, 128 and 512. `zoo/fig2_hw_n_sweep/gen_inputs.py` already builds single SpinalFlow nodes of 32 to 512 this way (lines 105 to 127). After Part 1 the campaign mapspaces are at `examples/node_mapspace/campaign/` (rule 14.5) and the Figure 2 script is at `zoo/fig2_hw_n_sweep/src/gen_inputs.py`.
- **To state in the paper.** A layer with fewer output channels than the node's spatial size cannot fill a big single node (`gen_inputs.py` line 127 uses the smaller of the two). That is the reason scale-up saturates, and the figure should say so.
- **Not checked.** A quick search found no fixed node count in the scheduler or the simulators (the mesh is X by Y), but nothing has been run at 64 nodes.
- **Not decided.** Whether the scale-out side is drawn twice, with scratchpad and with cache, and which model is used; which networks; the platform (analytic model or simulators); the accelerators; the sample count. The scheduler runs; whether the simulators run is not decided.
- **Measured.** Latency in cycles and DRAM weight traffic in bytes, with the absolute values of the base point printed; traffic drawn against the bound of fetching each weight once.

The plan checks the design against the three papers that compare one large unit with many small ones at a fixed budget: SCALE-Sim, Tangram (its Figure 11) and Gemini.

| Point | SCALE-Sim | Tangram | Gemini | This design | Verdict of the plan |
|---|---|---|---|---|---|
| What is equal | Processing elements only; memory per node is not stated | 16384 elements and 8 MB | Total compute; memory and area float | Compute and weight memory | Stricter than all three |
| Budget levels | 5, from 64 to 16384 elements | 1 | 3 | 4, from 8 to 512 | On par; one fewer than SCALE-Sim |
| Step and small unit | Times 4; arrays of 8 by 8 | One size; tiles of 8 by 8 | Varies | Times 4; nodes of spatial 8 | Same form as SCALE-Sim |
| Shared first point | Yes, both are one 8 by 8 array | No | No | Yes | Matches |
| Networks | 7 | 8 | 5 | One full model | Falls short |
| Per-layer view | DRAM bandwidth per layer for 2 networks | None | None | Whole model only | Falls short of SCALE-Sim |
| Links and DRAM | Links unconstrained, which the paper admits | Bus, network and DRAM energy counted | Network and die-to-die links modelled | Not specified yet | To specify |
| How the split is chosen | By hand, along output channels | Searched | Searched | Searched by the scheduler | Better than SCALE-Sim |
| What is reported | Only the ratio of the two sides | Energy by component, and runtime | Delay, energy, cost | Latency and DRAM traffic with absolute base values | Better than SCALE-Sim; no energy view |
| Ideal line or bound | None | None | None | Planned | Better |

The plan's verdict: the design holds up on structure. Five things would be raised by a reviewer who knows these papers.

1. **One model.** SCALE-Sim's main finding is that the preference flips for one network in seven. Three or more of the 8 captured networks are needed, of different kinds (a CNN, a residual CNN, a transformer).
2. **Is the single node treated fairly.** The single node can only use its spatial size along the dimensions its fixed dataflow allows (output channels in the campaign mapspaces), while the scale-out side lets the scheduler split other dimensions across nodes. SCALE-Sim's and Tangram's large arrays use two dimensions. The paper's premise is that a node keeps its published dataflow, and the figure must say so, or the big node looks like a strawman.
3. **What the links and the shared DRAM cost.** SCALE-Sim's free interconnect is its known weakness. The numbers should come from the event-driven simulator with a stated link and DRAM bandwidth, and a Tangram reader will ask whether the 64 local buffers hold duplicate weights.
4. **The rest of the budget.** Only weight memory is specified. The partial-sum and membrane-potential buffers also need a rule (in `fig2_hw_n_sweep` they are 144 bytes per unit of node size).
5. **Memory and compute move together across steps.** Inside a step the comparison is clean. Across steps the figure cannot say whether memory or compute caused a change, so the sentence "the remaining scaling axis is memory" needs the capacity sweeps of Figure 1 or the cache study to carry it.

Smaller points: a per-layer traffic view for one model, as in SCALE-Sim's Figure 10; an energy view, as in Tangram; a fifth step is possible, but a single node of spatial 2048 exceeds the 512 output channels of the largest VGG16 layer.

#### 3.2.6 Experiments B and C (proposals, not decided)

The plan proposes three experiments, each one task in `zoo/` with one figure (rule 15.10). It calls them "a proposal to react to, not a decision".

**Experiment B: one workload, more nodes (working name `scaling_nodes`).**

- Claim: with the node design fixed, speedup follows the ideal line up to a stated node count, and the cause of the bend is named.
- Fixed: the node design and the workload (strong scaling, named as such).
- Swept: nodes over 1, 2, 4, 8, 16, and further if 16 does not reach the bend.
- Series: heuristic schedule; searched schedule; searched schedule with cache.
- Measured: speedup with the ideal line, efficiency (speedup divided by nodes), and at every point the time split into compute, DRAM and links between nodes. Per-layer curves, with layers grouped by how they scale.
- Borrowed from: Simba (per-layer classes, both views), DaDianNao (time breakdown), Eyeriss v2 (named regime).

**Experiment C: the scheduler as the system grows (working name `scaling_scheduler`).**

- Claim: the searched schedule keeps its advantage over a heuristic as nodes are added, at a stated solve cost, and the analytic model agrees with the simulator within a stated error.
- Swept: the node counts of experiment B.
- Measured: traffic and latency of the searched schedule against the heuristic; Gurobi solve time and gap per layer; the difference between the scheduler's analytic numbers and the simulator's.
- Borrowed from: CoSA (time per layer, second platform), Cocco (comparison with an enumerated optimum on small cases), STEMS (the heuristic to compare against).

**What stays as it is.** `fig2_hw_n_sweep` (one node made bigger) stays the motivation figure. `sensitivity` (layer size and sparsity) stays a separate planned task; it is the workload-size axis.

#### 3.2.7 Rules for all three experiments, the cost, and the check

Rules from the reporting literature:

- Every ratio comes with the absolute value of its base.
- The same networks at every point of a sweep.
- Whole-network numbers are sums of cycles and bytes before any ratio is formed, as the paper's Metrics paragraph already says.
- The analytic model is stated to be deterministic; simulated points say how many samples they use.
- Points are joined by lines only on axes where values in between make sense.

What it would cost: new schedules for every node count and capacity point (which needs the Gurobi licence), new simulator runs for experiments A and B, and the trace store. The plan said on 2026-12-09 that none of this could run on the reconstruction cluster, because the conda environment did not exist and the licence was untested. Since then the environment `lays` exists there and was used for the reference run, and the licence, which had expired, works again since 2026-12-24 (section 3.6).

How the redesign would be checked: the plan has no section of checks. The nearest items are the reporting rules above, the second platform of experiment C, and the "not checked" note that nothing has been run at 64 nodes. A check for the new tasks is not recorded and has to be written when they are built. If the simulators are used with a cache series, their numbers depend on the NoC timing of section 3.1 (my inference), so the order of (a) and (b) matters.

#### 3.2.8 The decisions

| # | Decision | State on 2026-12-09 |
|---|---|---|
| 1 | Which claims the section makes: experiment A, B, C, or which combination | Not decided |
| 2 | What "equal budget" means in experiment A: equal memory only, as today, or equal memory and equal compute | Settled by the owner's specification: equal memory and equal compute |
| 3 | How far the sweeps go: the largest node count, and the memory points | Settled for experiment A: four steps up to 64 nodes and 4 MiB |
| 4 | Which networks, out of the 8 captured ones | Not decided |
| 5 | Which platform gives the numbers: the analytic model, the event-driven simulator, or both with the difference reported | Not decided |
| 6 | What the heuristic schedule is: a fixed time-batched order, or the best of the STEMS schedule family at each size | Not decided |
| 7 | What happens to the two existing studies in `zoo/eval_scaling/`, and whether the new tasks are built after the reconstruction | Settled by rules 15.13 and 15.14: the two studies are reconstructed as they are, and the redesign comes after the reconstruction |
| 8 | How much room the paper gives: one figure or two, and a table | Not decided |

Rule 15.14 records the plan author's reading of the owner's sentence "Do the design after the code reconfiguration": both the remaining design decisions and the implementation wait.

### 3.3 (c) The sensitivity study

**Decided.** `zoo/sensitivity/` stays a planned task. It is implemented after the reconstruction is complete, on the reconstructed branch and with the final names, and its code is written directly in the task shape of rule 15 (rule 15.8, decided 2026-12-09). It is new work and not a reconstruction row. Inside the task's own plan, two questions are closed by the owner: the density figure shows cache A only, and the capacities stay at the 16 KiB L1 and 512 KiB L2 of cache A.

**Open.** Questions Q4 to Q12 of the task's plan (below). The plan was written before the reconstruction, so its paths and several of its statements are stale. Whether the study runs before or after the NoC timing change of section 3.1 is not recorded.

#### 3.3.1 What exists today

`zoo/sensitivity/docs/` holds four files: `plan.md` (972 lines, stamped "AWAITING REVIEW, nothing implemented") and three mock files (`sensitivity_mock.py`, `.pdf`, `.png`). The mock script draws invented curves; it is a sketch of the figure and not a result. The task has no `README.md`, `run.py` or `plot.py`; it is the one task without them (rule 15.8).

The study answers the paper's RQ5, "Sensitivity to Layer Size and Sparsity" (`\label{sec:eval-sensitivity}`, `src/08_evaluation.tex` lines 209 to 221 of the paper repository). The plan defines two graphs, and the metric in both is performance:

- **G1.** The reuse-distance distribution of the swept VGG16 layers, one curve per layer, with that layer's measured performance in the legend. It answers the open `\todo{analyze reuse distance?}` at line 211.
- **G2.** The change of performance across a sweep of input spike density, run downward, three curves for a shallow, a middle and a deep layer, cache A only.

The setup as the plan gives it:

| Item | Value |
|---|---|
| Accelerator and design | LoAS with cache A (16 KiB L1, 512 KiB L2) |
| Layers | VGG16 at T=4: `layer_01_core_features_3` (shallow, 36 KiB of weights), `layer_05_core_features_17` (middle, 576 KiB), `layer_08_core_features_27` (deep, 2.25 MiB) |
| Density grid | 1.00, 0.70, 0.50, 0.35, 0.25, 0.15, 0.10, 0.05, 0.02 (nine points, synthetic input spikes) |
| Samples | 5 per layer and density (proposed, Q7) |
| Not run | No scratchpad run in `nocsim`, no cache B, no scheduler or Gurobi run, no change to the cache engine |

#### 3.3.2 What is planned, step by step

New code, as the plan lists it ("four pieces, all small, none touching the engine"):

| Piece | What it does |
|---|---|
| `gen_synth_inputs.py` | Writes the synthetic trace folders, one per density (`meta.json` and three `.npy` files). About 120 lines |
| `build_corpus.py` | For each layer, density and sample, runs the tracer in stream mode with a dump of the trace, hashes the result and appends to `provenance.json`. The plan models it on `zoo/concat_vs_khkw/run.py` |
| `mattson.py` | The reuse-distance consumer: a stack-distance tree over the access-log records, giving histograms and a distribution per layer, density and sample. The plan calls it the only piece with algorithmic content |
| `aggregate.py` and `plot.py` | Join, aggregate and draw |

The stages of the plan's execution chain:

| Stage | What happens | Gate |
|---|---|---|
| S0 | Take a snapshot of the hardware file, the three schedules and the layer shapes; rebuild the cache A and cache B settings from the columns of a committed row; generate one synthetic trace end to end and measure its cost | If the measured cost is more than twice the estimate, the grid or the sample count is cut before S2 |
| S1 | Compute the real input density of the 13 captured VGG16 layers for samples 0 to 9 | None; minutes, no simulation |
| S2 | Generate the corpus: 9 synthetic trace folders, then the tracer over 3 layers, 9 densities and S samples | Every realized density matches its target, and every check that a schedule matches its trace passes |
| S3 | Replay every stream in `cachesim` under cache A, with the access log on | Refuse any row with `max_wait_depth` not 0; assert that L2 accesses are far fewer than L1 accesses |
| S4 | Run `mattson.py` on each access log; run the real traces of the three layers through the same chain as a validation curve | The owner decides (Q6) whether the validation curve is in the figure |
| S5 | Aggregate into `sensitivity.csv` and `reuse_cdf.csv` | None |
| S6 | Draw the two figures | None |
| S7 | Paper integration: the two floats, their captions, the rewrite of the RQ5 text | Only after the figures are signed off |

The plan's standing gates: Q4, Q5 and Q7 are answered before S2, because they fix the corpus; Q6, Q9, Q11 and Q12 can be answered when the figure is signed off; Q8 and Q10 are about the paper's prose and gate S7 only.

#### 3.3.3 The open questions of the plan

| # | Question | The plan's proposal |
|---|---|---|
| Q3 | The reuse-distance consumer does not exist and must be written (a prerequisite, not a question) | See the stale points below |
| Q4 | The density grid, and the density at which G1 is drawn | The nine-point grid; 0.15 for G1 |
| Q5 | Synthetic spikes with an exact count, or drawn at random per site | Exact count |
| Q6 | Is the validation curve from real traces in G1, or only in the data file | In the figure |
| Q7 | The sample count | 5 per layer and density |
| Q8 | The paper's "Layer size" and "Sparsity" paragraphs (lines 213 to 219) do not describe these figures | Rewrite both |
| Q9 | Two single-column floats, or one wide figure | Two |
| Q10 | Line 221 of the paper commits RQ5 to "the gap between the scratchpad and the cache in off-chip traffic, latency, and energy"; the figures have no scratchpad and report neither traffic nor energy. The plan calls this blocking for the paper, not for the plan | Replace the sentence |
| Q11 | G1's layers: three, or all twelve replayable VGG16 layers | Three |
| Q12 | Is the companion series that separates memory stalls from the smaller amount of work in a sparser trace drawn in G2 | Draw it for all three layers |

Things the plan says it could not determine: the compute cycles per layer of the shallow and the middle layer under the campaign schedule; the L1 access counts of those two layers; the staging time of the energy model; and whether the synthetic reuse-distance distribution resembles the real one.

#### 3.3.4 What is stale in the plan, and how the study would be checked

The plan predates the reconstruction. These points must be corrected when it is taken up.

| In the plan | After Part 1 |
|---|---|
| Line 587 says no reuse-distance tool exists | One exists: `zoo/cache_dse/analysis/reuse_distance.py` at `7272bb2`, which becomes `zoo/fig5_reuse_distance/run.py` (rule 15.7). Whether `mattson.py` is still needed, or shares code with it, is not decided |
| `build_corpus.py` is modelled on `zoo/concat_vs_khkw/run.py` | That task leaves the branch (rule 15.30) and stays readable at the archive tag |
| The tracer is called `weight_trace_gen` | It is `python -m lays.tracer` (row C2) |
| The scripts sit at the top of `zoo/sensitivity/`, with `configs/` and `outputs/` | Rule 15 asks for `run.py`, `plot.py`, `inputs/`, `src/` and `results/`. Under rule 15.31 the steps go to `src/` and a short `run.py` calls them in order (my inference) |
| Paths into `zoo/wt500_fig3cfg/`, `zoo/fig12_edp/counts/`, `zoo/fig12_edp/stokes/`, `zoo/fig2_hw_n_sweep/` | The preview notes list the lines: `plan.md` lines 110, 190, 252, 400, 465, 482 to 505, 551, 587 and 643, and `sensitivity_mock.py` line 21. The new places are `zoo/wt500_campaign/docs/layer_shapes.md`, `zoo/fig12_edp/src/counts/`, `zoo/fig12_edp/jobs/stokes/`, `zoo/fig2_hw_n_sweep/src/` and `docs/` |

How the study would be checked: the gates of stages S0 to S4 above are the plan's own checks. The plan also builds one into the figure: at density 1.00 every weight line is selected by a spike, so the advantage of the cache must collapse towards 1; if the curves do not converge there, something in the chain is wrong. The study replays streams in `cachesim`, so its cycle counts change if the NoC timing of section 3.1 is switched on (my inference). Which `noc_model` it uses is not decided.

### 3.4 (d) Open parameter questions

**Decided.** Nothing. **Open.** Four questions from the session, and three further points that the plan tabs record for the owner. Each one changes numbers in the paper, so each should be settled before the 500-sample runs (my inference, by the same argument the plan gives for the NoC timing).

#### 3.4.1 The clock: 500 MHz against 1 GHz

- The paper says "All designs run at 1 GHz" (`src/08_evaluation.tex` line 70 of the paper repository).
- The energy table was synthesized at 1 GHz, but every latency in the results is computed at 500 MHz. The manifest of the table says "the pipeline time base remains 500 MHz". The plan author verified both lines.
- Rule 15.15 notes the same for the per-layer figure: its caption file says the numbers are at a 500 MHz clock; which one the data uses had not been checked there.
- Figure 1 is fixed at "energy from ASAP7 at 500 MHz".
- What the survey says: the single-accelerator cohort (Avalanche, Gamma, Spada, ACES) reports a 1 GHz clock with 128 GB/s over 16 HBM channels and CACTI. The multi-core papers give cycle counts at clocks of 1 to 10 GHz, so a latency quoted in cycles has to name its clock (LAD 75 ns at 1 GHz, p. 6; R-NUCA 45 ns, 90 cycles at 2 GHz, pp. 3, 8; Beckmann and Wood 260 cycles at 10 GHz, p. 321).
- Which clock the paper and the pipeline use is not decided.

#### 3.4.2 The DRAM rate (0.25 against 0.5) and cachesim's 24 cycles

- `nocsim` charges a transfer that touches DRAM ceil(packets x 0.25) cycles and no hops (`src/lays/nocsim/eventsim/EventSim.h` lines 141 to 145). A packet is 32 bytes.
- `cachesim` charges an L2 miss a wait for the one DRAM port and then `l2_miss_latency` = 24 cycles per 64-byte line (`examples/cache/base.json`; `src/core/engine.cpp` lines 576 to 578). The plan found no derivation of the 24.
- The two models disagree (gap 6 of section 3.1.2). Decision 5 of the NoC plan recommends taking `nocsim`'s rate, as a separate change with its own check. It is not decided.
- The session names a second open value for the rate, 0.5 in place of 0.25 (session fact). Where the 0.5 comes from is not recorded in the sources read for this file.
- Arithmetic for orientation (my inference): 0.25 cycles per 32-byte packet is 128 bytes per cycle, which is 128 GB/s at a 1 GHz clock and 64 GB/s at 500 MHz. A rate of 0.5 is 64 bytes per cycle, which is 64 GB/s at 1 GHz and 32 GB/s at 500 MHz. The DRAM rate and the clock question of section 3.4.1 are therefore tied together. `cachesim`'s 24 cycles are 48 ns at 500 MHz and 24 ns at 1 GHz.
- What the survey says: of the 15 multi-core papers, 5 use a fixed latency plus a bandwidth, 4 a DRAM timing model or simulator, 2 a fixed latency only, 1 states a bandwidth only, and 3 have no DRAM. Fixed latencies run from 75 cycles (LAD, 75 ns, p. 6) to 260 cycles (Beckmann and Wood, p. 321), with 120 cycles plus 12.8 GB/s per channel in Jigsaw (p. 8) and Whirlpool (p. 12). The survey recommends a fixed latency plus a per-channel bandwidth queue, quoted in ns and GB/s and tied to a named memory. It also passes on two cautions: ZSim found that ignoring DRAM contention or using an M/D/1 formula misestimates bandwidth-bound scaling (PDF p. 9), and Sniper's shipped configuration splits its 200 ns by hand into DRAM, directory and network parts, "a caution against counting mesh time twice when hops are added in front of a fixed DRAM latency". Neither of this project's two rules has a fixed latency in the survey's range: `nocsim` has a bandwidth and no latency, and `cachesim` has 24 cycles (my observation).

#### 3.4.3 Are the cache designs charged NoC energy for fill hops

- Today the cache designs are charged no weight hops (`zoo/archx/zoo/snn_edp/model.py` lines 84 to 85), while every line that moves from the L2 to an L1 crosses routers and links (gap 8). The plan says this favours the cache designs.
- Decision 4 of the NoC plan recommends charging them, from the new column `noc_fill_packet_hops`; the energy tables do not change (rule 12.3), only the count does. It is not decided.
- The default energy table already has rows `shared.link.hop` and `shared.router.hop` (read from `energy_table.json` at `7272bb2` for this file).
- What the survey says: 8 of 15 multi-core papers charge interconnect energy per transfer, 1 charges a flat power, 5 charge none, and 1 states it in code only. Jenga charges 63/71 pJ per router/link flit traversal with 128-bit flits (PDF p. 9), about 1.05 pJ per bit per hop by the survey's arithmetic. MemPool measures the interconnect at about half of a remote load's energy (6.4 of 12.71 pJ, p. 12), which the survey gives as the reason this term cannot be skipped.

#### 3.4.4 The cycles per hop: nocsim's value or another

- `nocsim` charges a transfer (hops + 4 x packets) cycles, which is 1 cycle per hop (`eventsim/EventSim.h` line 171). The NoC plan takes this value so that both designs use one rule, and it makes the value a setting, `noc_hop_latency`.
- What the survey says: simulated papers use 1 to 6 cycles per hop, most often 3, and three of the four 3-cycle papers split it as a 2-cycle router plus a 1-cycle link. Implemented hardware sits at 1 cycle per router (HammerBlade's RTL; OpenPiton's specification, p. 42). Jumanji swept its router delay from 1 to 3 cycles and its speedup over the baseline grew from 9% to 15% (p. 677), so the value moves results by several points and must be stated. Victim Replication ties its 3 cycles to a 5 mm tile and a 24 FO4 clock (p. 339). The survey recommends 3 cycles per hop as the default and a sweep of 1 to 6.
- A change of the value in `nocsim` would also change the latency of the scratchpad design (my inference). Whether the value changes, and in which simulator, is not decided.

#### 3.4.5 Further open points recorded in the plan tabs

| Point | What the plan records | State |
|---|---|---|
| Capacity | The paper says the three designs are compared "at equal on-chip capacity" (`src/08_evaluation.tex` line 170). The data compares a cache of 16 KiB + 512 KiB with a scratchpad of 32 KiB + 2 MiB (`zoo/fig12_edp/docs/cache_energy.md` lines 34 to 36). The plan author verified both lines | For the owner's decision |
| The L2 lookup of 2 cycles | No record says whether the 2 was meant to include travel (section 3.1.5). The survey's stated hit latencies are 6 to 20 cycles and it recommends a CACTI derivation (section 3.1.12) | Not decided |
| The two total cycle counts | A project note says the cycle counts of the cache designs and of the scratchpad design are not two measurements of one quantity, and that a ratio between them is not a speedup (section 3.1.8) | For the owner's decision |
| PTB's time window in the campaign map space | `examples/node_mapspace/campaign/ptb.yaml` carries a review flag: the window is `T: 64`, which matches the generator hardware (`PTBGen.h`: 8 x 8 = 64 ticks), while the owner had recalled 32. All current captures have T of at most 32, so both values admit every benchmark | Decided on 2026-12-16: 64 stays. No file changes, because each of the 151 stored PTB schedules records the sha256 of that file and any edit, even of the comment, would make them count as out of date |
| The mesh shape | The mesh is built per layer from the schedule and can be a chain of 1 by 16; the paper says 4 by 4 (section 3.1.6). How many of the 749 schedules give a chain is not checked | Not checked |
| Three points from a reading pass that the plan author did not recheck | The cache study covers LoAS on VGG16 only, while the text says "re-run the full workload per variant"; the scaling figure sums 13 VGG16 layers including the classifier, while the text says fully connected layers are excluded; two files disagree on whether the T=4 VGG16 is CIFAR-10 or CIFAR-100 | Not verified |

### 3.5 (e) The 500-sample runs

**Decided.** The requirement is that every result in the evaluation section uses 500 input samples. The 500-sample suite of traces is the complete input set (rule 4). **Open.** Everything about the runs themselves: they need the other clusters, and they should come after the timing and parameter decisions of sections 3.1 and 3.4.

#### 3.5.1 What exists today

Checked by the plan on 2026-12-09 against the tracked data: no item of the evaluation section stands on 500 samples. The captures themselves hold 500 samples per benchmark; the runs used fewer. The paper states no sample count anywhere.

| Evaluation item | Samples today | Evidence | What 500 takes |
|---|---|---|---|
| `fig:eval-scaling` | none | Scheduler only; a schedule does not depend on input samples | Nothing to run. The text should not suggest samples |
| `fig:eval-roofline` | 23 | `zoo/roofline/fig_roofline_cacheA.py` line 9: "n=23 complete samples" | The campaign finished |
| `fig:eval-spad-cache`, and the 17.2 times claim of the abstract | 23 | 23 folders in `zoo/fig12_edp/stokes/results_asap7_20261116/`: samples 000, 002 to 004, 006 to 023, 025 | The campaign finished |
| `tab:power-area` | 23 | Built from the same rows by `stokes/table_power_area.py` | The campaign finished |
| `fig:eval-cache-dse` | 10 | `SAMPLE_COUNT = 10` in `zoo/cache_dse/stokes_kit/make_sweep_manifest.py` line 21 and `make_phase_a_manifest.py` line 26 | Both lines set to 500, then 490 more samples: about 58,800 cache runs and about 300 GB of traces, on Stokes |

The campaign: `zoo/fig12_edp/` was planned for samples 0 to 499, split between Stokes, Delta and DeltaAI. The fetch record of 2026-11-16 holds 23 complete samples, all from Stokes; samples 001, 005, 024, 026 and 027 were left unfinished there. No result from Delta or DeltaAI is tracked, and those clusters could not be seen from the reconstruction cluster, so whether more samples exist there is not known. Reaching 500 means 477 more samples of 1,677 result rows each (559 feasible pairs of accelerator and layer, times three designs), then pricing, then redrawing both figures and the table. One sample needed about 19 GB of work space.

The motivation figures are not in the evaluation section: energy-profiling uses 10 samples, spinalflow-saturation 100, reuse-distance 10, design-space none.

The campaign's sweep, for reference:

| Swept | Values | Count |
|---|---|---|
| Accelerator | SpinalFlow, PTB, LoAS, Prosperity, GustavSNN | 5 |
| Benchmark | Spikformer (T=4), SDT (T=4), SpikingLM (T=4), VGG16 (T=32), VGG16 (T=4), ResNet19 (T=4), a VGG on CIFAR10-DVS (T=10), a VGG on DVS128-Gesture (T=16) | 8 (113 layers per accelerator) |
| Weight-memory design | scratchpad (32 KiB per node, 2 MiB global buffer), cache A, cache B (both 16 KiB 8-way L1 per node, 512 KiB 16-way L2) | 3 |
| Sample | planned 0 to 499 | 23 complete |

The hardware is one file, `zoo/wt500_fig3cfg/arch.yaml` (after Part 1: `examples/arch/campaign.yaml`): a 4 by 4 mesh of 16 nodes with 4 processing elements each. Prosperity cannot run 6 of the 12 layers of VGG16 at T=32. The campaign starts from the 749 schedules of `zoo/wt500_fig3cfg/` (755 pairs of accelerator and layer, 749 feasible; each the best of every traffic mode within a 30-second solver limit).

#### 3.5.2 What is planned, and what must be true first

The plan says what the reconstruction can do and what it cannot. It can make the sample count one setting per evaluation task, with 500 as its value, and make every plot print the number of samples it actually found. It cannot produce the missing results: those are runs on Stokes, Delta and DeltaAI. Whether the sample-count setting is part of a Part 1 row is not recorded in the row lists read for this file.

Before the runs start:

1. **The timing and the parameters are settled.** The NoC plan says the timing change should be done before the evaluation is rerun with 500 samples, or the long runs have to be repeated. The same holds for the parameter questions of section 3.4 (my inference).
2. **Access to Stokes, Delta and DeltaAI.** It is not known whether more finished samples exist on Delta or DeltaAI.
3. **The traces.** The large traces live outside git in the public Hugging Face dataset `YYDS555125/neuro-cache-traces` (rule 4). Checked on 2026-11-30 at revision `5293b07339fd79acdf9926e5ea1a4de8dd98fa01`: 8 trace folders under `delta/<benchmark>/`, 157 arrays, 35.15 GB. Still open before rule 4 is frozen: a dataset card with a licence, and a mount trial on a cluster.
4. **The machine paths.** The runner scripts carry paths of one machine. Row Z20 replaced them by `$NEURO_CACHE_TRACES` and `$NEURO_CACHE_DATA` in the Python scripts outside `jobs/` and `results/`; the cluster job files still carry them and are item (g) (section 3.7).
5. **The fingerprints.** After the branch is pulled, a resume of a sample that was started before raises an error (section 2.6). Unfinished samples are either finished from the archive tag or started again.
6. **The raw rows of the 23 samples.** The folder `full500_rows_fetch_20261116/rows/` (1.7 GB) is ignored by git (`.gitignore` line 105 at `7272bb2`), and three scripts read it (rule 7.3). Since 2026-12-24 a copy checked against `source_manifest.json` is on the reconstruction cluster, in `zoo/fig12_edp/results/full500_rows_fetch_20261116/rows/`. The preview notes give its place on another cluster as `/work/hdd/<project>/<account>/neuro_cache_figs_20261116/fig12_edp/stokes/full500_rows_fetch_20261116/rows`.
7. **The energy tables.** The campaign is priced with the NanGate45 table first (`zoo/fig12_edp/stokes/full500.py` line 428) and then repriced with ASAP7 at 1 GHz (`stokes/asap7_reprice.py`). Row Z6 replaced the archx copy, so count checkpoints made before `b6d9c7f` are recounted (section 4.0).

How the runs would be checked: not recorded as a plan. The existing pieces are the receipts and fingerprints of the campaign code, the per-sample completeness records of the fetch, and the plots printing the number of samples they found. Whether the 23 finished samples are kept or rerun depends on the timing decisions (my inference): if `noc_model` is switched on, their cache numbers are no longer comparable with new samples.

### 3.6 (f) The renewal of the Gurobi licence

**Decided.** The licence file stays on the cluster, its path is given through `GRB_LICENSE_FILE`, and its content is never written into the repository, a job log or a document (rule 13.5). **Done on 2026-12-24.** The licence, which had expired, works again, and the reference solve is made. **Open.** Nothing.

What needs the licence and what does not (rule 13, checked 2026-12-01):

| Needs it | Does not need it |
|---|---|
| The scheduler's own solving (`python -m lays.scheduler solve`, `enumerate`, `solve-trace`) | `make demo`, because its four schedules are tracked in `examples/schedules/loas/` |
| 19 scripts in `zoo/` | The tests in `tests/`, because none of them solves; two assert that `gurobipy` is not even loaded |
| The baselines of Figure 3 (row Z14 leaves them uncovered) | The model dump of section 2.4, for which the size-limited licence bundled with `gurobipy` is enough |
| Making the 749 campaign schedules again (rule 15.21) | |
| Every new schedule of the scalability redesign (section 3.2) | |

The cluster offers no Gurobi module, so the solver comes from the `gurobipy` package in the conda environment `lays`.

How it was checked on 2026-12-24, with `gurobipy` 13.0.2 in `lays`. It is a web licence: at its start the solver asks a server of the vendor for a token. On the login node a model of 50 and one of 5,000 binary variables solve to optimal, so it is not the size-limited licence of the package. A compute node reaches the server only through the cluster's proxy: without it the start fails, and with `module load WebProxy` both models solve. `nc/verify.sbatch` loads that module in its scheduler option.

What was to be done once the licence worked. Steps 1 and 2 are done, step 3 stands:

1. **Done on 2026-12-24.** Produce the reference that rule 13.4 asked for: solve the tracked layers again and compare with `examples/schedules/`. `nc/verify.sbatch` has this as an option (its fourth argument set to 1 runs `solve` and `solve-trace` on the four demo layers, and it reads the licence from `$HOME/gurobi.lic`).
2. **Done on 2026-12-24**, with `7521a50` as the head. Run it on the archive tag `7272bb2` and on the head of the branch, and compare the two (my inference: this is what closes the deviation from rule 13.4 in section 2.5).
3. Only then start work that needs new schedules.

The result of steps 1 and 2. On both commits `solve` ends with the status OPTIMAL and `solve-trace` solves all four layers. The JSON files were compared value by value:

| Pair | Result |
|---|---|
| Head against tag, the four schedules (58 to 62 values each) and the output of `solve` (28 values) | Equal, except the two fields that hold the path of the checkout (`configs/arch` and `configs/dataflow`) |
| Head against the tracked schedules, and tag against the tracked schedules | Every schedule value is equal. The differences are the same two path fields, the two digests `arch_yaml_sha256` and `mapspace_yaml_sha256`, which the tracked files do not have, and `configs/mapspace`, which only the tracked files have, as null |

So the scheduler gives the same four schedules before and after the reconstruction, and they are the tracked ones. The outputs are in `nc/out/7272bb2-solve/sched1/` and `nc/out/7521a50-solve/sched1/`. This covers the default solve and the four demo layers; `enumerate` and the 749 campaign schedules were not solved again.

### 3.7 (g) The cluster job files and rule 8

**Decided.** On 2026-12-17 the owner narrowed row Z20 for the branch `ISCA_artifact` to the Python scripts outside `jobs/` and `results/`. The job files (`.sbatch`, `.sh`, and the `.py` helpers inside `jobs/<cluster>/`) keep every line there and are reworked on the later branch, where the first job on each cluster can test them. **Open.** Everything below.

The inventory (session fact; the per-line table is outside the repository, at `/scratch/user/<account>/nc/team/notes/T64_lines.tsv`): 194 machine-specific lines in 77 files, all under `zoo/`. By kind: 26 name a trace root, 17 an output or data place, 21 another checkout spelled absolutely, 89 one cluster's environment (account, modules, conda, a private Python environment), 41 other. 130 of the 194 lines are in `jobs/` folders. None can be tried on the reconstruction cluster: no job of Delta, DeltaAI or Stokes runs there, and no real traces are there.

Six places where applying rule 8 to a job file changes what the job reads or writes, and not only how a path is spelled:

| # | Finding | The case |
|---|---|---|
| 1 | Jobs run another checkout | Every Figure 12 job on Delta, DeltaAI and Stokes changes into a second checkout (`neuro_cache_wcache`, on Stokes under the stage folder) before it runs. After rule 8.2 a job runs the checkout it was submitted from |
| 2 | Stokes reads three trace sets | The same layout under three roots: one for `fig2_hw_n_sweep`, `eval_scaling_sim` and `wt500_campaign`; one inside the stage folder for Figure 1, `cache_dse` and the Figure 12 Stokes jobs; one for a `cache_dse` sweep manifest. One value of `NEURO_CACHE_TRACES` cannot serve all Stokes jobs; a job needs the variable at submission |
| 3 | The Stokes stage folder is four things | The environment, a trace subset, outputs and a checkout sit under one name. Whether `NEURO_CACHE_DATA` becomes that folder, and whether its checkout stays the one jobs run, is the owner's decision |
| 4 | Outputs inside the trace folder | `zoo/cache_dse/jobs/stokes/spikinglm_v0_manifest.py` line 65 defaults its output to a folder under the trace root; `RUN.md` sets the output under the trace root; `zoo/fig12_edp/jobs/stokes/full500.py` line 261 derives the trace root from the output root. Two variables separate them, so outputs move |
| 5 | A job resumes from a tracked file | `zoo/fig12_edp/jobs/delta/run_counts.sbatch` writes its log and CSV into `zoo/fig12_edp/src/counts/`, and `--resume` continues the tracked `spinalflow_counts.csv`. Pointing the output at the data folder changes what is resumed; the tracked file would then be copied there first |
| 6 | `NEURO_CACHE_DATA` is global | Exported in a login profile, it also moves the default outputs of the `lays` commands (rule 8.5) from `<repo>/data` to the cluster's data folder. Exporting it per job avoids that |

Rule 8.2 does not hold for a batch job as written. It says a script finds the repository from its own location, and cites `zoo/cache_dse` `phase_a.sbatch` line 19. Slurm runs a batch script from a copy in its spool folder (seen on the reconstruction cluster: the script path inside a job was `/var/spool/slurmd/job<id>/slurm_script`), so `BASH_SOURCE` does not point into the repository; that line works only when `KIT` or `REPO` is exported. The proposal made with the inventory, not tried inside a job: a four-line prologue, the same in every job file, that takes the submitted path from `scontrol show job $SLURM_JOB_ID` (field `Command=`) when the script runs as `slurm_script`, stops with the variable's name when `NEURO_CACHE_TRACES` is unset, and defaults the data folder to `<repo>/data` as `lays.util.data_root()` does; plus one test in `tests/` that keeps the shell lines equal to the Python helper. `#SBATCH --output` lines cannot read a variable; they become relative to the submit folder or are set through `SBATCH_OUTPUT`.

Rulings taken for the branch `ISCA_artifact` that the later branch may reopen (session judgment): Slurm account lines stay in the cluster's own job folder, since rule 8.1 is about folders; the script copies under `zoo/fig12_edp/results/full500_rows_fetch_20261116/accounting/` are records (rule 8.4); module and conda lines of one cluster stay in that cluster's job folder.

What exists on `ISCA_artifact` to start from: every `jobs/<cluster>/` folder states in its README (for `cache_dse`, in `RUN.md`) which checkout its jobs run, which trace set they read, where outputs go and which variables they read today (`438405a`).

## 4. Decisions of the owner, and what still waits

### 4.0 Decided on 2026-12-11 and 2026-12-16

These decisions close the matching entries of sections 4.1 to 4.4, which are kept below as they were written because they hold the concrete files and the findings.

| Date | Question | Decision |
|---|---|---|
| 2026-12-11 | Where the campaign generator writes by default (4.2, item 2) | The data folder, `$NEURO_CACHE_DATA/wt500_campaign/`. Applied in Z3 |
| 2026-12-11 | The Gill Sans files of Figure 2 (4.2, item 1) | The files leave; the scripts fall back. Applied in Z13 |
| 2026-12-11 | Figure 1's folder name `outputs/` (4.2, item 6) | Kept. Applied in Z11 |
| 2026-12-11 | The six SpikingLM files of Figure 1 | Kept for now |
| 2026-12-11 | The 176 files of `demo/layer8_dummy/` and `demo/all_bench/cases/` (4.2, item 5) | Kept at their paths; the layout is done around them. Applied in Z8 |
| 2026-12-16 | The push | Push the branch and the tag if the branch replays exactly the results of the commit it started from. Done at `6c22a1b` (section 2.3) |
| 2026-12-16 | The energy model and archx (4.1: Z4, Z5, Z6) | The full plan runs on this branch: Z4, Z5, a new trial, then Z6. For the missing `cacti7` folder (4.1, Z6, reason 1) the owner's idea is used: the 76 files are outside code (72 files of CACTI 7 and 4 wrapper files), so they are kept in the repository and copied into the installed archx with archx's own `register_interface` (`src/archx/interface/interface.py` line 200, also `archx -ireg`). This was read in the code and is not yet tried. Z6 deletes the copy only after a trial in which every number is identical, including the DDR4 cases that go through `cacti7`, and after the owner has seen the result |
| 2026-12-16 | Where the table lookup lives (4.2, item 4) | Outside the model package: `zoo/common/energy_tables.py` reads `zoo/snn_edp/tables.yaml`, so a script that needs only a file path does not import the model. This departs from the wording of rule 12.2 ("one function of `snn_edp`") |
| 2026-12-16 | The name of the default table (4.2, item 3) | `asap7_partial` |
| 2026-12-16 | Z12, the SpikingLM panel | Not applied; the plot script stays as it is |
| 2026-12-16 | R6, the five-sample demo traces | They stay in git |
| 2026-12-16 | The crash of `gen --all-layers` (section 2.8) | Fixed in a commit of its own, labelled as a bug fix, with a test (`f859c77`) |
| 2026-12-16 | PTB's time window, 64 or 32 | 64 stays; no file changes (section 3.4.5) |
| 2026-12-16 | The stale tracked result of `zoo/demo_l2pf/` (4.2, item 8) | Replaced by the fresh cluster run in a commit of its own, labelled as a data refresh (`9e489aa`). In the new `summary.md` the machine paths of the run are replaced by `<repo>`, `<out>` and `python`. If the paper quotes numbers from the old file, they need checking |
| 2026-12-16 | Figure 2: the plot reads tracked `results/`, reruns write `outputs/` | Kept. The README must state the copy step (row R7) |
| 2026-12-16 | The tracked PDF of the GustavSNN paper (4.4, release) | The PDF leaves the branch; its manifest stays and says that the file is readable at the tag (`2f58252`). The paper's link is still not recorded |
| 2026-12-16 | Z20, machine paths | Applied on this branch, after the archx rows |
| 2026-12-16 | Z10, the raw campaign rows | The owner copies `rows/` from Delta into `zoo/fig12_edp/results/full500_rows_fetch_20261116/rows/` on the reconstruction cluster. Z10 waits for them. The same rows allow a real redraw of the two roofline tasks at the old and the new commit |
| 2026-12-16 | Three test file names (4.4, F2) | The rulebook's names: `test_nocsim_step_cycles.py`, `test_cachesim_stream_writer.py`, `test_nocsim_eventsim_flits.py`. Applied in `5c63104` |
| 2026-12-16 | Z6 after the second trial | Go ahead: the copy `zoo/archx/` is deleted (`b6d9c7f`). The trial's finding on the missing folder: upstream's `.gitignore` line 221 ignores `src/archx/interface/cacti7/`, and the package build leaves ignored files out; a one-line fault upstream, not reported there yet |
| 2026-12-16 | The rule "no build permitted" of `nangate45_memory.py` | The script may build CACTI 7, and `--check` compares numbers (`354f702`). Measured: a CACTI 7 built on the reconstruction cluster reproduces all 1,428 numbers; its file hash cannot equal the recorded one, because the build embeds debug information and paths |
| 2026-12-16 | Where the archx pin lives | With the energy model, in `zoo/snn_edp/requirements.txt` (`86f727d`) |
| 2026-12-17 | Z7, the measured list | `asap7_500mhz/` leaves whole; `rtl_tops/` stays, because `STRUCTURAL_AUDIT.json`, which the checks read, holds the hashes of ten of its files; the leftovers of `nangate45_memory/` leave (`2285809`). Two files keep their bytes although they now name a file that is not in the tree: `auto_syn_pnr_worklist.json`, read by `test_logic_lineage`, names `asap7_500mhz/midbit_genus/results.json` as its measurement catalog, and Figure 1's `asap7_genus/library_provenance.json` holds the hash of `asap7_500mhz/manifest.json`. Kept without a question (session judgment): the four upstream CACTI files that nothing opens, so that `src/cacti7/` keeps the upstream layout, and the records and documents under `results/` and `docs/` |
| 2026-12-17 | Z20 after the inventory | The Python scripts now; the job files on the later branch (section 3.7). A change of test outcome that follows (session judgment, stated in `8daf3be`): two Figure 12 tests that read the real traces skip when `NEURO_CACHE_TRACES` is unset, where they failed |

Closed without a question: the removed link `examples/input_trace/delta`. No code reads the traces through it, at `7272bb2` or now; the scripts use the absolute path on Delta, and only two dated plans name the link.

What Z6 means for a run (session fact): a new environment needs `pip install -r zoo/snn_edp/requirements.txt`, which builds a Rust core, and then the `archx -ireg` line; cluster jobs on Stokes and Delta need both before they run from this branch; count checkpoints made before `b6d9c7f` get a new tag and are recounted. The backend fingerprint in a count manifest depends on the build of the Rust core, so it is equal only between runs that load the same build; the tracked Figure 12 records hold the value of a third build. Four job files changed in Z6 pass a syntax check and were not tried on their clusters.

Still waiting: the paper's link for the manifest, and the points of sections 4.3 and 4.4 that the table above does not name.

### 4.1 The held rows

| Row | The concrete file or line | What is known | What the owner decides or supplies |
|---|---|---|---|
| Z6 (installed archx) | `zoo/archx/` (5,089 tracked files); the pin `github.com/UnaryLab/archx` at commit `49449c4fc1a023dd8b9c81a41720e53c1b61ba76`, version 0.1.1 (rule 11.1); the guard at `zoo/archx/zoo/snn_edp/__init__.py` line 17 | The trial install of rule 11.4 did not pass, for three reasons. (1) The installed package lacks its `interface/cacti7/` folder: 76 files in the upstream source and in the repository's copy, 0 in the installed package. (2) The energy model refuses an archx that is not at its expected path, with "archx already loaded from a different tree" (`11_strict_verify.log`), until its guard is edited. (3) Count checkpoints saved under the repository's copy would be rejected under the installed package, because the backend fingerprint differs (the field `/fingerprint/archx/source_sha256` in `manifest.json`). Where both sides could run, the energy values were identical: 66,763 numeric values in 675 file pairs, 0 differences (`30_compare_model_outputs.txt`). The install did build the Rust core and the CACTI binary from source (`04_pip_install_rust_module.log`, `40_site_cacti_query.log`). The three prebuilt Linux binaries of the repository's copy do not run on the reconstruction cluster, whose glibc is 2.28: `_core.abi3.so` asks for GLIBC 2.33, and `cacti-Linux-x86_64` for GLIBC 2.34 and GLIBCXX 3.4.29. The third prebuilt file is `cacti-Linux-aarch64` (my inference that this is the third binary meant) | Whether the row is dropped (archx stays as a copy, as in the preview), or the three problems are solved first. The real number of scripts that name a path into `zoo/archx/` is 28; the plan said 25. The trial log `step5_direct_files.txt` lists 29 files at `7272bb2`, one of them in the removed task `sparseloop_validation` (my reading of the difference) |
| Z4, Z5 (energy model to `zoo/snn_edp/`, tables by name) | `zoo/archx/zoo/snn_edp/` (246 files); the new `zoo/snn_edp/tables.yaml` | The owner chose this for the preview, with archx kept as a copy | Whether the same holds for the real branch. It is assumed, not confirmed |
| Z7 (unused files of the energy model) | The 246 files of the model; candidates named by rule 15.34 are `characterization/nangate45_memory/` (56 files), `characterization/asap7_500mhz/` (43 files) and `characterization/rtl_tops/` (36 files) | Rule 15.34: run all checks once with a recorder that logs every file opened; a file never opened goes to the archive, after the owner's yes. A file used only by a path that no check runs would be listed as unused. Whether the list has been measured is not recorded in the sources read for this file | A review of the measured list |
| Z10 (cut the old three-panel plot) | `zoo/roofline/fig12_roofline.py` at `7272bb2` (after row Z2: `zoo/common/fig12_roofline.py`): the function `plot` (lines 623 to 719), its call (line 918), the helpers `_workload_label` (lines 573 to 576) and `_rate_label` (lines 599 to 604), and lines 872 to 873 of the provenance text | The check needs the raw campaign rows: on the same rows, the old file and the cut file must write identical `extract.csv` and `roofline.csv`, and the two paper scripts must draw identical figures. The rows are on another cluster. A holding copy of the old file is kept in `zoo/common/pending_removal/` (rule 15.24). The file has no tests | The raw rows, or an existing `outputs/extract.csv`, on the cluster where the check runs. What happened: the owner sent the rows on 2026-12-24; the cut was tried on a copy, compared as described here, and applied as `b571736` without a holding copy |
| Z21 (delete the holding copy) | `zoo/common/pending_removal/` | Done only after Z10's full check passes | The owner's confirmation. What happened: the folder was never made, so there is nothing to delete (section 2.2) |
| Z12 (SpikingLM panel out of Figure 1) | `zoo/fig1_energy_profiling/src/plot_energy_3bench.py` (after row Z11: `plot.py`): the `spikinglm` entries of `PANEL_DEFS` (line 25), `SUFFIX` (line 30) and `CAPTION_PHRASES` (line 33), the default of `--panels` (line 52), and the three-panel sizes (lines 72, 99, 103) | It changes what the script draws with no argument, from three panels to two. Its check compares the old script with `--panels resnet19 vgg16` against the new script with no argument, on the same two number files. Those files (`outputs/fig1_numbers.csv`, `outputs/resnet19_fig1_numbers.csv`) are git-ignored and not on the reconstruction cluster | Whether the row is applied without its full check, or waits for the number files |
| R6 (five-sample demo traces) | `examples/input_trace/loas/` (31 arrays, 13.6 MB) | Rule 3: they stay tracked so that `make demo` and `make test` work on a clone with no network; whether they leave git is decided in the last clean-up row. They were drawn from the 10,000-sample LoAS captures, which are not uploaded, so they cannot be rebuilt from the trace store (rule 4) | Not decided: keep in git, or move out |
| Z20 (machine paths to environment variables) | About 45 scripts carry such a line (rule 8); counted for the tasks that remain, 86 lines in 39 code files of `zoo/` (rule 15.30). Example: `zoo/fig12_edp/demo/run.py` line 24, `TRACE_ROOT = Path('/work/nvme/<project>/<account>/input_trace_delta')` | Rule 8.1: `$NEURO_CACHE_TRACES` for the trace root and `$NEURO_CACHE_DATA` for outputs; a script stops with a message when a variable is not set (rule 8.3). Cluster jobs would stop until the variables are set | When to apply it, in step with the cluster checkouts |

### 4.2 Findings of the preview that need a decision when their rows are reached

| # | Row | The concrete file or line | The finding | The decision |
|---|---|---|---|---|
| 1 | Z13 | The seven files `GIL_____.TTF`, `GILB____.TTF`, `GILI____.TTF`, `GILBI___.TTF`, `GILC____.TTF`, `GILLUBCD.TTF`, `GILSANUB.TTF` in `zoo/fig2_hw_n_sweep/` (482 KB) | Rule 15.28 says the files can leave because no script reads them. Four scripts read `GIL*.TTF` from the task folder: the plot scripts of Figure 2 and Figure 3, `record_provenance.py` and `make_digit_font.py`. Without the files the figures fall back to DejaVu Sans, even where Gill Sans MT is installed. The files carry a Monotype copyright notice and remain in the git history either way | Keep the files, or accept the fallback, or change the four scripts. The preview made the code look in `zoo/fig2_hw_n_sweep/inputs/` and told the user to copy the fonts there |
| 2 | Z3 | `zoo/wt500_fig3cfg/gen_inputs.py` line 54, the default output folder (after Z3: `zoo/wt500_campaign/run.py`) | Rule 15.21 puts the 749 campaign schedules in `zoo/wt500_campaign/results/` and makes that the generator's default output. Running the generator without `--output-dir` would then solve every pair again and overwrite the tracked schedules, because its reuse check compares stored hardware paths with today's | Give the generator another default, or guard the tracked schedules |
| 3 | Z5 | `zoo/archx/zoo/snn_edp/energy_table.json`, the default table of the model | The table has no agreed name; the preview used `asap7_partial`. It is ASAP7 with 48 of its 98 rows marked `placeholder: pending-ASAP7-synthesis` | The name |
| 4 | Z5 | The lookup function in the `snn_edp` package (in the preview `snn_edp.tables.table_path`) | Looking a table up by name through a function inside the package makes seven scripts import the model for the first time. The import pins archx and sets thread variables. The preview note names `zoo/fig12_edp/stokes/asap7_reprice.py`, `zoo/cache_dse/stokes_kit/make_sweep_manifest.py`, `zoo/fig1_energy_profiling/archx_config/build_table.py`, the Figure 1 scripts in `src/`, and Figure 1's `run.py`. On the reconstruction cluster those scripts would stop importing, because the prebuilt archx core does not load there | Put the lookup outside the package, or accept the side effect |
| 5 | Z8 | `zoo/fig12_edp/demo/layer8_dummy/` and `zoo/fig12_edp/demo/all_bench/cases/` (176 tracked files); `zoo/archx/zoo/snn_edp/test_legacy_counts.py` line 11 | Rule 15.18 marks them to leave and says no test reads them. A test of the energy model reads them through the untracked file `demo/layer8_dummy/output_paths.json`. That file is absent from a checkout, so the six tests of that file fail before and after | Remove the folders and change or remove the test, or keep them |
| 6 | Z11 | `zoo/fig1_energy_profiling/configs/cases.json` (after Z11: `inputs/configs/cases.json`) | Figure 1's code keeps the folder name `outputs/` and does not move to `results/`, because the case list holds 1,440 paths that begin with `outputs/manifest/` and is covered by a recorded hash | Accept the exception to rule 15.4, or make the case list again |
| 7 | Z17 | The Stokes runner of the cache study, `zoo/cache_dse/stokes_kit/` (after Z17: `zoo/cache_dse/jobs/stokes/`). The exact file is not recorded in the sources read for this file | A fallback variable named `repo` resolves to `<repo>/zoo`. It is unused in practice and was left as it is | Fix it, or leave it |
| 8 | Z19 | `zoo/demo_l2pf/results/loas/results.csv` | The task could not be run again on the login node (the run was killed at 11.3 GB). The tracked `results.csv` uses policy names from before an earlier rename. Z19's check as written is that `run.py` reproduces this file | Run it as a cluster job; decide whether the tracked file is made again with today's names |

### 4.3 Further points from the preview notes

These are smaller. Each is a line someone has to settle when the row is applied. Paths are given as they are at `7272bb2` where the notes allow it. Line numbers taken from the preview notes are those of the preview tree and are a hint only; match on the text.

| Row | Point | Source |
|---|---|---|
| Z5 | The lookup finds the repository from the location of the imported package. Three old lines took the repository from a config or a manifest (`zoo/fig12_edp/delta/run_node.py` line 227, `zoo/fig12_edp/stokes/full500.py` line 453, `zoo/cache_dse/stokes_kit/make_sweep_manifest.py` line 259). The two are the same only when that repository is the checkout the script runs from | `F.md`, note A |
| Z4 | `scientific_files()` in `zoo/fig12_edp/energy_driver.py` would gain one key, `snn_edp/tables.py`. Whether the Figure 12 fingerprint covers that file is a decision | `F.md`, section 6 |
| Z4 | Five lines in `zoo/fig1_energy_profiling/archx_config/` build a path to the model and must follow its move (`model.py` line 12, `count.py` line 20, `build_table.py` line 10, `prepare_model.py` lines 7 and 51, `build_genus_bank.py` line 83). In the preview, `src/test_price_bank.py::test_committed_table_matches_banks` failed until they did | `C.md`, section 5; `F.md`, section 5 |
| Z4 | Four scripts kept under `zoo/fig12_edp/stokes/full500_rows_fetch_20261116/accounting/` name the old import path. Whether they are records or scripts to run again is the owner's call | `F.md`, section 8 |
| Z8 | `zoo/fig12_edp/.gitignore` is a file at the task's top level, which rule 15.1 does not list, and one of its lines is dead after the two old result folders leave | `B.md`, section 4 |
| Z8 | `zoo/fig12_edp/run_ec2/STAGING.md` line 23 excludes the campaign's output folder from a copy. After Z3 the schedules are tracked in `results/`, so excluding all of `results/` would drop them | `E.md`, section 3 |
| E3 | `zoo/fig2_hw_n_sweep/record_provenance.py` line 280 lists `src/lays/tracer/cli.py` as a source file to record. The file is split into three; which of them the list names is a decision | `A.md`, section 4c |
| D rows | `zoo/fig12_edp/nocsim/driver.py` lines 47 to 48 list source files for a fingerprint. Two of the files moved to `formats/`, and the code the list meant from two others moved as well | `A.md`, section 4c |
| Z rows | Result folders that used to be hidden by the `.gitignore` line `outputs/` are named `results/` after the layout rows, and nothing ignores them. The notes propose the new lines per task. Tracked `.json` and `.yaml` files in moved folders stay tracked, but a new file of these kinds needs `git add -f` or an exception line | `C.md`, `D.md`, `E.md`, `F.md`, their `.gitignore` sections |
| Z rows | Notes of past work that name old paths: whether rule 8.4 keeps their text is the owner's decision | `C.md`, section 3; `D.md`, section 6 |

### 4.4 Points the plan itself left "to settle in the row"

| Row | Point |
|---|---|
| F2 | The test names: the rulebook's table under rule 1 and the target tree disagree for three files, see section 6 |
| R2 | `docs/REPRODUCE.md` goes into the root `README.md`, or stays as a root-level file |
| R5 | `requirements.txt` pins archx "with Z6"; Z6 is held. Closed: Z6 is applied, and the pin is in `zoo/snn_edp/requirements.txt` (section 2.5) |
| R7, last clean-up | Whether data files over 1 MB move to the trace store (rule 7.2); `zoo/fig12_edp` alone tracks 140 MB |
| Z11 | The exact step list of Figure 1's new `run.py`: the README lists the VGG16 steps, and the ResNet19 steps are in `src/resnet19_ext.py`, `src/resnet19_collect.py` and `archx_config/stage_ab_resnet19.py` |
| Z13 | `zoo/fig2_hw_n_sweep/inputs/manifest.json.stale-5sample.bak` is a stale backup by its own name; it moves with `inputs/` unless the owner says it leaves |
| Z15 | No tracked script records the loop that ran the reuse-distance script over the 130 traces |
| Z18 | Which of the eight notes of `zoo/eval_scaling/docs/` belong to the scheduler-only study. Also: `sched_scaling/make_configs.py` line 54 reads `configs/arch_<arch>_<side>_x1.yaml`, files that the top-level `make_configs.py` writes and that are not tracked |
| Release | Two PDFs of other groups' published papers are tracked and would be redistributed (`zoo/fig12_edp/ref/gustavsnn_hpca26.pdf`, after Z8 `zoo/fig12_edp/docs/papers/gustavsnn_hpca26.pdf`; rule 15.19; decided on 2026-12-16, section 4.0). The Gill Sans files remain in the git history (rule 15.28). `zoo/fig12_edp/milestones/config.json` holds personal account names and leaves with its folder (rule 15.23), but stays in the history as well (my inference) |
| Rule 4 | A dataset card with a licence, and a mount trial on a cluster, before the rule is frozen |

### 4.5 Decided on 2026-12-24, and what waits now

| Decided by | Question | Decision |
|---|---|---|
| The owner | The raw campaign rows (Z10) | Sent from Delta. All 230 files match `source_manifest.json` |
| The owner | scipy, on which the width of the error bars depends | It goes into `requirements.txt` (`6f8b20c`) |
| The owner | Commits and pushes | Each reviewed row is committed, verified against the reference run and pushed |
| The owner | Whether to query the public trace dataset | Left to the manager. The query was made: the dataset holds exactly the 8 folders and 157 arrays that `examples/input_trace/README.md` lists, and not the SDT capture of Figure 2 (`10a2271`) |
| The owner | The second copy of the raw rows, outside the repository | Removed |
| The owner | The Python version in `pyproject.toml` | Left to the manager. It stays 3.10, and the root README says why (`86a9ee0`) |
| The owner | The intervals of the cache study | The summaries are remade with the Student-t factor (`438d8e5`) |
| The owner | The redraw of the ten-bar figure of the cache study | "yes": both files are replaced by a redraw from the remade table (`8d10480`) |
| The owner | The y axis of Figure 2 | It is linear, as the code draws it and the README says (`db6abaf`) |
| The owner | The missing inputs of Figure 12 | Sent from Delta; the three files are tracked (`af05fc7`) |
| The owner | Whether Gurobi works | Checked at the owner's request: it does, and the reference solve is made (section 3.6) |
| The manager, told to the owner | The holding copy of rule 15.24 (Z10, Z21) | None is made |
| The manager, told to the owner | Files that a README needs and that are on no branch or tag | The README states the fact; no file is added. The three of Figure 12 were added later, when the owner sent them (`af05fc7`) |
| The manager, told to the owner | Old model paths in the notes of `zoo/fig12_edp/docs/` | The notes name paths relative to the repository |
| The manager, told to the owner | The Python version in the root README | 3.12 |

What waits for the owner. Each point is a row of section 2.8, where the files and the effect are given:

- The SDT capture: "One capture of Figure 2 is not in the public trace store". It is not on Delta.
- The missing inputs of Figure 1: "Six files that code reads were on no branch or tag; three are left". The two ResNet19 files are not on Delta; the VGG16 numbers are on the reconstruction cluster, outside the repository.
- The title, the venue and the figure numbers: "No tracked file gives the paper's title or venue". The title and the venue in the README are pending: the paper is under review, and the owner decides later. The figure numbers stay open with them.
- The licence file: "No licence file". The owner on 2026-12-24: "ignore this question for now". It is set aside and not asked again.
- The rename of rule 15.17: "The name `demo` is still inside `zoo/fig12_edp/`".
- Three older rows: "A second docstring that the code contradicts", "Notes under `zoo/` cite documents that left", and "Fixture tests of Figure 12 that cannot pass".

The points that section 4.0 lists as still waiting wait as before.

## 5. How to resume

### 5.1 The order

The sources give these constraints on the order. Where two items have no recorded order between them, the list says so.

1. **Part 1 is finished.** No row waits (section 2.3). The points that wait for the owner are in section 4.5; none of them is a row.
2. **Decide what happens to the branch.** Part 1 is on `ISCA_artifact`. The owner said Part 2 is done "on a different branch". The name of that branch and the commit it starts from are not decided. Rule 6.1 says branches are joined only when the owner says so.
3. **The Gurobi licence and the re-solve reference** (section 3.6) are done since 2026-12-24, so work that needs a new schedule can start. The NoC timing work does not need the licence, because the cache engine and `make demo` do not solve (my inference from rule 13).
4. **The NoC timing of `cachesim`** (section 3.1). The plan places it as the first new work after the reconstruction and before the 500-sample runs. Steps 1 and 2 can be built before decisions 1 and 3 are answered.
5. **The parameter questions** (section 3.4) before any long run (my inference).
6. **The 500-sample runs** (section 3.5), after items 4 and 5.
7. **The scalability redesign** (section 3.2) and **the sensitivity study** (section 3.3). Both come after the reconstruction (rules 15.14 and 15.8). No order between them, or between them and items 4 to 6, is recorded. Both use `cachesim` if a cache series is drawn, so their numbers depend on item 4 (my inference).
8. **The last clean-up**: the large data files (rule 7.2), and the points of sections 4.4 and 4.5 for a public release. The demo traces stay in git (R6, section 4.0).

### 5.2 What must be true before starting

| Condition | State on 2026-12-24 | Where to look |
|---|---|---|
| Part 1 is complete, and every commit matched the reference | Every row is applied or closed | The status table of section 2.3, which gives the cluster check of each commit |
| The archive tag exists | `archive-2026-12` on `7272bb2`, in the repository and on the remote | `git ls-remote --tags origin` |
| The conda environment | `lays` exists on the reconstruction cluster (`/scratch/user/<account>/.conda/envs/lays`); it has scipy 1.18.1 since 2026-12-24. The package list of the reference run, `nc/out/ref/pip_freeze.txt`, is older and does not name scipy | Rule 13.1: built from `requirements.txt` |
| The Gurobi licence | Works on the reconstruction cluster; a compute node needs `module load WebProxy` | Section 3.6 |
| The other clusters | Not reachable from the reconstruction cluster; the state of samples on Delta and DeltaAI is not known | Section 3.5 |
| The traces | The 500-sample suite is in the Hugging Face dataset `YYDS555125/neuro-cache-traces` (35.15 GB); the five-sample demo traces are in git. The SDT capture of Figure 2 is not in the dataset (section 2.8) | Rule 4; `examples/input_trace/README.md` names the dataset and the revision (rule 4.4) |
| The raw campaign rows | On the reconstruction cluster, in the ignored folder `zoo/fig12_edp/results/full500_rows_fetch_20261116/rows/` (1.7 GB); not in git, so a fresh clone lacks them | Section 3.5.2, item 6 |
| The cluster checkouts | A campaign that is part of the way through cannot resume after pulling the branch | Section 2.6 |
| The decisions | Open | Sections 3.1.9, 3.2.8, 3.3.3, 3.4 and 4.5 |

### 5.3 The verification tools, and how the check changes for Part 2

The tools of section 2.4 are under `/scratch/user/<account>/nc/`: `verify.sbatch`, `tools/verify_commit.sh`, `tools/compare.sh`, `tools/sched_ref.sh`, `tools/dump_lp.py`, and the reference outputs in `out/ref/` and `out/ref_sched/`. They are outside the repository. A scratch file system is usually not permanent (my inference; whether this one is purged is not recorded), so they should be copied into the repository or into a durable place before the chat history is gone. Their absolute paths (`/home/<account>/projects/neuro_cache`, `/scratch/user/<account>/nc`, the cluster's module names in `verify.sbatch`) have to be changed for another user or cluster.

For Part 1 the check is "identical to the reference". For Part 2 it changes:

- **The NoC timing** keeps the old check as its first test: with `noc_model = none`, `make demo` gives the reference `results.csv` and the 43 C++ test files pass unchanged. On top come the hand-computed cases of section 3.1.8. If `links` or `distance` becomes the default (decision 8), a new reference `results.csv` has to be taken, twice, as rule 13.2 did for the old one (my inference).
- **Scheduler work** is checked by the re-solve reference of section 3.6, and by the model dump, which needs no licence server.
- **Zoo tasks** have no shared check; each task states its own.

### 5.4 The first hour on the new branch

1. Read section 2.3 to see what each row did and in which commit, and section 4.5 for what waits.
2. Confirm that the tag `archive-2026-12` points at `7272bb2`, and that the head of the branch still gives the reference `results.csv` (`tools/verify_commit.sh <commit>`, then `tools/compare.sh <label>`).
3. Check that the Gurobi licence still works (`GRB_LICENSE_FILE`; on a compute node with `module load WebProxy`).
4. Take the open decisions to the owner and the supervisor, one at a time, each on a concrete case: decision 1 of section 3.1.9 first, because it is the one explicitly left to the supervisor.
5. Start step 1 of section 3.1.7, which changes no number.

## 6. Where the sources disagree

These points were found while this file was written. None is resolved here.

| Point | One source | Another source |
|---|---|---|
| Test names for row F2 | The rulebook's table under rule 1: `test_nocsim_step_cycles.py`, `test_cachesim_stream_writer.py`, `test_nocsim_eventsim_flits.py` | The target tree in `srclays_rows.md` and the table in `rest.md`: `test_formats_step_cycles.py`, `test_formats_weight_stream.py`, `test_nocsim_flits_per_packet.py`. `rest.md` also leaves open `test_tracer_trace.py` against `test_formats_workload.py` |
| The end of each `__main__.py` | Rule 10.7: `raise SystemExit(main())` | `srclays_rows.md`: `sys.exit(main())` |
| The name of the request setting in the NoC plan | The files table: `noc_request_bytes` | The section on the request trip: `noc_request_packets` |
| Hops on a 4 by 4 mesh | The NoC plan: 1 to 7, with the L2 at the global buffer's port outside the grid | The survey: at most 4 from a central node and 6 from a corner, with the L2 at a node of the mesh |
| The farthest node in the NoC plan's examples | 16 hops in the table "what a weight fetch costs" (a chain of 1 by 16) | 7 hops in the table of the two readings (a 4 by 4 mesh). Both are right for their mesh shape; the plan explains it in its last section |
| Rows of the default energy table marked pending | Rule 12: 47 entries marked `pending-ASAP7-synthesis` | Session fact: 48 of 98 rows. A parse of the file at `7272bb2` for this file gives 98 rows, 48 with `placeholder` set to that value and 47 with `source` set to it |
| Scripts that name a path into `zoo/archx/` | Rule 11 and `rest.md`: 25 | Session fact: 28. The trial log lists 29 files at `7272bb2` |
| Copies of `dim_totals` | The plan and the preview note `A.md`: three | The repository: four identical copies, the fourth named `_compute_totals` in `nocsim/schedule/steps.py` (commit `45c694d`) |
| Files that read the Gill Sans fonts | Rule 15.28: "no script reads them" | The rulebook's own note at the end of rule 15 says `fig3_design_space/plot.py` line 34 reads the font files from that folder; the preview found four scripts |
| Tests that read the dry-run data of Figure 12 | Rule 15.18: "no test reads the dry-run data" | The preview: `test_legacy_counts.py` of the energy model reads it |
| Where the reconstruction is committed | Rules 6.1, 6.2 and row R0: a new branch `reconstruction` | Session fact: `ISCA_artifact`, on the owner's instruction (section 2.5) |
| The state of the reconstruction cluster in the scalability plan | The plan tab (2026-12-09): the conda environment does not exist and the licence is untested | Session facts (2026-12-10): the environment exists and the licence has expired |
