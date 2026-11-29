"""Tests for the rule registry."""

from py2migrate.rules import RULES, SEVERITIES, severity_rank


def test_every_rule_has_a_fix_hint():
    for rule in RULES.values():
        assert rule.fix, rule.id


def test_severities_are_known():
    for rule in RULES.values():
        assert rule.severity in SEVERITIES, rule.id


def test_severity_rank_orders_high_above_medium():
    assert severity_rank("high") > severity_rank("medium") > severity_rank("low")


def test_text_rules_all_carry_a_pattern():
    from py2migrate.rules import TEXT_RULES

    for rule in TEXT_RULES:
        assert rule.pattern is not None, rule.id
