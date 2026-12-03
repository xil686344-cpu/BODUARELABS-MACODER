"""Config: default, sezione [models] planner/coder, legacy [ollama] model."""
from app import config as configmod


def _write(tmp_path, text):
    p = tmp_path / "c.toml"
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_defaults_without_file(tmp_path):
    cfg = configmod.load(str(tmp_path / "assente.toml"))
    assert cfg["model"] == "qwen2.5-coder:3b"
    assert cfg["planner_model"] == "qwen2.5-coder:3b"
    assert cfg["authorized_remote"] == ""


def test_models_chain(tmp_path):
    p = _write(tmp_path, '[models]\nplanner = "a:1b"\ncoder = "b:7b"\n')
    cfg = configmod.load(p)
    assert cfg["planner_model"] == "a:1b"
    assert cfg["model"] == "b:7b"


def test_legacy_ollama_model(tmp_path):
    p = _write(tmp_path, '[ollama]\nmodel = "vecchio:3b"\n')
    cfg = configmod.load(p)
    assert cfg["model"] == "vecchio:3b"
    assert cfg["planner_model"] == "vecchio:3b"


def test_expand_command():
    import sys
    assert configmod.expand_command(["{PYTHON}", "-m", "pytest"]) == [sys.executable, "-m", "pytest"]
