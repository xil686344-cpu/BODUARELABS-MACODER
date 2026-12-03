#!/usr/bin/env python3
"""Ispezione ambiente read-only per il Mac target (Monterey Intel).

Non installa nulla, non scrive file, non usa credenziali, non tocca repo.
Uso:  python3 tools/check_env.py [--json]
Esce 0 se i requisiti critici (Python>=3.11, git) sono soddisfatti, 1 altrimenti.
"""
import importlib.util
import json
import platform
import shutil
import sqlite3
import subprocess
import sys
import urllib.request

OLLAMA_DEFAULT = "http://127.0.0.1:11434"


def _run(argv, timeout=15):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except FileNotFoundError:
        return None, "", "eseguibile non trovato"
    except Exception as exc:  # timeout ecc.
        return None, "", str(exc)


def check_ollama(endpoint):
    """Raggiungibile? Quali modelli coding installati? Solo GET locale."""
    try:
        with urllib.request.urlopen(endpoint + "/api/tags", timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        names = [m.get("name", "") for m in data.get("models", [])]
        return True, ("raggiungibile, modelli: " + (", ".join(names) if names else "(nessuno)"))
    except Exception as exc:
        return False, "non raggiungibile (%s) -> usare --demo" % exc


def collect(endpoint=OLLAMA_DEFAULT):
    mac_ver = platform.mac_ver()[0] if sys.platform == "darwin" else ""
    out = {}
    out["os"] = {
        "ok": sys.platform == "darwin" and mac_ver.startswith("12."),
        "detail": "platform=%s mac_ver=%s (atteso: macOS 12.x)" % (sys.platform, mac_ver or "?"),
    }
    mach = platform.machine()
    out["arch"] = {"ok": mach == "x86_64", "detail": "machine=%s (atteso: x86_64)" % mach}
    try:
        rc, mem, _ = _run(["sysctl", "-n", "hw.memsize"])
        gb = int(mem) // (1024 ** 3) if rc == 0 else -1
    except Exception:
        gb = -1
    out["ram"] = {"ok": gb >= 8, "detail": "RAM=%s GB" % (gb if gb >= 0 else "?")}
    py = sys.version_info
    out["python"] = {
        "ok": (py.major, py.minor) >= (3, 11),
        "detail": "Python %s (richiesto >= 3.11, da python.org, in venv)" % platform.python_version(),
    }
    try:
        import tomllib  # noqa: F401  (3.11+)
        out["tomllib"] = {"ok": True, "detail": "tomllib disponibile (config leggibile)"}
    except ImportError:
        out["tomllib"] = {"ok": False, "detail": "tomllib assente: serve Python >= 3.11"}
    rc, so, _ = _run(["git", "--version"])
    out["git"] = {"ok": rc == 0, "detail": so if rc == 0 else "git assente (Xcode CLT)"}
    try:
        free_gb = shutil.disk_usage("/").free // (1024 ** 3)
    except Exception:
        free_gb = -1
    out["disk"] = {"ok": free_gb >= 10, "detail": "liberi=%s GB (consigliati >= 10)" % free_gb}
    ok, det = check_ollama(endpoint)
    out["ollama"] = {"ok": ok, "detail": "endpoint %s: %s" % (endpoint, det)}
    for mod in ("PySide6", "keyring"):
        found = importlib.util.find_spec(mod) is not None
        out[mod] = {"ok": found, "detail": ("trovato" if found else "ASSENTE -> pip install -r requirements.txt")}
    try:
        c = sqlite3.connect(":memory:")
        c.execute("select 1")
        out["sqlite"] = {"ok": True, "detail": "sqlite3 stdlib ok"}
    except Exception as exc:
        out["sqlite"] = {"ok": False, "detail": str(exc)}
    return out


def main(argv):
    endpoint = OLLAMA_DEFAULT
    as_json = "--json" in argv
    for a in argv:
        if a.startswith("--endpoint="):
            endpoint = a.split("=", 1)[1]
    rep = collect(endpoint)
    if as_json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        print("== check_env: Mac target (Monterey Intel) ==")
        for k, v in rep.items():
            print("[%s] %-8s %s" % ("OK " if v["ok"] else "NO ", k, v["detail"]))
        print("Nota: demo mode disponibile senza Ollama (--demo).")
    crit = rep["python"]["ok"] and rep["git"]["ok"]
    return 0 if crit else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
