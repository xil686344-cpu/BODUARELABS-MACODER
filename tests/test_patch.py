"""Patch: applicazione esatta, creazione file, rifiuti (fuori repo, delete,
contesto errato)."""
import pytest
from pathlib import Path

from app.tools.patch import (PatchApplyError, PatchParseError, apply_file_patch,
                             parse_unified_diff)

DIFF_MOD = """--- a/calc.py
+++ b/calc.py
@@ -1,6 +1,8 @@
 def add(a, b):
     return a + b


 def div(a, b):
+    if b == 0:
+        raise ValueError("divisione per zero")
     return a / b
"""

DIFF_NEW = """--- /dev/null
+++ b/nuovo.py
@@ -0,0 +1,2 @@
+x = 1
+y = 2
"""

DIFF_DEL = """--- a/vecchio.py
+++ /dev/null
@@ -1 +0,0 @@
-addio
"""


def _repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    (r / "calc.py").write_text("def add(a, b):\n    return a + b\n\n\ndef div(a, b):\n    return a / b\n",
                               encoding="utf-8")
    return r


def test_modify(tmp_path):
    r = _repo(tmp_path)
    (res,) = [apply_file_patch(r, fp) for fp in parse_unified_diff(DIFF_MOD)]
    assert res == "modified"
    txt = (r / "calc.py").read_text(encoding="utf-8")
    assert 'raise ValueError("divisione per zero")' in txt
    assert "return a + b" in txt  # resto intatto


def test_create(tmp_path):
    r = _repo(tmp_path)
    (res,) = [apply_file_patch(r, fp) for fp in parse_unified_diff(DIFF_NEW)]
    assert res == "created"
    assert (r / "nuovo.py").read_text(encoding="utf-8") == "x = 1\ny = 2\n"


def test_delete_refused(tmp_path):
    r = _repo(tmp_path)
    (r / "vecchio.py").write_text("addio\n", encoding="utf-8")
    with pytest.raises(PatchApplyError):
        apply_file_patch(r, parse_unified_diff(DIFF_DEL)[0])


def test_outside_refused(tmp_path):
    r = _repo(tmp_path)
    bad = DIFF_MOD.replace("a/calc.py", "a/../fuori.py").replace("b/calc.py", "b/../fuori.py")
    with pytest.raises((PatchApplyError, PatchParseError)):
        apply_file_patch(r, parse_unified_diff(bad)[0])


def test_bad_context_refused(tmp_path):
    r = _repo(tmp_path)
    bad = DIFF_MOD.replace("return a + b", "return a - b")
    with pytest.raises(PatchApplyError):
        apply_file_patch(r, parse_unified_diff(bad)[0])


def test_empty_diff():
    with pytest.raises(PatchParseError):
        parse_unified_diff("")
