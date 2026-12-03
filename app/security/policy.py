"""Policy di sicurezza: confini del repository e regole push.

Tutto il codice operativo (tools, agente, UI) deve passare da qui prima di
scrivere file, eseguire test, committare o pushare.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath


class PathTraversalError(ValueError):
    pass


class PushRefusedError(ValueError):
    pass


@dataclass
class PushPolicy:
    authorized_remote: str = ""          # normalizzato, vuoto = push disabilitato
    auto_push_branches: list = field(default_factory=list)  # "host/owner/repo:branch"
    default_branch: str = "main"


def resolve_inside(root: Path, rel: str) -> Path:
    """Risolve `rel` dentro `root`. Solleva PathTraversalError se scappa fuori.

    Rifiuta: percorsi assoluti, drive Windows, `..` che esce, NUL byte.
    """
    if "\x00" in rel:
        raise PathTraversalError("percorso con NUL byte")
    p = rel.replace("\\", "/").strip()
    if not p or p.startswith("/") or (len(p) > 1 and p[1] == ":"):
        raise PathTraversalError("percorso assoluto non consentito: %r" % rel)
    pure = PurePosixPath(p)
    if ".." in pure.parts:
        # Ricostruisci e verifica che resti dentro (niente .. residui).
        stack: list[str] = []
        for part in pure.parts:
            if part in (".", ""):
                continue
            if part == "..":
                if not stack:
                    raise PathTraversalError("path traversal: %r" % rel)
                stack.pop()
            else:
                stack.append(part)
        p = "/".join(stack)
    target = (root / p).resolve() if p else root.resolve()
    root_r = root.resolve()
    if target != root_r and root_r not in target.parents:
        raise PathTraversalError("fuori dal repository: %r" % rel)
    return target


def normalize_remote(url: str) -> str | None:
    """Normalizza un remote GitHub in `host/owner/repo`, o None se non valido.

    RIFIUTA URL con credenziali incollate (utente:password@) — mai token nel remote.
    """
    u = (url or "").strip()
    if not u:
        return None
    host_path = None
    if "://" in u:
        # https://, http://, ssh://... — userinfo consentita SOLO senza password
        # (es. git@ in ssh://git@host/...). user:password = credenziali -> rifiuto.
        rest = u.split("://", 1)[1]
        head = rest.split("/", 1)[0]
        if "@" in head:
            if ":" in head.split("@")[0]:
                return None
            rest = rest.split("@", 1)[1]
        host_path = rest
    elif ":" in u and "@" in u.split(":")[0]:
        # forma scp: git@github.com:owner/repo(.git)
        user_host, _, path = u.partition(":")
        if ":" in user_host.split("@")[0]:
            return None
        host = user_host.split("@")[-1]
        host_path = host + "/" + path
    else:
        return None
    host_path = host_path.rstrip("/")
    if host_path.endswith(".git"):
        host_path = host_path[: -len(".git")]
    parts = [x for x in host_path.split("/") if x]
    if len(parts) != 3 or any(not x or x in (".", "..") for x in parts):
        return None
    host, owner, repo = parts
    if "." not in host:
        return None
    return "%s/%s/%s" % (host.lower(), owner, repo)


def check_push(policy: PushPolicy, remote_url: str, branch: str,
               confirm_default: bool = False) -> tuple[bool, str]:
    """Decide se il push è consentito. Mai eccezioni silenziose: motivo chiaro."""
    if not policy.authorized_remote:
        return False, "nessun remote autorizzato configurato (push disabilitato)"
    want = normalize_remote(remote_url)
    if want is None:
        return False, "remote non riconosciuto o con credenziali incollate: rifiutato"
    if want != policy.authorized_remote:
        return False, "remote %s != autorizzato %s" % (want, policy.authorized_remote)
    if not branch or branch.startswith("-") or ".." in branch:
        return False, "branch non valido: %r" % branch
    if branch == policy.default_branch and not confirm_default:
        return False, ("push su branch predefinito '%s': serve conferma esplicita" % branch)
    return True, "ok"


def is_auto_push(policy: PushPolicy, remote_url: str, branch: str) -> bool:
    want = normalize_remote(remote_url)
    if want is None:
        return False
    return ("%s:%s" % (want, branch)) in policy.auto_push_branches
