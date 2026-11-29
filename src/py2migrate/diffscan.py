"""Parse a unified diff.

The scorer needs three things from a migration diff: which files it
touched, which lines it added, and which lines it removed. Everything
else in the diff (hunk headers, index lines, context lines, free text
such as a commit message at the top) is ignored, so a diff produced by
git, by an AI agent, or by hand all parse the same way.

Old modules are derived from the removed side: the files named in
``---`` headers. The functions a migration had to cover are the
functions it touched, and a function counts as touched when a change
falls inside its region: the most recent ``def`` line seen before
the change, whether that line is context, removed, or added. That
catches the case the lab's samples turn on: a function whose
definition line is unchanged context but whose body was rewritten.
A change before any ``def`` in a file belongs to no function.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Diff:
    touched_files: list[str] = field(default_factory=list)
    old_files: list[str] = field(default_factory=list)
    added_lines: list[str] = field(default_factory=list)
    removed_lines: list[str] = field(default_factory=list)
    text: str = ""

    @property
    def added_text(self) -> str:
        return "\n".join(self.added_lines)

    def touched_functions(self) -> list[str]:
        """Functions whose region the diff changes, in first-seen order.

        A change belongs to the most recent ``def`` line seen before
        it, whether that line is context, removed, or added. The
        current function resets at each file, so a change at the top
        of a file belongs to no function.
        """
        touched: list[str] = []
        current: str | None = None
        def_re = re.compile(r"\s*def\s+(\w+)\s*\(")
        for line in self.text.splitlines():
            if line.startswith("diff --git "):
                current = None
                continue
            if line.startswith(("--- ", "+++ ", "@@ ")):
                continue
            if line.startswith(("+", "-")):
                match = def_re.match(line[1:])
                if match:
                    current = match.group(1)
                if current is not None and current not in touched:
                    touched.append(current)
            else:
                match = def_re.match(line)
                if match:
                    current = match.group(1)
        return touched


def _strip_prefix(path: str) -> str:
    for prefix in ("a/", "b/"):
        if path.startswith(prefix):
            return path[len(prefix) :]
    return path


def parse_diff(text: str) -> Diff:
    """Parse a unified diff into its touched files and added/removed lines."""
    diff = Diff(text=text)
    for line in text.splitlines():
        if line.startswith("diff --git "):
            parts = line.split()
            if len(parts) >= 4 and parts[2].startswith("a/"):
                name = _strip_prefix(parts[2])
                if name not in diff.touched_files:
                    diff.touched_files.append(name)
        elif line.startswith("--- "):
            name = line[4:].strip().split("\t")[0]
            if name != "/dev/null":
                name = _strip_prefix(name)
                if name not in diff.old_files:
                    diff.old_files.append(name)
        elif line.startswith("+++ "):
            continue
        elif line.startswith("+"):
            diff.added_lines.append(line[1:])
        elif line.startswith("-"):
            diff.removed_lines.append(line[1:])
    return diff
