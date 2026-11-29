# ADR 0004: Differential proof via a callable protocol

## Status

Accepted.

## Context

A rubric can say a migration looks right. Only running the code can
say it behaves the same. The lab proves this for one ledger: it runs
the same operations against the legacy and modern ledgers and diffs
the outcomes. That harness is tied to the ledger's methods, so it
cannot be a general tool. The question was what the portable core
of it is.

There is also a hard limit that has to be stated, not worked around:
genuine Python 2 syntax cannot execute under Python 3. No tool can
run a Python 2 file to compare it with its migration. The old side
has to be a runnable baseline, code written in Python 2 style that
still parses and runs under Python 3, the way the lab's legacy ledger
is written. Differential testing proves the migration kept behaviour;
it cannot run code that never ran under Python 3.

## Decision

The portable core is a scenario: a function name and its arguments.
`score --scenarios` loads scenarios from JSON, imports the named
function from the old tree and from the new tree under distinct
module names, calls both with the same arguments, and compares the
results. Numbers compare through Decimal(str(...)), so a float 0.1
and a Decimal("0.10") count as the same amount, which is what a
money migration means by the same behaviour. Anything else compares
by ==, then by repr. Raised exceptions compare by type name: the
same failure on both sides is a match, a different failure is a
mismatch. Each mismatch costs 10 correctness points.

## Consequences

- Any pure function can be differentially tested with a JSON file
  and two directories. No test framework and no ledger-specific
  driver is needed.
- Stateful code needs the state to be visible in a return value.
  Side effects alone (rows inserted, files written) are not observed.
- A migration whose old code cannot run under Python 3 gets no
  differential proof from this tool. The scanner and the rubric
  still apply; the report says the differential check did not run,
  instead of pretending it did.
