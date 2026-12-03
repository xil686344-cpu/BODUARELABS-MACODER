"""Orchestratore: richiesta -> analisi -> piano -> approvazione -> patch
-> checkpoint -> apply -> test -> commit -> push -> riepilogo.

Ogni passo è un metodo chiamato dalla UI (niente azioni automatiche a catena:
l'utente approva piano, patch, test, commit, push uno a uno).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from app.agent import context as ctx
from app.agent.schemas import (Plan, ProposedChange, SchemaError, coerce_changes,
                               coerce_plan)
from app.security.secrets import redact_text
from app.tools import files as filetools
from app.tools import gitops
from app.tools import testrunner
from app.tools.patch import apply_file_patch, parse_unified_diff

PLAN_SYSTEM = (
    "Sei un assistente di programmazione. Rispondi SOLO con JSON valido, "
    "senza testo fuori dal JSON. Schema piano: "
    '{"summary": str, "steps": [str|{title,detail}], "tests": [str], "notes": str}. '
    "Schema modifiche (solo quando richieste): "
    '[{"path": "relativo/alla/repo", "diff": "unified diff con header ---/+++/@@ "}]. '
    "Mai percorsi assoluti, mai file fuori repo, mai cancellazioni, "
    "mai comandi shell, mai segreti."
)


@dataclass
class ApplyReport:
    path: str
    result: str  # created|modified


@dataclass
class Checkpoint:
    sha_before: str
    files: dict = field(default_factory=dict)  # path -> (sha256, existed, bytes)
    applied: dict = field(default_factory=dict)  # path -> sha256 dopo apply


class Orchestrator:
    def __init__(self, repo: str | Path, cfg: dict, db, llm_plan=None, llm_code=None):
        self.repo = Path(repo).resolve()
        self.cfg = cfg
        self.db = db
        self.llm_plan = llm_plan if llm_plan is not None else llm_code  # catena planner->coder
        self.llm_code = llm_code if llm_code is not None else llm_plan
        self.pending_plan: Plan | None = None
        self.pending_changes: list[ProposedChange] = []
        self.checkpoint: Checkpoint | None = None

    # -- 1. analisi ------------------------------------------------------
    def analyze(self, request: str) -> dict:
        overview = ctx.build_overview(self.repo)
        return {"overview": overview,
                "hint": "Panoramica pronta. Ora 'Proponi piano' per il piano leggibile."}

    # -- 2. piano --------------------------------------------------------
    def propose_plan(self, request: str) -> Plan:
        if self.llm_plan is None:
            raise RuntimeError("Modello planner non configurato (modalità demo?)")
        overview = ctx.build_overview(self.repo)
        messages = [
            {"role": "system", "content": PLAN_SYSTEM},
            {"role": "user", "content": "Repository:\n%s\n\nRichiesta: %s\n\nRispondi con il JSON del piano." % (overview, request)},
        ]
        raw = self.llm_plan(messages)
        import json
        try:
            obj = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
        except Exception as exc:
            raise SchemaError("il modello non ha restituito JSON valido: %s" % exc)
        plan = coerce_plan(obj)
        self.pending_plan = plan
        return plan

    def request_changes(self, instruction: str) -> list[ProposedChange]:
        """Chiede al modello coder le patch in formato diff (dopo piano approvato)."""
        if self.llm_code is None:
            raise RuntimeError("Modello coder non configurato (modalità demo?)")
        if self.pending_plan is None:
            raise RuntimeError("approva prima un piano")
        summary = "\n".join("- %s" % s.title for s in self.pending_plan.steps)
        messages = [
            {"role": "system", "content": PLAN_SYSTEM},
            {"role": "user", "content": "Piano approvato:\n%s\n\nIstruzione: %s\n\nRispondi con il JSON delle modifiche." % (summary, instruction)},
        ]
        raw = self.llm_code(messages)
        import json
        try:
            start = raw.find("[")
            obj = json.loads(raw[start: raw.rfind("]") + 1])
        except Exception as exc:
            raise SchemaError("patch non in JSON valido: %s" % exc)
        changes = coerce_changes(obj, self.repo)
        self.pending_changes = changes
        return changes

    # -- 3. checkpoint + apply + rollback --------------------------------
    def make_checkpoint(self) -> Checkpoint:
        try:
            sha = gitops.head_sha(self.repo)
        except Exception:
            sha = ""  # cartella non-git (es. demo): checkpoint solo file
        self.checkpoint = Checkpoint(sha_before=sha, files={})
        return self.checkpoint

    def apply_pending(self) -> list[ApplyReport]:
        if not self.pending_changes:
            raise RuntimeError("nessuna modifica proposta")
        if self.checkpoint is None:
            self.make_checkpoint()
        assert self.checkpoint is not None
        reports = []
        for ch in self.pending_changes:
            for fp in parse_unified_diff(ch.diff):
                for rel in (fp.old_path, fp.new_path):
                    if rel == "/dev/null":
                        continue
                    p = self.repo / rel
                    if rel not in self.checkpoint.files:
                        if p.is_file():
                            data = p.read_bytes()
                            self.checkpoint.files[rel] = (hashlib.sha256(data).hexdigest(), True, data)
                        else:
                            self.checkpoint.files[rel] = ("", False, b"")
                res = apply_file_patch(self.repo, fp)
                assert self.checkpoint is not None
                for rel2 in (fp.old_path, fp.new_path):
                    if rel2 != "/dev/null":
                        q = self.repo / rel2
                        if q.is_file():
                            self.checkpoint.applied[rel2] = hashlib.sha256(q.read_bytes()).hexdigest()
                reports.append(ApplyReport(path=ch.path, result=res))
        self.pending_changes = []
        return reports

    def rollback(self) -> list[str]:
        """Ripristina i file toccati. Non tocca altro. Rifiuta se l'utente
        ha modificato un file DOPO la nostra applicazione."""
        if not self.checkpoint:
            raise RuntimeError("nessun checkpoint")
        restored = []
        for rel, (sha, existed, data) in self.checkpoint.files.items():
            p = self.repo / rel
            if existed and p.is_file():
                now = hashlib.sha256(p.read_bytes()).hexdigest()
                if now != sha and now != self.checkpoint.applied.get(rel):
                    raise RuntimeError("rollback rifiutato: %s modificato dopo l'applicazione" % rel)
            if existed:
                p.write_bytes(data)
            elif p.is_file() and rel in self._created_by_us():
                p.unlink()
            restored.append(rel)
        self.checkpoint = None
        return restored

    def _created_by_us(self) -> set:
        if not self.checkpoint:
            return set()
        return {r for r, (_, ex, _) in self.checkpoint.files.items() if not ex}

    # -- 4. test / commit / push (chiamati dalla UI dopo conferma) --------
    def run_test(self, name: str) -> dict:
        allowed = self.cfg.get("allowed_tests", {})
        if name not in allowed:
            raise RuntimeError("test non in allowlist: %r" % name)
        return testrunner.run_allowed(self.repo, name, allowed[name])

    def commit(self, files: list[str], message: str) -> str:
        return gitops.commit(self.repo, files, message)

    def push(self, remote: str, branch: str, confirm_default: bool = False):
        from app.security.policy import PushPolicy
        policy = PushPolicy(
            authorized_remote=self.cfg.get("authorized_remote", ""),
            auto_push_branches=self.cfg.get("auto_push_branches", []),
            default_branch=self.cfg.get("default_branch", "main"))
        return gitops.push(self.repo, remote, branch, policy, confirm_default)


class DemoOrchestrator(Orchestrator):
    """Modalità senza modello: piano e patch prefissati sul demo_repo."""

    DEMO_PLAN = Plan(
        summary="Demo: aggiungere guardia divisione-per-zero in calc.div + test.",
        steps=[], tests=["pytest"], notes="Nessuna chiamata di rete eseguita.")
    DEMO_DIFF = """--- a/calc.py
+++ b/calc.py
@@ -9,5 +9,7 @@
     return a * b


 def div(a, b):
+    if b == 0:
+        raise ValueError("divisione per zero")
     return a / b
"""

    def __init__(self, repo, cfg, db):
        super().__init__(repo, cfg, db)
        from app.agent.schemas import Step
        self.DEMO_PLAN.steps = [Step("Leggere calc.py e test_calc.py"),
                                Step("Aggiungere guardia b == 0 in div"),
                                Step("Eseguire pytest e mostrare output")]

    def propose_plan(self, request: str) -> Plan:
        self.pending_plan = self.DEMO_PLAN
        return self.DEMO_PLAN

    def request_changes(self, instruction: str):
        self.pending_changes = [ProposedChange(path="calc.py", diff=self.DEMO_DIFF)]
        return self.pending_changes
