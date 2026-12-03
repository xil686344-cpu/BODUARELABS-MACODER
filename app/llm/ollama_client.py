"""Client Ollama: solo stdlib (urllib), solo endpoint locale configurato.

Nessuna dipendenza HTTP, nessuna chiamata cloud: l'URL resta quello in config.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from app.llm.errors import (BadResponse, ConnectionFailed, ContextFull,
                            ModelMissing, OllamaError, RequestTimeout)

_CONTEXT_HINTS = ("context", "too large", "too long", "maximum context",
                  "context length", "token limit")


def _get(url: str, timeout: int):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise OllamaError("HTTP %s su %s" % (exc.code, url))
    except urllib.error.URLError as exc:
        raise ConnectionFailed(url.rsplit("/api/", 1)[0])
    except TimeoutError:
        raise RequestTimeout(timeout)
    except (ValueError, UnicodeDecodeError) as exc:
        raise BadResponse("JSON non valido: %s" % exc)


def _post(url: str, payload: dict, timeout: int):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read().decode("utf-8", "replace")[:300]
        except Exception:
            detail = ""
        low = detail.lower()
        if any(h in low for h in _CONTEXT_HINTS):
            raise ContextFull()
        if exc.code == 404 and "model" in low:
            raise ModelMissing(payload.get("model", "?"), [])
        raise OllamaError("HTTP %s: %s" % (exc.code, detail))
    except urllib.error.URLError:
        raise ConnectionFailed(url.rsplit("/api/", 1)[0])
    except TimeoutError:
        raise RequestTimeout(timeout)
    except (ValueError, UnicodeDecodeError) as exc:
        raise BadResponse("JSON non valido: %s" % exc)


def list_models(endpoint: str, timeout: int = 10) -> list[str]:
    data = _get(endpoint.rstrip("/") + "/api/tags", timeout)
    models = data.get("models", [])
    if not isinstance(models, list):
        raise BadResponse("'models' non è una lista")
    return [m.get("name", "") for m in models if isinstance(m, dict)]


def check_model(endpoint: str, model: str, timeout: int = 10) -> tuple[bool, str]:
    names = list_models(endpoint, timeout)
    if model in names:
        return True, "modello '%s' installato" % model
    return False, str(ModelMissing(model, names))


def chat(endpoint: str, model: str, messages: list[dict], timeout: int = 300,
         options: dict | None = None) -> str:
    """Chat non-streaming. Ritorna il testo. Solleva errori tipizzati."""
    payload = {"model": model, "messages": messages, "stream": False}
    if options:
        payload["options"] = options
    data = _post(endpoint.rstrip("/") + "/api/chat", payload, timeout)
    try:
        text = data["message"]["content"]
    except (KeyError, TypeError):
        raise BadResponse("manca message.content")
    if not isinstance(text, str) or not text.strip():
        raise BadResponse("contenuto vuoto")
    return text
