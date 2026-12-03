"""Percorsi: traversal bloccato, dentro-repo consentito, assoluti vietati."""
import pytest
from pathlib import Path

from app.security.policy import (PathTraversalError, PushPolicy, check_push,
                                 is_auto_push, normalize_remote, resolve_inside)


def test_inside_ok(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    assert resolve_inside(root, "a/b.py") == (root / "a/b.py").resolve()


def test_dotdot_inside_ok(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    assert resolve_inside(root, "a/../b.py").name == "b.py"


@pytest.mark.parametrize("evil", ["../x", "../../etc/passwd", "a/../../../y",
                                  "/assoluto", "C:/win", "a\x00b", ""])
def test_traversal_blocked(tmp_path, evil):
    root = tmp_path / "repo"
    root.mkdir()
    with pytest.raises(PathTraversalError):
        resolve_inside(root, evil)


@pytest.mark.parametrize("url,want", [
    ("https://github.com/Owner/Repo", "github.com/Owner/Repo"),
    ("https://github.com/Owner/Repo.git", "github.com/Owner/Repo"),
    ("git@github.com:Owner/Repo.git", "github.com/Owner/Repo"),
    ("ssh://git@github.com/Owner/Repo", "github.com/Owner/Repo"),
    ("https://user:pass@github.com/Owner/Repo", None),  # credenziali: rifiuto
    ("https://github.com/solo-owner", None),
    ("non-un-url", None),
    ("", None),
])
def test_normalize_remote(url, want):
    assert normalize_remote(url) == want


def test_push_rules():
    pol = PushPolicy(authorized_remote="github.com/me/repo", default_branch="main")
    ok, msg = check_push(pol, "", "agent/x")
    assert not ok  # remote vuoto: rifiuto
    ok, _ = check_push(PushPolicy(), "https://github.com/me/repo", "agent/x")
    assert not ok  # push disabilitato senza autorizzato
    ok, _ = check_push(pol, "https://github.com/altro/repo", "agent/x")
    assert not ok  # remote diverso
    ok, msg = check_push(pol, "https://github.com/me/repo.git", "main")
    assert not ok and "predefinito" in msg
    ok, _ = check_push(pol, "git@github.com:me/repo.git", "main", confirm_default=True)
    assert ok
    ok, _ = check_push(pol, "https://github.com/me/repo", "agent/x")
    assert ok


def test_auto_push():
    pol = PushPolicy(authorized_remote="github.com/me/repo",
                     auto_push_branches=["github.com/me/repo:agent/x"])
    assert is_auto_push(pol, "https://github.com/me/repo", "agent/x")
    assert not is_auto_push(pol, "https://github.com/me/repo", "main")
