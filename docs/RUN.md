# RUN — avvio e distribuzione su macOS Monterey Intel

Tutto avviene nel tuo Mac, niente lascia la macchina salvo `git push`
esplicito verso il remote autorizzato.

## 1. Prerequisiti (verifica, non installazione cieca)

```bash
python3 tools/check_env.py
```

Deve dire: OS macOS 12.x, arch x86_64, Python >= 3.11, git presente.
Ollama assente? L'app parte comunque in **demo** (`--demo`).

## 2. Python 3.11 (solo se manca)

Scarica l'installer **macOS 64-bit universal2** di Python 3.11 da
python.org (funziona su Monterey Intel). Non toccare `/usr/bin/python3`
di sistema: l'app usa sempre il venv.

## 3. Ambiente virtuale + dipendenze

```bash
cd /percorso/di/local-agent
python3.11 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
python -m pytest -q        # deve essere tutto verde
```

Nota PySide6: `requirements.txt` fissa **6.5.3** (Qt 6.5 LTS, dichiara
supporto macOS 11+). Se una futura versione alzasse il minimo a macOS 13+,
resta su 6.5.x: verifica con `check_env.py` dopo ogni upgrade.

## 4. Ollama (solo CPU su questo Mac)

1. Installa Ollama per macOS dal sito ufficiale (richiede macOS 11+, ok su 12).
2. `ollama pull qwen2.5-coder:3b` (compromesso velocità/qualità su 6-core;
   per risposte più rapide prova `:1.5b`, per qualità `:7b` con più attesa).
3. `ollama list` deve mostrare il modello scelto in `config.toml`.

Prestazioni oneste: su CPU Intel 2013 un modello 3b risponde in decine di
secondi per task piccoli. La demo resta disponibile per provare la UI.

## 4b. Consulente configurazione (catene di modelli)

Prima di tirare a indovinare i modelli, rileva cosa può reggere il tuo Mac:

```bash
source .venv/bin/activate
python tools/advise_config.py                  # report: hardware, catene, pull
python tools/advise_config.py --benchmark       # + tok/s reali (solo installati)
python tools/advise_config.py --write config.suggested.toml
```

Il report propone 3 catene planner→coder (veloce / equilibrata / qualità),
dice cosa scaricare (`ollama pull …`) e genera una config pronta da rivedere.
Stesso report disponibile nella UI: Impostazioni > "Analizza Mac e consiglia
catena" (con pulsante "Copia config suggerita").

## 5. Configurazione

```bash
cp config.example.toml config.toml
cp gitignore.txt .gitignore   # il workspace non accetta nomi che iniziano col punto
# compila: repo path, model, authorized_remote (https o ssh, senza token)
```

## 6. Avvio

```bash
source .venv/bin/activate
python -m app.main            # normale
python -m app.main --demo     # senza Ollama
```

Dati locali in `~/.local-agent/` (DB SQLite + copia demo). Niente in cloud.

## 7. App `.app` macOS (solo dopo verifica)

Non prometto compatibilità né notarizzazione finché non verificate.
Strada documentata, da provare sul tuo Mac:

```bash
pip install pyinstaller
pyinstaller --windowed --name "AgenteLocale" app/main.py
```

Poi: test dell'`.app` su Monterey, firma con certificato Apple personale
(`codesign`), e solo se serve distribuirla: notarizzazione (`notarytool`).
Senza firma, Gatekeeper bloccherà l'avvio su altri Mac: è normale, aprila
da Finder con tasto destro > Apri la prima volta.
