"""Tests for config loading."""

from pathlib import Path

import pytest

from py2migrate.config import Config, load_config
from py2migrate.errors import Py2migrateError


def test_defaults_when_no_file(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = load_config()
    assert config == Config(ignore=[], fail_on="high", min_score=80)


def test_full_config_parsed(tmp_path: Path):
    path = tmp_path / "py2migrate.toml"
    path.write_text(
        "[tool.py2migrate]\n"
        'ignore = ["vendor/*"]\n'
        'fail_on = "medium"\n'
        "min_score = 90\n",
        encoding="utf-8",
    )
    config = load_config(path)
    assert config.ignore == ["vendor/*"]
    assert config.fail_on == "medium"
    assert config.min_score == 90


def test_config_discovered_under_root(tmp_path: Path):
    (tmp_path / "py2migrate.toml").write_text(
        '[tool.py2migrate]\nmin_score = 70\n', encoding="utf-8"
    )
    config = load_config(root=tmp_path)
    assert config.min_score == 70
    assert config.fail_on == "high"


def test_unknown_keys_ignored(tmp_path: Path):
    path = tmp_path / "py2migrate.toml"
    path.write_text(
        "[tool.py2migrate]\nfuture_option = true\n", encoding="utf-8"
    )
    assert load_config(path).fail_on == "high"


def test_bad_fail_on_rejected(tmp_path: Path):
    path = tmp_path / "py2migrate.toml"
    path.write_text('[tool.py2migrate]\nfail_on = "everything"\n', encoding="utf-8")
    with pytest.raises(Py2migrateError):
        load_config(path)


def test_bad_min_score_rejected(tmp_path: Path):
    path = tmp_path / "py2migrate.toml"
    path.write_text("[tool.py2migrate]\nmin_score = 101\n", encoding="utf-8")
    with pytest.raises(Py2migrateError):
        load_config(path)


def test_bad_ignore_type_rejected(tmp_path: Path):
    path = tmp_path / "py2migrate.toml"
    path.write_text('[tool.py2migrate]\nignore = "vendor/*"\n', encoding="utf-8")
    with pytest.raises(Py2migrateError):
        load_config(path)


def test_missing_config_file_rejected(tmp_path: Path):
    with pytest.raises(Py2migrateError):
        load_config(tmp_path / "nope.toml")


def test_malformed_toml_rejected(tmp_path: Path):
    path = tmp_path / "py2migrate.toml"
    path.write_text("[tool.py2migrate\n", encoding="utf-8")
    with pytest.raises(Py2migrateError):
        load_config(path)
