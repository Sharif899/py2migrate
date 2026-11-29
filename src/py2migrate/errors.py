"""Errors raised by py2migrate.

The CLI turns these into a one-line message on stderr and exit code 2.
Nothing in the library raises anything else for bad user input: a bad
config, a missing file, an unparseable diff or an unimportable scenario
module all arrive here, so the CLI never needs a traceback to explain
itself.
"""

from __future__ import annotations


class Py2migrateError(Exception):
    """Bad input or a failed precondition, reported cleanly to the user."""
