# Security model and key handling

## 1. Security architecture

SIRM-Studio does not implement cryptographic primitives. It uses the existing SIRM-Security library for optional signed-and-sealed result packaging.

The current composition is:

- ML-DSA-87 for sender digital signatures;
- ML-KEM-1024 for recipient key establishment;
- HKDF-SHA-256 for derivation;
- AES-256-GCM for authenticated encryption.

The secure routes package an accepted SIRM-Core response. They do not certify that the underlying program, model, proof assumptions, deployment, or cryptographic backend is universally secure.

## 2. Key ownership

Studio needs two distinct inputs:

1. Studio sender signing seed — 32-byte ML-DSA-87 private seed. It stays on the Studio host.
2. Recipient public key — 1568-byte ML-KEM-1024 public key. It may be distributed to the sender.

The recipient keeps its 64-byte ML-KEM private seed. Studio does not need the recipient's private key. The recipient also needs the Studio ML-DSA public key to verify sender authentication.

The key-generation command creates a new directory containing:

| File | Material | Intended owner |
|---|---|---|
| recipient-kem.private.seed | Private ML-KEM-1024 seed | Recipient only |
| recipient-kem.public | Public ML-KEM-1024 key | Studio may read |
| studio-signing.private.seed | Private ML-DSA-87 seed | Studio host only |
| studio-signing.public | Public ML-DSA-87 verification key | Recipient may read |

The tool refuses to overwrite an existing output directory. On POSIX systems it creates a private directory and mode-0600 files.

## 3. Configure Studio

Generate a key bundle in a new directory:

~~~bash
python -m sirm_studio keys create --output-dir .sirm-studio-keys
~~~

Protect the private files and configure the two paths:

~~~bash
chmod 700 .sirm-studio-keys
chmod 600 .sirm-studio-keys/*.seed

export SIRM_STUDIO_SIGNING_SEED_FILE="$PWD/.sirm-studio-keys/studio-signing.private.seed"
export SIRM_STUDIO_RECIPIENT_KEM_PUBLIC_KEY_FILE="$PWD/.sirm-studio-keys/recipient-kem.public"
~~~

The service checks the signing-seed file permissions on POSIX systems. Both paths must be configured together. If neither is supplied, secure export remains disabled.

The generated bundle is a deployment starting point. Separate client and server key custody should be arranged before using it with real customer data. Never copy private seeds into README files, issues, logs, environment examples, CI artifacts, or source control.

## 4. Signed-and-sealed package

The secure routes package the complete upstream Core response with a format identifier, version, run identifier, evidence label, engine metadata, and trace. The associated-data string binds the message to its Studio route, package kind, and Core run identifier.

The signed-and-sealed message authenticates the payload and its recipient/application binding before encryption. The recipient should:

1. obtain the sender verification key through an independently authenticated channel;
2. open the envelope using its own ML-KEM private key and the exact associated-data string returned alongside the envelope;
3. verify the embedded ML-DSA signature;
4. inspect the upstream evidence class, engine version, assumptions, and trace without strengthening the claim.

A key identifier is a lookup value derived from public key bytes. It is not proof of a natural person's, organization's, or service's identity.

## 5. Operational limitations

This release does not provide:

- hardware security modules, secure enclaves, secret managers, or automated key rotation;
- key revocation, identity proofing, recipient authorization, or a public-key directory;
- built-in replay database or forward secrecy for long-lived recipient keys;
- TLS, authentication, authorization, tenant isolation, or remote network deployment;
- a FIPS 140-3 validated cryptographic module or independent cryptographic audit;
- automatic secure deletion or guaranteed zeroization of Python process memory.

SIRM-Security's stream container is a separate archival-stream capability. Studio's initial secure-result route uses the signed-and-sealed message API; it does not claim to be a live streaming media transport.

## 6. Local service boundary

Studio binds to 127.0.0.1. For each HTTP request, it requires a Host value of 127.0.0.1 or localhost with the Studio listener's configured port; other hostnames and ports are rejected with HTTP 403. POST routes require the exact application/json media type (optional parameters such as charset are allowed).

The SIRM-Core client is restricted to a loopback URL, does not follow HTTP redirects, and reads at most 8 MiB from any upstream response. These controls reduce accidental cross-origin access and unbounded response handling; they do not replace authentication or a hardened deployment gateway.

The SIRM-Core service also runs on loopback. Do not expose these ports to a public or customer network. A reverse proxy or tunnel does not automatically make the application production-safe; a separately reviewed gateway and deployment security design are required.
