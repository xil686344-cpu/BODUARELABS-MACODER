"""Budget contesto: quanto codice dare al modello, con avvisi espliciti."""
from __future__ import annotations

from pathlib import Path

from app.tools import files as filetools

DEFAULT_MAX = 24000
PER_FILE = 8000


def build_overview(root: str | Path, limit: int = 300) -> str:
    """Panoramica repo: lista file (limitata) per orientare il modello."""
    allf = filetools.list_files(root)
    shown = allf[:limit]
    more = len(allf) - len(shown)
    txt = "File nel repository (%d totali%s):\n%s" % (
        len(allf), (" — mostro %d" % limit) if more > 0 else "", "\n".join(shown))
    return txt


def build_bundle(root: str | Path, paths: list[str],
                 per_file: int = PER_FILE, total: int = DEFAULT_MAX) -> tuple[str, list[str]]:
    """Legge i file scelti, tronca oltre budget. Ritorna (testo, file_letti)."""
    root_p = Path(root).resolve()
    parts, read = [], []
    used = 0
    for rel in paths:
        try:
            d = filetools.read_file(root_p, rel, offset=1, limit=400)
        except Exception as exc:
            parts.append("## %s\n[non leggibile: %s]\n" % (rel, exc))
            continue
        text = d["text"][:per_file]
        if used + len(text) > total:
            parts.append("## %s\n[OMESSO: budget contesto esaurito]\n" % rel)
            continue
        used += len(text)
        tail = "\n[...troncato...]" if (d["truncated"] or len(d["text"]) > per_file) else ""
        parts.append("## %s (righe %d)\n%s%s\n" % (rel, d["total_lines"], text, tail))
        read.append(rel)
    head = "[contesto: %d caratteri su budget %d]\n" % (used, total)
    return head + "\n".join(parts), read
