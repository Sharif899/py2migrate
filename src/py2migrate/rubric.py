"""Rubric evaluator for migration diffs.

Scores a proposed migration on the four things a migration reviewer
checks, 25 points each, 100 total:

- correctness: does it preserve behaviour and remove the defects?
- completeness: does it cover every module and every public function?
- maintainability: types, docstrings, no dead code or TODOs left behind?
- production readiness: tests, no secrets, backwards compatibility noted?

Verdict: PASS at 80+, NEEDS WORK at 60-79, FAIL below 60.

This is the rubric from legacy-migration-lab, generalised. The lab
hardcoded which modules and functions a migration had to cover,
because it scored one ledger. Here the expected modules and functions
come from the diff itself (see diffscan), so the same rubric scores
any migration. The deductions are unchanged: on the lab's own sample
diffs this reproduces its scores exactly, 35 for the bad migration
and 100 for the good one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from py2migrate.diffscan import Diff, parse_diff

CRITERIA = ("correctness", "completeness", "maintainability", "production_readiness")
PASS_MARK = 80
NEEDS_WORK_MARK = 60


@dataclass
class Evaluation:
    scores: dict
    findings: list = field(default_factory=list)

    @property
    def total(self) -> int:
        return sum(self.scores.values())

    @property
    def verdict(self) -> str:
        if self.total >= PASS_MARK:
            return "PASS"
        if self.total >= NEEDS_WORK_MARK:
            return "NEEDS WORK"
        return "FAIL"


def evaluate_diff(
    diff: str | Diff,
    expected_modules: list[str],
    expected_functions: list[str],
) -> Evaluation:
    """Score a migration diff against the expected modules and functions."""
    parsed = diff if isinstance(diff, Diff) else parse_diff(diff)
    added = parsed.added_lines
    added_text = parsed.added_text
    touched = parsed.touched_files
    scores = {name: 25 for name in CRITERIA}
    findings: list[str] = []

    # Correctness: defects must go, behaviour must be preserved.
    if re.search(r"\bmd5\b", added_text, re.IGNORECASE):
        scores["correctness"] -= 10
        findings.append("correctness: MD5 hashing still present in the migration")
    if re.search(r"float\s*\(", added_text):
        scores["correctness"] -= 5
        findings.append("correctness: float() still used for money")
    if re.search(r"except\s*:", added_text):
        scores["correctness"] -= 5
        findings.append("correctness: bare except: still present")
    if "Decimal" not in added_text and "decimal" not in added_text.lower():
        scores["correctness"] -= 5
        findings.append("correctness: no Decimal money handling in the migration")
    if re.search(r"execute\s*\([^)]*\+", added_text) or re.search(
        r"execute\s*\([^)]*%\s", added_text
    ):
        scores["correctness"] -= 5
        findings.append("correctness: SQL still built by concatenation")

    # Completeness: every module and every public function must be covered.
    missing_modules = [m for m in expected_modules if m not in touched]
    if missing_modules:
        scores["completeness"] -= 10
        findings.append(
            "completeness: modules not touched: {}".format(", ".join(missing_modules))
        )
    missing_functions = [f for f in expected_functions if f not in added_text]
    if missing_functions:
        scores["completeness"] -= 10
        findings.append(
            "completeness: functions not migrated: {}".format(", ".join(missing_functions))
        )

    # Maintainability: types, docstrings, no leftovers.
    defs = [line for line in added if line.strip().startswith("def ")]
    untyped = [d for d in defs if "->" not in d]
    if defs and untyped:
        scores["maintainability"] -= 10
        findings.append(
            f"maintainability: {len(untyped)} of {len(defs)} added functions lack return type hints"
        )
    if '"""' not in added_text and "'''" not in added_text:
        scores["maintainability"] -= 5
        findings.append("maintainability: no docstrings in the migration")
    if "TODO" in added_text or "FIXME" in added_text:
        scores["maintainability"] -= 5
        findings.append("maintainability: TODO or FIXME left in the diff")

    # Production readiness: tests, no secrets, backwards compatibility.
    if not any("test" in f for f in touched):
        scores["production_readiness"] -= 10
        findings.append("production_readiness: no tests added with the migration")
    if re.search(r"password\s*=\s*[\"'][^\"']+[\"']", added_text, re.IGNORECASE) or re.search(
        r"SECRET\s*=\s*[\"']", added_text
    ):
        scores["production_readiness"] -= 10
        findings.append("production_readiness: hardcoded secret in the diff")
    if "backwards" not in parsed.text.lower() and "compat" not in parsed.text.lower():
        scores["production_readiness"] -= 5
        findings.append(
            "production_readiness: no backwards compatibility note in the diff"
        )

    scores = {k: max(0, v) for k, v in scores.items()}
    return Evaluation(scores=scores, findings=findings)


def evaluate_parsed_diff(diff: str | Diff) -> Evaluation:
    """Score a diff, deriving expectations from the diff itself."""
    parsed = diff if isinstance(diff, Diff) else parse_diff(diff)
    return evaluate_diff(parsed, parsed.old_files, parsed.touched_functions())
