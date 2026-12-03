[🇬🇧 English](README.md) · [🇮🇹 Italiano](README.it.md) · [🇪🇸 Español](README.es.md) · [🇫🇷 Français](README.fr.md) · 🇩🇪 **Deutsch**

# MACODER — persönlicher Programmier-Assistent für Intel-Macs

Private Desktop-App für einen einzigen Benutzer, für deine Repositories.
Arbeitet mit **ausschließlich lokalem Ollama**, schlägt einen Plan vor,
zeigt den Diff, führt freigegebene Tests aus, committet und pusht zu GitHub
unter strengen Regeln. Keine Cloud, keine Konten, keine Telemetrie.

![tester](docs/demo-de.gif)

*Kompatibilitäts-Tester (zuerst): erkennt die Maschine und empfiehlt
Planner → Coder-Ketten. Echte Ausführung in einer Test-Sandbox — auf deinem
Mac meldet sie macOS 12.x und deine Modelle.*

![screenshot tester](docs/screenshot-de.png)

![die echte App](docs/app-de.gif)

*Die echte Desktop-App: Chat → Plan → Diff → Test → Commit → Push.
Simuliertes Mockup mit den echten Interface-Texten — echte Screenshots
nur von einem Mac.*

![screenshot app](docs/app-de.png)

## So funktioniert's

Ausprobieren (macOS Monterey Intel, Python-3.11-venv):

```
python3 tools/check_env.py
python3 tools/advise_config.py
python -m pytest -q
python -m app.main --demo
```

Ablauf: Anfrage → Repo-Analyse → lesbarer Plan (du stimmst zu) → Patch-
Vorschlag → Diff → freigegebene Tests → Commit auf `agent/...`-Branch → Push
nur an das freigegebene Remote → Zusammenfassung.

## Modellketten

Der Berater (`tools/advise_config.py`) erkennt deine echte Hardware und
empfiehlt eine Planner → Coder-Kette:

| Kette | Planner | Coder | Hinweis |
|---|---|---|---|
| schnell | qwen2.5-coder:1.5b | qwen2.5-coder:3b | schnelle Versuche |
| ausgewogen | qwen2.5-coder:3b | qwen2.5-coder:7b | empfohlene Standardwahl |
| Qualität | qwen2.5-coder:7b | qwen2.5-coder:14b | langsam auf CPU von 2013 |

Konfiguriert in `config.toml` unter `[models]`, oder vom Berater kopiert
(`--write config.suggested.toml`).

## Die Bausteine

- **app/ui/** — PySide6-Desktop: Chat, Plan, Diff, Git, Einstellungen + Keychain.
- **app/agent/** — Orchestrator mit Checkpoint und Rollback.
- **app/llm/** — reiner Stdlib-Client zu deinem lokalen Ollama.
- **app/tools/** — die einzige Allowlist: Lesen, Suchen, Patch, Git, Tests.
- **app/security/** — Path-Traversal-Sperren, Secret-Filter, Push-Policy
  (nie Force-Push, nie Push auf den Default-Branch ohne Bestätigung, nur das
  freigegebene Remote). Der GitHub-Token lebt **nur in der macOS-Keychain**.
- **app/advisor.py** — erkennt die Hardware und empfiehlt Modellketten.
- **app/storage/** — SQLite für Verlauf und Zustand. Keine Secrets darin.

Anleitung: `docs/RUN.md`. Token-Anleitung: `docs/GITHUB_TOKEN.md`.

## Ehrliche Grenzen

- Nur CPU auf einem Mac von 2013: Kleine Modelle antworten in zig Sekunden.
  Der Demo-Modus läuft ganz ohne Modell.
- Desktop-UI und Keychain sind **nur auf einem echten Mac** verifiziert,
  von nirgendwo sonst versprochen.
- Das Modell gibt nur validiertes JSON aus: Es berührt nie direkt Dateien,
  Shell oder Netzwerk. Repo-Inhalte gelten als nicht vertrauenswürdige Daten.

## Lizenz

MIT — siehe `LICENSE`.

<p align="center">BoduareLabs ©</p>
