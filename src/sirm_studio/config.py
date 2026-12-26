"""Environment-backed settings with strict loopback defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


class ConfigurationError(ValueError):
    """A deployment setting is invalid or violates the local-only boundary."""


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8770
    core_url: str = "http://127.0.0.1:8765"
    timeout_seconds: float = 20.0
    signing_seed_file: Path | None = None
    recipient_kem_public_key_file: Path | None = None

    @classmethod
    def from_env(cls) -> Settings:
        host = os.environ.get("SIRM_STUDIO_HOST", "127.0.0.1").strip()
        try:
            port = int(os.environ.get("SIRM_STUDIO_PORT", "8770"))
            timeout = float(os.environ.get("SIRM_STUDIO_TIMEOUT_SECONDS", "20"))
        except ValueError as exc:
            raise ConfigurationError("port and timeout settings must be numeric") from exc

        core_url = os.environ.get("SIRM_CORE_URL", "http://127.0.0.1:8765").strip().rstrip("/")
        signing_path = os.environ.get("SIRM_STUDIO_SIGNING_SEED_FILE", "").strip()
        recipient_path = os.environ.get(
            "SIRM_STUDIO_RECIPIENT_KEM_PUBLIC_KEY_FILE", ""
        ).strip()

        settings = cls(
            host=host,
            port=port,
            core_url=core_url,
            timeout_seconds=timeout,
            signing_seed_file=Path(signing_path).expanduser() if signing_path else None,
            recipient_kem_public_key_file=(
                Path(recipient_path).expanduser() if recipient_path else None
            ),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if self.host != "127.0.0.1":
            raise ConfigurationError(
                "SIRM-Studio is loopback-only in this release; host must be 127.0.0.1"
            )
        if not 1 <= self.port <= 65535:
            raise ConfigurationError("SIRM_STUDIO_PORT must be between 1 and 65535")
        if not 0 < self.timeout_seconds <= 120:
            raise ConfigurationError("timeout must be greater than 0 and at most 120 seconds")

        try:
            parsed = urlsplit(self.core_url)
            hostname = parsed.hostname
            parsed_port = parsed.port
        except ValueError as exc:
            raise ConfigurationError("SIRM_CORE_URL is malformed") from exc

        if (
            parsed.scheme != "http"
            or hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
            or (parsed_port is not None and not 1 <= parsed_port <= 65535)
        ):
            raise ConfigurationError(
                "SIRM_CORE_URL must be a plain HTTP URL on the local loopback interface"
            )

        key_paths = (
            self.signing_seed_file,
            self.recipient_kem_public_key_file,
        )
        if (key_paths[0] is None) != (key_paths[1] is None):
            raise ConfigurationError(
                "configure both the signing seed file and recipient KEM public key file, or neither"
            )
