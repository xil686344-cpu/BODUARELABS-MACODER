[🇬🇧 English](README.md) · 🇮🇹 **Italiano** · [🇪🇸 Español](README.es.md) · [🇫🇷 Français](README.fr.md) · [🇩🇪 Deutsch](README.de.md)

# MACODER — agente personale di programmazione per Mac Intel

App desktop privata, monoutente, per i tuoi repository. Lavora con
**Ollama solo locale**, propone un piano, mostra il diff, esegue test
autorizzati, committa e pusha su GitHub secondo regole rigide.
Niente cloud, niente account, niente telemetria.

![tester](docs/demo-it.gif)

*Tester modelli compatibili (per primo): rileva la macchina e consiglia
catene planner → coder. Esecuzione reale degli strumenti inclusi in una
sandbox di prova — sul tuo Mac riporteranno macOS 12.x e i tuoi modelli.*

![screenshot tester](docs/screenshot-it.png)

![l'app vera](docs/app-it.gif)

*L'app desktop vera: chat → piano → diff → test → commit → push.
Anteprima simulata dai testi reali dell'interfaccia — screenshot veri
solo dal Mac.*

![screenshot app](docs/app-it.png)

## Come funziona

Provala (macOS Monterey Intel, venv Python 3.11):

```
python3 tools/check_env.py
python3 tools/advise_config.py
python -m pytest -q
python -m app.main --demo
```

Flusso: richiesta → analisi repo → piano leggibile (approvi tu) → proposta
patch → diff → test autorizzati → commit su branch `agent/...` → push solo
verso il remote autorizzato → riepilogo.

## Catene di modelli

Il consulente (`tools/advise_config.py`) rileva il tuo hardware reale e
consiglia una catena planner → coder:

| catena | planner | coder | nota |
|---|---|---|---|
| veloce | qwen2.5-coder:1.5b | qwen2.5-coder:3b | prove rapide |
| equilibrata | qwen2.5-coder:3b | qwen2.5-coder:7b | default consigliato |
| qualità | qwen2.5-coder:7b | qwen2.5-coder:14b | lento su CPU 2013 |

Si configurano in `config.toml` sotto `[models]`, o si copiano dal
consulente (`--write config.suggested.toml`).

## I pezzi

- **app/ui/** — desktop PySide6: chat, piano, diff, git, impostazioni + Keychain.
- **app/agent/** — orchestratore con checkpoint e rollback.
- **app/llm/** — client solo-stdlib verso il tuo Ollama locale.
- **app/tools/** — l'unica allowlist: lettura, ricerca, patch, git, test.
- **app/security/** — blocchi path traversal, filtri segreti, policy push
  (mai force push, mai push sul default branch senza conferma, solo remote
  autorizzato). Il token GitHub vive **solo nel Keychain macOS**.
- **app/advisor.py** — rileva l'hardware e consiglia le catene di modelli.
- **app/storage/** — SQLite per cronologia e stato. Niente segreti dentro.

Guida completa: `docs/RUN.md`. Guida token: `docs/GITHUB_TOKEN.md`.

## Limiti onesti

- Solo CPU su Mac 2013: i modelli piccoli rispondono in decine di secondi.
  La demo funziona senza alcun modello.
- UI desktop e Keychain verificati **solo su Mac reale**, mai promessi altrove.
- Il modello emette solo JSON validato: non tocca mai file, shell o rete
  direttamente. I contenuti del repo sono trattati come dati non fidati.

## Monterey su Mac Pro 2013 (Trashcan): TIPS e WORKAROUND

Pensato per questo Mac: **Mac Pro 2013 (MacPro6,1, Trashcan) — Xeon 6-core, 64 GB di RAM, doppia AMD FirePro D500 — con macOS Monterey (12.x)**, l'ultimo macOS ufficiale per questa macchina. Catalina resta supportata: sotto trovi note aggiuntive per Monterey.

- **Ollama in locale**: `ollama pull qwen2.5-coder:7b` — con 64 GB gira in CPU senza problemi; l'endpoint resta `http://127.0.0.1:11434`. La prima risposta è lenta, è normale.
- **Python/venv**: `python3 -m venv .venv && source .venv/bin/activate` con Python python.org Intel (non quello di sistema).
- **Chiavi e permessi**: solo in `config` locale o env, mai nel repo; i file da GitHub perdono l'exec bit → `chmod +x *.sh` se serve.

## Licenza

MIT — vedi `LICENSE`.

<p align="center">BoduareLabs ©</p>
