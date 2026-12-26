import pytest

import sirm_studio.cli as cli


def test_explicit_zero_port_is_rejected_instead_of_ignored(monkeypatch, capsys):
    monkeypatch.setenv("SIRM_STUDIO_HOST", "127.0.0.1")
    monkeypatch.setenv("SIRM_STUDIO_PORT", "8770")
    monkeypatch.setenv("SIRM_CORE_URL", "http://127.0.0.1:8765")
    monkeypatch.setenv("SIRM_STUDIO_TIMEOUT_SECONDS", "20")
    monkeypatch.delenv("SIRM_STUDIO_SIGNING_SEED_FILE", raising=False)
    monkeypatch.delenv("SIRM_STUDIO_RECIPIENT_KEM_PUBLIC_KEY_FILE", raising=False)
    monkeypatch.setattr(cli, "serve", lambda *args, **kwargs: pytest.fail("server must not start"))

    assert cli.main(["serve", "--port", "0"]) == 2
    assert "between 1 and 65535" in capsys.readouterr().err
