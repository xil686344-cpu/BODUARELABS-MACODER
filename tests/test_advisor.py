"""Consulente: profili deterministici su probe finti + probe reale senza crash."""
from app import advisor


def fake_probe(ram_gb=64.0, installed=None):
    return {"os": "Darwin", "mac_ver": "12.7", "arch": "x86_64",
            "hw_model": "MacPro6,1", "cpu": "Intel Xeon E5", "cores": 12,
            "ram_gb": ram_gb, "disk_free_gb": 200, "python": "3.11.0",
            "ollama_ok": True, "installed": installed or [],
            "ollama_bin": True, "endpoint": "http://127.0.0.1:11434"}


def test_default_policy():
    rec = advisor.recommend(fake_probe())
    assert rec["default"] == "equilibrata"  # CPU 2013: default prudente, non max RAM
    by = {x["name"]: x for x in rec["profiles"]}
    assert by["qualità"]["fits"] is True      # 64 GB bastano a tutti
    assert by["veloce"]["missing"] == ["qwen2.5-coder:1.5b", "qwen2.5-coder:3b"]
    assert by["veloce"]["disk_gb"] > 0


def test_installed_not_missing():
    rec = advisor.recommend(fake_probe(installed=["qwen2.5-coder:3b", "qwen2.5-coder:7b"]))
    by = {x["name"]: x for x in rec["profiles"]}
    assert by["equilibrata"]["missing"] == []
    assert by["equilibrata"]["disk_gb"] == 0


def test_small_ram_no_profile():
    rec = advisor.recommend(fake_probe(ram_gb=6.0))
    assert rec["default"] is None
    assert any("demo" in w for w in rec["warnings"])


def test_toml_has_chain():
    rec = advisor.recommend(fake_probe())
    prof = next(x for x in rec["profiles"] if x["name"] == rec["default"])
    toml = advisor.suggested_toml("http://127.0.0.1:11434", prof)
    assert 'planner = "qwen2.5-coder:3b"' in toml
    assert 'coder = "qwen2.5-coder:7b"' in toml


def test_report_mentions_pulls():
    rec = advisor.recommend(fake_probe())
    rep = advisor.render_report(fake_probe(), rec)
    assert "ollama pull qwen2.5-coder:7b" in rep
    assert "default consigliato" in rep


def test_probe_never_raises():
    p = advisor.probe("http://127.0.0.1:9")  # porta chiusa: deve reggere
    assert "ram_gb" in p and "installed" in p
