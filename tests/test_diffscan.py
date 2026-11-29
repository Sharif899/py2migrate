"""Tests for diff parsing."""

from py2migrate.diffscan import parse_diff

DIFF = """\
Backwards compatible: same API.
diff --git a/legacy/ledger.py b/legacy/ledger.py
--- a/legacy/ledger.py
+++ b/legacy/ledger.py
@@ -1,3 +1,3 @@
 import hashlib
-    def create_account(self, name, password):
-        h = hashlib.md5(password.encode()).hexdigest()
+    def create_account(self, name: str, password: str) -> bool:
+        h = hashlib.pbkdf2_hmac("sha256", password.encode(), b"salt", 1000)
diff --git a/tests/test_ledger.py b/tests/test_ledger.py
--- /dev/null
+++ b/tests/test_ledger.py
@@ -0,0 +1,2 @@
+def test_create() -> None:
+    assert True
"""


def test_touched_files():
    diff = parse_diff(DIFF)
    assert diff.touched_files == ["legacy/ledger.py", "tests/test_ledger.py"]


def test_old_files_exclude_new_files():
    diff = parse_diff(DIFF)
    assert diff.old_files == ["legacy/ledger.py"]


def test_touched_functions_come_from_changed_regions():
    diff = parse_diff(DIFF)
    assert diff.touched_functions() == ["create_account", "test_create"]


def test_change_before_any_def_belongs_to_no_function():
    diff = parse_diff("diff --git a/m.py b/m.py\n--- a/m.py\n+++ b/m.py\n@@ -1 +1 @@\n+import os\n")
    assert diff.touched_functions() == []


def test_added_lines_exclude_headers():
    diff = parse_diff(DIFF)
    assert all(not line.startswith(("diff ", "---", "+++")) for line in diff.added_lines)
    assert any("pbkdf2_hmac" in line for line in diff.added_lines)


def test_empty_diff_parses_to_nothing():
    diff = parse_diff("")
    assert diff.touched_files == []
    assert diff.added_lines == []
    assert diff.touched_functions() == []
