"""python -m lays.cachesim {sweep, run}.

  sweep  run the native cachesim_sweep with every later argument passed as is
  run    run the native cachesim_run the same way

`python -m lays.cachesim sweep --help` prints the native usage."""
import argparse
import subprocess
import sys

from lays.util import repo_root

NATIVE = repo_root() / "src/lays/cachesim/native"
BINS = {"sweep": NATIVE / "build/release/cachesim_sweep",
        "run": NATIVE / "build/release/cachesim_run"}


def native(name, args):
    """Exit code of the native binary `name` run on `args`, building it first if missing."""
    if not BINS[name].is_file():
        subprocess.run(["make", "-C", str(NATIVE), "MODE=release", "apps"], check=True,
                       stdout=sys.stderr)
    return subprocess.run([str(BINS[name]), *args]).returncode


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    # sweep and run take no arguments of their own, --help included, so they are
    # dispatched before argparse sees (and could reinterpret) the native flags.
    if argv and argv[0] in BINS:
        return native(argv[0], argv[1:])
    p = argparse.ArgumentParser(prog="python -m lays.cachesim",
                                description=__doc__.split("\n\n")[1],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in BINS:
        sub.add_parser(name, help=f"run cachesim_{name}; every later argument goes to it")
    p.parse_args(argv)  # sweep and run were dispatched above: this prints the help or an error and exits
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
