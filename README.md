# Agente personale di programmazione — macOS Monterey Intel

App desktop privata, monoutente, per uso personale. Lavora sui tuoi repository
con Ollama **solo locale**, propone piani, mostra diff, esegue test autorizzati,
fa commit e push su GitHub secondo regole rigide. Niente cloud, niente account,
niente telemetria.

Target verificato sulla carta: **macOS Monterey 12.x Intel x86_64, CPU-only**.
Requisiti reali confermati dallo script `tools/check_env.py` (da eseguire sul Mac).

## Avvio rapido (sul Mac)

```bash
# 1. Python 3.11 da python.org (MAI toccare il Python di sistema), poi:
python3.11 -m venv .venv
source .venv/bin/activate

# 2. Ispezione ambiente (read-only, non installa nulla):
python tools/check_env.py

# 3. Dipendenze nel venv:
pip install -r requirements.txt

# 4. Test:
python -m pytest -q

# 5. Configurazione:
cp config.example.toml config.toml   # e compila repo_path, model, remote

# 6. Avvio:
python -m app.main            # oppure: python -m app.main --demo (senza Ollama)
```

Dettagli completi in `docs/RUN.md`. Token GitHub: `docs/GITHUB_TOKEN.md`.

## Struttura

```
app/            # ui/ agent/ llm/ tools/ security/ storage/ advisor.py
  # advisor.py = consulente: rileva il Mac e propone catene planner->coder
tools/          # check_env.py (read-only) + advise_config.py (consulente CLI)
tests/          # pytest: policy, segreti, patch, db, ollama, git, advisor
docs/           # PLAN.md, RUN.md, GITHUB_TOKEN.md
demo_repo/      # progetto esempio per la modalità demo (nessun modello richiesto)
config.example.toml
requirements.txt
```

## Regole di sicurezza (sintesi)

- Il modello emette solo JSON validato: mai shell, mai file fuori repo.
- Checkpoint prima di applicare, rollback che non tocca il tuo lavoro.
- Mai force push / reset --hard / storia riscritta; mai push su default branch
  senza conferma esplicita; push solo verso remote autorizzato.
- Token GitHub solo in Keychain macOS. Mai in file, log, prompt o chat.
