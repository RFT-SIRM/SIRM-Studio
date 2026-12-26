import pytest

from sirm_studio.config import ConfigurationError, Settings


def test_default_settings_are_loopback_only(monkeypatch):
    for name in (
        "SIRM_STUDIO_HOST",
        "SIRM_STUDIO_PORT",
        "SIRM_CORE_URL",
        "SIRM_STUDIO_TIMEOUT_SECONDS",
        "SIRM_STUDIO_SIGNING_SEED_FILE",
        "SIRM_STUDIO_RECIPIENT_KEM_PUBLIC_KEY_FILE",
    ):
        monkeypatch.delenv(name, raising=False)
    settings = Settings.from_env()
    assert settings.host == "127.0.0.1"
    assert settings.port == 8770
    assert settings.core_url == "http://127.0.0.1:8765"


def test_remote_studio_bind_is_rejected():
    with pytest.raises(ConfigurationError, match="loopback-only"):
        Settings(host="0.0.0.0").validate()


def test_remote_core_url_is_rejected():
    with pytest.raises(ConfigurationError, match="loopback"):
        Settings(core_url="https://core.example.com").validate()


def test_signing_key_and_recipient_key_must_be_configured_together():
    from pathlib import Path

    with pytest.raises(ConfigurationError, match="both"):
        Settings(signing_seed_file=Path("signing.seed")).validate()
