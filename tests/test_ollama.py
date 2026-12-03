"""Ollama client: mapping errori con urlopen finto (nessuna rete)."""
import io
import json
import urllib.error

import pytest

from app.llm import ollama_client
from app.llm.errors import (BadResponse, ConnectionFailed, ContextFull,
                            ModelMissing, OllamaError)


class FakeResp:
    def __init__(self, payload: bytes):
        self._p = payload

    def read(self):
        return self._p

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _patch(monkeypatch, fn):
    monkeypatch.setattr(ollama_client.urllib.request, "urlopen", fn)


def test_list_models(monkeypatch):
    _patch(monkeypatch, lambda *a, **k: FakeResp(json.dumps(
        {"models": [{"name": "qwen2.5-coder:3b"}]}).encode()))
    assert ollama_client.list_models("http://x:11434") == ["qwen2.5-coder:3b"]


def test_connection_failed(monkeypatch):
    def boom(*a, **k):
        raise urllib.error.URLError("giù")
    _patch(monkeypatch, boom)
    with pytest.raises(ConnectionFailed):
        ollama_client.list_models("http://x:11434")


def test_chat_ok(monkeypatch):
    _patch(monkeypatch, lambda *a, **k: FakeResp(json.dumps(
        {"message": {"content": "ciao mondo"}}).encode()))
    assert ollama_client.chat("http://x", "m", []) == "ciao mondo"


def test_chat_bad_json(monkeypatch):
    _patch(monkeypatch, lambda *a, **k: FakeResp(b"non json"))
    with pytest.raises(BadResponse):
        ollama_client.chat("http://x", "m", [])


def test_chat_context_full(monkeypatch):
    def boom(*a, **k):
        raise urllib.error.HTTPError("http://x", 400, "bad",
                                     {}, io.BytesIO(b"model requires more context"))
    _patch(monkeypatch, boom)
    with pytest.raises(ContextFull):
        ollama_client.chat("http://x", "m", [])


def test_check_model_missing(monkeypatch):
    _patch(monkeypatch, lambda *a, **k: FakeResp(json.dumps({"models": []}).encode()))
    ok, msg = ollama_client.check_model("http://x", "assente")
    assert not ok and "non installato" in msg
