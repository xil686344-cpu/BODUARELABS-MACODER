"""Tool patch: parse + applicazione di unified diff, solo dentro il repo.

Supporta modifica file e creazione file nuovi. RIFIUTA cancellazioni
(sicurezza: niente perdita dati da parte del modello).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.security.policy import PathTraversalError, resolve_inside
from app.security.secrets import is_secret_path


class PatchParseError(ValueError):
    pass


class PatchApplyError(ValueError):
    pass


@dataclass
class Hunk:
    old_start: int
    old_len: int
    new_start: int
    new_len: int
    lines: list = field(default_factory=list)  # righe con prefisso ' '/'+'/'-'


@dataclass
class FilePatch:
    old_path: str   # 'a/...' oppure '/dev/null'
    new_path: str   # 'b/...' oppure '/dev/null'
    hunks: list = field(default_factory=list)


def _strip_prefix(p: str) -> str:
    if p == "/dev/null":
        return p
    for pre in ("a/", "b/"):
        if p.startswith(pre):
            return p[len(pre):]
    return p


def parse_unified_diff(text: str) -> list[FilePatch]:
    """Parser minimale ma rigoroso di unified diff multi-file."""
    files: list[FilePatch] = []
    cur: FilePatch | None = None
    cur_hunk: Hunk | None = None
    for raw in text.splitlines():
        if raw.startswith("--- "):
            if cur is not None and cur_hunk is None and not cur.hunks:
                raise PatchParseError("blocco senza hunk per %s" % cur.old_path)
            cur = FilePatch(old_path=raw[4:].strip().split("\t")[0],
                            new_path="", hunks=[])
            cur_hunk = None
            files.append(cur)
        elif raw.startswith("+++ "):
            if cur is None:
                raise PatchParseError("+++ senza ---")
            cur.new_path = raw[4:].strip().split("\t")[0]
        elif raw.startswith("@@ "):
            if cur is None:
                raise PatchParseError("hunk fuori da file")
            try:
                head = raw.split("@@")[1].strip()
                old, new = head.split()
                o_start, _, o_len = old[1:].partition(",")
                n_start, _, n_len = new[1:].partition(",")
                cur_hunk = Hunk(int(o_start), int(o_len or "1"),
                                int(n_start), int(n_len or "1"), [])
                cur.hunks.append(cur_hunk)
            except Exception:
                raise PatchParseError("header hunk malformato: %r" % raw)
        elif cur_hunk is not None and (raw[:1] in (" ", "+", "-") or raw == ""):
            # Riga vuota dentro un hunk = riga di contesto vuota (come git diff).
            cur_hunk.lines.append(" " if raw == "" else raw)
        elif raw.startswith("diff ") or raw.startswith("index "):
            continue
        elif not raw.strip():
            continue
        else:
            raise PatchParseError("riga diff non riconosciuta: %r" % raw[:60])
    out = []
    for fp in files:
        if not fp.new_path:
            raise PatchParseError("blocco incompleto (manca +++)")
        if not fp.hunks:
            raise PatchParseError("nessun hunk per %s" % fp.new_path)
        for h in fp.hunks:
            n_old = sum(1 for ln in h.lines if ln[:1] in (" ", "-"))
            n_new = sum(1 for ln in h.lines if ln[:1] in (" ", "+"))
            if n_old != h.old_len or n_new != h.new_len:
                raise PatchParseError(
                    "hunk @@ -%d,%d +%d,%d @@ incoerente: %d righe vecchie, %d nuove" %
                    (h.old_start, h.old_len, h.new_start, h.new_len, n_old, n_new))
        fp.old_path, fp.new_path = _strip_prefix(fp.old_path), _strip_prefix(fp.new_path)
        out.append(fp)
    if not out:
        raise PatchParseError("diff vuoto")
    return out


def _check_target(root: Path, rel: str) -> Path:
    if is_secret_path(rel):
        raise PatchApplyError("file segreto, patch vietata: %r" % rel)
    try:
        return resolve_inside(root, rel)
    except PathTraversalError as exc:
        raise PatchApplyError(str(exc))


def apply_file_patch(root: str | Path, fp: FilePatch) -> str:
    """Applica un FilePatch. Ritorna 'created' o 'modified'."""
    root_p = Path(root).resolve()
    if fp.new_path == "/dev/null":
        raise PatchApplyError("cancellazioni vietate (rischio perdita dati)")
    target = _check_target(root_p, fp.new_path)
    if fp.old_path == "/dev/null":
        if target.exists():
            raise PatchApplyError("creazione su file esistente: %s" % fp.new_path)
        original: list[str] = []
    else:
        src = _check_target(root_p, fp.old_path)
        if src != target:
            raise PatchApplyError("rinomina non supportata: %s -> %s" % (fp.old_path, fp.new_path))
        if not src.is_file():
            raise PatchApplyError("file da modificare assente: %s" % fp.old_path)
        with open(src, "r", encoding="utf-8", errors="replace") as f:
            original = f.read().split("\n")
            if original and original[-1] == "":
                original.pop()  # newline finale: gestito in scrittura
    new: list[str] = []
    idx = 0  # posizione in original (0-based)
    for h in fp.hunks:
        want = h.old_start - 1
        if h.old_start == 0:
            want = 0  # hunk per file nuovo (@@ -0,0 ... @@)
        if want < idx:
            raise PatchApplyError("hunk sovrapposti in %s" % fp.new_path)
        new.extend(original[idx:want])
        idx = want
        for ln in h.lines:
            kind, content = ln[0], ln[1:]
            if kind == " ":
                if idx >= len(original) or original[idx] != content:
                    raise PatchApplyError(
                        "contesto non corrispondente in %s (riga %d)" % (fp.new_path, idx + 1))
                new.append(content)
                idx += 1
            elif kind == "-":
                if idx >= len(original) or original[idx] != content:
                    raise PatchApplyError(
                        "riga da rimuovere assente in %s (riga %d)" % (fp.new_path, idx + 1))
                idx += 1
            else:  # '+'
                new.append(content)
    new.extend(original[idx:])
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(new) + ("\n" if new else ""))
    return "created" if fp.old_path == "/dev/null" else "modified"
