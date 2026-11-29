"""Tests for generic differential testing."""

from pathlib import Path

import pytest

from py2migrate.differential import Scenario, load_scenarios, run_differential
from py2migrate.errors import Py2migrateError

OLD_FEES = '''\
def fee(amount):
    return round(float(amount) * 0.025, 2)


def total(amount):
    return round(float(amount) + fee(amount), 2)
'''

NEW_FEES = '''\
from decimal import Decimal, ROUND_HALF_UP


def fee(amount) -> Decimal:
    """2.5% fee, rounded to cents."""
    return (Decimal(str(amount)) * Decimal("0.025")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def total(amount) -> Decimal:
    """Amount plus its fee."""
    return Decimal(str(amount)) + fee(amount)
'''


@pytest.fixture
def trees(tmp_path: Path):
    old = tmp_path / "old"
    new = tmp_path / "new"
    old.mkdir()
    new.mkdir()
    (old / "fees.py").write_text(OLD_FEES, encoding="utf-8")
    (new / "fees.py").write_text(NEW_FEES, encoding="utf-8")
    return old, new


def test_matching_scenarios_all_match(trees):
    old, new = trees
    report = run_differential(
        old,
        new,
        "fees",
        [Scenario("fee", [100.0]), Scenario("total", [49.99])],
    )
    assert report.all_match
    assert len(report.outcomes) == 2


def test_float_and_decimal_compare_equal(trees):
    # The whole point: 2.5 == Decimal("2.50") must count as a match,
    # or no money migration could ever pass differential testing.
    old, new = trees
    report = run_differential(old, new, "fees", [Scenario("fee", [100.0])])
    assert report.outcomes[0].match is True


def test_float_tenth_matches_decimal_tenth(trees):
    # 0.1 as a float is not exactly 0.10 in binary. A money migration
    # must not fail on that: the amounts are the same.
    old, new = trees
    report = run_differential(old, new, "fees", [Scenario("fee", [0.4])])
    assert report.outcomes[0].match is True


def test_mismatch_is_reported(trees):
    old, new = trees
    (new / "fees.py").write_text(
        NEW_FEES.replace('Decimal("0.025")', 'Decimal("0.05")'),
        encoding="utf-8",
    )
    report = run_differential(old, new, "fees", [Scenario("fee", [100.0])])
    assert report.all_match is False
    assert len(report.mismatches) == 1
    assert report.mismatches[0].old == 2.5


def test_matching_exceptions_count_as_match(tmp_path: Path):
    old = tmp_path / "old"
    new = tmp_path / "new"
    old.mkdir()
    new.mkdir()
    (old / "m.py").write_text(
        "def get(d, k):\n    return d[k]\n", encoding="utf-8"
    )
    (new / "m.py").write_text(
        "def get(d, k):\n    return d[k]\n", encoding="utf-8"
    )
    report = run_differential(
        old, new, "m", [Scenario("get", [{"a": 1}, "missing"])]
    )
    assert report.all_match
    assert report.outcomes[0].old_error == "KeyError"
    assert report.outcomes[0].new_error == "KeyError"


def test_different_exceptions_are_a_mismatch(tmp_path: Path):
    old = tmp_path / "old"
    new = tmp_path / "new"
    old.mkdir()
    new.mkdir()
    (old / "m.py").write_text(
        "def get(d, k):\n    return d[k]\n", encoding="utf-8"
    )
    (new / "m.py").write_text(
        "def get(d, k):\n    return d.get(k, 0)\n", encoding="utf-8"
    )
    report = run_differential(
        old, new, "m", [Scenario("get", [{"a": 1}, "missing"])]
    )
    assert report.all_match is False


def test_missing_function_is_an_error(trees):
    old, new = trees
    with pytest.raises(Py2migrateError):
        run_differential(old, new, "fees", [Scenario("nope", [])])


def test_missing_module_is_an_error(trees):
    old, new = trees
    with pytest.raises(Py2migrateError):
        run_differential(old, new, "absent", [Scenario("fee", [1.0])])


def test_load_scenarios_rejects_bad_json(tmp_path: Path):
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(Py2migrateError):
        load_scenarios(path)


def test_load_scenarios_rejects_missing_call(tmp_path: Path):
    path = tmp_path / "bad.json"
    path.write_text('[{"args": [1]}]', encoding="utf-8")
    with pytest.raises(Py2migrateError):
        load_scenarios(path)
