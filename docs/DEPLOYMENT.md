# Local deployment

## Requirements

- Python 3.11 or newer.
- Git access to the public RFT-SIRM component repositories.
- A cryptographic backend supported by the pinned SIRM-Security dependency for post-quantum operations.

## Install the pinned SIRM-Core service

Start a terminal for Core:

~~~bash
python -m pip install "git+https://github.com/RFT-SIRM/SIRM-Core.git@77badf579f305140605f67cd3c3eb4a8bf0f3324"
python -m sirm_core serve
~~~

The current SIRM-Core service binds to 127.0.0.1:8765 by default and manages its own audit SQLite database.

## Install SIRM-Studio

In a second terminal:

~~~bash
git clone https://github.com/RFT-SIRM/SIRM-Studio.git
cd SIRM-Studio
python -m pip install -e ".[test]"
python -m sirm_studio serve
~~~

Open http://127.0.0.1:8770 (or http://localhost:8770). Requests must use one of these local hostnames and the configured Studio port; alternate hostnames and reverse-proxy access are rejected.

Studio forwards mathematical and proof-verification requests to SIRM-Core. If Core is not available, the Studio dashboard remains accessible and reports the upstream state as NOT_CONNECTED.

## Environment configuration

| Variable | Default | Purpose |
|---|---|---|
| SIRM_STUDIO_HOST | 127.0.0.1 | Local bind address; remote binding is rejected. |
| SIRM_STUDIO_PORT | 8770 | Studio HTTP port. |
| SIRM_CORE_URL | http://127.0.0.1:8765 | Loopback URL of SIRM-Core. |
| SIRM_STUDIO_TIMEOUT_SECONDS | 20 | Timeout for an upstream Core request. |
| SIRM_STUDIO_SIGNING_SEED_FILE | unset | Optional 32-byte ML-DSA-87 private seed file. |
| SIRM_STUDIO_RECIPIENT_KEM_PUBLIC_KEY_FILE | unset | Optional 1568-byte ML-KEM-1024 recipient public key file. |

The application reads process environment variables. It does not automatically parse .env files. Use your shell, service manager, or an approved secret-injection mechanism to provide configuration.

Remote URLs, credentials in URLs, query strings, fragments, and non-loopback Core hosts are rejected by the current configuration validator. The Core client does not follow redirects and caps upstream response reads at 8 MiB.

## Configure signed-and-sealed exports

Generate a fresh key bundle in a new local directory:

~~~bash
python -m sirm_studio keys create --output-dir .sirm-studio-keys
~~~

Keep both private seed files outside version control. Configure the Studio signing seed and the recipient public key:

~~~bash
export SIRM_STUDIO_SIGNING_SEED_FILE="$PWD/.sirm-studio-keys/studio-signing.private.seed"
export SIRM_STUDIO_RECIPIENT_KEM_PUBLIC_KEY_FILE="$PWD/.sirm-studio-keys/recipient-kem.public"
python -m sirm_studio serve
~~~

The recipient needs its own recipient-kem.private.seed and the Studio studio-signing.public file. Transfer public keys using an authenticated channel. The private KEM seed must never be placed on the Studio server unless that server is also the intended recipient.

## Tests and quality checks

~~~bash
python -m pip install -e ".[test]"
python -m pytest -q
ruff check src tests
python -m build
~~~

The GitHub Actions workflow runs the test and lint checks on the configured Python matrix.

## Deployment boundary

This is a local operator application, not a remote service. No production reverse-proxy recipe is provided because authentication, TLS, authorization, tenant separation, quotas, key custody, logging, monitoring, backups, recovery, and incident response have not been implemented or reviewed as a single deployment system. Do not expose the service to untrusted networks.
