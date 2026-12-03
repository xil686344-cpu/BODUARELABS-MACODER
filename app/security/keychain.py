"""Token GitHub: SOLO Keychain macOS via `keyring` (API native, mai CLI).

Il token non transita mai su riga comando, file, log o prompt.
"""
from __future__ import annotations

import json
import urllib.request

SERVICE = "local-agent-github"
ACCOUNT = "github-personal-token"
_API_USER = "https://api.github.com/user"


def available() -> tuple[bool, str]:
    try:
        import keyring  # import pigro: l'app resta avviabile senza
        keyring.get_keyring()
        return True, "keyring ok (%s)" % type(keyring.get_keyring()).__name__
    except Exception as exc:
        return False, "keyring non disponibile: %s" % exc


def save_token(token: str) -> None:
    if not token or not token.strip():
        raise ValueError("token vuoto")
    import keyring
    keyring.set_password(SERVICE, ACCOUNT, token.strip())


def load_token() -> str | None:
    import keyring
    try:
        return keyring.get_password(SERVICE, ACCOUNT)
    except Exception:
        return None


def delete_token() -> bool:
    import keyring
    try:
        keyring.delete_password(SERVICE, ACCOUNT)
        return True
    except Exception:
        return False


def verify_token(token: str, timeout: int = 15) -> tuple[bool, str]:
    """GET /user con Bearer. Ritorna (ok, login|motivo). Il token non appare mai."""
    req = urllib.request.Request(
        _API_USER,
        headers={"Authorization": "Bearer " + token,
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "local-agent-monterey"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        login = data.get("login", "?")
        return True, "token valido (utente: %s)" % login
    except Exception as exc:
        # Mai includere il token: solo classe errore + dettaglio server.
        return False, "verifica fallita: %s: %s" % (type(exc).__name__, _safe_detail(exc))


def _safe_detail(exc: Exception) -> str:
    try:
        if hasattr(exc, "read"):
            body = exc.read().decode("utf-8", "replace")[:200]  # type: ignore
            return "HTTP %s %s" % (getattr(exc, "code", "?"), body)
    except Exception:
        pass
    return "connessione non riuscita"
