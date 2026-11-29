"""The rule registry: every pattern the scanner knows, in one place.

A rule has an id, a severity, a message, and a fix hint. Severity is
what ``--fail-on`` filters on: ``high`` means the code will not run or
is a genuine defect, ``medium`` means it is unsafe or misleading but
the code still runs. The fix hint is what the report shows the reader
next to the finding, so a report is useful without opening the docs.

Text rules run on every file, because genuine Python 2 code does not
parse under Python 3 and can only be scanned as text. AST rules run
when the file parses.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    severity: str
    message: str
    fix: str
    pattern: re.Pattern | None = None


TEXT_RULES: list[Rule] = [
    Rule(
        "PY2_PRINT",
        "high",
        "print statement, not a function call",
        "use print(...)",
        re.compile(r"^\s*print\s+[^(]"),
    ),
    Rule(
        "PY2_PRINT_REDIRECT",
        "high",
        "print >> statement, removed in Python 3",
        "use print(..., file=...)",
        re.compile(r"^\s*print\s*>>"),
    ),
    Rule(
        "PY2_XRANGE",
        "high",
        "xrange, removed in Python 3",
        "use range(...)",
        re.compile(r"\bxrange\s*\("),
    ),
    Rule(
        "PY2_ITERITEMS",
        "high",
        "dict.iteritems, removed in Python 3",
        "use .items()",
        re.compile(r"\.iteritems\s*\("),
    ),
    Rule(
        "PY2_ITERKEYS",
        "high",
        "dict.iterkeys, removed in Python 3",
        "use .keys()",
        re.compile(r"\.iterkeys\s*\("),
    ),
    Rule(
        "PY2_ITERVALUES",
        "high",
        "dict.itervalues, removed in Python 3",
        "use .values()",
        re.compile(r"\.itervalues\s*\("),
    ),
    Rule(
        "PY2_RAW_INPUT",
        "high",
        "raw_input, renamed to input in Python 3",
        "use input(...)",
        re.compile(r"\braw_input\s*\("),
    ),
    Rule(
        "PY2_HAS_KEY",
        "high",
        "dict.has_key, removed in Python 3",
        "use `in`",
        re.compile(r"\.has_key\s*\("),
    ),
    Rule(
        "PY2_UNICODE",
        "high",
        "unicode type, removed in Python 3",
        "use str",
        re.compile(r"\bunicode\s*\("),
    ),
    Rule(
        "PY2_LONG",
        "high",
        "long type, removed in Python 3",
        "use int",
        re.compile(r"\blong\s*\("),
    ),
    Rule(
        "PY2_BASSTRING",
        "high",
        "basestring, removed in Python 3",
        "use str",
        re.compile(r"\bbasestring\b"),
    ),
    Rule(
        "PY2_APPLY",
        "high",
        "apply(), removed in Python 3",
        "call the function directly",
        re.compile(r"\bapply\s*\("),
    ),
    Rule(
        "PY2_EXCEPT_COMMA",
        "high",
        "except E, e: syntax, removed in Python 3",
        "use except E as e:",
        re.compile(r"^\s*except\s+\w+\s*,\s*\w+\s*:"),
    ),
]

# AST rules have no pattern: the visitor in scanner.py raises them.
AST_RULES: list[Rule] = [
    Rule(
        "MD5_HASH",
        "high",
        "hashlib.md5 used for passwords",
        "use hashlib.pbkdf2_hmac or bcrypt",
    ),
    Rule(
        "FLOAT_MONEY",
        "medium",
        "float() used, unsafe for money",
        "use Decimal",
    ),
    Rule(
        "BARE_EXCEPT",
        "medium",
        "bare except: hides failures",
        "catch a named exception",
    ),
    Rule(
        "MUTABLE_DEFAULT",
        "medium",
        "mutable default argument",
        "default to None and build inside",
    ),
    Rule(
        "STRING_SQL",
        "high",
        "SQL built by string concatenation or % formatting",
        "use parameter placeholders",
    ),
]

RULES: dict[str, Rule] = {rule.id: rule for rule in TEXT_RULES + AST_RULES}

SEVERITIES = ("high", "medium", "low")


def severity_rank(severity: str) -> int:
    """Higher number means more severe; used by --fail-on filtering."""
    return {"high": 3, "medium": 2, "low": 1}[severity]
