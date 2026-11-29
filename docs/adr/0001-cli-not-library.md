# ADR 0001: A command line tool, not a library

## Status

Accepted.

## Context

The job is concrete: point at a repo and find what a migration has
to remove, then grade a proposed migration. That is a command, not a
library call. A library would make the caller wire up the scanner,
the rubric and the differential runner, and every caller would wire
them slightly differently, which is how you get two teams scoring the
same migration two ways.

## Decision

py2migrate ships as the `py2migrate` command with two subcommands,
`scan` and `score`. The modules under `src/py2migrate` are importable
and tested directly, because tests should not have to go through the
CLI to check the scanner, but the CLI is the product: it owns
argument parsing, output formats, and exit codes.

## Consequences

- The tool is usable from a shell, from CI, and from a pre-commit
  hook with no wrapper code.
- Library reuse is possible (import `py2migrate.scanner`) but not
  promised as a stable API; the CLI contract is the stable one.
- Every behaviour that matters has to be reachable from the CLI, or
  it does not ship.
