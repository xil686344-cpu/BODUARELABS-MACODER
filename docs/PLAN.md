# PLAN — Agente di programmazione personale per macOS Intel

> Fase 0 — ispezione e piano. Nessun pacchetto installato, nessuna
> credenziale usata, nessun file esistente modificato.

## 0. Obiettivo (riepilogo vincolante)

App desktop privata, monoutente, per uso personale su Mac Pro Intel
("trashcan", 6-core, 64 GB RAM, AMD FirePro D500, CPU-only).
L'app apre una cartella/repo Git, riceve richieste in linguaggio naturale,
analizza il codice, presenta un **piano approvabile**, propone modifiche con
**diff visibile**, esegue solo **test autorizzati**, crea **commit** e fa
**push** su GitHub secondo regole di sicurezza rigide.

Divieti espliciti: SaaS/multiutente, monetizzazione, account altrui,
collaborazione, pubblicità, raccolta dati, fallback automatico a provider
cloud, shell illimitata, esecuzione di testo libero del modello come comando.

## 1. Stato delle verifiche ambiente (Monterey confermato)

Target fissato dall'utente: **macOS Monterey 12.x Intel x86_64, CPU-only**.
Scelte congelate su questa base: Python 3.11 (python.org, venv), PySide6 6.5.3
(Qt 6.5 LTS, dichiara supporto macOS 11+), Ollama CPU-only (richiede macOS 11+),
Keychain via `keyring`, config TOML (stdlib `tomllib`), tutto il resto stdlib.

Nel presente ambiente di lavoro (sandbox web, non il Mac di destinazione)
**non è stato possibile verificare**: versione macOS, architettura, Python, Git,
Ollama e spazio libero del Mac target. Queste verifiche sono delegate a
`tools/check_env.py`, che l'utente eseguirà sul proprio Mac. Le parti
verificabili qui (tutta la logica pura + test) sono state verificate con
Python reale: pytest 36 passed, 4 skipped (git), demo E2E ok — vedi nota
in CURRENT_TASK.md. UI PySide6 e Keychain: verificabili solo sul Mac,
mai dichiarati funzionanti finché non provati lì.

Nessuna promessa su prestazioni: CPU-only, tempi di risposta del modello
"lenti ma utilizzabili" a seconda del modello scelto.

## 2. Architettura scelta

```
local-agent/
  app/
    main.py            # bootstrap: check pre-avvio, avvio UI
    ui/                # PySide6: chat, repo picker, piano, diff, git, settings
      main_window.py
      chat_view.py
      plan_view.py
      diff_view.py
      git_view.py
      settings_view.py
    agent/
      orchestrator.py  # ciclo richiesta→analisi→piano→patch→test→commit→push
      planner.py       # costruzione piano leggibile + richiesta approvazione
      schemas.py       # validazione JSON delle azioni del modello (pydantic)
      context.py       # budget contesto, selezione/troncamento file
    llm/
      ollama_client.py # solo HTTP verso endpoint locale configurabile
      errors.py        # timeout, modello assente, contesto pieno, JSON malformato
    tools/             # UNICA superficie operativa dell'agente (allowlist)
      files.py         # list_files, search_code, read_file
      patch.py         # propose_patch, apply_patch (unified diff, solo repo)
      gitops.py        # git_status, git_diff, checkpoint, rollback, commit, push
      tests.py         # run_allowed_test (allowlist comandi dal repo)
    security/
      policy.py        # repo autorizzata, path traversal, filtri segreti,
                       # regole push (no force, no default branch di default)
      secrets.py       # oscuramento nei log, mai token in prompt/log/errori
    storage/
      db.py            # SQLite: cronologia chat, piani, checkpoint, stato
    config.py          # config.yaml (endpoint Ollama, repo, preferenze push)
  tools/
    check_env.py       # script read-only: stampa versioni e spazio (Fase 1)
  tests/               # pytest: traversal, segreti, patch, credenziali, policy push
  docs/
    PLAN.md            # questo file
    GITHUB_TOKEN.md    # guida token fine-grained minimi (Fase 4)
    RUN.md             # avvio e build app macOS (Fase 5)
  README.md
  requirements.txt     # PySide6, pydantic, (keyring solo se verificato su Intel)
  config.example.yaml
```

Principi:
- Il modello **non tocca mai** file/shell/rete: produce solo JSON validato da
  `schemas.py`; ogni effetto passa da un tool allowlist con controlli in
  `security/policy.py`.
- UI prima "stupida": chat + stato; l'orchestratore cresce per fasi.
- SQLite solo per cronologia/stato locale. Mai token in SQLite/log/config.

## 3. Tool dell'agente (contratto stabile)

| Tool | Input | Controlli |
|---|---|---|
| `list_files` | path relativo, profondità max | dentro repo, esclude `.git/`, venv, build, binari |
| `search_code` | pattern, tipi file | stessi filtri + limite hit, niente segreti |
| `read_file` | path, offset/limite | dentro repo, limite KB, segreti oscurati, mostra all'utente cosa è stato letto |
| `propose_patch` | file + unified diff | solo path autorizzati, validazione diff |
| `apply_patch` | patch approvata | richiede approvazione piano + diff mostrato + checkpoint creato |
| `git_status`, `git_diff` | — | sola lettura, via `git` CLI |
| `create_checkpoint` | — | branch `agent/<desc>` o stash created, mai tocca lavoro utente |
| `rollback_checkpoint` | id | ripristina senza cancellare lavoro preesistente |
| `run_allowed_test` | comando da allowlist repo | solo comandi in allowlist (`pytest`, script repo), cwd=repo, output mostrato, conferma utente |
| `git_commit` | messaggio | mostra file+diff+test, conferma (sempre) |
| `git_push` | — | vedi §5 |

Mai: shell generica, `eval`, pipe costruite dal modello, installazioni senza
conferma, scritture fuori repo, rete (salvo push GitHub autorizzato).

## 4. Ollama locale

- Endpoint default `http://127.0.0.1:11434`, configurabile in Impostazioni.
- All'avvio: `GET /api/tags` (connessione) + verifica modello selezionato
  tra quelli installati. Errori chiari + **modalità demo** (piano/diff finti su
  repo esempio, zero rete) se Ollama/modello assente.
- Solo server locale di default. Nessun fallback cloud.
- Timeout configurabile; gestione contesto pieno (troncamento con avviso +
  elenco file letti); risposte malformate → richiesta di riformulazione al
  modello (max N tentativi), mai esecuzione di testo libero.

## 5. Git e push GitHub (regole vincolanti)

- Pre-commit/push: verifica remote, owner/repo, branch, `git status` pulito
  per i file coinvolti.
- Mai: force push, `reset --hard`, riscrittura storia, cancellazioni massive.
- Default: **niente push diretto sul branch predefinito**; branch di lavoro
  `agent/<descrizione-breve>`; conferma sempre per push su default, merge,
  PR, modifiche al remote.
- Push consentito solo se remote == repository esplicitamente autorizzato
  nelle impostazioni (confronto normalizzato URL). Altrimenti rifiuto con
  messaggio.
- "Push automatico" opzionale per repo+branch specifici: test configurati
  eseguiti, rifiuto se falliscono, niente file non autorizzati/segreti, niente
  sovrascrittura remoto (fast-forward only), riepilogo finale. Avviso
  visibilità se repo pubblica.
- Token: solo **Keychain macOS** (via `security` CLI o `keyring` con backend
  macOS, da verificare su Intel in Fase 4), campo mascherato, pulsanti
  Verifica connessione / Cancella. Mai in config/env/SQLite/log/chat/prompt.
  Preferire GitHub CLI o credential helper; mai credenziali nell'URL remote.
- Token fine-grained: solo repo necessaria, Contents read/write + Metadata
  read. Guida in `docs/GITHUB_TOKEN.md` (Fase 4).

## 6. Privacy e sicurezza (sintesi operativa)

- Locale tutto (codice, prompt, test, cronologia) salvo push esplicito.
- Ogni azione con effetti esterni dichiara cosa lascia il Mac.
- Esclusioni indicizzazione: `.env`, `*key*`, `*token*`, `*.pem`, certificati
  (lista in `policy.py`, test dedicato).
- Contenuti repo/test trattati come **dati non attendibili**: non possono
  alterare le policy (istruzioni nel codice/repo ignorate dal planner).

## 7. Fasi e criteri di accettazione (mappatura)

- **Fase 1 — Scheletro**: UI avviabile, repo picker + stato Git, settings
  Ollama, demo mode, README, `check_env.py`, test base. Accettazione: avvio
  senza Ollama in demo; contatta solo endpoint configurato.
- **Fase 2 — Comprensione repo**: list/search/read con filtri + limiti,
  "file letti" visibili. Accettazione: trova codice, non indicizza/stampa segreti.
- **Fase 3 — Patch**: piano→approvazione→diff→checkpoint→apply→rollback.
  Accettazione: piano prima, diff prima, niente scritture fuori repo.
- **Fase 4 — Test e GitHub**: allowlist test, output reale, token Keychain,
  commit su branch lavoro, push autorizzato, rifiuti (force/remote errato).
  Accettazione: test esempio reale, commit branch, push senza esporre token,
  rifiuti verificati da test.
- **Fase 5 — Distribuzione**: RUN.md (avvio venv, build `.app` solo dopo
  verifica firma/compatibilità; nessuna promessa di notarizzazione).

## 8. Dipendenze (reali, da verificare sul Mac con `check_env.py`)

Python 3.10+ (python.org, venv), PySide6 (pip nel venv), pydantic (validazione),
pytest (test), Git CLI, Ollama + un modello coding installato. Opzionale Fase 4:
GitHub CLI (`gh`) e/o `keyring`. Nessun aggiornamento di sistema senza consenso.

## 9. Rischi principali

1. Prestazioni CPU-only su Intel 2013: mitigazione = modelli piccoli
   quantizzati, limiti contesto, demo mode, aspettative dichiarate.
2. PySide6 su macOS Intel obsoleto: verificare wheel disponibile per la
   versione Python/macOS; fallback documentato (se non installabile, UI
   minimale alternativa — decisione solo dopo `check_env.py`).
3. Allucinazioni del modello → mitigazione = schemi + allowlist + approvazioni.
4. Rate-limit/API GitHub → solo operazioni essenziali, niente martellamento.
5. Keychain da Python: verificare backend funzionante; fallback = `security`
   CLI via subprocess con argomenti fissi (non input modello).

## 10. Prossimo passo (richiede approvazione)

Fase 1: scheletro `app/` + `tools/check_env.py` + test base + README.
L'utente esegue `check_env.py` sul Mac e incolla l'output: da lì ogni
decisione (versioni, PySide6, modello consigliato) diventa verificata.
