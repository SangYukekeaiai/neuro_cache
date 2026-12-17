import hashlib
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import energy_tables as et  # noqa: E402

TABLES = et.read_tables(et.REPO/et.TABLES_FILE)


def test_names():
    assert list(TABLES) == ['asap7_partial', 'nangate45', 'asap7_1ghz', 'dummy', 'asap7_syn']
    assert et.DEFAULT_TABLE in TABLES


@pytest.mark.parametrize('name', list(TABLES))
def test_listed_file_exists_with_listed_sha256(name):
    path = et.table_path(name)
    assert path == et.REPO/TABLES[name]['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == TABLES[name]['sha256']


def test_reader_matches_yaml():
    yaml = pytest.importorskip('yaml')
    assert yaml.safe_load((et.REPO/et.TABLES_FILE).read_text()) == TABLES


def test_unknown_name_stops():
    with pytest.raises(KeyError, match=r"tables\.yaml.*'no_such_table'"):
        et.table_path('no_such_table')


def test_missing_file_stops(tmp_path):
    with pytest.raises(FileNotFoundError, match=r"tables\.yaml.*'nangate45'"):
        et.table_path('nangate45', repo=tmp_path)


def test_repo_resolves_under_given_folder(tmp_path):
    path = tmp_path/TABLES['dummy']['file']
    path.parent.mkdir(parents=True)
    path.write_text('{}')
    assert et.table_path('dummy', repo=tmp_path) == path
    assert et.table_path('dummy', repo=str(tmp_path)) == path


def test_unreadable_line_stops(tmp_path):
    bad = tmp_path/'tables.yaml'
    bad.write_text('dummy:\n  file: a.json\n  colour: red\n')
    with pytest.raises(ValueError, match=r'tables\.yaml line 3'):
        et.read_tables(bad)
