"""Schemi: validazione rigorosa dell'output del modello (solo stdlib).

Il modello produce DATI (JSON/diff). Se non validano, si richiede riformulazione:
mai eseguire, mai applicare, mai mostrare come piano ciò che non valida.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.security.policy import resolve_inside
from app.tools.patch import PatchApplyError, parse_unified_diff


class SchemaError(ValueError):
    pass


@dataclass
class Step:
    title: str
    detail: str = ""


@dataclass
class Plan:
    summary: str
    steps: list = field(default_factory=list)   # list[Step]
    tests: list = field(default_factory=list)   # list[str]
    notes: str = ""


@dataclass
class ProposedChange:
    path: str
    diff: str


def _as_str(v, what):
    if not isinstance(v, str) or not v.strip():
        raise SchemaError("%s mancante o non stringa" % what)
    return v.strip()


def coerce_plan(obj) -> Plan:
    if not isinstance(obj, dict):
        raise SchemaError("piano: oggetto JSON atteso")
    summary = _as_str(obj.get("summary"), "summary")
    raw_steps = obj.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise SchemaError("piano: 'steps' lista non vuota attesa")
    steps = []
    for i, s in enumerate(raw_steps, 1):
        if isinstance(s, str):
            steps.append(Step(title=s.strip()))
        elif isinstance(s, dict) and isinstance(s.get("title"), str) and s["title"].strip():
            steps.append(Step(title=s["title"].strip(), detail=str(s.get("detail", ""))[:500]))
        else:
            raise SchemaError("piano: step #%d malformato" % i)
    tests = obj.get("tests", [])
    if not isinstance(tests, list) or any(not isinstance(t, str) for t in tests):
        raise SchemaError("piano: 'tests' deve essere lista di stringhe")
    notes = obj.get("notes", "")
    if not isinstance(notes, str):
        raise SchemaError("piano: 'notes' deve essere stringa")
    return Plan(summary=summary, steps=steps, tests=[t for t in tests if t.strip()],
                notes=notes[:2000])


def coerce_changes(obj, repo_root: str | Path) -> list[ProposedChange]:
    """Valida [{path, diff}]: path dentro repo, diff parsabile e applicabile."""
    root = Path(repo_root).resolve()
    if not isinstance(obj, list) or not obj:
        raise SchemaError("modifiche: lista non vuota attesa")
    out = []
    for i, c in enumerate(obj, 1):
        if not isinstance(c, dict):
            raise SchemaError("modifica #%d: oggetto atteso" % i)
        path = _as_str(c.get("path"), "modifica #%d: path" % i)
        diff = _as_str(c.get("diff"), "modifica #%d: diff" % i)
        try:
            fps = parse_unified_diff(diff)
        except Exception as exc:
            raise SchemaError("modifica #%d: diff malformato (%s)" % (i, exc))
        for fp in fps:
            for rel in (fp.old_path, fp.new_path):
                if rel == "/dev/null":
                    continue
                try:
                    resolve_inside(root, rel)
                except Exception as exc:
                    raise SchemaError("modifica #%d fuori repo: %s" % (i, exc))
            if fp.new_path == "/dev/null":
                raise SchemaError("modifica #%d: cancellazioni vietate" % i)
        out.append(ProposedChange(path=path, diff=diff))
    return out
