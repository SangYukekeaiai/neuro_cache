"""Energy tables by name: the names and files listed in zoo/snn_edp/tables.yaml.

table_path(name) returns the path of a listed table. The list is read from the checkout
that holds this file. The returned path is under repo: with repo=None that is this
checkout; a caller whose repository comes from a config or a manifest passes it. The
sha256 values are checked by test_energy_tables.py, not here.
"""
from pathlib import Path

DEFAULT_TABLE = 'asap7_partial'
REPO = Path(__file__).resolve().parents[2]
TABLES_FILE = 'zoo/snn_edp/tables.yaml'


def read_tables(path):
    """Read tables.yaml: `<name>:` at column 0, then two-space `file:` and `sha256:` lines."""
    tables, name = {}, None
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        key, colon, value = line.strip().partition(':')
        if line[0] != ' ' and colon and not value:
            name = key
            tables[name] = {}
        elif line.startswith('  ') and name and key in ('file', 'sha256') and value.strip():
            tables[name][key] = value.strip()
        else:
            raise ValueError(f'{TABLES_FILE} line {number}: unreadable: {line!r}')
    return tables


def table_path(name, repo=None):
    """The path of the energy table called name, under repo (default: this checkout)."""
    repo = REPO if repo is None else Path(repo)
    tables = read_tables(REPO/TABLES_FILE)
    if name not in tables:
        raise KeyError(f'{TABLES_FILE} lists no energy table named {name!r}')
    path = repo/tables[name]['file']
    if not path.is_file():
        raise FileNotFoundError(f'{TABLES_FILE}: the file of energy table {name!r} is missing: {path}')
    return path
