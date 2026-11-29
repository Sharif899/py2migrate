"""Scan files and trees for Python 2 idioms and legacy defects.

Lifted from the scanner in legacy-migration-lab and hardened for use
as a tool on arbitrary repos: more text rules, a severity per rule, an
encoding fallback (Python 2 files are often latin-1, not utf-8), and a
tree walk that skips the directories nobody means to scan (.git,
.venv, __pycache__) and honours ignore globs from the config.

Two passes run on every file. The text pass runs first because genuine
Python 2 code does not parse under Python 3, so it can only be scanned
as text. The AST pass runs when the file parses, and catches the
defects that survive a migration: MD5 hashing, float money, bare
except, mutable defaults, and SQL built by concatenation.
"""

from __future__ import annotations

import ast
import fnmatch
import io
import re
import tokenize
from pathlib import Path

from py2migrate.errors import Py2migrateError
from py2migrate.findings import FileReport, Finding, ScanReport
from py2migrate.rules import RULES, TEXT_RULES

SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".tox", ".eggs", "node_modules"}
SKIP_FILES = {"*.egg-info"}


def read_source(path: Path) -> str:
    """Read a source file, trying utf-8 first, then latin-1.

    Python 2 files are often latin-1 or plain ascii. latin-1 maps every
    byte, so it never fails; the fallback only loses exactness on
    already-broken files, and the scanner works on lines, not bytes.
    """
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1")
    except OSError as exc:
        raise Py2migrateError(f"cannot read {path}: {exc}") from exc


def _scan_text(source: str) -> list[Finding]:
    findings = []
    for lineno, line in enumerate(source.splitlines(), 1):
        if line.strip().startswith("#"):
            continue
        for rule in TEXT_RULES:
            if rule.pattern is not None and rule.pattern.search(line):
                findings.append(
                    Finding(rule.id, lineno, rule.message, rule.severity, rule.fix)
                )
    return findings


class _AstVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.findings: list[Finding] = []

    def _add(self, rule_id: str, lineno: int, message: str) -> None:
        rule = RULES[rule_id]
        self.findings.append(
            Finding(rule.id, lineno, message, rule.severity, rule.fix)
        )

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr == "md5":
            self._add("MD5_HASH", node.lineno, "hashlib.md5 used for passwords")
        if isinstance(func, ast.Name) and func.id == "float":
            self._add("FLOAT_MONEY", node.lineno, "float() used, unsafe for money")
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            self._add("BARE_EXCEPT", node.lineno, "bare except: hides failures")
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        for default in node.args.defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self._add(
                    "MUTABLE_DEFAULT",
                    node.lineno,
                    f"mutable default argument on {node.name}",
                )
        self.generic_visit(node)


def _scan_ast(source: str) -> list[Finding]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    visitor = _AstVisitor()
    visitor.visit(tree)
    return visitor.findings


def _scan_sql_concat(source: str) -> list[Finding]:
    """Flag SQL built by string concatenation or % formatting.

    A line is flagged when it formats a string with % (a quote followed
    by %, or a continuation line starting with %), or when a + appears
    inside a string literal on that line, and a SQL keyword appears on
    that line or the two lines above it. A + in code, such as inside a
    parameter tuple, does not count.
    """
    lines = source.splitlines()
    plus_in_string: set[int] = set()
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.STRING and "+" in tok.string:
                plus_in_string.add(tok.start[0])
    except (tokenize.TokenError, SyntaxError, IndentationError):
        pass
    findings = []
    rule = RULES["STRING_SQL"]
    sql_words = ("SELECT", "INSERT", "UPDATE", "DELETE", "VALUES")
    for lineno, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        percent_format = bool(re.search(r"""["']\s*%""", line)) or stripped.startswith(
            "%"
        )
        if not (percent_format or lineno in plus_in_string):
            continue
        window = "\n".join(lines[max(0, lineno - 3) : lineno])
        if any(w in window.upper() for w in sql_words):
            findings.append(
                Finding(rule.id, lineno, rule.message, rule.severity, rule.fix)
            )
    return findings


def scan_file(path: str | Path) -> list[Finding]:
    """Scan one file and return its findings, in line order."""
    source = read_source(Path(path))
    findings = _scan_text(source) + _scan_ast(source) + _scan_sql_concat(source)
    findings.sort(key=lambda f: (f.line, f.rule))
    return findings


def _is_ignored(path: Path, root: Path, ignore: list[str]) -> bool:
    rel = str(path.relative_to(root))
    return any(fnmatch.fnmatch(rel, pattern) for pattern in ignore)


def scan_tree(root: str | Path, ignore: list[str] | None = None) -> ScanReport:
    """Scan every .py file under a directory, honouring ignore globs."""
    root = Path(root)
    if not root.exists():
        raise Py2migrateError(f"no such path: {root}")
    ignore = list(ignore or [])
    report = ScanReport()
    if root.is_file():
        if root.suffix == ".py":
            report.files.append(
                FileReport(str(root), scan_file(root))
            )
            report.files_scanned = 1
        return report
    for path in sorted(root.rglob("*.py")):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if _is_ignored(path, root, ignore):
            continue
        try:
            findings = scan_file(path)
        except Py2migrateError:
            report.files_skipped += 1
            continue
        report.files.append(FileReport(str(path), findings))
        report.files_scanned += 1
    return report
