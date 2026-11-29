"""Tests for the CLI: exit codes, text and JSON output, clean errors."""

import json
from pathlib import Path

from py2migrate.cli import main
from tests.conftest import examples_dir


def test_scan_clean_tree_exits_zero(repo: Path, capsys):
    assert main(["scan", str(repo / "pkg" / "clean.py")]) == 0
    assert "0 finding(s)" in capsys.readouterr().out


def test_scan_dirty_tree_exits_one(repo: Path, capsys):
    assert main(["scan", str(repo)]) == 1
    out = capsys.readouterr().out
    assert "PY2_PRINT" in out
    assert "fix:" in out


def test_scan_json_output_is_parseable(repo: Path, capsys):
    assert main(["scan", str(repo), "--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["total"] == 11
    assert data["passed"] is False
    assert data["fail_on"] == "high"


def test_scan_fail_on_medium_fails_on_float_money(tmp_path: Path):
    (tmp_path / "fees.py").write_text(
        "def fee(amount):\n    return float(amount) * 0.025\n", encoding="utf-8"
    )
    assert main(["scan", str(tmp_path), "--fail-on", "medium"]) == 1
    assert main(["scan", str(tmp_path)]) == 0


def test_scan_missing_path_exits_two(capsys):
    assert main(["scan", "/no/such/path"]) == 2
    assert "no such path" in capsys.readouterr().err


def test_scan_bad_config_exits_two(tmp_path: Path, capsys):
    config = tmp_path / "py2migrate.toml"
    config.write_text('[tool.py2migrate]\nfail_on = "all"\n', encoding="utf-8")
    assert main(["scan", str(tmp_path), "--config", str(config)]) == 2
    assert "fail_on" in capsys.readouterr().err


def test_score_good_diff_exits_zero(capsys):
    diff = examples_dir() / "ai_migration_good.diff"
    assert main(["score", str(diff)]) == 0
    out = capsys.readouterr().out
    assert "score: 100/100" in out
    assert "PASS" in out


def test_score_bad_diff_exits_one(capsys):
    diff = examples_dir() / "ai_migration_bad.diff"
    assert main(["score", str(diff)]) == 1
    out = capsys.readouterr().out
    assert "score: 35/100" in out
    assert "FAIL" in out


def test_score_json_output(capsys):
    diff = examples_dir() / "ai_migration_good.diff"
    assert main(["score", str(diff), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["total"] == 100
    assert data["verdict"] == "PASS"
    assert data["passed"] is True


def test_score_min_score_raises_the_bar(capsys):
    diff = examples_dir() / "ai_migration_good.diff"
    assert main(["score", str(diff), "--min-score", "101"]) == 1


def test_score_missing_diff_exits_two(capsys):
    assert main(["score", "/no/such.diff"]) == 2
    assert "no such diff file" in capsys.readouterr().err


def test_score_quickstart_end_to_end(capsys):
    root = examples_dir() / "quickstart"
    assert (
        main(
            [
                "score",
                str(root / "migration.diff"),
                "--old",
                str(root / "old"),
                "--new",
                str(root / "new"),
                "--scenarios",
                str(root / "scenarios.json"),
                "--module",
                "fees",
            ]
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "score: 100/100" in out
    assert "differential: 6 scenario(s), 0 mismatch(es)" in out
