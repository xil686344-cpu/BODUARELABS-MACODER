"""Filtri segreti: nomi file vietati, pattern, oscuramento.

Tutto ciò che è segreto non deve MAI finire in: indice, prompt a Ollama,
log, errori mostrati, messaggi di commit.
"""
import re

# Nomi (minuscoli) che marcano un file come segreto: mai indicizzare/leggere.
SECRET_NAMES = {
    ".env", ".env.local", ".env.production", ".env.development",
    "id_rsa", "id_ed25519", ".pem", ".key", ".p12", ".pfx",
    "credentials.json", "secrets.yaml", "secrets.yml", "secrets.json",
    ".netrc", "_netrc", "keychain",
}
SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".kdbx")
SECRET_DIR_PARTS = {".git", "keychains"}  # mai indicizzare il contenuto

_PATTERNS = [
    r"ghp_[A-Za-z0-9]{20,}",          # GitHub classic PAT
    r"github_pat_[A-Za-z0-9_]{20,}",  # GitHub fine-grained PAT
    r"gho_[A-Za-z0-9]{20,}",
    r"AKIA[0-9A-Z]{16}",              # AWS key id
    r"sk-[A-Za-z0-9]{20,}",           # stile OpenAI
    r"xox[bap]-[A-Za-z0-9-]{10,}",    # Slack
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"]{4,}['\"]",
]
_SECRET_RE = re.compile("|".join(_PATTERNS), re.IGNORECASE)
REDACTED = "***REDACTED***"


def is_secret_path(relpath: str) -> bool:
    """True se il percorso (relativo, stile posix) è un file segreto."""
    low = relpath.replace("\\", "/").lower()
    parts = low.split("/")
    if any(p in SECRET_DIR_PARTS for p in parts):
        return True
    name = parts[-1]
    if name in SECRET_NAMES or name.startswith(".env"):
        return True
    return any(name.endswith(s) for s in SECRET_SUFFIXES)


def redact_text(text: str) -> str:
    """Oscura i segreti. Usare su OGNI testo che va in log/errori/prompt."""
    return _SECRET_RE.sub(REDACTED, text)


def contains_secret(text: str) -> bool:
    return _SECRET_RE.search(text) is not None
