# Figure 1 energy profiling

Figure 1 of the paper shows, for LoAS on ResNet19 and VGG16, the off-chip energy (weights and other) with a weight scratchpad of 128 KiB, 256 KiB, 512 KiB and 1 MiB and with the ideal, normalized to the 128 KiB bar of each panel. The labels on the bars give the gap to that bar. `plot.py --panels resnet19 vgg16` draws it.

**The figure cannot be redrawn from this repository.** `plot.py` reads `outputs/fig1_numbers.csv` (VGG16), `outputs/resnet19_fig1_numbers.csv` and `outputs/resnet19_energy_validation.json`. Neither these files nor the retained counts behind them are in the repository, on any branch or tag: `outputs/` is not tracked. Without the counts `run.py` cannot run, and without the numbers and validation files `plot.py` cannot. The VGG16 counts were made on Stokes ([submission](jobs/stokes/submission.json)). Every `outputs/...` path in this README is untracked.

- `plot.py --panels resnet19 vgg16` writes `outputs/fig1_energy_profiling_resnet_vgg.pdf` and `.png`, `outputs/fig1_resnet_vgg_caption.txt` and `outputs/fig1_resnet_vgg_provenance.json`.
- `src/collect_whole_run_bounds.py` writes the VGG16 numbers: `outputs/fig1_numbers.csv` (bar and segment means with 95% CI), `outputs/whole_model_samples.csv`, `outputs/layer_energy.csv` and `outputs/energy_validation.json`.
- `src/resnet19_collect.py` writes the same four files for ResNet19, with the prefix `resnet19_`.

## The energy campaign behind the numbers

The VGG16 campaign compares single-node PTB, LoAS and GustavSNN on all twelve kept B09 VGG16 convolution layers, samples 000 to 009; the figure shows its LoAS rows. Only weight scratchpad capacity varies: 128 KiB, 256 KiB, 512 KiB and 1 MiB. The ideal bar uses deduplicated unique-weight reads and fills at 256 KiB and its own runtime bracket. Its value is the midpoint energy; the interval columns of `fig1_numbers.csv` cover the runtime bounds and sample uncertainty, and `plot.py` does not draw them. The full dedup audit (`outputs/self_checks/ideal_dedup_audit/verification.json`) confirms that all three architectures have the same absolute ideal off-chip weight energy; their normalized values use different baseline denominators.

There are 1,440 native/NoC cases and price-free archx checkpoints, 1,800 priced layer rows including ideal, and 150 complete whole-model sample groups. All 15 bars (three architectures, five bars each) contain twelve layers and ten samples. The saved SHA inventories verify 11,520 native files and 4,320 archx files unchanged by pricing.

The ResNet19 campaign covers LoAS only: 13 stride-1 convolution layers, ten samples, the same four sizes and the ideal, whose duration is simulated (`src/resnet19_collect.py`) and not bracketed.

Logic prices are **ASAP7 Genus synthesis-only estimates**, using the nine measured basic modules, linear width/depth interpolation and explicit compositions. Reports have unconstrained I/O and mixed default library declarations (AO/INVBUF/OA/SEQ 0.77V/0C; SIMPLE 0.70V/25C). No post-route parasitics or uniform-TT/end-to-end timing claim is made. SRAM uses the FN-CACTI 7nm/0.7V extrapolated physical model; commodity DDR4/IO retain the pinned CACTI7 model. The full table hash is in [table_manifest.json](archx_config/table_manifest.json) and the caption. These are not final post-route prices.

## Hardware and input contracts

LoAS has sixteen COUT PEs; PTB has eight; GustavSNN has one HO stream and eight COUT lanes, one detector and no two-stream merger. [The inventory](docs/energy_model.md) and [architecture manifest](inputs/configs/arch_manifest.json) record every physical instance and geometry.

All twelve configurations have fixed 256 KiB psum and 512 KiB vmem capacity. They cover the approved 128/256 KiB sizing envelope with 25% margin and power-of-two rounding; one-pixel GustavSNN visits use less simultaneous state without resizing these provisions. They are capacity/feasibility provisions, charged once for area/leakage with **zero added dynamic SRAM accesses**. State activity remains in native registers/LIF/RFs. Fixed inventory does not imply fixed leakage energy when duration varies. No GB exists: the required NoCLevel schema slot is inert and every case has zero GB events.

The schedule constructor enforces HO→WO→COUT for LoAS/PTB, with the complete T batch resident inside each visit; GustavSNN uses COUT→HO→WO→T with one pixel/timestep per visit and a resident weight tile across pixel/time steps. The twelve manifests (`outputs/manifest/index.json`) contain 144 native-bridge-compatible schedules. [Schema and report checks](docs/schema_and_report_checks.md) record the exact contracts. The classifier is excluded; no convolution is dropped for state-buffer capacity.

Inputs under `$NEURO_CACHE_TRACES/B09/loas_vgg16_T4_n500/` are read-only. All generated files are in this directory; the shared simulator and the installed archx are used without edits. The retained PTB/LoAS counts come from `fig1-counts` arrays 1147750/1147751; GustavSNN counts come from array 1149283 with the decoded T-innermost traversal. [Submission](jobs/stokes/submission.json), [preflight](jobs/stokes/preflight.json), [accounting](jobs/stokes/accounting.txt), and fetch verification (`outputs/count_fetch_verification.json`) retain evidence. The timestep recount (`outputs/self_checks/temporal_order/REPORT.md`) records all 480 cases, unique-weight and compulsory-traffic gates, and the measured segment deltas.

## Reproduce from retained counts

Run from the repository root, with all BLAS/OMP thread counts set to one, `PYTHONDONTWRITEBYTECODE=1` and `ARCHX_DISABLE_PERFORMANCE_CACHE=1`. The `archx_config/` steps need archx and run in the environment `fig12-archx`; [the characterization README](../snn_edp/inputs/characterization/README.md) (Provisioning) creates it, and [the root README](../../README.md#installation) gives the same two install lines. `plot.py` needs only Matplotlib and NumPy: the environment of the root README's Installation. The text font is Gill Sans, or Gill Sans MT, when installed, else DejaVu Sans; `plot.py` writes the font it used into its provenance file.

```bash
# Stage A: counter files -> saved graph; no table argument or table read.
conda run -n fig12-archx python -B zoo/fig1_energy_profiling/archx_config/count.py

# Stage B: saved graphs + table only; simulator inputs are not opened.
conda run -n fig12-archx python -B zoo/fig1_energy_profiling/archx_config/price.py \
  --table zoo/fig1_energy_profiling/archx_config/energy_table_asap7_syn.json

conda run -n fig12-archx python -B zoo/fig1_energy_profiling/src/collect_whole_run_bounds.py
MPLCONFIGDIR=zoo/fig1_energy_profiling/outputs/mplconfig \
  python -B zoo/fig1_energy_profiling/plot.py --panels resnet19 vgg16
```

`run.py` makes the numbers in one command: the three steps above before the plot, then the ResNet19 Stage A and Stage B over all four sizes (`archx_config/stage_ab_resnet19.py`) and the ResNet19 whole-model collection (`src/resnet19_collect.py`), in that order. It runs each step under the Python that starts it, prints each command first and stops at the first step that fails. It runs in the `fig12-archx` environment, with the settings above and the `PYTHONPATH` that `stage_ab_resnet19.py` documents:

```bash
PYTHONPATH=src:. conda run -n fig12-archx python -B zoo/fig1_energy_profiling/run.py
```

`plot.py` is not a step of `run.py`. It draws the figure afterwards in the environment of the root README's Installation, with the `plot.py --panels resnet19 vgg16` command of the first block above.

Both stages also accept a single-case/checkpoint path and output directory (`--help`). A synthesis/table update runs Stage B only. Tests execute counting with the table absent, pricing with simulator-input access blocked and count callbacks forbidden, and a changed-table reprice with byte-identical count checkpoints. The retained fixed-time pricing test checks the source dynamic estimate. The displayed whole-run ideal is computed by `collect_whole_run_bounds.py`: native compute is fixed, duration is bracketed, and leakage follows that bracket. The pre-execution analysis (`outputs/self_checks/whole_run_ideal/PRE_EXECUTION.md`) supplies coverage, native work/stalls, and per-case bounds; the fixed-time figure archive (`outputs/archive/fixed_time_before_whole_run.json`) remains available for comparison.

```bash
PYTHONPATH=src:. conda run -n fig12-archx python -B -m pytest -q \
  zoo/fig1_energy_profiling/src \
  --basetemp=zoo/fig1_energy_profiling/outputs/tmp/tests -p no:cacheprovider
```

## Not started by run.py

- `src/resnet19_ext.py` builds the ResNet19 schedules, manifests and `inputs/configs/cases_resnet19.json` from the ResNet19 input capture, in the environment its docstring names. Its products are inputs of the ResNet19 count runs, not of the energy steps.
- The ResNet19 count and ideal runs (`src/run_task.py` and `src/whole_run_ideal.py` over `inputs/configs/cases_resnet19.json`) are cluster array runs over input traces that are not on this machine. `stage_ab_resnet19.py` and `resnet19_collect.py` read their retained results in `outputs/counts_resnet19/` and `outputs/whole_run_ideal_resnet19/`.
- The SpikingLM steps (`src/spikinglm_ext.py`, the three `*_spikinglm.sbatch` jobs in `jobs/stokes/` and `src/spikinglm_collect.py`) make the SpikingLM panel, which the paper's figure does not show. Without `--panels`, `plot.py` draws that panel too, from the retained `outputs/spikinglm_fig1_numbers.csv` and `outputs/spikinglm_energy_validation.json`.

## Scripts that read the input traces

The input traces are kept outside the repository. These scripts find them under
`$NEURO_CACHE_TRACES` (read by `lays.util`) and stop with a message naming the variable when
it is unset:

- `src/check_schedule_contract.py`, `src/prepare_arch.py` and `src/make_schedules.py`:
  `B09/loas_vgg16_T4_n500`, through `trace()` in `src/schedule_spec.py`;
- `src/audit_ideal.py`: the same capture;
- `src/resnet19_ext.py`: `B09/loas_resnet19_T4_n500`, unless `--trace` names the capture folder;
- `src/spikinglm_ext.py`: `A07/spikinglm_t4_T4_n500`, unless `--trace` names the capture folder.

They run from the repository root with `src` and the root on the import path:

```bash
export NEURO_CACHE_TRACES=/work/<disk>/<project>/<account>/input_trace_delta
PYTHONPATH=src:. conda run -n fig12-archx python -B zoo/fig1_energy_profiling/src/audit_ideal.py
```

The job files in `jobs/stokes/` pass `--trace-root` themselves and do not read the variable.

## Layout

`run.py` makes the numbers and `plot.py` draws the figure. `inputs/configs/` holds the case list, the schedule contracts, the architecture manifest and the segment map; `arch/` the twelve architecture files and their three bases; `jobs/stokes/` the Stokes job files and the records of their runs; `src/` the steps, checks and tests; `archx_config/` the archx model and the price bank; `docs/` the design notes. The job files take the task folder from `$SLURM_SUBMIT_DIR`, so they are submitted from `zoo/fig1_energy_profiling/`; `jobs/stokes/submission.json` records the `sbatch` commands of the two count arrays.

Two folders keep their names. `outputs/` stays `outputs/`: `inputs/configs/cases.json` names its 1,440 manifests as `outputs/manifest/...`, and the case list stays byte-identical so that it matches its recorded hash. `arch/` stays at `arch/`: `inputs/configs/arch_manifest.json` and the manifests retained on Stokes name the architecture files as `arch/<name>.yaml`, and the scripts open those paths from the task folder.

`jobs/stokes/source_sha256.json` and `jobs/stokes/preflight_sources.json` record a source check made before the Stokes count runs: the first holds the hashes of 407 files, keyed by the paths of that time (`zoo/fig1_energy_profiling/configs/cases.json`, `zoo/fig1_energy_profiling/stokes/fig1_counts.sbatch`, ...), and the second its result. No script in this repository reads them.
