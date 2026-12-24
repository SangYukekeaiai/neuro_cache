# Captured input spike traces: the committed LoAS subsets

`loas/<workload>/` holds one `meta.json` (layer name -> input-tensor shape
`[T, B, Cin, Hin, Win]`) plus one `<layer_name>.npy` per captured layer, binary
`uint8` spikes over CIFAR-10. Read them through
`lays.formats.input_to_sched_tracer_workload.load_layer_trace` (`src/lays/formats/input_to_sched_tracer_workload.py`),
which validates each array against the shape `meta.json` declares.

## What is committed here, and what is not

These are **5-sample subsets**, not the full captures. The originals are 10,000
CIFAR-10 samples per layer and **25.8 GB** across both workloads, which is why
they never lived in this repo.

The `_n5` suffix is deliberate: the source directories are named `_all` because
they hold all 10,000 samples, and a directory named `_all` holding five of them
would read as the full capture later.

| Directory | Layers | Samples | Size |
|---|---|---|---|
| `loas/vgg16_T4_n5` | 12 | 5 of 10,000 | 3.6 MB |
| `loas/resnet19_T4_n5` | 19 | 5 of 10,000 | 10.0 MB |

Both subsets hold **the same five images**, indices `[2697, 3078, 5110, 6367,
8502]`, drawn with `numpy.random.default_rng(0)`. The same indices across every
layer of both workloads is what makes the subset a subset of *images*: the
reconstruction walks one network's layers as a single forward pass, so a
per-layer draw would put different CIFAR-10 images in layer 2 than in layer 1.
Seed, indices, and method are recorded in each `meta.json` under `subset`.

The 500-sample captures that the figure tasks under `zoo/` read are a separate
set, not in git either; the next section says where they are.

## The traces of the figure tasks

The 500-sample suite is the public Hugging Face dataset
`YYDS555125/neuro-cache-traces`, checked on 2026-11-30 at revision
`5293b07339fd79acdf9926e5ea1a4de8dd98fa01`: 157 arrays, 35.15 GB, in 8 folders
`delta/<benchmark>/<trace_dir>/`, each with one `meta.json` and one `.npy` per
layer, as above. The table was checked against the dataset's file listing at that
revision on 2026-12-24: it has exactly these folders and layer counts, 35,147,796,096
bytes of arrays in all. They are the folders `zoo/wt500_campaign/run.py` reads.

| Benchmark | Capture folder | Layers |
|---|---|---|
| A02 | `spikformer_4_384_cifar100_T4_n500` | 12 |
| A04 | `sdt_2_512_cifar100_T4_n500` | 16 |
| A07 | `spikinglm_t4_T4_n500` | 72 |
| A08 | `vgg16_cifar10_loas_T32_n500` | 13 |
| B09 | `loas_vgg16_T4_n500` | 13 |
| B09 | `loas_resnet19_T4_n500` | 19 |
| C01 | `sma_azo_vgg_cifar10_dvs_T10_n500` | 6 |
| C01 | `sma_azo_vgg_dvs128_gesture_T16_n500` | 6 |

Download the folders a task needs, or mount the dataset with `hf-mount` where the
machine allows it (no mount trial on a cluster is recorded yet). Then set
`NEURO_CACHE_TRACES` to the `delta/` folder, the one that holds `A02/` to `C01/`:

```
export NEURO_CACHE_TRACES=<download folder>/delta
```

The scripts join it with `<benchmark>/<trace_dir>`; `zoo/wt500_campaign/run.py`, for
example, opens `$NEURO_CACHE_TRACES/B09/loas_vgg16_T4_n500/meta.json`.

One capture is not in the dataset at that revision: `A04/sdt_2_512_T4_n500`, which the
SDT series of `zoo/fig2_hw_n_sweep` reads. By sha256, none of its 16 arrays is there;
`A04/sdt_2_512_cifar100_T4_n500` has the same number of arrays and the same total size,
but other contents. The capture is the owner's, so that series cannot be remade from the
public dataset.

The capture procedure itself -- the Slurm array, its
task-to-benchmark map, and the settings to verify before submitting -- is in
`slurm/README_DELTA.md` of the separate `neuro_cache_bench_trace` checkout, not
in this repo.

## How the subset was cut

The cutting tool is not in the repo; `git show 21467c4:scripts/subset_input_traces.py` is its source.

## Where the full captures live

The 10,000-sample captures the subset was cut from are not public: they are not in
the dataset above, and the subset cannot be rebuilt from it. The owner's copy is on
Delta:

```
/work/<disk>/<project>/<account>/neuro_cache_trace/input_trace/loas/{vgg16_T4_all,resnet19_T4_all}
```

26 GB, on the project's allocation rather than in `$HOME`. Alongside them are
`capture/` (the LoAS grabber that produced them), `model/` (the checkpoints it
needs), `tests/`, and the original `README.md` and slurm script, so a re-capture
is possible without the snapshot.

With access to that copy, to solve schedules for the full 10,000 samples instead of
the committed five, point `--trace-root` of `python -m lays.scheduler solve-trace` at
that path (solving needs a Gurobi licence):

```
python -m lays.scheduler solve-trace --arch loas \
    --trace-root /work/<disk>/<project>/<account>/neuro_cache_trace/input_trace/loas \
    --trace-dirs vgg16_T4_all resnet19_T4_all --cache-dir data/schedules
```

## How this was recovered, in case it happens again

This section is a record of 2026-08, last edited in 2026-10; its paths are the owner's.

These lived in a sibling repo at `/u/yyu9/neuro_cache_trace/`, which was deleted
between the 2026-08-11 and 2026-08-12 daily home snapshots. Delta home is NFS
and exposes read-only snapshots at `/u/yyu9/.snapshot/`, one per day, retained
roughly 30 days, and `.snapshot` exists at every level of the tree. The copy
above came from

```
/u/yyu9/.snapshot/snapshot-daily-_2026-08-11_17_00_00_UTC/neuro_cache_trace/
```

That snapshot's retention window has closed, so the `/work` copy above is the
only one left. Looping the snapshots and testing for a path is how the deletion
date was bracketed: the newest snapshot still holding it is the last day the
file existed. Note that `/projects` and `/work` are Lustre and have
**no** snapshots, so only `$HOME` is recoverable this way, which is the reason
the durable copy above is the one that matters.
