#!/usr/bin/env python3
"""End to end: nocsim and wcache on the same layers and samples of one
benchmark, joined into one table.

Steps: check the inputs under examples/input_trace/<bench>/; take the tracked schedules
from examples/schedules, solving the missing ones with `python -m lays.scheduler
solve-trace` into <out>/schedules; build the native tools; `python -m
lays.tracer gen` the step cycles and the WCTS streams; run `python -m
lays.nocsim --simulate` and `python -m lays.cachesim sweep` over a config grid (the run
file's grid, or --grid; a JSON array of wcache configs);
write <out>/results.csv (one row per layer, sample and config) and
<out>/summary.md (geomean speedup per config, and every command run).

  python -m lays.pipeline [--run FILE] [--bench loas] [--layers all | V8 R9 ... | DIR/LAYER] [--jobs N]
  python -m lays.pipeline --verify-baseline [DIR]   check <out>/results.csv against DIR
  python -m lays.pipeline --check-bench BENCH       check examples/input_trace/BENCH (or a directory)
                                                    against the contract in README.md, "Input contract"

The settings of a run come from a run file (default examples/runs/loas_demo.yaml);
a flag given on the command line wins over the value in the file.
"""
import argparse
import concurrent.futures as cf
import csv
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import yaml

from lays.formats.sched_to_tracer_noc_schedule import check_schedule_matches_trace
from lays.util import data_root, repo_root
from lays.formats.shared_constants import ARCH_NAMES
from lays.formats.input_to_sched_tracer_workload import exclusion_reason, layer_params, valid_layer_names

ROOT = repo_root()
# The run file read at import; main(["--run", FILE]) reads another.
DEFAULT_RUN = ROOT / "examples/runs/loas_demo.yaml"
RUN_KEYS = ("bench", "arch", "trace_root", "workloads", "layers", "samples", "grid", "grid_name", "out")
# The keys that hold a path: $VARIABLES are expanded, a relative path is taken from ROOT.
RUN_PATHS = ("arch", "trace_root", "grid", "out")


def load_run(path):
    """The settings of the run file `path`: exactly the keys RUN_KEYS, the path
    values expanded and made absolute (out may be null)."""
    path = pathlib.Path(path)
    run = yaml.safe_load(path.read_text())
    if not isinstance(run, dict):
        sys.exit(f"run file {path}: not a mapping of settings")
    bad = ([f"unknown key {k!r}" for k in run if k not in RUN_KEYS]
           + [f"missing key {k!r}" for k in RUN_KEYS if k not in run])
    if bad:
        sys.exit(f"run file {path}: " + ", ".join(bad))
    for k in RUN_PATHS:
        if run[k] is None and k == "out":
            continue
        if run[k] is None:
            sys.exit(f"run file {path}: {k}: null is not allowed, give a path")
        value = os.path.expandvars(str(run[k]))
        if "$" in value:
            unset = re.search(r"\$\{?(\w*)", value).group(1)
            sys.exit(f"run file {path}: {k}: the variable {unset} is not set")
        run[k] = ROOT / value
    if not isinstance(run["grid_name"], str) or not run["grid_name"]:
        sys.exit(f"run file {path}: grid_name: want a name, such as khkw")
    return run


def run_settings(run):
    """INPUT_TRACE, NOCSIM_ARCH, TAGS, WORKLOADS of a loaded run file."""
    return (run["trace_root"], {run["bench"]: run["arch"]}, list(run["layers"]),
            list(run["workloads"].items()))


RUN = load_run(DEFAULT_RUN)
# INPUT_TRACE: one directory per benchmark, <trace_root>/<bench>/<trace_dir>/{meta.json,<layer>.npy}.
# NOCSIM_ARCH: the nocsim arch each benchmark is simulated on (the run file's bench and arch).
# TAGS: the layers run by default. WORKLOADS: (tag prefix, trace dir) of the workloads that have layer tags.
INPUT_TRACE, NOCSIM_ARCH, TAGS, WORKLOADS = run_settings(RUN)
# Tracked schedules: examples/schedules/<bench>/<trace_dir>/<layer>.json.
SCHEDULES = ROOT / "examples/schedules"
# Config columns of the wcache output copied into results.csv.
KEY_FIELDS = ("layout", "line_size_bytes", "l2_size_bytes", "l2_banks",
              "prefetch_policy", "prefetch_distance")
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join(
    p for p in (str(ROOT / "src"), os.environ.get("PYTHONPATH")) if p)}
# Commands run in parallel can each hold several GB (in make demo the largest
# single command peaked at 14 GB RSS), so the default stays below the core count.
DEFAULT_JOBS = min(8, os.cpu_count() or 1)


def speedup(nocsim_cycles, wcache_cycles):
    return nocsim_cycles / wcache_cycles


def geomean(xs):
    return math.exp(sum(math.log(x) for x in xs) / len(xs))


def join_results(nocsim, wcache_rows):
    """One results row per wcache row; `nocsim` maps (trace_dir, layer, sample)
    to total_cycles, and a wcache row without a nocsim run is a KeyError."""
    out = []
    for w in wcache_rows:
        r = {k: v for k, v in w.items() if k != "total_cycles"}
        n = nocsim[(w["trace_dir"], w["layer"], w["sample"])]
        r["nocsim_total_cycles"] = n
        r["wcache_total_cycles"] = int(w["total_cycles"])
        r["speedup_vs_nocsim"] = speedup(n, r["wcache_total_cycles"])
        out.append(r)
    return out


def summarize(rows):
    """[(config, geomean speedup, row count)] in first-seen config order."""
    by = {}
    for r in rows:
        by.setdefault(r["config"], []).append(r["speedup_vs_nocsim"])
    return [(c, geomean(xs), len(xs)) for c, xs in by.items()]


def run(cmd, capture=False):
    r = subprocess.run(cmd, cwd=ROOT, env=ENV, text=True,
                       stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                       stderr=subprocess.PIPE)
    if r.returncode != 0:
        sys.exit(f"command failed (rc {r.returncode}): {cmd}\n{r.stderr[-3000:]}")
    return r.stdout


def run_all(cmds, record, jobs, capture=False):
    record.extend(cmds)
    with cf.ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(lambda c: run(c, capture), cmds))


def tags(bench="loas"):
    """(tag, trace_dir, layer) for every valid layer of the `_n5` workloads
    present under examples/input_trace/<bench>/; the tag is V<n> or R<n>."""
    out = []
    for prefix, trace_dir in WORKLOADS:
        path = INPUT_TRACE / bench / trace_dir / "meta.json"
        if path.is_file():
            out += [(f"{prefix}{int(layer.split('_')[1])}", trace_dir, layer)
                    for layer in valid_layer_names(json.loads(path.read_text()))]
    return out


def resolve_layers(bench, specs):
    """(trace_dir, layer) for each spec: `trace_dir/layer`, a tag such as V8
    of a workload under examples/input_trace/<bench>/, or `all` for every tag."""
    known = None
    out = []
    for s in specs:
        if "/" in s:
            out.append(tuple(s.split("/", 1)))
            continue
        if known is None:
            known = {t: (d, l) for t, d, l in tags(bench)}
        if s == "all":
            out += known.values()
        elif s in known:
            out.append(known[s])
        else:
            sys.exit(f"unknown layer {s!r} for bench {bench!r}: give trace_dir/layer, "
                     f"all, or one of {sorted(known)}")
    return out


def check_inputs(bench, layers, samples):
    """Problems with the inputs for (bench, layers, samples); empty when all are present."""
    root = INPUT_TRACE / bench
    if not root.is_dir():
        return [f"no input traces: {root} does not exist"]
    problems = []
    if bench not in NOCSIM_ARCH:
        problems.append(f"no nocsim arch for bench {bench!r} (known: {sorted(NOCSIM_ARCH)})")
    for d, layer in layers:
        meta = root / d / "meta.json"
        if not meta.is_file():
            problems.append(f"missing {meta}")
            continue
        m = json.loads(meta.read_text())
        if layer not in m["layers"]:
            problems.append(f"{layer} is not a valid layer in {meta}")
            continue
        try:
            reason = exclusion_reason(m, layer)
        except ValueError as e:
            problems.append(f"{meta}: {e}")
            continue
        if reason is not None:
            problems.append(f"{d}/{layer} is excluded: {reason}")
        elif not (root / d / f"{layer}.npy").is_file():
            problems.append(f"missing {root / d / f'{layer}.npy'}")
        elif samples[-1] >= m["layers"][layer][1]:
            problems.append(f"samples {samples[0]}..{samples[-1]} out of range: {d}/{layer} "
                            f"has {m['layers'][layer][1]} samples")
    return problems


def check_bench(spec):
    """(problems, notes) for a benchmark directory against the input-trace
    contract (README.md, "Input contract"): `spec` is a name under examples/input_trace/ or a
    directory path. Empty problems means every trace dir, meta.json and .npy
    is complete and the code knows the benchmark."""
    import numpy as np
    root = pathlib.Path(spec) if os.sep in spec or pathlib.Path(spec).is_dir() else INPUT_TRACE / spec
    bench = root.name
    problems, notes = [], []
    for what, path in (("arch config", ROOT / "examples/arch" / f"{bench}.yaml"),
                       ("dataflow config", ROOT / "examples/node_mapspace" / f"{bench}.yaml"),
                       ("native model", ROOT / "src/lays/tracer/include/archmodels" / bench / "Makefile")):
        if not path.is_file():
            problems.append(f"no {what} for bench {bench!r}: missing {path.relative_to(ROOT)}")
    if bench not in ARCH_NAMES:
        problems.append(f"bench {bench!r} is not in lays.tracer.ARCH_NATIVE_BRIDGES "
                        f"(known: {sorted(ARCH_NAMES)})")
    if bench not in NOCSIM_ARCH:
        problems.append(f"no nocsim arch for bench {bench!r} in pipeline.NOCSIM_ARCH (known: {sorted(NOCSIM_ARCH)})")
    if not root.is_dir():
        return problems + [f"no input traces: {root} does not exist"], notes
    metas = sorted(root.glob("*/meta.json"))
    if not metas:
        return problems + [f"no trace dirs: {root} has no <trace_dir>/meta.json"], notes
    for meta_path in metas:
        d = meta_path.parent
        try:
            m = json.loads(meta_path.read_text())
        except ValueError as e:
            problems.append(f"{meta_path}: not JSON ({e})")
            continue
        layers = m.get("layers")
        if not isinstance(layers, dict) or not layers:
            problems.append(f"{meta_path}: no 'layers' dict (layer name -> [T, B, Cin, Hin, Win])")
            continue
        if m.get("dtype", "uint8") != "uint8":
            problems.append(f"{meta_path}: dtype {m['dtype']!r}, the loaders take uint8")
        shapes = {}
        for name, shape in layers.items():
            if not (isinstance(shape, list) and len(shape) == 5
                    and all(isinstance(x, int) and x > 0 for x in shape)):
                problems.append(f"{meta_path}: layer {name}: {shape!r} is not [T, B, Cin, Hin, Win]")
                continue
            shapes[name] = shape
            npy = d / f"{name}.npy"
            if not npy.is_file():
                problems.append(f"missing {npy}")
                continue
            arr = np.load(npy, mmap_mode="r")
            if arr.dtype != np.uint8:
                problems.append(f"{npy}: dtype {arr.dtype}, want uint8")
            if list(arr.shape) != shape:
                problems.append(f"{npy}: shape {tuple(arr.shape)}, meta.json says {tuple(shape)}")
        if len({s[1] for s in shapes.values()}) > 1:
            problems.append(f"{meta_path}: layers disagree on B (the sample count): "
                            + ", ".join(f"{n}={s[1]}" for n, s in shapes.items()))
        if "n_samples" not in m:
            problems.append(f"{meta_path}: no 'n_samples' (the sample count B, see README.md, section \"Input contract\")")
        elif shapes and m["n_samples"] not in {s[1] for s in shapes.values()}:
            problems.append(f"{meta_path}: n_samples {m['n_samples']} differs from the layers' B")
        checked = {"layers": shapes, "layer_params": m.get("layer_params", {})}
        for name in list(shapes):
            try:
                layer_params(checked, name)
            except ValueError as e:
                problems.append(f"{meta_path}: {e}")
                del shapes[name]
        valid = valid_layer_names(checked)
        tracked = [l for l in valid if (SCHEDULES / bench / d.name / f"{l}.json").is_file()]
        stale = []
        for l in tracked:
            try:
                check_schedule_matches_trace(SCHEDULES / bench / d.name / f"{l}.json", d, l)
            except ValueError as e:
                stale.append(f"  {e}")
        notes.append(f"{root.name}/{d.name}: {len(layers)} layers, {len(valid)} usable, "
                     f"{len(tracked)} with a tracked schedule, {len(stale)} stale")
        notes += stale
        notes += [f"  excluded {n}: {exclusion_reason(checked, n)}" for n in shapes if n not in valid]
    return problems, notes


def missing_schedules(root, bench, layers):
    return [root / bench / d / f"{l}.json" for d, l in layers
            if not (root / bench / d / f"{l}.json").is_file()]


def can_solve():
    try:
        import gurobipy  # noqa: F401
    except ImportError:
        return False
    return True


def schedules_for(bench, layers, out, record):
    """The schedule root to use: the tracked one when it has every layer, else
    <out>/schedules, seeded with the tracked schedules and solved for the
    layers the tracked ones lack. Exits when a schedule was solved for another
    workload than meta.json gives."""
    root = SCHEDULES
    missing = missing_schedules(root, bench, layers)
    if missing:
        root = out / "schedules"
        if (SCHEDULES / bench).is_dir():
            shutil.copytree(SCHEDULES / bench, root / bench, dirs_exist_ok=True)
        dirs = list(dict.fromkeys(p.parent.name for p in missing))
        names = list(dict.fromkeys(p.stem for p in missing))
        # One call so summary.csv holds every row; solve-trace applies each layer
        # name only to the dirs whose meta.json has it and reuses cached schedules
        # only when their stored arch/mapspace content hashes still match.
        run_all([[sys.executable, "-m", "lays.scheduler", "solve-trace", "--arch", bench,
                  "--trace-root", str(INPUT_TRACE / bench), "--trace-dirs", *dirs,
                  "--layers", *names, "--cache-dir", str(root)]],
                record, 1)
        # solve-trace exits 1, which stops run(), when a layer is infeasible or fails;
        # this catches a requested layer it did not try (not a valid layer in meta.json).
        still = missing_schedules(root, bench, layers)
        if still:
            sys.exit("solve-trace did not write these schedules (see "
                     f"{root / 'summary.csv'}):\n  " + "\n  ".join(map(str, still)))
    stale = []
    for d, l in layers:
        try:
            check_schedule_matches_trace(root / bench / d / f"{l}.json", INPUT_TRACE / bench / d, l)
        except ValueError as e:
            stale.append(str(e))
    if stale:
        sys.exit("\n".join(stale))
    return root


def load_grid(path, name=None):
    """(grid name, list of wcache configs) of the JSON file `path`; the name is
    `name`, or the file's stem when no name is given."""
    path = pathlib.Path(path)
    grid = json.loads(path.read_text())
    if not isinstance(grid, list) or not grid:
        sys.exit(f"--grid {path}: no configs (want a non-empty JSON array of wcache configs)")
    return name or path.stem, grid


def write_grid(out_dir, grid, name):
    """Write `grid` to out_dir/<name>_<k>.json, one file per cin_block in order
    of first appearance, because cachesim_sweep gives one mapper to a whole grid
    file. Returns {cin_block: path}."""
    groups = {}
    for p in grid:
        groups.setdefault(p.get("cin_block"), []).append(p)
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for k, (cin_block, points) in enumerate(groups.items()):
        paths[cin_block] = out_dir / f"{name}_{k}.json"
        paths[cin_block].write_text(json.dumps(points, indent=1))
    return paths


def out_dir(a):
    return pathlib.Path(a.out or data_root() / "demo" / a.bench).resolve()


def demo(a):
    t0 = time.time()
    out = out_dir(a)
    layers = resolve_layers(a.bench, a.layers)
    samples = range(a.sample_start, a.sample_start + a.sample_count)
    problems = check_inputs(a.bench, layers, samples)
    missing = missing_schedules(SCHEDULES, a.bench, layers)
    if missing and not can_solve():
        problems += ["gurobipy does not import, so this schedule cannot be solved: "
                     f"{p}" for p in missing]
    if problems:
        sys.exit("cannot run the demo:\n  " + "\n  ".join(problems))
    grid_name, grid = load_grid(a.grid) if a.grid else load_grid(RUN["grid"], RUN["grid_name"])
    out.mkdir(parents=True, exist_ok=True)
    cmds = []
    sched_root = schedules_for(a.bench, layers, out, cmds)

    builds = [["make", "-C", str(ROOT / "src/lays/cachesim/native"), "MODE=release", "apps"],
              ["make", "-C", str(ROOT / "src/lays/nocsim/eventsim")]]
    if (ROOT / "src/lays/tracer/include/archmodels" / a.bench / "Makefile").is_file():
        builds.append(["make", "-C", str(ROOT / "src/lays/tracer/include/archmodels" / a.bench)])
    run_all(builds, cmds, 1)

    gen = [sys.executable, "-m", "lays.tracer", "gen", "--arch", a.bench,
           "--trace-root", str(INPUT_TRACE / a.bench),
           "--schedule-cache", str(sched_root), "--workers", "1"]
    streams = {(d, l, s): out / "streams" / d / f"{l}_s{s:05d}.wcts"
               for d, l in layers for s in samples}
    for p in streams.values():
        p.parent.mkdir(parents=True, exist_ok=True)
    run_all([gen + ["--trace-dir", d, "--layer", l, "--out-dir", str(out / "weight_traces"),
                    "--sample-start", str(a.sample_start), "--sample-count", str(a.sample_count),
                    "--force"] for d, l in layers]
            + [gen + ["--trace-dir", d, "--layer", l, "--stream", "--sample-start", str(s),
                      "--sample-count", "1", "--dump-trace", str(p)]
               for (d, l, s), p in streams.items()], cmds, a.jobs)

    nocsim_cmds = []
    for d, l in layers:
        sched = sched_root / a.bench / d / f"{l}.json"
        lyaml = out / "layers" / d / f"{l}.yaml"
        lyaml.parent.mkdir(parents=True, exist_ok=True)
        lyaml.write_text(yaml.safe_dump(json.loads(sched.read_text())["workload"], sort_keys=False))
        for s in samples:
            tc = out / "nocsim" / d / f"{l}_s{s:05d}.csv"
            tc.parent.mkdir(parents=True, exist_ok=True)
            nocsim_cmds.append(
                [sys.executable, "-m", "lays.nocsim", "--schedule", str(sched),
                 "--layer", str(lyaml), "--arch", str(NOCSIM_ARCH[a.bench]),
                 "--weight-trace", str(out / "weight_traces" / a.bench / d / l / f"sample_{s:05d}.json.gz"),
                 "--out", str(tc), "--simulate"])

    # cachesim_sweep gives one mapper to a whole grid, so write_grid puts points
    # that differ in cin_block in separate files, each its own invocation.
    grid_files = [(g, [f"{grid_name}_{i:02d}" for i, p in enumerate(grid) if p.get("cin_block") == cb])
                  for cb, g in write_grid(out / "grid", grid, grid_name).items()]
    wc_work = [(d, l, s, g, names) for (d, l, s) in streams for g, names in grid_files]
    wc_cmds = [[sys.executable, "-m", "lays.cachesim", "sweep",
                "--config-grid", str(g), "--trace", str(streams[(d, l, s)]),
                "--arm", "cache", "--tier", grid_name, "--run-id", f"demo-{l}-s{s}-{g.stem}", "--header"]
               for d, l, s, g, _ in wc_work]

    nocsim = {}
    for (d, l, s), stdout in zip(list(streams), run_all(nocsim_cmds, cmds, a.jobs, capture=True)):
        got = [ln for ln in stdout.splitlines() if ln.startswith("total_cycles")]
        if not got:
            sys.exit(f"nocsim printed no total_cycles for {d}/{l} s{s}:\n{stdout[-2000:]}")
        nocsim[(d, l, s)] = int(got[0].split(":")[1])

    wcache_rows = []
    for (d, l, s, _, names), stdout in zip(wc_work, run_all(wc_cmds, cmds, a.jobs, capture=True)):
        got = list(csv.DictReader(stdout.splitlines()))
        if len(got) != len(names):
            sys.exit(f"cachesim_sweep gave {len(got)} rows for {len(names)} configs ({d}/{l} s{s})")
        for name, w in zip(names, got):
            wcache_rows.append({"trace_dir": d, "layer": l, "sample": s, "config": name,
                                **{k: w[k] for k in KEY_FIELDS}, "total_cycles": w["total_cycles"]})

    rows = join_results(nocsim, wcache_rows)
    with open(out / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    write_summary(out / "summary.md", a, layers, grid_name, rows, cmds, time.time() - t0)
    print(f"{len(rows)} rows -> {out / 'results.csv'}  ({time.time() - t0:.0f}s)")
    return 0


def write_summary(path, a, layers, grid_name, rows, cmds, seconds):
    keys = {r["config"]: " ".join(f"{k}={r[k]}" for k in KEY_FIELDS) for r in rows}
    lines = [f"# Demo: {a.bench}", "",
             f"Layers: {', '.join(f'{d}/{l}' for d, l in layers)}; samples "
             f"{a.sample_start}..{a.sample_start + a.sample_count - 1}; grid {grid_name} "
             f"({len(keys)} configs); {len(rows)} rows; {seconds:.0f} s.", "",
             "speedup_vs_nocsim = nocsim total_cycles / wcache total_cycles; "
             "geomean over every (layer, sample) of the config.", "",
             "| config | geomean speedup | rows | key fields |", "|---|---|---|---|"]
    lines += [f"| {c} | {g:.4f} | {n} | {keys[c]} |" for c, g, n in summarize(rows)]
    lines += ["", "## Commands", "",
              f"Run as: {json.dumps([sys.executable, *sys.argv])}. Every command below ran "
              f"with cwd {ROOT} and PYTHONPATH={ENV['PYTHONPATH']}, in this order "
              "(commands in one group ran in parallel).", "", "```"]
    lines += [json.dumps(c) for c in cmds] + ["```", ""]
    path.write_text("\n".join(lines))


def verify(results_path, base):
    """Mismatches between results.csv and the reference wcache sweep and nocsim CSVs."""
    with open(base / "wcache/khkw_sweep.csv", newline="") as f:
        ref_w = {(r["workload"], r["layer"], r["sample_idx"], r["line_size_bytes"], r["l2_banks"],
                  r["prefetch_policy"], r["prefetch_distance"]): r["total_cycles"]
                 for r in csv.DictReader(f)}
    with open(base / "nocsim/stage3_results.csv", newline="") as f:
        ref_n = {(r["trace_dir"], r["layer"], r["sample"]): r["total_cycles"] for r in csv.DictReader(f)}
    with open(results_path, newline="") as f:
        rows = list(csv.DictReader(f))
    bad = missing = 0
    for r in rows:
        kw = (r["trace_dir"], r["layer"], r["sample"], r["line_size_bytes"], r["l2_banks"],
              r["prefetch_policy"], r["prefetch_distance"])
        for name, ref, key, col in (("wcache", ref_w, kw, "wcache_total_cycles"),
                                    ("nocsim", ref_n, kw[:3], "nocsim_total_cycles")):
            if key not in ref:
                missing += 1
                print(f"  {name} not in reference: {key}")
            elif ref[key] != r[col]:
                bad += 1
                print(f"  {name} mismatch {key}: ref {ref[key]} demo {r[col]}")
    pairs = {(r["trace_dir"], r["layer"], r["sample"]) for r in rows}
    print(f"{results_path}: {len(rows)} rows; wcache compared {len(rows)} against {len(ref_w)} "
          f"reference rows, nocsim compared {len(rows)} ({len(pairs)} distinct layer-samples) "
          f"against {len(ref_n)}; mismatches {bad}, not in reference {missing}")
    return 1 if bad or missing or not rows else 0


def main(argv=None):
    global RUN, INPUT_TRACE, NOCSIM_ARCH, TAGS, WORKLOADS
    pre = argparse.ArgumentParser(add_help=False)
    pre.add_argument("--run")
    run_file = pre.parse_known_args(argv)[0].run
    if run_file:
        RUN = load_run(run_file)
        INPUT_TRACE, NOCSIM_ARCH, TAGS, WORKLOADS = run_settings(RUN)
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--run", metavar="FILE",
                   help="run file (default examples/runs/loas_demo.yaml); a flag given here wins over it")
    p.add_argument("--bench", default=RUN["bench"])
    p.add_argument("--layers", nargs="+", default=list(TAGS),
                   help="trace_dir/layer, a tag such as V8, or all for every tag "
                        "(default: the run file's layers, %(default)s)")
    p.add_argument("--sample-start", type=int, default=RUN["samples"]["start"])
    p.add_argument("--sample-count", type=int, default=RUN["samples"]["count"])
    p.add_argument("--out", default=RUN["out"],
                   help="default: the run file's out; when null, $NEURO_CACHE_DATA/demo/<bench>")
    p.add_argument("--grid",
                   help="JSON array of wcache configs, named after the file's stem "
                        "(default: the run file's grid, named by its grid_name)")
    p.add_argument("--jobs", type=int, default=DEFAULT_JOBS,
                   help="parallel commands (default %(default)s; each can use several GB)")
    p.add_argument("--verify-baseline", nargs="?", const=str(ROOT / ".baseline/after"),
                   metavar="DIR", help="only compare <out>/results.csv with DIR's reference CSVs")
    p.add_argument("--check-bench", metavar="BENCH",
                   help="only check examples/input_trace/BENCH (or the directory BENCH) against the input contract")
    a = p.parse_args(argv)
    if a.check_bench:
        problems, notes = check_bench(a.check_bench)
        print("\n".join(notes + [f"{a.check_bench}: {len(problems)} problems"] + problems))
        return 1 if problems else 0
    for name in ("sample_count", "jobs"):
        if getattr(a, name) < 1:
            p.error(f"--{name.replace('_', '-')} must be at least 1")
    if a.sample_start < 0:
        p.error("--sample-start must be at least 0")
    if a.verify_baseline:
        return verify(out_dir(a) / "results.csv", pathlib.Path(a.verify_baseline))
    return demo(a)


if __name__ == "__main__":
    sys.exit(main())
