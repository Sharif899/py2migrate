"""py2migrate: scan Python repos for Python 2 idioms and score migrations.

Two commands: ``scan`` finds what a migration has to remove, ``score``
grades a proposed migration against a rubric and proves, with
differential testing, that the migrated code still behaves the same.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
