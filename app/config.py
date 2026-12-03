"""Config: `config.toml` (tomllib stdlib, sola lettura) + override in SQLite.

Niente YAML, niente nuove dipendenze. I segreti NON stanno mai qui.
"""
from __future__ import annotations

import sys

DEFAULTS = {
    "endpoint": "http://127.0.0.1:11434",
    "model": "qwen2.5-coder:3b",          # coder (patch)
    "planner_model": "qwen2.5-coder:3b",  # planner (piani): catena planner->coder
    "timeout_seconds": 300,
    "repo_path": "",
    "default_branch": "main",
    "authorized_remote": "",
    "auto_push_branches": [],
    "max_context_chars": 24000,
    "allowed_tests": {"pytest": ["{PYTHON}", "-m", "pytest", "-q"]},
}


def load(path: str) -> dict:
    cfg = {k: (dict(v) if isinstance(v, dict) else (list(v) if isinstance(v, list) else v))
           for k, v in DEFAULTS.items()}
    try:
        import tomllib
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except FileNotFoundError:
        return cfg
    except Exception as exc:
        raise ValueError("config non leggibile %s: %s" % (path, exc))
    oll = data.get("ollama", {})
    cfg["endpoint"] = oll.get("endpoint", cfg["endpoint"])
    base_model = oll.get("model", cfg["model"])
    cfg["timeout_seconds"] = int(oll.get("timeout_seconds", cfg["timeout_seconds"]))
    models = data.get("models", {})
    cfg["model"] = models.get("coder", base_model)          # patch
    cfg["planner_model"] = models.get("planner", base_model)  # piani
    repo = data.get("repo", {})
    cfg["repo_path"] = repo.get("path", cfg["repo_path"])
    cfg["default_branch"] = repo.get("default_branch", cfg["default_branch"])
    gh = data.get("github", {})
    cfg["authorized_remote"] = gh.get("authorized_remote", cfg["authorized_remote"])
    cfg["auto_push_branches"] = list(gh.get("auto_push_branches", []))
    t = data.get("tests", {}).get("allowed", {})
    if isinstance(t, dict) and t:
        cfg["allowed_tests"] = {k: list(v) for k, v in t.items()}
    adv = data.get("advanced", {})
    if "max_context_chars" in adv:
        cfg["max_context_chars"] = int(adv["max_context_chars"])
    return cfg


def expand_command(argv: list) -> list:
    return [sys.executable if a == "{PYTHON}" else a for a in argv]
