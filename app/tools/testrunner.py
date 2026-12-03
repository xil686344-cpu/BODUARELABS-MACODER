"""Tool test: esegue SOLO comandi dalla allowlist di config, cwd = repo.

Il modello non sceglie mai comandi liberi: sceglie un nome dalla lista
(e l'utente conferma prima dell'esecuzione).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from app.config import expand_command

DEFAULT_TIMEOUT = 300
MAX_OUT = 20_000


class TestRunError(RuntimeError):
    pass


def run_allowed(repo: str | Path, name: str, command: list,
                timeout: int = DEFAULT_TIMEOUT) -> dict:
    if not name or not isinstance(command, list) or not command:
        raise TestRunError("test non consentito: %r" % name)
    argv = expand_command([str(a) for a in command])
    # Nota: argv proviene dalla config dell'utente (fidato), NON dal modello.
    try:
        p = subprocess.run(argv, cwd=str(repo), capture_output=True, text=True,
                           timeout=timeout)
    except FileNotFoundError:
        raise TestRunError("eseguibile non trovato: %s" % argv[0])
    except subprocess.TimeoutExpired:
        raise TestRunError("test '%s': timeout dopo %ds" % (name, timeout))
    out = ((p.stdout or "") + ("\n--- stderr ---\n" + p.stderr if p.stderr else ""))[:MAX_OUT]
    return {"name": name, "command": " ".join(argv), "cwd": str(repo),
            "returncode": p.returncode, "ok": p.returncode == 0, "output": out}
