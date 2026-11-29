"""Tests for score_migration: rubric plus residual scan plus differential."""

from pathlib import Path

import pytest

from py2migrate.errors import Py2migrateError
from py2migrate.score import score_migration
from tests.conftest import examples_dir


def _load(name: str) -> str:
    return (examples_dir() / name).read_text(encoding="utf-8")


def test_good_migration_scores_100():
    result = score_migration(_load("ai_migration_good.diff"))
    assert result.total == 100
    assert result.verdict == "PASS"
    assert result.differential is None
    assert result.residual == []


def test_bad_migration_scores_35():
    result = score_migration(_load("ai_migration_bad.diff"))
    assert result.total == 35
    assert result.verdict == "FAIL"


def test_empty_diff_is_an_error():
    with pytest.raises(Py2migrateError):
        score_migration("")


def test_residual_idioms_cost_correctness(tmp_path: Path):
    new = tmp_path / "new"
    new.mkdir()
    (new / "leftover.py").write_text('print "still old"\n', encoding="utf-8")
    result = score_migration(_load("ai_migration_good.diff"), new_root=new)
    assert len(result.residual) == 1
    assert result.residual[0].rule == "PY2_PRINT"
    assert result.total == 95
    assert result.verdict == "PASS"


def test_residual_medium_findings_do_not_cost(tmp_path: Path):
    new = tmp_path / "new"
    new.mkdir()
    (new / "fees.py").write_text(
        "def fee(amount):\n    return float(amount) * 0.025\n", encoding="utf-8"
    )
    result = score_migration(_load("ai_migration_good.diff"), new_root=new)
    assert result.total == 100


def test_differential_mismatch_costs_correctness(tmp_path: Path):
    old = tmp_path / "old"
    new = tmp_path / "new"
    old.mkdir()
    new.mkdir()
    (old / "fees.py").write_text(
        "def fee(amount):\n    return round(float(amount) * 0.025, 2)\n",
        encoding="utf-8",
    )
    (new / "fees.py").write_text(
        "from decimal import Decimal\n"
        "\n"
        "\n"
        "def fee(amount) -> Decimal:\n"
        '    return (Decimal(str(amount)) * Decimal("0.05")).quantize(Decimal("0.01"))\n',
        encoding="utf-8",
    )
    scenarios = tmp_path / "scenarios.json"
    scenarios.write_text('[{"call": "fee", "args": [100.0]}]', encoding="utf-8")
    result = score_migration(
        _load("ai_migration_good.diff"),
        new_root=new,
        old_root=old,
        scenarios_path=scenarios,
        scenarios_module="fees",
    )
    assert result.differential is not None
    assert result.differential.all_match is False
    assert result.total == 90
    assert any("behaviour changed" in f for f in result.evaluation.findings)


def test_scenarios_without_old_and_module_is_an_error(tmp_path: Path):
    scenarios = tmp_path / "scenarios.json"
    scenarios.write_text('[{"call": "fee", "args": [1]}]', encoding="utf-8")
    with pytest.raises(Py2migrateError):
        score_migration(
            _load("ai_migration_good.diff"), scenarios_path=scenarios
        )


def test_quickstart_migration_scores_100():
    root = examples_dir() / "quickstart"
    diff = (root / "migration.diff").read_text(encoding="utf-8")
    result = score_migration(
        diff,
        new_root=root / "new",
        old_root=root / "old",
        scenarios_path=root / "scenarios.json",
        scenarios_module="fees",
    )
    assert result.total == 100
    assert result.verdict == "PASS"
    assert result.differential is not None
    assert result.differential.all_match
    assert len(result.differential.outcomes) == 6
