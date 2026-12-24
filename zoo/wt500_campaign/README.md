# wt500_campaign: the 5-arch x 8-benchmark x 500-sample weight-trace campaign

This task holds the schedules of the 500-sample weight-trace campaign, the
generator that solves them, and the job folders that turned them into weight
traces on the clusters. Its old folder name is `wt500_fig3cfg`: notes and
records in this repository that name that folder mean this one, and the
campaign keeps that name as an identifier (`name: wt500_fig3cfg` in
`inputs/sweep_config.yaml`, the schema `wt500_fig3cfg-manifest-v1` of the
manifest). The half `fig3cfg` recorded that the campaign's hardware file was
derived from Figure 3's (the table below); the schedules are not used by
Figure 3.

The campaign plan, `docs/plans/2026-11-10-weight-trace-500-campaign-plan.md`,
is in the archive tag `archive-2026-12`.

## Files

| Path | Role |
|---|---|
| `run.py` | The generator: derives each layer's workload from its capture's `meta.json`, solves one schedule per (arch, capture, layer) with the scheduler, checks each against its native bridge (`zoo/common/bridge_check.py`) and writes the campaign manifest |
| `inputs/sweep_config.yaml` | One-file listing of the whole weight-trace sweep (axes, inputs, order, outputs) |
| `results/` | The campaign schedules (below) |
| `jobs/slurm/` | The Slurm array harness that generates the weight traces from the schedules; it has no cluster path built in (`jobs/slurm/README.md`) |
| `jobs/stokes/` | The Stokes launch, monitor, pilot and cache-simulation scripts of the campaign run |
| `docs/` | The campaign's notes: `CAVEATS.md`, `HANDOFF.md`, `PAUSE-2026-11-11.md`, `layer_dim_coverage.md`, `layer_shapes.md`, `prosperity_infeasibility.md`, and one walkthrough per architecture in `walkthroughs/` |
| `src/test_run.py` | Tests of `run.py` |

The campaign hardware and map spaces live in `examples/`, where every task
reads them:

| File | Role |
|---|---|
| `examples/arch/campaign.yaml` | Campaign hardware (one fixed multi-node LAYS config, shared by all 5 archs) |
| `examples/node_mapspace/campaign/loas.yaml` | LoAS node-mapspace |
| `examples/node_mapspace/campaign/ptb.yaml` | PTB node-mapspace (T: 64) |
| `examples/node_mapspace/campaign/spinalflow.yaml` | SpinalFlow node-mapspace |
| `examples/node_mapspace/campaign/prosperity.yaml` | Prosperity node-mapspace |
| `examples/node_mapspace/campaign/gustavsnn.yaml` | GustavSNN node-mapspace |

## The schedules in results/

| Path | Content |
|---|---|
| `results/manifest.json` | The campaign manifest: 755 rows (151 per arch), 749 schedules and 6 Prosperity layers with no feasible schedule; each row carries its `mode`, the 13 `mode_statuses` and the `schedule_sha256` of its schedule; `mode_digest` holds the per-mode table |
| `results/schedules/<arch>/<capture>/<layer>.json` | The 749 schedules |
| `results/workloads/` | The per-layer workload YAMLs the sweep solved |

The schedules were solved on DeltaAI at repo commit `b1dc999` and packed on
2026-11-11 as the S2 close-out of the campaign. They need the Gurobi licence
and the full sweep to make again. Every schedule can be checked against the
`schedule_sha256` of its manifest row.

## How to run

```
export NEURO_CACHE_TRACES=/work/<disk>/<project>/<account>/input_trace_delta
PYTHONPATH=src python zoo/wt500_campaign/run.py --dry-run
PYTHONPATH=src python zoo/wt500_campaign/run.py --output-dir <folder>
```

`run.py` needs the captures under `--trace-root` (default: `$NEURO_CACHE_TRACES`; with neither,
it stops with a message naming the variable)
and, to solve, the Gurobi licence in the conda environment `--conda-env`
(default `gurobi`; [the root README](../../README.md#installation) says what it must hold). `--dry-run` writes the inventory and the planned pairs
without solving, `--smoke` solves one layer per architecture, and `--arch`
restricts the solve. It writes the schedules, workloads and `manifest.json`
under `--output-dir`, by default `$NEURO_CACHE_DATA/wt500_campaign/`
(`data/wt500_campaign/` when the variable is unset); it writes into the
tracked `results/` only when that folder is given as `--output-dir`. A
schedule already in the output folder, solved with the same hardware and
map-space files (path and content), is reused unless `--force` is given.

The job scripts read the schedules from `results/` (`results/manifest.json`
and `results/schedules/`) and write what they make under the task's
`outputs/`, which is not tracked: the Slurm cases and shard runs in
`outputs/slurm/`, the Stokes pilot in `outputs/pilot_l1/`.

```
PYTHONPATH=src python -m pytest zoo/wt500_campaign
```

runs the tests of `run.py` and of both job folders.

## Hardware (`examples/arch/campaign.yaml`): diffs from `zoo/fig3_design_space/inputs/arch.yaml`

| Field | fig3 | campaign | Why |
|---|---:|---:|---|
| `num_pes` per node | 32 | **4** | the campaign node has exactly 4 PEs (the user's setting) |
| L1 (node) weight scratchpad | 30,720 B | **32,768 B** (32 KB) | the user's L1 size for the campaign |
| L2 (global buffer) weight | 1,966,080 B | **2,097,152 B** (2 MB) | the user's L2 size for the campaign; the fig3 value is 15/16 of 2 MB |
| `problem:` block | fig3 showcase layer | **removed** | workloads come from each benchmark's `meta.json` |

Unchanged: 16 nodes, L1 psum/vmem 1,024 B, L2 psum/vmem 65,536 B, bitwidths
8/16/32, `DRAM_LATENCY: 0.25`, `single_node: false`, inter-node fanout <= 16.
Total PEs: 16 nodes x 4 = 64.

## Mapspaces: diffs from `zoo/fig3_design_space/inputs/mapspaces/`

| Arch | fig3 variant | Campaign change |
|---|---|---|
| loas | `loas_t4.yaml`: T {spatial: 4} | **T: full**, as in the published `examples/node_mapspace/loas.yaml` |
| ptb | `ptb_t4.yaml`: T {spatial: 4} | **T: 64**, the published window, as in `examples/node_mapspace/ptb.yaml` and PTBGen.h (TW_SIZE 8 x PE_COLS_MAX 8 = 64 ticks). Every current capture has T <= 32, so the cap admits every benchmark |
| spinalflow | `spinalflow_fig3.yaml` | kept as-is |
| prosperity | `prosperity_fig3.yaml` | kept as-is (CIN 16 residency: see bridge note in the file) |
| gustavsnn | `gustavsnn_fig3.yaml` | kept as-is |

Spatial-budget check against `num_pes: 4`: every mapspace's node spatial
product is exactly 4 (loas/ptb/spinalflow/prosperity COUT 4; gustavsnn
COUT 2 x HO 2), so no idle or over-subscribed lanes.

## Benchmarks and samples (fixed inputs, not files here)

8 captures under `$NEURO_CACHE_TRACES` (on Delta,
`/work/<disk>/<project>/<account>/input_trace_delta`): A02, A04, A07,
A08, B09 vgg16, B09 resnet19, C01 cifar10-dvs, C01 dvs128-gesture, all
`n_samples: 500`; the campaign runs **all 500 samples** of every valid layer.
GustavSNN executes last. See the plan for the stage list (schedule solve on
DeltaAI, generation on Stokes, delivery back to DeltaAI).
