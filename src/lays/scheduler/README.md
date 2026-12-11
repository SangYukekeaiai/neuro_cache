# lays.scheduler: the SNN scheduler

The scheduler solves a loop schedule for one SNN layer on one accelerator: which prime factor of each
of the seven dimensions (`KH`, `KW`, `CIN`, `COUT`, `HO`, `WO`, `T`) runs at the node level, at the
NoC level and off chip, spatially or temporally, and in which order. It builds a mixed-integer program
in the style of CoSA and solves it with Gurobi. The tracer and the NoC simulator read the schedule
file it writes.

Every command that solves needs `gurobipy` and a Gurobi licence (`GRB_LICENSE_FILE`). `--help` imports
no `gurobipy`; neither does a `solve-trace` call that finds every schedule already in its cache with
matching digests (see Known limits).

## Commands

From the repo folder, with `src` on `PYTHONPATH`. Each example needs a Gurobi licence.

```bash
# one layer, one traffic mode (the defaults of --layer, --arch and --dataflow are these files)
PYTHONPATH=src python -m lays.scheduler solve \
    --layer examples/workloads/sample_snn_layer.yaml \
    --arch examples/arch/spinalflow.yaml --dataflow examples/node_mapspace/spinalflow.yaml

# the same layer under every traffic mode, keeping the one with the lowest score
PYTHONPATH=src python -m lays.scheduler enumerate \
    --layer examples/workloads/sample_snn_layer.yaml \
    --arch examples/arch/spinalflow.yaml --dataflow examples/node_mapspace/spinalflow.yaml

# layers of a captured trace, one schedule file per layer
PYTHONPATH=src python -m lays.scheduler solve-trace --arch loas \
    --trace-root examples/input_trace/loas --trace-dirs resnet19_T4_n5 \
    --layers layer_09_layer2_0_conv2 --cache-dir data/schedules
```

`python -m lays.scheduler solve --help` (and `enumerate --help`, `solve-trace --help`) lists every flag.

- `solve` and `enumerate` take `--layer`, `--arch`, `--dataflow`, `--out`, `--time-limit`, `--mip-gap`
  and `--solver-log`; `enumerate` also takes the score weights `--w-u` (0.1), `--w-tr` (1.0) and
  `--w-dl` (10.0). Each exits 0 with a solution, 3 without one, and 2 when an input is missing or
  invalid or Gurobi fails.
- `solve-trace` takes `--arch` (required, one of `ARCH_NAMES` in `src/lays/formats/shared_constants.py`),
  `--arch-yaml` (default `examples/arch/loas_inst16_node32kb.yaml` for loas, else
  `examples/arch/<arch>.yaml`), `--node-mapspace` (default `examples/node_mapspace/<arch>.yaml`),
  `--trace-root` and `--trace-dirs` (where each capture's `meta.json` is), `--layers` (each name applies
  to the trace dirs whose `meta.json` has it; default every layer `valid_layer_names` accepts),
  `--cache-dir` (required) and `--force`. A `--layers` name that no trace dir has exits 2; a layer that is
  infeasible or fails is recorded and the call exits 1 after the other layers are done.

The one-shot run (`python -m lays.pipeline`) calls `solve-trace` only for a layer that has no schedule
under `examples/schedules/`.

## Inputs

- The layer, arch and node mapspace YAML files, read through `lays.parser` (`src/lays/parser/README.md`).
- For `solve-trace`, a capture's `meta.json`: `build_workload_from_trace` in
  `src/lays/formats/input_to_sched_tracer_workload.py` turns one of its layers into the workload that is
  solved, and `valid_layer_names` there says which layers can be solved and replayed.

## Outputs

| Command | Output |
|---|---|
| `solve` | `--out`, default `$NEURO_CACHE_DATA/scheduler/schedule.json` (`data_root` in `src/lays/util.py`): the raw result of `solve_schedule`; a summary is printed. |
| `enumerate` | `--out`, default `$NEURO_CACHE_DATA/scheduler/enumeration.json`, and the printed summary beside it with the suffix `.txt`. |
| `solve-trace` | `<cache-dir>/<arch>/<trace_dir>/<layer>.json`, one schedule file each, and `<cache-dir>/summary.csv` with the columns `arch, trace_dir, layer, status, dram_num_steps, error`. |

A schedule file holds the fields of `ScheduleArtifact` in
`src/lays/formats/sched_to_tracer_noc_schedule.py`: `arch`, `trace_dir`, `layer_name`, `workload`,
`result` (the raw solve result with its `strategy`), `dram_num_steps`, `mode` (the winning traffic mode),
`arch_yaml_sha256` and `mapspace_yaml_sha256`. The `strategy` block is read back by
`schedule_from_strategy` in `src/lays/formats/sched_to_tracer_noc_decode.py`. The constants shared with
the readers (`SNN_GB_START_LEVEL`, `ARCH_NAMES` and the variable indices) are in
`src/lays/formats/shared_constants.py`. The tracked schedules of the demo layers are under
`examples/schedules/loas/`.

## Files

| File | What it holds |
|---|---|
| `__main__.py` | The command line: `main`, `_build_parser`, `_run_solve`, `_run_enumerate`, `_run_solve_trace`, `_default_arch_yaml`. |
| `report.py` | The printed summaries: `_print_summary` for `solve`, `format_enumeration_summary` for `enumerate`. |
| `solve.py` | `solve_schedule` builds and solves the model for one traffic mode; `solve_best_schedule` solves every mode and keeps the lowest score. |
| `enumerator.py` | `enumerate_modes`: every traffic mode with the score weights given, and the comparison. |
| `modes.py` | `TrafficMode`: `BASE` and twelve loop-order variants for partial sums and membrane potentials, and what each adds to the model. |
| `schedule_vars.py` | `create_schedule_vars`: the decision variables and the loop-level layout. |
| `constraints/` | `assignment.py`, `node_capacity.py`, `node_level.py`, `spatial.py`, `temporal_order.py`. |
| `objectives/` | `utilization.py`, `compute.py`, `traffic/` (`spatial.py`, `temporal.py`, `total.py`) and their sum in `combined.py`. |
| `metrics.py` | `extract_metrics`: the score's terms read back from the solved variables in linear scale. |
| `strategy.py` | `build_strategy`: the solved levels written as the `strategy` block of the result. |
| `artifact.py` | `solve_and_cache_schedule`: solves one layer of a capture with `solve_best_schedule` and writes its schedule file. |

## The score

`solve_best_schedule` and `enumerate_modes` compare the traffic modes by one score, lower is better:

    score = W_u * (Util_weight + Util_psum + Util_vmem)
          + W_Tr * (Tr_weight + Tr_psum + Tr_vmem)
          + W_Dl * Dl

`Util_v` is the bytes of variable `v` resident in the NoC-level buffer, `Tr_v` is `Util_v` times its
spatial cost times its temporal traffic, and `Dl` is the number of temporal iterations over all levels.
The docstring of `enumerator.py` defines the terms; `metrics.py` computes them.

## Known limits

- Solving needs Gurobi; there is no other solver.
- `solve-trace` skips a layer only when its schedule file exists and the stored `arch_yaml_sha256` and
  `mapspace_yaml_sha256` equal the SHA-256 of the arch and mapspace files given; a file it cannot read,
  or one without those fields, is solved again. The tracked schedules under `examples/schedules/` carry
  no digests, so `solve-trace` on them solves again; the one-shot run reads them directly.
- The defaults of `--layer`, `--arch` and `--dataflow` of `solve` and `enumerate` are relative to the
  current folder; those of `solve-trace` are taken from the repo folder.

## Tests

`tests/test_scheduler_cli.py` covers `solve-trace` without solving: a cached schedule is skipped without
importing `gurobipy`, a schedule whose stored digests differ from the config files is solved again (the
solve is replaced by a stand-in), the default arch file for loas, and `--layers` applying only to the
trace dirs that have the layer.

```bash
PYTHONPATH=src python -m pytest tests/test_scheduler_cli.py -q
```
