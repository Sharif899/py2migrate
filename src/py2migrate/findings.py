"""Findings and scan reports.

A Finding is one rule hit in one file: the rule id, the line, the
message, and the severity, all copied from the rule registry so the
report never has to look the rule up again. A ScanReport is the whole
run: one FileReport per file that was scanned, plus the counts. Both
serialise to plain dicts for ``--format json``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Finding:
    rule: str
    line: int
    message: str
    severity: str
    fix: str = ""


@dataclass
class FileReport:
    path: str
    findings: list[Finding] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ScanReport:
    files: list[FileReport] = field(default_factory=list)
    files_scanned: int = 0
    files_skipped: int = 0

    @property
    def total(self) -> int:
        return sum(len(f.findings) for f in self.files)

    def at_or_above(self, severity: str) -> int:
        """Findings at or above the given severity (see rules.severity_rank)."""
        from py2migrate.rules import severity_rank

        rank = severity_rank(severity)
        return sum(
            1
            for f in self.files
            for finding in f.findings
            if severity_rank(finding.severity) >= rank
        )

    def to_dict(self) -> dict:
        return {
            "files": [f.to_dict() for f in self.files],
            "files_scanned": self.files_scanned,
            "files_skipped": self.files_skipped,
            "total": self.total,
        }
