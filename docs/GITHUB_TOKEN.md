# GITHUB_TOKEN — fine-grained PAT con permessi minimi

Il token vive **solo nel Keychain macOS** (campo Impostazioni > Token GitHub).
Mai in chat, terminale registrato, file, log o prompt. Se lo incolli altrove
per sbaglio, revocalo subito.

## Creazione (github.com, 5 minuti)

1. Avatar > **Settings** > **Developer settings** > **Personal access tokens**
   > **Fine-grained tokens** > **Generate new token**.
2. **Resource owner**: il tuo account. **Expiration**: la più breve che ti
   serve (es. 7–30 giorni; puoi revocarlo quando vuoi).
3. **Repository access** > **Only select repositories** > scegli SOLO il repo
   autorizzato (es. il tuo repo di lavoro).
4. **Permissions** > **Repository permissions**:
   - **Contents: Read and write** (serve per il push);
   - **Metadata: Read only** (impostato in automatico, richiesto dall'API).
   - Tutto il resto: **No access**.
5. **Generate token** > copialo subito (non sarà più mostrato).

## Uso nell'app

Impostazioni > incolla nel campo Token > **Salva nel Keychain** >
**Verifica** (chiama `GET /user`, mostra solo lo username) >
**Cancella** quando non serve più.

## Regole operative dell'app (già codificate)

- Niente token nell'URL remote (`git remote -v` deve restare pulito).
- Push solo se il remote normalizzato == quello autorizzato in config.
- Mai force push / reset --hard; mai push su default branch senza conferma.
- Repo pubblica? La UI ti ricorda che il push sarà visibile a tutti.
