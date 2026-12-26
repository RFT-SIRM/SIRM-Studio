"""Generate a local ML-KEM / ML-DSA key bundle without overwriting files."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat

from sirm_security import KEMPrivateKey, SigningKey


def _write_exclusive(path: Path, content: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, stat.S_IRUSR | stat.S_IWUSR)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
    except Exception:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def create_key_bundle(output_dir: str | Path) -> dict[str, str]:
    """Create distinct recipient and Studio signing keys in a new private directory."""
    directory = Path(output_dir).expanduser()
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    try:
        if os.name == "posix":
            directory.chmod(0o700)

        recipient = KEMPrivateKey.generate()
        signer = SigningKey.generate()
        files = {
            "recipient-kem.private.seed": recipient.export_seed_bytes(),
            "recipient-kem.public": recipient.public_key.public_bytes(),
            "studio-signing.private.seed": signer.export_seed_bytes(),
            "studio-signing.public": signer.public_key.public_bytes(),
        }
        for filename, content in files.items():
            _write_exclusive(directory / filename, content)
        return {name: str(directory / name) for name in files}
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        raise
