"""Consulente configurazione: cosa può reggere QUESTO Mac? Quali modelli concatenare?

Solo stdlib, sola lettura (salvo --write esplicito). Rileva hardware reale,
confronta con un catalogo onesto di modelli coding (pesi GGUF Q4 approssimati,
finestre di contesto dichiarate dai vendor) e propone 3 catene planner->coder.
Le velocità su CPU sono STIME esplicite: misurale con --benchmark (locale,
solo modelli già installati, con il tuo consenso).
"""
from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
import urllib.request
from dataclasses import dataclass

RESERVE_GB = 8.0  # OS + app + margine: mai promettere tutta la RAM ai modelli


@dataclass(frozen=True)
class ModelSpec:
    key: str
    gb: float      # peso Q4 approssimato su disco / in RAM
    ctx: int       # finestra contesto (token)
    blurb: str


CATALOG: dict[str, ModelSpec] = {
    "qwen2.5-coder:1.5b": ModelSpec("qwen2.5-coder:1.5b", 1.0, 32768,
        "velocissimo su CPU, piani e bozze"),
    "qwen2.5-coder:3b": ModelSpec("qwen2.5-coder:3b", 1.9, 32768,
        "equilibrio velocità/qualità su CPU 2013"),
    "qwen2.5-coder:7b": ModelSpec("qwen2.5-coder:7b", 4.7, 32768,
        "buona qualità, attese sensibili su CPU vecchia"),
    "qwen2.5-coder:14b": ModelSpec("qwen2.5-coder:14b", 9.0, 32768,
        "migliore qualità, lento: solo con pazienza"),
    "starcoder2:3b": ModelSpec("starcoder2:3b", 1.7, 16384,
        "alternativa leggera, contesto 16k"),
    "starcoder2:7b": ModelSpec("starcoder2:7b", 4.0, 4096,
        "contesto corto (4k): solo file piccoli"),
    "codellama:7b-code": ModelSpec("codellama:7b-code", 3.8, 16384,
        "generazione precedente, ripiego se qwen non va"),
    "qwen2.5:7b": ModelSpec("qwen2.5:7b", 4.7, 32768,
        "chat generale (spiegazioni in italiano), opzionale"),
    "nomic-embed-text": ModelSpec("nomic-embed-text", 0.3, 8192,
        "embedding per ricerca futura, NON usato dall'agente ora"),
}

# Catene planner -> coder: il planner piccolo scrive il piano in fretta,
# il coder più capace scrive le patch. Uso sequenziale: RAM = max, non somma.
PROFILES = [
    {"name": "veloce",
     "planner": "qwen2.5-coder:1.5b", "coder": "qwen2.5-coder:3b",
     "note": "Risposte rapide, qualità base. Per provare e задачи piccole."},
    {"name": "equilibrata",
     "planner": "qwen2.5-coder:3b", "coder": "qwen2.5-coder:7b",
     "note": "Default consigliato su Mac Pro 2013: piani veloci, patch solide."},
    {"name": "qualità",
     "planner": "qwen2.5-coder:7b", "coder": "qwen2.5-coder:14b",
     "note": "Attese lunghe su CPU 2013. Solo se la qualità vale più del tempo."},
]


def _run(argv, timeout=10):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return p.stdout.strip() if p.returncode == 0 else ""
    except Exception:
        return ""


def probe(endpoint: str = "http://127.0.0.1:11434") -> dict:
    """Rilevazione hardware/software. Non solleva mai: campi mancanti = '' / -1."""
    ram_gb, cpu, model, cores = -1.0, "", "", -1
    if sys.platform == "darwin":
        mem = _run(["sysctl", "-n", "hw.memsize"])
        try:
            ram_gb = int(mem) / (1024 ** 3)
        except Exception:
            pass
        cpu = _run(["sysctl", "-n", "machdep.cpu.brand_string"])
        model = _run(["sysctl", "-n", "hw.model"])
        try:
            cores = int(_run(["sysctl", "-n", "hw.ncpu"]) or 0)
        except Exception:
            pass
    elif sys.platform.startswith("linux"):
        try:
            with open("/proc/meminfo") as f:
                for ln in f:
                    if ln.startswith("MemTotal:"):
                        ram_gb = int(ln.split()[1]) / (1024 ** 2)
                        break
        except Exception:
            pass
        cores = __import__("os").cpu_count() or -1
    try:
        disk_free_gb = shutil.disk_usage("/").free // (1024 ** 3)
    except Exception:
        disk_free_gb = -1
    installed: list[str] = []
    ollama_ok = False
    try:
        with urllib.request.urlopen(endpoint.rstrip("/") + "/api/tags", timeout=6) as r:
            data = json.loads(r.read().decode("utf-8"))
        installed = [m.get("name", "") for m in data.get("models", [])]
        ollama_ok = True
    except Exception:
        pass
    return {
        "os": platform.system(), "mac_ver": platform.mac_ver()[0],
        "arch": platform.machine(), "hw_model": model, "cpu": cpu,
        "cores": cores, "ram_gb": round(ram_gb, 1),
        "disk_free_gb": disk_free_gb,
        "python": platform.python_version(),
        "ollama_ok": ollama_ok, "installed": installed,
        "ollama_bin": bool(shutil.which("ollama")),
        "endpoint": endpoint,
    }


def usable_ram_gb(p: dict) -> float:
    ram = p.get("ram_gb", -1)
    return round(ram - RESERVE_GB, 1) if ram and ram > 0 else -1.0


def recommend(p: dict) -> dict:
    """Profili con fits/missing/pull. Default = equilibrata (motivo: CPU, non RAM)."""
    usable = usable_ram_gb(p)
    installed = set(p.get("installed", []))
    profiles = []
    for prof in PROFILES:
        ps, cs = CATALOG[prof["planner"]], CATALOG[prof["coder"]]
        need = round(max(ps.gb, cs.gb) * 1.3, 1)  # margine KV-cache/overhead
        fits = usable > 0 and need <= usable
        missing = [k for k in (prof["planner"], prof["coder"]) if k not in installed]
        disk = round(sum(CATALOG[k].gb for k in missing), 1)
        profiles.append({**prof, "need_gb": need, "fits": fits,
                         "missing": missing, "disk_gb": disk})
    by_name = {x["name"]: x for x in profiles}
    default = None
    if by_name["equilibrata"]["fits"]:
        default = "equilibrata"
    elif by_name["veloce"]["fits"]:
        default = "veloce"
    warnings = []
    if (p.get("ram_gb", -1) or -1) < 0:
        warnings.append("RAM non rilevata: riesegui sul Mac target.")
    elif default is None:
        warnings.append("RAM utile insufficiente (%.1f GB): usa la modalità demo." % usable)
    if not p.get("ollama_ok"):
        warnings.append("Ollama non raggiungibile: installalo o usa --demo.")
    if not p.get("installed"):
        warnings.append("Nessun modello installato: servono `ollama pull` (comandi sotto).")
    return {"usable_ram_gb": usable, "profiles": profiles, "default": default,
            "warnings": warnings}


def suggested_toml(endpoint: str, profile: dict, timeout: int = 300) -> str:
    lines = [
        "# Generato da tools/advise_config.py — profilo '%s'. Rivedi e copia in config.toml." % profile["name"],
        "[ollama]",
        'endpoint = "%s"' % endpoint,
        "[models]",
        'planner = "%s"' % profile["planner"],
        'coder = "%s"' % profile["coder"],
        "timeout_seconds = %d" % timeout,
        "",
        "[repo]",
        'path = ""   # <-- tuo repository',
        'default_branch = "main"',
        "",
        "[github]",
        'authorized_remote = ""   # <-- https://github.com/utente/repo (senza token)',
        "auto_push_branches = []",
        "",
        "[tests]",
        "[tests.allowed]",
        'pytest = ["{PYTHON}", "-m", "pytest", "-q"]',
        "",
    ]
    return "\n".join(lines)


def render_report(p: dict, rec: dict) -> str:
    L = []
    L.append("== Consulente configurazione ==")
    L.append("Macchina: %s %s | %s | %s | CPU: %s | core: %s | RAM: %s GB (utili: %s) | disco libero: %s GB | Python %s" % (
        p.get("os"), p.get("mac_ver") or "?", p.get("arch"), p.get("hw_model") or "?",
        (p.get("cpu") or "?")[:60], p.get("cores"), p.get("ram_gb"), rec["usable_ram_gb"],
        p.get("disk_free_gb"), p.get("python")))
    L.append("Ollama: %s | installati: %s" % (
        "ok" if p.get("ollama_ok") else "NON raggiungibile",
        ", ".join(p.get("installed", [])) or "(nessuno)"))
    L.append("")
    L.append("Catene planner -> coder (uso sequenziale, RAM contata sul maggiore):")
    for prof in rec["profiles"]:
        ps, cs = CATALOG[prof["planner"]], CATALOG[prof["coder"]]
        mark = "OK " if prof["fits"] else "NO "
        star = "  <-- default consigliato" if prof["name"] == rec["default"] else ""
        L.append("[%s] %-11s planner=%s (%.1fGB/%dk) coder=%s (%.1fGB/%dk)%s" % (
            mark, prof["name"], prof["planner"], ps.gb, ps.ctx,
            prof["coder"], cs.gb, cs.ctx, star))
        L.append("      serve RAM ~%.1f GB | da scaricare: %s (%.1f GB) | %s" % (
            prof["need_gb"],
            ", ".join(prof["missing"]) if prof["missing"] else "niente (già installati)",
            prof["disk_gb"], prof["note"]))
        for m in prof["missing"]:
            L.append("      $ ollama pull %s" % m)
    if rec["warnings"]:
        L.append("")
        L.append("Avvisi:")
        L += ["  ! %s" % w for w in rec["warnings"]]
    L.append("")
    L.append("Prossimo passo: `python3 tools/advise_config.py --write config.suggested.toml`,")
    L.append("rivedi il file, copialo in config.toml con il tuo repo e avvia l'app.")
    return "\n".join(L)


def benchmark(endpoint: str, model: str, timeout: int = 180) -> dict | None:
    """Misura tok/s reali su un modello GIÀ installato (locale, tuo consenso)."""
    import time as _t
    payload = json.dumps({"model": model, "prompt": "Reply with exactly: ok",
                          "stream": False, "options": {"num_predict": 8}}).encode()
    req = urllib.request.Request(endpoint.rstrip("/") + "/api/generate", data=payload,
                                 headers={"Content-Type": "application/json"})
    try:
        t0 = _t.time()
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        dt = _t.time() - t0
        ev, ed = data.get("eval_count"), data.get("eval_duration")
        tok_s = round(ev / (ed / 1e9), 1) if ev and ed else None
        return {"model": model, "tok_s": tok_s, "wall_s": round(dt, 1),
                "response": str(data.get("response", ""))[:40]}
    except Exception as exc:
        return {"model": model, "error": "%s" % exc}
