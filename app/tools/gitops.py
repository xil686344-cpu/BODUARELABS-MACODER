"""Tool git: status, diff, branch, remote, commit, push.

Solo argv fissi, niente shell, cwd sempre = repo. Mai --force / reset --hard
(non esistono proprio come funzioni). Prompt Git disabilitato per non bloccarsi.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from app.security.policy import PushPolicy, check_push, normalize_remote
from app.security.secrets import contains_secret, redact_text

_TIMEOUT = 60
_BRANCH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9/_.-]{0,120}$")


class GitError(RuntimeError):
    pass


def _git(repo: str | Path, *args: str, timeout: int = _TIMEOUT) -> tuple[int, str, str]:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"   # mai prompt interattivi (niente blocchi)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        p = subprocess.run(["git", *args], cwd=str(repo), capture_output=True,
                           text=True, timeout=timeout, env=env)
        return p.returncode, p.stdout or "", p.stderr or ""
    except FileNotFoundError:
        raise GitError("git non trovato (installare Xcode CLT)")
    except subprocess.TimeoutExpired:
        raise GitError("git %s: timeout" % (args[0] if args else "?"))


def _ok(repo, *args):
    rc, out, err = _git(repo, *args)
    if rc != 0:
        raise GitError("git %s fallito: %s" % (" ".join(args), redact_text((err or out)[:500])))
    return out


def status(repo: str | Path) -> list[tuple[str, str]]:
    """[(xy, path)] da `git status --porcelain=v1`. Sola lettura."""
    out = _ok(repo, "status", "--porcelain=v1", "-uall")
    rows = []
    for ln in out.splitlines():
        if len(ln) > 3:
            rows.append((ln[:2], ln[3:].strip().strip('"')))
    return rows


def diff(repo: str | Path, path: str | None = None) -> str:
    args = ["diff", "--no-color", "--"]
    if path:
        args.append(path)
    return _ok(repo, *args)


def current_branch(repo: str | Path) -> str:
    return _ok(repo, "rev-parse", "--abbrev-ref", "HEAD").strip()


def head_sha(repo: str | Path) -> str:
    return _ok(repo, "rev-parse", "HEAD").strip()


def remote_url(repo: str | Path, name: str = "origin") -> str | None:
    rc, out, _ = _git(repo, "remote", "get-url", name)
    return out.strip() if rc == 0 and out.strip() else None


def create_branch(repo: str | Path, name: str) -> str:
    if not _BRANCH_RE.match(name) or ".." in name or name.startswith("-"):
        raise GitError("nome branch non valido: %r" % name)
    _ok(repo, "checkout", "-b", name)
    return name


def commit(repo: str | Path, files: list[str], message: str) -> str:
    """Committa SOLO i file elencati. Il messaggio con segreti viene rifiutato."""
    if not files:
        raise GitError("niente da committare")
    if not message.strip() or contains_secret(message):
        raise GitError("messaggio commit vuoto o contenente segreti: rifiutato")
    for f in files:
        if f.startswith("-") or f.startswith("/"):
            raise GitError("percorso file non valido: %r" % f)
    _ok(repo, "add", "--", *files)
    rc, out, err = _git(repo, "commit", "-m", message)
    if rc != 0:
        raise GitError("commit fallito: %s" % redact_text((err or out)[:500]))
    return head_sha(repo)


def push(repo: str | Path, remote: str, branch: str, policy: PushPolicy,
         confirm_default: bool = False) -> tuple[int, str]:
    """Push fast-forward only (git push semplice, mai force). Rispetta la policy."""
    allowed, reason = check_push(policy, remote, branch, confirm_default)
    if not allowed:
        raise GitError("push rifiutato: %s" % reason)
    if remote.startswith("-") or branch.startswith("-"):
        raise GitError("push rifiutato: nomi non validi")
    # argv fisso: impossibile iniettare --force; git push semplice = solo fast-forward
    rc, out, err = _git(repo, "push", remote, branch, timeout=180)
    return rc, redact_text(((out or "") + (err or ""))[:4000])
