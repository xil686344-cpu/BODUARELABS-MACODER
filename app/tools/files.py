"""Tool file: list_files, search_code, read_file. Sola lettura, dentro il repo.

Esclude: .git, dipendenze, build, binari, file segreti. Limiti rigidi su
dimensioni e numero risultati (il modello non deve affogare nel contesto).
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from app.security.policy import PathTraversalError, resolve_inside
from app.security.secrets import is_secret_path

EXCLUDED_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv", "env",
    ".tox", "build", "dist", ".eggs", ".idea", ".vscode",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", "Pods", "DerivedData",
}
EXCLUDED_SUFFIXES = (
    ".pyc", ".pyo", ".so", ".dylib", ".o", ".a", ".lib", ".dll", ".exe",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".icns",
    ".mp3", ".mp4", ".mov", ".wav", ".zip", ".tar", ".gz", ".dmg", ".pdf",
    ".sqlite", ".db", ".DS_Store",
)
MAX_LIST = 2000
MAX_FILE_BYTES = 200_000      # oltre: troncato con avviso
MAX_READ_CHARS = 60_000       # tetto per singola read (contesto modello)
MAX_HITS = 200


class FileToolError(ValueError):
    pass


def _rel_posix(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def list_files(root: str | Path, rel: str = ".", depth: int = 8) -> list[str]:
    """Elenco percorsi relativi (file only), ordinato. Mai segreti, mai .git."""
    root_p = Path(root).resolve()
    base = resolve_inside(root_p, rel)
    if not base.is_dir():
        raise FileToolError("non è una cartella: %r" % rel)
    try:
        max_depth = max(0, min(int(depth), 12))
    except Exception:
        raise FileToolError("profondità non valida")
    found: list[str] = []
    base_depth = len(base.parts)
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames
                       if d not in EXCLUDED_DIRS and not d.endswith(".egg-info")]
        cur = Path(dirpath)
        if len(cur.parts) - base_depth > max_depth:
            dirnames[:] = []
            continue
        for fn in sorted(filenames):
            rp = _rel_posix(root_p, cur / fn)
            if is_secret_path(rp) or fn == ".DS_Store":
                continue
            if fn.endswith(EXCLUDED_SUFFIXES):
                continue
            found.append(rp)
            if len(found) >= MAX_LIST:
                return sorted(found)
    return sorted(found)


def _is_binary(path: Path) -> bool:
    try:
        with open(path, "rb") as f:
            return b"\x00" in f.read(8192)
    except OSError:
        return True


def search_code(root: str | Path, pattern: str, include: str = "*.py",
                max_hits: int = MAX_HITS) -> list[dict]:
    """Cerca pattern (regex) nei file. Ritorna [{path, line, text}]."""
    root_p = Path(root).resolve()
    try:
        rx = re.compile(pattern)
    except re.error as exc:
        raise FileToolError("regex non valida: %s" % exc)
    import fnmatch
    hits: list[dict] = []
    for rp in list_files(root_p):
        if not fnmatch.fnmatch(rp, include):
            continue
        p = root_p / rp
        try:
            if p.stat().st_size > 1_000_000 or _is_binary(p):
                continue
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                for no, line in enumerate(f, 1):
                    if rx.search(line):
                        hits.append({"path": rp, "line": no, "text": line.rstrip("\n")[:300]})
                        if len(hits) >= min(max_hits, MAX_HITS):
                            return hits
        except OSError:
            continue
    return hits


def read_file(root: str | Path, rel: str, offset: int = 1,
              limit: int = 200) -> dict:
    """Legge righe [offset, offset+limit). Segreti: rifiuto con errore chiaro."""
    root_p = Path(root).resolve()
    if is_secret_path(rel.replace("\\", "/")):
        raise FileToolError("file segreto: lettura vietata (%r)" % rel)
    try:
        target = resolve_inside(root_p, rel)
    except PathTraversalError as exc:
        raise FileToolError(str(exc))
    if not target.is_file():
        raise FileToolError("file non trovato: %r" % rel)
    if target.stat().st_size > MAX_FILE_BYTES:
        raise FileToolError("file troppo grande (>%d byte): %r" % (MAX_FILE_BYTES, rel))
    if _is_binary(target):
        raise FileToolError("file binario: %r" % rel)
    if offset < 1 or limit < 1 or limit > 2000:
        raise FileToolError("offset/limit non validi")
    with open(target, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    total = len(lines)
    chunk = lines[offset - 1: offset - 1 + limit]
    text = "\n".join(chunk)
    truncated = len(text) > MAX_READ_CHARS
    return {"path": rel, "offset": offset, "total_lines": total,
            "text": text[:MAX_READ_CHARS], "truncated": truncated,
            "end": truncated or (offset - 1 + len(chunk) >= total)}
