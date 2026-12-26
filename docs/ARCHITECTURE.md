# SIRM-Studio architecture

## 1. Purpose

SIRM-Studio is the local application gateway for the RFT-SIRM software stack. It connects the existing SIRM-Core HTTP service to a browser-based operator workspace and exposes an optional path for recipient-bound cryptographic export.

It is intentionally an integration layer. It does not copy ARITHION mathematics into Studio, replace SIRM-Core's evidence policy, or implement cryptographic primitives itself.

## 2. Component responsibilities

| Component | Implemented responsibility | Not its responsibility |
|---|---|---|
| SIRM-Studio | Local dashboard, HTTP routing, strict request intake, orchestration, secure-export packaging | Mathematical semantics, proof-kernel implementation, key-management infrastructure, model-provider authority |
| SIRM-Core | Contract validation, bounded dispatch, ARITHION adapter calls, proof verification, response evidence labels, SQLite audit persistence | Arbitrary model tool execution, arbitrary Python, hosted user management |
| ARITHION | Typed exact computation and proof-object v2 mathematical checking primitives | Proving arbitrary natural-language claims or validating every application-level statement |
| SIRM-Security | ML-KEM-1024, HKDF-SHA-256, AES-256-GCM, ML-DSA-87, signed-and-sealed application envelopes | Establishing a real-world identity for an unauthenticated public key or managing production identity lifecycle |

Studio communicates with SIRM-Core through its existing HTTP contract. SIRM-Core owns its runtime and audit ledger. Studio does not duplicate or reinterpret the Core ledger.

## 3. Runtime topology

~~~mermaid
flowchart TD
    O[Local operator browser] -->|loopback HTTP| S[SIRM-Studio :8770]
    S -->|structured task| C[SIRM-Core :8765]
    C -->|pinned adapter| A[ARITHION]
    A --> C
    C -->|result, evidence, trace| S
    C --> L[SQLite audit ledger]
    S -->|optional sign and seal| Q[SIRM-Security]
    Q --> X[Recipient-bound encrypted artifact]
~~~

The Core and Studio processes are separate. Start SIRM-Core first, then start Studio. A successful Studio health response does not mean that a Core request has been completed; the live Core state is reported separately.

## 4. Implemented flows

### 4.1 Exact computation

1. The operator submits a JSON task to Studio.
2. Studio rejects duplicate keys, floating-point JSON values, malformed requests, and oversized task bodies.
3. Studio forwards the task to SIRM-Core's POST /v1/compute endpoint.
4. SIRM-Core validates the task contract and resource limits.
5. The pinned ARITHION adapter performs type inference before evaluating supported exact operations.
6. SIRM-Core returns the result, evidence label, engine metadata, and ordered trace.
7. Studio returns the upstream response without upgrading its evidence class.

Current supported SIRM-Core task surface:

- Scalar expressions over Q and Q(i): add, subtract, multiply, and negate.
- Finite matrices over Q and Q(i): addition, multiplication, and trace.
- Explicit resource limits and canonical rational string components.

Recognized but unavailable operations are not promoted to capabilities. Consult the live GET /v1/capabilities response for the source of truth.

### 4.2 Proof-object v2 verification

Studio forwards the original proof-object JSON text to SIRM-Core's POST /v1/verify/proof-object-v2 endpoint. SIRM-Core checks the same bytes through the ARITHION primary decoder/kernel and independent Fraction-based verifier. Their kernel identity, digest, and conditional status must agree.

The resulting labels remain distinct:

- KERNEL_CHECKED — accepted derivation with an empty assumption context.
- CONDITIONALLY_KERNEL_CHECKED — accepted derivation with a retained non-empty assumption context.

The verifiers do not prove assumptions supplied to the proof object. A digest is not a signature.

### 4.3 Signed-and-sealed evidence export

The optional secure route is enabled only when Studio is configured with:

- an ML-DSA-87 private signing seed; and
- the recipient's ML-KEM-1024 public key.

For accepted computation or proof-verification responses, Studio creates a canonical evidence package and calls SIRM-Security's sign-and-seal operation. The signature binds the payload, recipient key identifier, and associated data; the package is then encrypted to the recipient public key.

The secure API returns the envelope and public identifiers, not the plaintext result. The recipient needs its corresponding ML-KEM private seed and the Studio ML-DSA verification public key to open and verify the artifact.

## 5. Evidence and trust boundaries

| Label or state | Meaning |
|---|---|
| EXACT_COMPUTATION | A supported finite operation was evaluated by the configured exact engine. It is not automatically a theorem. |
| KERNEL_CHECKED | Both proof checkers accepted the same proof-object bytes, with no assumptions. |
| CONDITIONALLY_KERNEL_CHECKED | Both checkers accepted the derivation, but it depends on explicit assumptions. |
| REJECTED / UNSUPPORTED | The request failed validation, exceeded a limit, used an unavailable operation, or did not pass verification. |
| SEALED | An accepted upstream response was packaged and cryptographically protected for the configured recipient. It does not change the upstream evidence class. |

Trust boundaries:

- User input is untrusted until SIRM-Core validates its task contract.
- Model-provider output is not part of this release. A future provider will be an untrusted proposer, not an execution or evidence authority.
- ARITHION exact semantics apply only to the implemented fragment.
- A valid proof object establishes a checked derivation relative to its calculus and premises, not the truth of external premises.
- A SHA-256 audit chain is tamper-evident local history, not an external timestamp, signed record, or physically immutable ledger.
- A public key identifier is not proof of its owner's identity. Key distribution and authentication remain deployment responsibilities.

## 6. Model-provider boundary

SIRM-Core exposes a provider-neutral protocol for normalized requests and proposed tool calls. The pinned upstream source does not contain live hosted or local language-model provider implementations. Studio therefore reports providers as NOT_CONFIGURED and does not claim a natural-language-to-tool execution loop.

When providers are added, their outputs must remain proposals. A separate Studio policy layer must parse, schema-check, budget, authorize, and route every proposed task through the same Core capability registry. The model must never assign evidence labels or bypass the Core runtime.

## 7. Process and network boundary

Studio binds only to 127.0.0.1. Its configured Core URL must also use loopback HTTP. The HTTP handler accepts only a Host value of 127.0.0.1 or localhost on the configured listener port. POST endpoints require application/json, and the Core client rejects redirects and caps upstream response reads at 8 MiB.

There is no authentication, authorization, tenant isolation, TLS termination, external gateway, or remote-access mode in this release.

Do not change the bind host or expose either local service to an untrusted network. A future deployment gateway requires its own reviewed authentication, authorization, TLS, tenant, quota, logging, and incident-response design.
