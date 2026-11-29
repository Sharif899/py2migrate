"""Tests for the scanner."""

from pathlib import Path

from py2migrate.scanner import scan_file, scan_tree
from tests.conftest import CLEAN_PY, FLOAT_MONEY_PY, examples_dir


def _rules(path):
    return {finding.rule for finding in scan_file(path)}


def test_py2_snippet_flagged(py2_file: Path):
    rules = _rules(py2_file)
    for rule in [
        "PY2_PRINT",
        "PY2_XRANGE",
        "PY2_ITERITEMS",
        "PY2_RAW_INPUT",
        "PY2_HAS_KEY",
        "PY2_UNICODE",
        "PY2_LONG",
    ]:
        assert rule in rules


def test_py2_snippet_finding_count(py2_file: Path):
    # 5 print statements, one each of xrange, iteritems, raw_input,
    # has_key, unicode, long.
    assert len(scan_file(py2_file)) == 11


def test_clean_file_is_clean(tmp_path: Path):
    path = tmp_path / "clean.py"
    path.write_text(CLEAN_PY, encoding="utf-8")
    assert scan_file(path) == []


def test_float_money_is_medium(tmp_path: Path):
    path = tmp_path / "fees.py"
    path.write_text(FLOAT_MONEY_PY, encoding="utf-8")
    findings = scan_file(path)
    assert len(findings) == 1
    assert findings[0].rule == "FLOAT_MONEY"
    assert findings[0].severity == "medium"


def test_md5_and_bare_except_and_mutable_default(tmp_path: Path):
    path = tmp_path / "bad.py"
    path.write_text(
        'import hashlib\n'
        "\n"
        "\n"
        "def check(password, seen=[]):\n"
        "    h = hashlib.md5(password.encode()).hexdigest()\n"
        "    try:\n"
        "        return h in seen\n"
        "    except:\n"
        "        return False\n",
        encoding="utf-8",
    )
    rules = _rules(path)
    assert rules == {"MD5_HASH", "BARE_EXCEPT", "MUTABLE_DEFAULT"}


def test_string_sql_flagged(tmp_path: Path):
    path = tmp_path / "db.py"
    path.write_text(
        "import sqlite3\n"
        "\n"
        "\n"
        "def find(conn, name):\n"
        '    cur = conn.execute("SELECT * FROM users WHERE name = \'%s\'" % name)\n'
        "    return cur.fetchone()\n",
        encoding="utf-8",
    )
    assert "STRING_SQL" in _rules(path)


def test_string_sql_not_flagged_for_placeholders(tmp_path: Path):
    path = tmp_path / "db.py"
    path.write_text(
        "import sqlite3\n"
        "\n"
        "\n"
        "def find(conn, name):\n"
        '    cur = conn.execute("SELECT * FROM users WHERE name = ?", (name,))\n'
        "    return cur.fetchone()\n",
        encoding="utf-8",
    )
    assert "STRING_SQL" not in _rules(path)


def test_unparseable_file_still_scanned_as_text(tmp_path: Path):
    # A file with Python 2 syntax cannot parse; the text rules must
    # still fire and the AST pass must not crash.
    path = tmp_path / "py2.py"
    path.write_text("print 'hello'\n", encoding="utf-8")
    assert _rules(path) == {"PY2_PRINT"}


def test_latin1_file_reads_without_crashing(tmp_path: Path):
    path = tmp_path / "latin.py"
    path.write_bytes(b"# caf\xe9\nprint 'x'\n")
    assert "PY2_PRINT" in _rules(path)


def test_tree_scan_skips_hidden_and_venv_dirs(repo: Path):
    report = scan_tree(repo)
    scanned = {Path(f.path).name for f in report.files}
    assert scanned == {"legacy.py", "clean.py"}
    assert report.files_scanned == 2


def test_tree_scan_respects_ignore_globs(repo: Path):
    report = scan_tree(repo, ignore=["pkg/legacy.py"])
    scanned = {Path(f.path).name for f in report.files}
    assert scanned == {"clean.py"}


def test_tree_scan_single_file(py2_file: Path):
    report = scan_tree(py2_file)
    assert report.files_scanned == 1
    assert report.total == 11


def test_tree_scan_missing_path_raises():
    import pytest

    from py2migrate.errors import Py2migrateError

    with pytest.raises(Py2migrateError):
        scan_tree("/no/such/path")


def test_example_snippet_matches_lab_sample():
    assert len(scan_file(examples_dir() / "legacy_snippet_py2.py")) == 11
