# Roadmap and release gates

This roadmap separates an executable local demonstration from future product commitments.

## Stage 0 — Local integration foundation

**This repository's first implementation scope**

- Local-first Studio dashboard and HTTP gateway.
- Integration with the pinned SIRM-Core service.
- Structured exact-computation and proof-verification requests.
- Optional SIRM-Security signed-and-sealed result package.
- Explicit health, capability, evidence, and security-configuration states.
- Tests, CI, architecture, deployment, security, and licensing documentation.

Acceptance gates: unit and HTTP boundary tests pass; CI starts the pinned SIRM-Core service and verifies exact Q and Q(i) requests through the Studio HTTP API; secure routes fail closed without keys; and documentation matches the implemented route inventory.

## Stage 1 — Model-provider adapters

Add one provider at a time behind the provider-neutral protocol. Each adapter requires:

- documented provider/API version and explicit operator credentials;
- bounded request/response sizes, timeouts, cancellation, and error handling;
- structured tool-call proposals, never arbitrary executable code;
- schema validation and capability checks before any Core call;
- prompt-injection and untrusted-content tests;
- token, cost, provider-request ID, and latency accounting;
- tests with recorded fixtures and a clear live-test policy.

A model is a proposer. SIRM-Core remains the execution and evidence authority. No provider is considered integrated until the code, configuration, tests, and public documentation agree.

## Stage 2 — Controlled customer pilot

Define a single domain contract, representative corpus, independent expected results, role model, customer key ownership, data retention, operator controls, and an incident procedure. Complete a security review before accepting production data.

## Stage 3 — Multi-user deployment

Design and implement authentication, authorization, tenant separation, TLS, external gateway, quotas, secret management, key rotation, signed audit checkpoints, backup/recovery, monitoring, and operational support. This stage is not achieved by changing the bind host.

## Separate research workstreams

- **SIRM-Bench:** a reproducible model-only versus model-assisted benchmark. Keep benchmark claims tied to a versioned corpus, measured repeated runs, and auditable scoring. Do not publish illustrative error percentages as observed results.
- **SIRM-Ledger:** a separate domain product candidate. It requires its own schemas, domain validation, transaction semantics, retention, independent verification, and licensing design. It is not silently included in Studio.
- **SIRM-Gateway:** Studio is already the local gateway/control surface in this repository's current scope. A future remote gateway would require the security and multi-user controls above.

## Release policy

Do not tag a production release until the release commit has passing CI, pinned dependency revisions, tested installation, a complete license inventory, documented security limitations, and reproducible example evidence. Any future provider or domain connector must have its own implementation and test gates.
