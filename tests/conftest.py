"""Shared fixtures: small source files and diffs in a temp directory."""

from __future__ import annotations

from pathlib import Path

import pytest

PY2_SNIPPET = """\
print "starting ledger"
for i in xrange(10):
    print i
data = {"a": 1}
for k, v in data.iteritems():
    print k, v
name = raw_input("name: ")
if data.has_key("a"):
    print unicode(name)
print long(42)
"""

CLEAN_PY = '''\
"""Clean module."""


def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b
'''

FLOAT_MONEY_PY = '''\
def fee(amount):
    return float(amount) * 0.025
'''


@pytest.fixture
def py2_file(tmp_path: Path) -> Path:
    path = tmp_path / "legacy.py"
    path.write_text(PY2_SNIPPET, encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "legacy.py").write_text(PY2_SNIPPET, encoding="utf-8")
    (tmp_path / "pkg" / "clean.py").write_text(CLEAN_PY, encoding="utf-8")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "junk.py").write_text(PY2_SNIPPET, encoding="utf-8")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "junk.py").write_text(PY2_SNIPPET, encoding="utf-8")
    return tmp_path


def examples_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "examples"
