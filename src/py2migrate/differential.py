"""Generic differential testing for a migration.

The idea comes from the ledger harness in legacy-migration-lab: run
the same operations against the old code and the new code and compare
every outcome. The lab's harness is tied to one ledger, so this module
generalises it to the smallest portable form: a scenario names a
function and its arguments, and the same function is imported from
two module roots, the old tree and the new tree, and called with the
same arguments on both sides.

Two limits are built into the design and stated here, not hidden:

1. Genuine Python 2 syntax cannot execute under Python 3. The old
   side has to be a runnable baseline: code written in Python 2 style
   that still parses and runs under Python 3, the way the lab's legacy
   ledger is written. Differential testing proves the migration kept
   behaviour; it cannot run code that never ran under Python 3.
2. Only return values and raised exceptions are compared. Side
   effects (files written, rows inserted) are not observed; a scenario
   that needs them should assert on a value the function returns.

Results compare numerically when both sides are numbers: each value
is read through ``Decimal(str(value))`` first, so a float 0.1 and a
Decimal("0.10") count as the same amount, which is what a money
migration means by the same behaviour. A plain ``==`` would fail
that comparison, because float 0.1 is not exactly 0.10 in binary.
Non-numeric results compare by ``==`` first, then by repr, so a
mismatch is still reported with both values visible.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from py2migrate.errors import Py2migrateError


@dataclass
class Scenario:
    call: str
    args: list = field(default_factory=list)
    kwargs: dict = field(default_factory=dict)


@dataclass
class ScenarioOutcome:
    scenario: Scenario
    old: object
    new: object
    match: bool
    old_error: str | None = None
    new_error: str | None = None


@dataclass
class DifferentialReport:
    outcomes: list[ScenarioOutcome] = field(default_factory=list)

    @property
    def mismatches(self) -> list[ScenarioOutcome]:
        return [o for o in self.outcomes if not o.match]

    @property
    def all_match(self) -> bool:
        return not self.mismatches


def load_scenarios(path: str | Path) -> list[Scenario]:
    """Load scenarios from a JSON file: a list of call/args/kwargs objects."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        raise Py2migrateError(f"cannot read scenarios {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise Py2migrateError(f"cannot parse scenarios {path}: {exc}") from exc
    if not isinstance(data, list):
        raise Py2migrateError(
            f"scenarios {path} must be a JSON list, got {type(data).__name__}"
        )
    scenarios = []
    for i, item in enumerate(data):
        if not isinstance(item, dict) or "call" not in item:
            raise Py2migrateError(
                f"scenarios {path}: entry {i} must be an object with a call key"
            )
        args = item.get("args", [])
        kwargs = item.get("kwargs", {})
        if not isinstance(args, list) or not isinstance(kwargs, dict):
            raise Py2migrateError(
                f"scenarios {path}: entry {i} needs args as a list and kwargs as an object"
            )
        scenarios.append(Scenario(item["call"], args, kwargs))
    return scenarios


def _load_module(root: Path, module: str, tag: str):
    """Import ``module`` from ``root`` under a distinct name.

    The two sides load under different names (old_fees, new_fees) so
    importing the second does not return the first from sys.modules.
    """
    path = root / (module.replace(".", "/") + ".py")
    if not path.exists():
        path = root / module.replace(".", "/") / "__init__.py"
    if not path.exists():
        raise Py2migrateError(
            f"module {module} not found under {root}"
        )
    name = "{}_{}".format(tag, module.replace(".", "_"))
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise Py2migrateError(f"cannot load module {module} from {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception as exc:
        raise Py2migrateError(
            f"module {module} under {root} failed to import: {exc}"
        ) from exc
    return mod


def _call(func, args: list, kwargs: dict):
    """Call a function, returning (value, error type name or None)."""
    try:
        return func(*args, **kwargs), None
    except Exception as exc:  # noqa: BLE001 - any failure of the code
        # under test is a result to compare, not an error in this tool.
        return None, type(exc).__name__


def _same(old, new) -> bool:
    """Do two results mean the same thing?

    Numbers compare through Decimal(str(...)), so 0.1 and
    Decimal("0.10") match: they are the same amount written two ways,
    and a money migration must not fail on that. Anything else
    compares by ==, then by repr.
    """
    if isinstance(old, (int, float, Decimal)) and isinstance(
        new, (int, float, Decimal)
    ):
        try:
            return Decimal(str(old)) == Decimal(str(new))
        except InvalidOperation:
            pass
    try:
        if old == new:
            return True
    except Exception:  # noqa: BLE001, S110 - a == that raises is not
        # a match; fall through to the repr comparison below.
        pass
    return repr(old) == repr(new)


def run_differential(
    old_root: str | Path,
    new_root: str | Path,
    module: str,
    scenarios: list[Scenario],
) -> DifferentialReport:
    """Run scenarios against the old and new implementations and compare."""
    old_mod = _load_module(Path(old_root), module, "old")
    new_mod = _load_module(Path(new_root), module, "new")
    report = DifferentialReport()
    for scenario in scenarios:
        old_func = getattr(old_mod, scenario.call, None)
        new_func = getattr(new_mod, scenario.call, None)
        if old_func is None or new_func is None:
            missing = "old" if old_func is None else "new"
            raise Py2migrateError(
                f"function {scenario.call} not found in the {missing} implementation of {module}"
            )
        old_value, old_error = _call(old_func, scenario.args, scenario.kwargs)
        new_value, new_error = _call(new_func, scenario.args, scenario.kwargs)
        if old_error is None and new_error is None:
            match = _same(old_value, new_value)
        else:
            match = old_error == new_error
        report.outcomes.append(
            ScenarioOutcome(
                scenario=scenario,
                old=old_value if old_error is None else None,
                new=new_value if new_error is None else None,
                match=match,
                old_error=old_error,
                new_error=new_error,
            )
        )
    return report
