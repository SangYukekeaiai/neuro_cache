# zoo/common: code that several tasks share

A file lives here when two or more tasks in `zoo/` use it. A task imports from `lays`,
from this folder and from itself, and from no other task. A script puts this folder on
its import path itself, as `sys.path.insert(0, ...)` with the path to `zoo/common`.

| File | What it is | Used by |
|---|---|---|
| `bridge_check.py` | The bridge check of the campaign: `check_bridge_compatibility` decodes every tile of a solved schedule and checks it against the contracts of its architecture's native bridge, `_bridge_tile_violations` checks one tile. | Imported by `zoo/wt500_campaign/run.py` (before a schedule enters the campaign manifest) and by `zoo/fig1_energy_profiling/src/make_schedules.py`, `resnet19_ext.py`, `spikinglm_ext.py` and `check_schedule_contract.py`. |
| `cache_grid.py` | The cache-grid builder: `examples/cache/base.json` crossed with the axes of `examples/cache/khkw_sweep.json` (`load_base`, `load_sweep`, `grid_for`, `full_grid`). `test_cache_grid.py` beside it keeps `examples/cache/khkw_grid.json` equal to `full_grid()`. The step that writes one grid file per line size is `write_grid` in `src/lays/pipeline.py`. | `zoo/demo_l2pf/run.py` |
| `make_configs.py` | Step S0 of the scaling studies. Writes the configuration snapshot into `zoo/eval_scaling_sim/inputs/`: the architecture YAMLs `arch_<arch>_<side>_x<m>.yaml`, the mapspace folders `mapspaces_<arch>_<side>/`, the cache configs `cache_x<m>.json`, `sweep_config.json` and `provenance.json`. It takes no arguments. | The simulation study `zoo/eval_scaling_sim/` reads all of them; the scheduler-only study `zoo/eval_scaling/` (`src/make_configs.py`) reads the `x1` architecture YAMLs and the `multi` mapspace folders. |
| `wt_gen_inputs_snapshot.py` | A frozen copy of the campaign's schedule generator (`zoo/wt500_campaign/run.py`), kept apart so that the scaling studies do not change when the campaign does. It solves the schedules of the chosen architectures into an output folder and writes their manifest. Its default folders are those of `zoo/eval_scaling_sim/`. | Imported by `zoo/eval_scaling_sim/src/gen_inputs.py` and `zoo/eval_scaling/src/gen_inputs.py`, which both restrict it to the capture `B09/loas_vgg16_T4_n500`. |
| `fig12_roofline.py` | Reads the raw rows of the EDP campaign into `extract.csv`, aggregates them per architecture, arm and workload, derives the compute and DRAM roofs and checks the points against them, and writes `roofline.csv`, the three-panel figure `fig12_roofline.png`/`.pdf` and a provenance note. By default it writes to `zoo/eval_roofline/results/` and `zoo/eval_roofline/docs/fig12_provenance.md`; the `run.py` of each task below passes that task's `results/` instead. | Run by `zoo/eval_roofline/run.py` and `zoo/eval_spad_cache/run.py`; imported by `zoo/eval_roofline/plot.py` and `zoo/eval_spad_cache/plot.py` (the roof and point loaders). |
| `energy_tables.py` | The energy tables by name: `table_path(name, repo=None)` returns the file that `zoo/snn_edp/tables.yaml` lists for `name`, under `repo` (default: this checkout); `DEFAULT_TABLE` is `asap7_partial`. A name that is not listed or a listed file that is missing stops with a message naming `tables.yaml`. `test_energy_tables.py` beside it checks every listed file against its sha256. | The scripts of `zoo/fig12_edp/`, `zoo/fig1_energy_profiling/` and `zoo/cache_dse/jobs/stokes/make_sweep_manifest.py` that read an energy table; the model package `zoo/snn_edp/src` keeps its own default path. |

Run from the repository root:

```bash
PYTHONPATH=src python -m pytest zoo/common
PYTHONPATH=src python zoo/common/make_configs.py
PYTHONPATH=src python zoo/common/fig12_roofline.py <rows_dir>
```

`make_configs.py` reads the campaign mapspaces in `examples/node_mapspace/campaign/` and the
cache template `examples/cache/base.json`, and it needs the capture's `meta.json` under
the trace root to write `provenance.json`. `fig12_roofline.py` needs
the raw campaign rows, which are kept outside the repository; the folder in its
docstring holds the rows the figure is drawn from.

The input traces and the campaign rows are found through two variables, read by
`lays.util`:

```bash
export NEURO_CACHE_TRACES=/work/<disk>/<project>/<account>/input_trace_delta
export NEURO_CACHE_DATA=/work/<disk>/<project>/<account>
```

- `make_configs.py` reads `$NEURO_CACHE_TRACES/B09/loas_vgg16_T4_n500/meta.json`.
- `wt_gen_inputs_snapshot.py` reads its captures under `$NEURO_CACHE_TRACES`, unless
  `--trace-root` names another folder.
- `fig12_roofline.py` with no `rows_dir` reads
  `$NEURO_CACHE_DATA/neuro_cache_figs_20261116/fig12_edp/stokes/full500_rows_fetch_20261116/rows`.

A script that needs `NEURO_CACHE_TRACES` stops with a message naming it when it is unset.
`NEURO_CACHE_DATA` unset means `<repo>/data`.
