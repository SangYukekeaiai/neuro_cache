#!/usr/bin/env python3
"""Path helpers: the repo folder, the data root and the trace root."""

from __future__ import annotations

import os
import pathlib


def repo_root() -> pathlib.Path:
    """The repo folder, worked out from this file's place (src/lays/util.py)."""
    return pathlib.Path(__file__).resolve().parents[2]


def data_root() -> pathlib.Path:
    """Root of the data kept outside git, from $NEURO_CACHE_DATA.

    Default when unset or empty: <repo>/data.

    Layout under it (the default outputs): demo/<bench>/ (scripts/pipeline.py),
    scheduler/{schedule,enumeration}.json, tracer/weight_traces/, nocsim/tc.csv.
    """
    return pathlib.Path(os.environ.get("NEURO_CACHE_DATA")
                        or repo_root() / "data")


def trace_root() -> pathlib.Path:
    """Root of the input traces kept outside git, from $NEURO_CACHE_TRACES.

    No default: when the variable is unset or empty, this stops the program
    (SystemExit) with a one-line message that names it.
    """
    traces = os.environ.get("NEURO_CACHE_TRACES")
    if not traces:
        raise SystemExit("NEURO_CACHE_TRACES is not set: set it to the folder that holds the input traces")
    return pathlib.Path(traces)
