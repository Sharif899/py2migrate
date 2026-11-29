# ADR 0003: The rubric, generalised from the lab

## Status

Accepted.

## Context

legacy-migration-lab scores a migration diff on four criteria worth
25 points each: correctness, completeness, maintainability, and
production readiness, with PASS at 80. The numbers are calibrated:
on the lab's own sample diffs the bad migration scores 35 and the
good one 100. The problem is that the lab hardcodes which modules and
functions a migration has to cover, because it scores one ledger.
A tool cannot hardcode its user's codebase.

## Decision

Keep the rubric and every deduction exactly as the lab wrote them,
and derive the expectations from the diff instead of hardcoding
them. Expected modules are the files named in the diff's `---`
headers. Expected functions are the functions the diff touched: a
change belongs to the most recent `def` line seen before it, whether
that line is context, removed, or added. That catches the case the
lab's samples turn on, a function whose definition line is unchanged
context but whose body was rewritten.

## Consequences

- The same rubric scores any migration, and it still scores the
  lab's samples 35 and 100. That parity is covered by tests, so any
  future change to a deduction has to justify moving those numbers.
- The derivation is only as good as the diff. A diff that renames a
  function will flag the old name as not migrated, which is correct
  to flag: a rename is a behaviour question the reviewer should see.
- Substring matching is used for function names, as in the lab. A
  function named `balance` matches an added line that merely mentions
  it. That is a known weakness, accepted because the rubric is a
  review aid, not a proof; the differential check in `score` is the
  proof.
