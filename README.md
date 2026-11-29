# py2migrate

Scan a Python repo for Python 2 idioms, and score a migration of
that repo against a rubric, with differential proof that the migrated
code still behaves the same. Two commands, no server, no key.

```bash
py2migrate scan legacy/
py2migrate score migration.diff --old legacy/ --new modern/ --scenarios scenarios.json --module fees
```

## Honest framing

This is a tool, not a demo. The scanner reads real files and reports
real findings. The scorer grades a real diff. There are no mock
models and no sample data in the code paths: the quickstart below
runs against small example files shipped in this repo, and the
differential check runs real functions from those files.

Two limits are worth knowing before you use it. First, genuine
Python 2 syntax cannot execute under Python 3, so differential
testing needs a runnable baseline: old code written in Python 2
style that still parses and runs under Python 3. The scanner and the
rubric still apply to code that cannot run; the report says the
differential check did not run instead of pretending it did. Second,
the rubric is a review aid, not a proof. It flags what a reviewer
would flag. The differential check is the proof.

## Install

```bash
pip install py2migrate
```

From source:

```bash
git clone https://github.com/Sharif899/py2migrate
cd py2migrate
pip install -e .[dev]
```

Python 3.12 or newer.

## Quickstart

Everything here runs offline against the examples in this repo.

Scan the old code. Expect findings:

```bash
py2migrate scan examples/quickstart/old
```

Scan the migrated code. Expect none:

```bash
py2migrate scan examples/quickstart/new
```

Score the migration: rubric, residual scan of the new tree, and six
differential scenarios proving the new code returns the same values
as the old code. Expect 100 out of 100:

```bash
py2migrate score examples/quickstart/migration.diff \
  --old examples/quickstart/old \
  --new examples/quickstart/new \
  --scenarios examples/quickstart/scenarios.json \
  --module fees
```

The two sample diffs from the migration lab are in `examples/` too.
The bad one scores 35 and fails; the good one scores 100 and passes:

```bash
py2migrate score examples/ai_migration_bad.diff
py2migrate score examples/ai_migration_good.diff
```

## scan

```bash
py2migrate scan <path>... [--format text|json] [--config FILE] [--fail-on high|medium|low]
```

Walks files and directories and reports Python 2 idioms with file,
line, severity, and a fix hint. Text rules catch what cannot parse
under Python 3 (print statements, xrange, iteritems, raw_input,
has_key, unicode, long, basestring, apply, comma-form except).
AST rules run when a file parses (MD5 hashing, float money, bare
except, mutable defaults, SQL built by concatenation). `.git`,
`.venv` and `__pycache__` are skipped; `py2migrate.toml` can ignore
more.

Exit code 0 means no findings at or above the fail-on severity.
Exit code 1 means there are. Exit code 2 means the tool could not
run (missing path, bad config).

## score

```bash
py2migrate score <diff> [--old DIR] [--new DIR] [--scenarios FILE] [--module NAME] [--format text|json] [--config FILE] [--min-score N]
```

Grades a unified diff on four criteria worth 25 points each:
correctness, completeness, maintainability, production readiness.
PASS is 80 or more, NEEDS WORK is 60 to 79, FAIL is below 60. The
expectations come from the diff itself: the files in its `---`
headers and the functions the diff touched.

With `--new`, the scanner also runs over the migrated tree. Every
high-severity Python 2 idiom still standing there costs 5
correctness points. With `--scenarios` (and `--old`, `--new`, and
`--module`), the same calls run against the old and new
implementations and the results are compared. Each mismatch costs 10
correctness points.

Exit code 0 means the score reached the minimum (80 by default).
Exit code 1 means it did not. Exit code 2 means the tool could not
run.

## Config

Optional. Put `py2migrate.toml` in the root of the repo you scan,
or pass `--config`. An example is in `examples/py2migrate.toml`.

```toml
[tool.py2migrate]
ignore = ["tests/fixtures/*", "vendor/*"]
fail_on = "high"
min_score = 80
```

`ignore` is a list of fnmatch globs, matched against paths relative
to the scanned root. `fail_on` is the lowest severity that fails a
scan. `min_score` is the score a migration needs to pass, out of 100.

## Where this came from

The scanner, the differential idea, and the rubric started in
[legacy-migration-lab](https://github.com/Sharif899/legacy-migration-lab),
a payments ledger migrated from Python 2 style to modern Python 3.12
with a behavioural equivalence proof. py2migrate takes those four
pieces out of the lab and turns them into a tool that runs on any
repo. The rubric is unchanged from the lab: on the lab's own sample
diffs it still scores 35 for the bad migration and 100 for the good
one.
