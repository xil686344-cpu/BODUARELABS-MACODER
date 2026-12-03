[🇬🇧 English](README.md) · [🇮🇹 Italiano](README.it.md) · 🇪🇸 **Español** · [🇫🇷 Français](README.fr.md) · [🇩🇪 Deutsch](README.de.md)

# MACODER — agente personal de programación para Mac Intel

App de escritorio privada, de un solo usuario, para tus repositorios.
Trabaja con **Ollama solo local**, propone un plan, muestra el diff, ejecuta
pruebas autorizadas, hace commit y push a GitHub bajo reglas estrictas.
Sin nube, sin cuentas, sin telemetría.

![tester](docs/demo-es.gif)

*Tester de modelos compatibles (primero): detecta la máquina y recomienda
cadenas planner → coder. Ejecución real en un sandbox de prueba — en tu Mac
mostrarán macOS 12.x y tus modelos.*

![screenshot tester](docs/screenshot-es.png)

![la app real](docs/app-es.gif)

*La app de escritorio real: chat → plan → diff → test → commit → push.
Maqueta simulada con los textos reales de la interfaz — capturas reales
solo desde un Mac.*

![screenshot app](docs/app-es.png)

## Cómo funciona

Pruébala (macOS Monterey Intel, venv Python 3.11):

```
python3 tools/check_env.py
python3 tools/advise_config.py
python -m pytest -q
python -m app.main --demo
```

Flujo: petición → análisis del repo → plan legible (tú apruebas) → propuesta
de parche → diff → pruebas autorizadas → commit en rama `agent/...` → push
solo al remoto autorizado → resumen.

## Cadenas de modelos

El asesor (`tools/advise_config.py`) detecta tu hardware real y recomienda
una cadena planner → coder:

| cadena | planner | coder | nota |
|---|---|---|---|
| rápida | qwen2.5-coder:1.5b | qwen2.5-coder:3b | pruebas rápidas |
| equilibrada | qwen2.5-coder:3b | qwen2.5-coder:7b | valor recomendado |
| calidad | qwen2.5-coder:7b | qwen2.5-coder:14b | lento en CPU 2013 |

Se configuran en `config.toml` bajo `[models]`, o se copian del asesor
(`--write config.suggested.toml`).

## Las piezas

- **app/ui/** — escritorio PySide6: chat, plan, diff, git, ajustes + Keychain.
- **app/agent/** — orquestador con checkpoint y rollback.
- **app/llm/** — cliente solo-stdlib hacia tu Ollama local.
- **app/tools/** — la única allowlist: lectura, búsqueda, parche, git, pruebas.
- **app/security/** — bloqueos path traversal, filtros de secretos, política
  push (jamás force push, jamás push a la rama por defecto sin confirmación,
  solo remoto autorizado). El token de GitHub vive **solo en el Keychain macOS**.
- **app/advisor.py** — detecta el hardware y recomienda cadenas de modelos.
- **app/storage/** — SQLite para historial y estado. Nada de secretos dentro.

Guía completa: `docs/RUN.md`. Guía del token: `docs/GITHUB_TOKEN.md`.

## Límites honestos

- Solo CPU en un Mac 2013: los modelos pequeños responden en decenas de
  segundos. La demo funciona sin ningún modelo.
- UI de escritorio y Keychain verificados **solo en un Mac real**, jamás
  prometidos desde otro lugar.
- El modelo solo emite JSON validado: nunca toca archivos, shell o red
  directamente. Los contenidos del repo se tratan como datos no confiables.

## Monterey en Mac Pro 2013 (Trashcan): TIPS y SOLUCIONES

Pensado para este Mac: **Mac Pro 2013 (MacPro6,1, Trashcan) — Xeon de 6 núcleos, 64 GB de RAM, doble AMD FirePro D500 — con macOS Monterey (12.x)**, el último macOS oficial para esta máquina. Catalina sigue siendo compatible: abajo hay notas adicionales para Monterey.

- **Ollama local**: `ollama pull qwen2.5-coder:7b` — con 64 GB corre en CPU sin problemas; el endpoint sigue `http://127.0.0.1:11434`. La primera respuesta es lenta, es normal.
- **Python/venv**: `python3 -m venv .venv && source .venv/bin/activate` con Python Intel de python.org (no el del sistema).
- **Claves y permisos**: solo en `config` local o env, nunca en el repo; los archivos de GitHub pierden el bit de ejecución → `chmod +x *.sh` si hace falta.

## Licencia

MIT — ver `LICENSE`.

<p align="center">BoduareLabs ©</p>
