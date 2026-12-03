[🇬🇧 English](README.md) · [🇮🇹 Italiano](README.it.md) · [🇪🇸 Español](README.es.md) · 🇫🇷 **Français** · [🇩🇪 Deutsch](README.de.md)

# MACODER — agent de programmation personnel pour Mac Intel

App de bureau privée, mono-utilisateur, pour tes dépôts. Elle travaille avec
**Ollama uniquement local**, propose un plan, montre le diff, exécute des
tests autorisés, commit et pousse vers GitHub sous des règles strictes.
Ni cloud, ni comptes, ni télémétrie.

![tester](docs/demo-fr.gif)

*Testeur de modèles compatibles (en premier) : détecte la machine et
recommande des chaînes planner → coder. Exécution réelle dans un sandbox
de test — sur ton Mac ils afficheront macOS 12.x et tes modèles.*

![screenshot tester](docs/screenshot-fr.png)

![la vraie app](docs/app-fr.gif)

*La vraie app de bureau : chat → plan → diff → test → commit → push.
Maquette simulée avec les vrais textes de l'interface — captures réelles
uniquement depuis un Mac.*

![screenshot app](docs/app-fr.png)

## Comment ça marche

Essaie-la (macOS Monterey Intel, venv Python 3.11) :

```
python3 tools/check_env.py
python3 tools/advise_config.py
python -m pytest -q
python -m app.main --demo
```

Flux : demande → analyse du dépôt → plan lisible (tu approuves) → proposition
de patch → diff → tests autorisés → commit sur branche `agent/...` → push
uniquement vers le remote autorisé → résumé.

## Chaînes de modèles

Le conseiller (`tools/advise_config.py`) détecte ton matériel réel et
recommande une chaîne planner → coder :

| chaîne | planner | coder | note |
|---|---|---|---|
| rapide | qwen2.5-coder:1.5b | qwen2.5-coder:3b | essais rapides |
| équilibrée | qwen2.5-coder:3b | qwen2.5-coder:7b | défaut recommandé |
| qualité | qwen2.5-coder:7b | qwen2.5-coder:14b | lent sur CPU 2013 |

Elles se configurent dans `config.toml` sous `[models]`, ou se copient
depuis le conseiller (`--write config.suggested.toml`).

## Les pièces

- **app/ui/** — bureau PySide6 : chat, plan, diff, git, réglages + Keychain.
- **app/agent/** — orchestrateur avec checkpoint et rollback.
- **app/llm/** — client stdlib uniquement vers ton Ollama local.
- **app/tools/** — la seule allowlist : lecture, recherche, patch, git, tests.
- **app/security/** — blocages path traversal, filtres de secrets, politique
  push (jamais de force push, jamais de push sur la branche par défaut sans
  confirmation, uniquement le remote autorisé). Le token GitHub vit
  **uniquement dans le Keychain macOS**.
- **app/advisor.py** — détecte le matériel et recommande les chaînes de modèles.
- **app/storage/** — SQLite pour l'historique et l'état. Aucun secret dedans.

Guide complet : `docs/RUN.md`. Guide du token : `docs/GITHUB_TOKEN.md`.

## Limites honnêtes

- CPU uniquement sur un Mac 2013 : les petits modèles répondent en dizaines
  de secondes. La démo fonctionne sans aucun modèle.
- UI de bureau et Keychain vérifiés **uniquement sur un vrai Mac**, jamais
  promis d'ailleurs.
- Le modèle n'émet que du JSON validé : il ne touche jamais fichiers, shell
  ou réseau directement. Les contenus du dépôt sont traités comme des données
  non fiables.

## Licence

MIT — voir `LICENSE`.

<p align="center">BoduareLabs ©</p>
