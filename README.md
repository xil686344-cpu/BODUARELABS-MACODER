🇬🇧 **English** · [🇮🇹 Italiano](README.it.md) · [🇪🇸 Español](README.es.md) · [🇫🇷 Français](README.fr.md) · [🇩🇪 Deutsch](README.de.md)

# MACODER — personal coding agent for Intel Macs

Private, single-user desktop app for your own repositories. It works with
**local-only Ollama**, proposes a plan, shows the diff, runs authorized
tests, commits and pushes to GitHub under strict safety rules.
No cloud, no accounts, no telemetry.

![tester](docs/demo-en.gif)

*Compatible-models tester (first): probes the machine and recommends
planner → coder chains. Real run of the included CLI tools in a test
sandbox — on your Mac they report macOS 12.x and your models.*

![screenshot tester](docs/screenshot-en.png)

![the real app](docs/app-en.gif)

*The real desktop app: chat → plan → diff → test → commit → push.
Simulated preview built from the actual UI strings — true screenshots
only from a Mac.*

![screenshot app](docs/app-en.png)

## How it works

Try it (macOS Monterey Intel, Python 3.11 venv):

```
python3 tools/check_env.py
python3 tools/advise_config.py
python -m pytest -q
python -m app.main --demo
```

Flow: request → repo analysis → readable plan (you approve) → patch
proposal → diff → authorized tests → commit on `agent/...` branch → push
only to the authorized remote → summary.

## Model chains

The advisor (`tools/advise_config.py`) probes your real hardware and
recommends a planner → coder chain:

| chain | planner | coder | note |
|---|---|---|---|
| fast | qwen2.5-coder:1.5b | qwen2.5-coder:3b | quick tries |
| balanced | qwen2.5-coder:3b | qwen2.5-coder:7b | recommended default |
| quality | qwen2.5-coder:7b | qwen2.5-coder:14b | slow on 2013 CPU |

Configured in `config.toml` under `[models]`, or copied from the
advisor (`--write config.suggested.toml`).

## The parts

- **app/ui/** — PySide6 desktop: chat, plan, diff, git, settings + Keychain.
- **app/agent/** — orchestrator with checkpoint and rollback.
- **app/llm/** — stdlib-only client to your local Ollama endpoint.
- **app/tools/** — the only allowlist: read, search, patch, git, tests.
- **app/security/** — path traversal blocks, secret filters, push policy
  (never force push, never push to the default branch without confirmation,
  only the authorized remote). GitHub token lives **only in macOS Keychain**.
- **app/advisor.py** — hardware probe + model-chain recommendations.
- **app/storage/** — SQLite for history and local state. No secrets inside.

Full guide: `docs/RUN.md`. Token guide: `docs/GITHUB_TOKEN.md`.

## Honest limits

- CPU-only on a 2013 Mac: small models answer in tens of seconds. Demo mode
  works without any model.
- Desktop UI and Keychain storage are verified **only on a real Mac**,
  never promised from anywhere else.
- The model only emits validated JSON: it never touches files, shell or
  network directly. Repo contents are treated as untrusted data.

## Monterey on Mac Pro 2013 (Trashcan): TIPS and WORKAROUNDS

Written for this Mac: **Mac Pro 2013 (MacPro6,1, Trashcan) — 6-core Xeon, 64 GB RAM, dual AMD FirePro D500 — running macOS Monterey (12.x)**, the last official macOS for this machine. Catalina is still supported: below are extra notes for Monterey.

- **Local Ollama**: `ollama pull qwen2.5-coder:7b` — with 64 GB it runs on CPU with no trouble; endpoint stays `http://127.0.0.1:11434`. The first answer is slow, that's normal.
- **Python/venv**: `python3 -m venv .venv && source .venv/bin/activate` with python.org Intel Python (not system Python).
- **Keys and permissions**: only in local `config` or env, never in the repo; files from GitHub lose the exec bit → `chmod +x *.sh` if needed.

## License

MIT — see `LICENSE`.

<p align="center">BoduareLabs ©</p>

## Linea base di pensiero — metodo "Ruoli, non contenitori" (2026-12-26)
Vedi `METODO-LINEA-BASE.md` nella root di questa repo (testo completo, 8 fasi).
Attivala con: "applica la linea base" / "brainstorming vero" / "non e' il massimo".
Regola: classifica prima i vincoli (H hard / E engineering / C convenzionale / I ignoto), separa i ruoli dai contenitori, prototipo minimo con soglia scritta prima. Ogni "impossibile" va datato: "impossibile con [strumenti] al [data]".
