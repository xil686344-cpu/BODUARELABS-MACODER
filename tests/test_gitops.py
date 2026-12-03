"""Git: status/diff/branch/commit/push-policy su repo temporaneo reale.

Saltato se `git` non è installato (es. qui nel worker di verifica).
"""
import shutil

import pytest

from app.security.policy import PushPolicy
from app.tools import gitops

git = shutil.which("git")
pytestmark = pytest.mark.skipif(git is None, reason="git assente")


def _repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    gitops._git(r, "init", "-b", "main")
    gitops._git(r, "-c", "user.email=t@t", "-c", "user.name=t", "commit",
                "--allow-empty", "-m", "init")
    (r / "a.py").write_text("x = 1\n", encoding="utf-8")
    return r


def test_status_branch_commit(tmp_path):
    r = _repo(tmp_path)
    assert gitops.current_branch(r) == "main"
    st = gitops.status(r)
    assert any(p == "a.py" for _, p in st)  # untracked visibile
    sha = gitops.commit(r, ["a.py"], "agent: aggiungo a.py")
    assert len(sha) == 40
    assert gitops.status(r) == []
    assert gitops.diff(r) == ""  # worktree pulito: diff vuoto


def test_commit_refuses_secrets(tmp_path):
    r = _repo(tmp_path)
    with pytest.raises(gitops.GitError):
        gitops.commit(r, ["a.py"], "token ghp_abcdefghij1234567890 dentro")


def test_bad_branch_name(tmp_path):
    r = _repo(tmp_path)
    with pytest.raises(gitops.GitError):
        gitops.create_branch(r, "../evil")


def test_push_refused_no_policy(tmp_path):
    r = _repo(tmp_path)
    with pytest.raises(gitops.GitError):  # nessun remote autorizzato
        gitops.push(r, "origin", "agent/x", PushPolicy())
