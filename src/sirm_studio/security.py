"""Optional SIRM-Security integration for signed-and-sealed evidence packages."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from typing import Any

from sirm_security import KEMPublicKey, SigningKey, sign_and_seal

from sirm_studio.config import ConfigurationError, Settings


@dataclass(frozen=True)
class SecurityMaterial:
    """In-memory signing key and recipient public key; private bytes are never returned."""

    signing_key: SigningKey | None
    recipient_key: KEMPublicKey | None

    @classmethod
    def from_settings(cls, settings: Settings) -> SecurityMaterial:
        if settings.signing_seed_file is None:
            return cls(signing_key=None, recipient_key=None)

        seed_path = settings.signing_seed_file
        public_path = settings.recipient_kem_public_key_file
        if public_path is None:
            raise ConfigurationError("recipient KEM public key path is missing")
        if not seed_path.is_file() or not public_path.is_file():
            raise ConfigurationError("configured SIRM-Security key files must exist")

        if os.name == "posix":
            mode = stat.S_IMODE(seed_path.stat().st_mode)
            if mode & 0o077:
                raise ConfigurationError(
                    (
                        "signing seed file must not be readable or writable by "
                        "group or others; use chmod 600"
                    )
                )

        seed = seed_path.read_bytes()
        public_bytes = public_path.read_bytes()
        if len(seed) != 32:
            raise ConfigurationError("ML-DSA-87 signing seed must contain exactly 32 bytes")
        if len(public_bytes) != 1568:
            raise ConfigurationError("ML-KEM-1024 public key must contain exactly 1568 bytes")

        try:
            signing_key = SigningKey.from_seed_bytes(seed)
            recipient_key = KEMPublicKey.from_bytes(public_bytes)
        except (TypeError, ValueError) as exc:
            raise ConfigurationError(f"SIRM-Security key material is invalid: {exc}") from exc
        finally:
            del seed
            del public_bytes

        return cls(signing_key=signing_key, recipient_key=recipient_key)

    @property
    def enabled(self) -> bool:
        return self.signing_key is not None and self.recipient_key is not None

    def status(self) -> dict[str, Any]:
        if not self.enabled:
            return {
                "status": "NOT_CONFIGURED",
                "algorithms": [],
                "detail": (
                    "Signed-and-sealed exports are disabled until operator key "
                    "files are configured."
                ),
            }
        assert self.signing_key is not None
        assert self.recipient_key is not None
        return {
            "status": "READY",
            "algorithms": [
                "ML-DSA-87",
                "ML-KEM-1024",
                "HKDF-SHA-256",
                "AES-256-GCM",
            ],
            "sender_key_id": self.signing_key.public_key.key_id,
            "recipient_key_id": self.recipient_key.key_id,
        }

    def seal(self, payload: bytes, *, associated_data: bytes) -> dict[str, Any]:
        if not self.enabled:
            raise ConfigurationError("signed-and-sealed export is not configured")
        assert self.signing_key is not None
        assert self.recipient_key is not None
        envelope = sign_and_seal(
            self.signing_key,
            self.recipient_key,
            payload,
            associated_data=associated_data,
        )
        return {
            "algorithm": "ML-DSA-87 + ML-KEM-1024 + HKDF-SHA-256 + AES-256-GCM",
            "sender_key_id": self.signing_key.public_key.key_id,
            "recipient_key_id": self.recipient_key.key_id,
            "associated_data": associated_data.decode("ascii"),
            "envelope": envelope.to_dict(),
        }
