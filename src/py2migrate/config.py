"""Configuration: py2migrate.toml.

One file, one table, three keys. The file is optional; everything has
a default, so the tool works with no config at all.

    [tool.py2migrate]
    ignore = ["tests/fixtures/*", "vendor/*"]
    fail_on = "high"
    min_score = 80

``ignore`` is a list of fnmatch globs, matched against paths relative
to the scanned root. ``fail_on`` is the lowest severity that fails a
scan: high, medium or low. ``min_score`` is the score a migration
needs to pass, out of 100. Unknown keys are ignored, so a config
written for a newer version does not break an older tool; a wrong type
or an unknown severity is an error, because silently guessing would
change what the tool reports.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from py2migrate.errors import Py2migrateError
from py2migrate.rules import SEVERITIES

CONFIG_FILENAME = "py2migrate.toml"
DEFAULT_FAIL_ON = "high"
DEFAULT_MIN_SCORE = 80


@dataclass
class Config:
    ignore: list[str] = field(default_factory=list)
    fail_on: str = DEFAULT_FAIL_ON
    min_score: int = DEFAULT_MIN_SCORE


def _parse_table(table: dict, source: str) -> Config:
    config = Config()
    ignore = table.get("ignore", [])
    if not isinstance(ignore, list) or not all(
        isinstance(item, str) for item in ignore
    ):
        raise Py2migrateError(f"{source}: ignore must be a list of strings")
    config.ignore = list(ignore)
    fail_on = table.get("fail_on", DEFAULT_FAIL_ON)
    if fail_on not in SEVERITIES:
        raise Py2migrateError(
            "{}: fail_on must be one of {}, got {!r}".format(source, ", ".join(SEVERITIES), fail_on)
        )
    config.fail_on = fail_on
    min_score = table.get("min_score", DEFAULT_MIN_SCORE)
    if not isinstance(min_score, int) or isinstance(min_score, bool):
        raise Py2migrateError(f"{source}: min_score must be an integer")
    if not 0 <= min_score <= 100:
        raise Py2migrateError(
            f"{source}: min_score must be between 0 and 100, got {min_score}"
        )
    config.min_score = min_score
    return config


def load_config(path: str | Path | None = None, root: str | Path | None = None) -> Config:
    """Load config from an explicit path, or py2migrate.toml under root."""
    if path is not None:
        config_path = Path(path)
        if not config_path.exists():
            raise Py2migrateError(f"no such config file: {config_path}")
    elif root is not None:
        config_path = Path(root) / CONFIG_FILENAME
        if not config_path.exists():
            return Config()
    else:
        config_path = Path(CONFIG_FILENAME)
        if not config_path.exists():
            return Config()
    try:
        with open(config_path, "rb") as fh:
            data = tomllib.load(fh)
    except tomllib.TOMLDecodeError as exc:
        raise Py2migrateError(
            f"cannot parse {config_path}: {exc}"
        ) from exc
    except OSError as exc:
        raise Py2migrateError(
            f"cannot read {config_path}: {exc}"
        ) from exc
    table = data.get("tool", {}).get("py2migrate", {})
    if not isinstance(table, dict):
        raise Py2migrateError(
            f"{config_path}: [tool.py2migrate] must be a table"
        )
    return _parse_table(table, str(config_path))
