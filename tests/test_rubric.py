"""Tests for the rubric.

The two sample diffs come from legacy-migration-lab, and this rubric
must score them exactly as the lab's evaluator did: 35 for the bad
migration, 100 for the good one. That is the parity check that the
generalisation (expectations derived from the diff instead of
hardcoded) did not change the scoring.
"""

from py2migrate.rubric import evaluate_parsed_diff
from tests.conftest import examples_dir


def _load(name: str) -> str:
    return (examples_dir() / name).read_text(encoding="utf-8")


def test_bad_diff_scores_35_and_fails():
    evaluation = evaluate_parsed_diff(_load("ai_migration_bad.diff"))
    assert evaluation.total == 35
    assert evaluation.verdict == "FAIL"
    assert any("MD5" in f for f in evaluation.findings)
    assert any("secret" in f.lower() for f in evaluation.findings)


def test_good_diff_scores_100_and_passes():
    evaluation = evaluate_parsed_diff(_load("ai_migration_good.diff"))
    assert evaluation.total == 100
    assert evaluation.verdict == "PASS"
    assert evaluation.findings == []


def test_verdict_boundaries():
    from py2migrate.rubric import Evaluation

    assert Evaluation({"a": 80}).verdict == "PASS"
    assert Evaluation({"a": 79}).verdict == "NEEDS WORK"
    assert Evaluation({"a": 60}).verdict == "NEEDS WORK"
    assert Evaluation({"a": 59}).verdict == "FAIL"


def test_missing_module_costs_completeness():
    from py2migrate.rubric import evaluate_diff

    diff = (
        "diff --git a/other.py b/other.py\n"
        "--- a/other.py\n"
        "+++ b/other.py\n"
        "@@ -1 +1 @@\n"
        "-def gone():\n"
        "+def gone() -> None:\n"
        '+    """Migrated."""\n'
        "+    from decimal import Decimal\n"
        "+    return Decimal(1)\n"
    )
    evaluation = evaluate_diff(
        diff, ["missing/module.py"], ["gone"]
    )
    assert any("missing/module.py" in f for f in evaluation.findings)
    assert evaluation.scores["completeness"] == 15


def test_missing_function_costs_completeness():
    from py2migrate.rubric import evaluate_diff

    diff = (
        "diff --git a/mod.py b/mod.py\n"
        "--- a/mod.py\n"
        "+++ b/mod.py\n"
        "@@ -1 +1 @@\n"
        "-def gone():\n"
        "-def also_gone():\n"
        "+def gone() -> None:\n"
        '+    """Migrated."""\n'
        "+    from decimal import Decimal\n"
        "+    return Decimal(1)\n"
    )
    evaluation = evaluate_diff(diff, ["mod.py"], ["gone", "also_gone"])
    assert any("also_gone" in f for f in evaluation.findings)
