import json
import os
import stat

import pytest

from sirm_security import KEMPrivateKey, SealedMessage, SigningKey, open_and_verify

from sirm_studio.config import ConfigurationError, Settings
from sirm_studio.security import SecurityMaterial


def test_security_is_disabled_when_key_paths_are_not_configured():
    material = SecurityMaterial.from_settings(Settings())
    assert material.enabled is False
    assert material.status()["status"] == "NOT_CONFIGURED"


def test_real_signed_and_sealed_round_trip(tmp_path):
    recipient = KEMPrivateKey.generate()
    signer = SigningKey.generate()

    signing_path = tmp_path / "studio-signing.private.seed"
    public_path = tmp_path / "recipient-kem.public"
    signing_path.write_bytes(signer.export_seed_bytes())
    public_path.write_bytes(recipient.public_key.public_bytes())
    if os.name == "posix":
        signing_path.chmod(stat.S_IRUSR | stat.S_IWUSR)

    material = SecurityMaterial.from_settings(
        Settings(
            signing_seed_file=signing_path,
            recipient_kem_public_key_file=public_path,
        )
    )
    assert material.enabled is True
    payload = b'{"evidence":"EXACT_COMPUTATION","result":"11/15"}'
    aad = b"SIRM-Studio/evidence/v1/exact-computation/run-001"
    sealed = material.seal(payload, associated_data=aad)

    envelope_bytes = json.dumps(
        sealed["envelope"], sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    recovered = open_and_verify(
        recipient,
        SealedMessage.from_bytes(envelope_bytes),
        signer.public_key,
        associated_data=aad,
    )
    assert recovered == payload


@pytest.mark.skipif(os.name != "posix", reason="POSIX permission bits are not portable")
def test_signing_seed_with_broad_permissions_is_rejected(tmp_path):
    seed_path = tmp_path / "signing.seed"
    public_path = tmp_path / "recipient.pub"
    seed_path.write_bytes(b"x" * 32)
    public_path.write_bytes(b"y" * 1568)
    seed_path.chmod(0o644)
    with pytest.raises(ConfigurationError, match="chmod 600"):
        SecurityMaterial.from_settings(
            Settings(
                signing_seed_file=seed_path,
                recipient_kem_public_key_file=public_path,
            )
        )
