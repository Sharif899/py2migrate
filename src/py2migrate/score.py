"""Score a migration: rubric, residual scan, differential proof.

One command, three checks, in the order a reviewer would do them:

1. The rubric grades the diff itself: did it remove the defects, cover
   every module and function, keep the code maintainable, and ship
   tests without secrets.
2. If a new tree is given, the scanner runs over it. Any Python 2
   idiom still standing in the migrated code costs correctness: 5
   points per high-severity finding. A migration that leaves the old
   code behind has not migrated.
3. If scenarios are given, differential testing runs the same calls
   against the old and new implementations. Each mismatch costs 10
   correctness points: a migration that changes behaviour has failed
   at the one thing it must not do.

The result is one Evaluation with the adjusted scores, plus the
residual findings and the differential report for the caller to show.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from py2migrate.differential import (
    DifferentialReport,
    Scenario,
    load_scenarios,
    run_differential,
)
from py2migrate.diffscan import Diff, parse_diff
from py2migrate.errors import Py2migrateError
from py2migrate.findings import Finding
from py2migrate.rubric import Evaluation, evaluate_parsed_diff
from py2migrate.scanner import scan_tree

RESIDUAL_COST = 5
MISMATCH_COST = 10


@dataclass
class ScoreResult:
    evaluation: Evaluation
    residual: list[Finding] = field(default_factory=list)
    differential: DifferentialReport | None = None
    residual_files: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return self.evaluation.total

    @property
    def verdict(self) -> str:
        return self.evaluation.verdict


def _apply_residual(evaluation: Evaluation, residual: list[Finding]) -> None:
    high = [f for f in residual if f.severity == "high"]
    if not high:
        return
    cost = RESIDUAL_COST * len(high)
    evaluation.scores["correctness"] = max(
        0, evaluation.scores["correctness"] - cost
    )
    evaluation.findings.append(
        f"correctness: {len(high)} Python 2 idiom(s) still present in the migrated code"
    )


def _apply_differential(
    evaluation: Evaluation, report: DifferentialReport
) -> None:
    mismatches = report.mismatches
    if not mismatches:
        return
    cost = MISMATCH_COST * len(mismatches)
    evaluation.scores["correctness"] = max(
        0, evaluation.scores["correctness"] - cost
    )
    for outcome in mismatches:
        evaluation.findings.append(
            f"correctness: behaviour changed for {outcome.scenario.call}{tuple(outcome.scenario.args)!r}: old={outcome.old!r} new={outcome.new!r}"
        )


def score_migration(
    diff_text: str,
    new_root: str | Path | None = None,
    scenarios_path: str | Path | None = None,
    scenarios_module: str | None = None,
    old_root: str | Path | None = None,
    ignore: list[str] | None = None,
) -> ScoreResult:
    """Score a migration diff, with optional residual scan and differential."""
    diff: Diff = parse_diff(diff_text)
    if not diff.touched_files and not diff.added_lines:
        raise Py2migrateError("the diff is empty or not a unified diff")
    evaluation = evaluate_parsed_diff(diff)
    result = ScoreResult(evaluation=evaluation)

    if new_root is not None:
        report = scan_tree(new_root, ignore)
        result.residual = [
            finding for f in report.files for finding in f.findings
        ]
        result.residual_files = [f.path for f in report.files if f.findings]
        _apply_residual(evaluation, result.residual)

    if scenarios_path is not None:
        if old_root is None or new_root is None or scenarios_module is None:
            raise Py2migrateError(
                "differential testing needs --old, --new and --module "
                "with --scenarios"
            )
        scenarios: list[Scenario] = load_scenarios(scenarios_path)
        if not scenarios:
            raise Py2migrateError(f"no scenarios in {scenarios_path}")
        result.differential = run_differential(
            old_root, new_root, scenarios_module, scenarios
        )
        _apply_differential(evaluation, result.differential)

    return result
