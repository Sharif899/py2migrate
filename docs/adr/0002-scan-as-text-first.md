# ADR 0002: Scan as text first, AST second

## Status

Accepted.

## Context

Genuine Python 2 code does not parse under Python 3. `print x` is a
syntax error, `xrange` is a NameError waiting to happen, and a file
full of Python 2 idioms cannot be fed to `ast.parse` at all. A
scanner that only used the AST would find nothing in exactly the
files that need scanning most.

## Decision

Two passes, in this order. The text pass runs on every file and
catches the Python 2-only constructs with regular expressions:
print statements, xrange, iteritems, raw_input, has_key, unicode,
long, basestring, apply, and the comma form of except. The AST pass
runs only when the file parses, and catches the defects that survive
a migration: MD5 hashing, float money, bare except, mutable defaults,
and SQL built by concatenation. A file that fails to parse still gets
its text findings; the AST pass returns nothing instead of crashing.

Files are read as utf-8 first, then latin-1. Python 2 files are
often latin-1, and latin-1 maps every byte, so the fallback never
fails. The tree walk skips `.git`, `.venv`, `__pycache__` and the
other directories nobody means to scan, and honours ignore globs
from the config.

## Consequences

- The scanner finds Python 2 idioms in code that cannot run under
  Python 3 at all, which is the whole point of the tool.
- Text rules can false-positive on strings and comments. Comment
  lines are skipped, and each rule is anchored to the construct it
  names rather than a bare keyword, which keeps the noise down.
- AST rules only fire on code that parses, so a half-migrated file
  gets text findings for the old syntax and AST findings for the
  defects in the parts that already parse.
