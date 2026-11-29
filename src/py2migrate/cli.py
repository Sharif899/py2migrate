"""Command line interface: ``py2migrate scan`` and ``py2migrate score``.

``scan`` walks files or directories and reports Python 2 idioms with
file, line and severity. ``score`` grades a migration diff against the
rubric, optionally checking the migrated tree for leftover idioms and
running differential scenarios against the old and new code.

Exit codes: 0 means pass, 1 means the scan found idioms at or above
the fail-on severity or the migration scored below the minimum, 2
means the tool itself could not run (missing file, bad config, bad
diff). Errors print one line on stderr, never a traceback.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from py2migrate import __version__
from py2migrate.config import load_config
from py2migrate.differential import DifferentialReport
from py2migrate.errors import Py2migrateError
from py2migrate.findings import ScanReport
from py2migrate.rules import SEVERITIES
from py2migrate.scanner import scan_tree
from py2migrate.score import ScoreResult, score_migration


def _jsonable(value):
    """Make a value JSON-safe, falling back to repr for odd types."""
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        return repr(value)


def _render_scan_text(report: ScanReport) -> str:
    lines = []
    for file_report in report.files:
        if not file_report.findings:
            continue
        lines.append(f"{file_report.path}: {len(file_report.findings)} finding(s)")
        for finding in file_report.findings:
            lines.append(
                f"  line {finding.line} [{finding.rule}] {finding.message} (fix: {finding.fix})"
            )
    lines.append(
        f"{report.total} finding(s) in {report.files_scanned} file(s) scanned, {report.files_skipped} skipped"
    )
    return "\n".join(lines)


def _differential_to_dict(report: DifferentialReport) -> dict:
    return {
        "all_match": report.all_match,
        "mismatches": len(report.mismatches),
        "outcomes": [
            {
                "call": outcome.scenario.call,
                "args": [_jsonable(a) for a in outcome.scenario.args],
                "kwargs": {
                    k: _jsonable(v) for k, v in outcome.scenario.kwargs.items()
                },
                "old": _jsonable(outcome.old),
                "new": _jsonable(outcome.new),
                "match": outcome.match,
                "old_error": outcome.old_error,
                "new_error": outcome.new_error,
            }
            for outcome in report.outcomes
        ],
    }


def _render_score_text(result: ScoreResult) -> str:
    lines = [
        f"score: {result.total}/100  verdict: {result.verdict}",
    ]
    for name, score in result.evaluation.scores.items():
        lines.append(f"  {name:<20} {score}/25")
    for finding in result.evaluation.findings:
        lines.append("  - " + finding)
    if result.residual:
        lines.append(
            f"remaining idioms in migrated code: {len(result.residual)}"
        )
        for finding in result.residual:
            lines.append(
                f"  [{finding.rule}] {finding.message}"
            )
    if result.differential is not None:
        report = result.differential
        lines.append(
            f"differential: {len(report.outcomes)} scenario(s), {len(report.mismatches)} mismatch(es)"
        )
        for outcome in report.mismatches:
            lines.append(
                f"  MISMATCH {outcome.scenario.call}{tuple(outcome.scenario.args)!r}: old={outcome.old!r} new={outcome.new!r}"
            )
    return "\n".join(lines)


def _score_to_dict(result: ScoreResult) -> dict:
    return {
        "scores": result.evaluation.scores,
        "total": result.total,
        "verdict": result.verdict,
        "findings": result.evaluation.findings,
        "residual": [asdict(f) for f in result.residual],
        "differential": (
            _differential_to_dict(result.differential)
            if result.differential is not None
            else None
        ),
    }


def _cmd_scan(args: argparse.Namespace) -> int:
    config = load_config(args.config, args.paths[0])
    fail_on = args.fail_on or config.fail_on
    report = ScanReport()
    for path in args.paths:
        part = scan_tree(path, config.ignore)
        report.files.extend(part.files)
        report.files_scanned += part.files_scanned
        report.files_skipped += part.files_skipped
    if args.format == "json":
        out = report.to_dict()
        out["fail_on"] = fail_on
        out["passed"] = report.at_or_above(fail_on) == 0
        print(json.dumps(out, indent=2))
    else:
        print(_render_scan_text(report))
    return 0 if report.at_or_above(fail_on) == 0 else 1


def _cmd_score(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    min_score = args.min_score if args.min_score is not None else config.min_score
    diff_path = Path(args.diff)
    if not diff_path.exists():
        raise Py2migrateError(f"no such diff file: {diff_path}")
    try:
        diff_text = diff_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise Py2migrateError(f"cannot read {diff_path}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise Py2migrateError(f"cannot read {diff_path}: not utf-8") from exc
    result = score_migration(
        diff_text,
        new_root=args.new,
        scenarios_path=args.scenarios,
        scenarios_module=args.module,
        old_root=args.old,
        ignore=config.ignore,
    )
    if args.format == "json":
        out = _score_to_dict(result)
        out["min_score"] = min_score
        out["passed"] = result.total >= min_score
        print(json.dumps(out, indent=2))
    else:
        print(_render_score_text(result))
    return 0 if result.total >= min_score else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="py2migrate",
        description="Scan Python repos for Python 2 idioms and score migrations.",
    )
    parser.add_argument("--version", action="version", version="py2migrate " + __version__)
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="report Python 2 idioms in files or trees")
    scan.add_argument("paths", nargs="+", help="file or directory to scan")
    scan.add_argument("--format", choices=["text", "json"], default="text")
    scan.add_argument("--config", help="path to a py2migrate.toml file")
    scan.add_argument(
        "--fail-on",
        choices=list(SEVERITIES),
        default=None,
        help="lowest severity that fails the scan (default: from config)",
    )
    scan.set_defaults(func=_cmd_scan)

    score = sub.add_parser("score", help="score a migration diff against the rubric")
    score.add_argument("diff", help="unified diff of the migration")
    score.add_argument("--old", help="directory with the pre-migration code")
    score.add_argument("--new", help="directory with the migrated code")
    score.add_argument("--scenarios", help="JSON file of differential scenarios")
    score.add_argument(
        "--module",
        help="module name the scenarios call, found under --old and --new",
    )
    score.add_argument("--format", choices=["text", "json"], default="text")
    score.add_argument("--config", help="path to a py2migrate.toml file")
    score.add_argument(
        "--min-score",
        type=int,
        default=None,
        help="minimum score to pass, out of 100 (default: from config)",
    )
    score.set_defaults(func=_cmd_score)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Py2migrateError as exc:
        print(f"py2migrate: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
