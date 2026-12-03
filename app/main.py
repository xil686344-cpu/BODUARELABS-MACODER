"""Bootstrap: config, DB, preflight Ollama (rapido, non bloccante), UI."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # src/local-agent/
sys.path.insert(0, str(ROOT))

from app import config as configmod
from app.agent.orchestrator import DemoOrchestrator, Orchestrator
from app.storage import db as dbmod

HOME_DIR = Path.home() / ".local-agent"


def build_orch_factory(cfg, db, demo: bool, llm_plan, llm_code):
    def factory(repo_path: str):
        rp = Path(repo_path).expanduser()
        if not rp.is_dir():
            raise ValueError("cartella non trovata: %s" % repo_path)
        if demo:
            return DemoOrchestrator(rp, cfg, db)
        if llm_plan is None and llm_code is None:
            raise ValueError("Ollama non disponibile: usa --demo o configura i modelli")
        return Orchestrator(rp, cfg, db, llm_plan=llm_plan, llm_code=llm_code)
    return factory


def make_llm_chat(cfg, model: str):
    from app.llm import ollama_client
    endpoint = cfg["endpoint"]
    timeout = int(cfg.get("timeout_seconds", 300))

    def chat(messages):
        return ollama_client.chat(endpoint, model, messages, timeout=timeout)
    return chat


def main(argv=None):
    ap = argparse.ArgumentParser(description="Agente personale (Monterey Intel)")
    ap.add_argument("--demo", action="store_true", help="senza Ollama, repo esempio")
    ap.add_argument("--config", default=str(ROOT / "config.toml"))
    args = ap.parse_args(argv)

    cfg = configmod.load(args.config)
    HOME_DIR.mkdir(parents=True, exist_ok=True)
    database = dbmod.connect(str(HOME_DIR / "agent.db"))

    demo = args.demo
    llm_plan = llm_code = None
    if not demo:
        if args.config == str(ROOT / "config.toml") and (ROOT / "demo_repo").is_dir() \
                and not cfg.get("repo_path"):
            pass  # nessun repo configurato: la UI chiederà di aprirne uno
        try:
            from app.llm import ollama_client
            ok_coder, _ = ollama_client.check_model(cfg["endpoint"], cfg["model"], timeout=8)
            ok_planner, _ = ollama_client.check_model(
                cfg["endpoint"], cfg.get("planner_model", cfg["model"]), timeout=8)
            if ok_coder:
                llm_code = make_llm_chat(cfg, cfg["model"])
            if ok_planner:
                llm_plan = make_llm_chat(cfg, cfg.get("planner_model", cfg["model"]))
            if not ok_coder:
                demo = True  # coder assente -> demo, con avviso in UI
        except Exception:
            demo = True  # Ollama giù -> demo

    if demo and not cfg.get("repo_path"):
        import shutil
        demo_src = ROOT / "demo_repo"
        demo_dst = HOME_DIR / "demo_repo"
        if demo_src.is_dir() and not demo_dst.is_dir():
            shutil.copytree(demo_src, demo_dst)

    from PySide6.QtWidgets import QApplication
    app = QApplication([])
    from app.ui.main_window import MainWindow
    factory = build_orch_factory(cfg, database, demo, llm_plan, llm_code)
    win = MainWindow(factory, cfg, database, demo=demo)
    if demo and not cfg.get("repo_path"):
        win.open_repo(str(HOME_DIR / "demo_repo"))
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
