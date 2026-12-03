"""Segreti: nomi vietati, pattern, oscuramento. Niente token nei log."""
from app.security.secrets import contains_secret, is_secret_path, redact_text


def test_secret_names():
    assert is_secret_path(".env")
    assert is_secret_path(".env.local")
    assert is_secret_path("config/.env.production")
    assert is_secret_path("id_rsa")
    assert is_secret_path("certs/server.pem")
    assert is_secret_path("k.key")
    assert not is_secret_path("src/main.py")
    assert not is_secret_path("README.md")
    assert not is_secret_path("envelope.py")  # non confondere substring


def test_redact_github_pat():
    tok = "ghp_abcdefghij1234567890"
    assert contains_secret("token=" + tok)
    out = redact_text("usa " + tok + " qui")
    assert tok not in out and "***REDACTED***" in out


def test_redact_private_key():
    assert contains_secret("-----BEGIN RSA PRIVATE KEY-----")
    assert "PRIVATE KEY" not in redact_text("x -----BEGIN RSA PRIVATE KEY----- y")


def test_redact_assignment():
    s = 'api_key = "supersegreta123"'
    assert contains_secret(s)
    assert "supersegreta123" not in redact_text(s)


def test_clean_text_untouched():
    s = "nessun segreto qui, solo codice"
    assert not contains_secret(s)
    assert redact_text(s) == s
