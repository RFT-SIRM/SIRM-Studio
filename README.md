<h1 align="center">SIRM-Studio</h1>

<p align="center">
  <sub>EXACT COMPUTATION / EVIDENCE ORCHESTRATION / POST-QUANTUM SECURITY</sub>
</p>

<p align="center">
  <a href="docs/ARCHITECTURE.md"><img src="docs/badges/studio-control.svg" width="151" height="31" alt="SIRM-Studio control plane"></a>&nbsp;&nbsp;
  <a href="https://github.com/RFT-SIRM/ARITHION"><img src="docs/badges/arithion.svg" width="151" height="31" alt="ARITHION exact mathematical engine"></a>&nbsp;&nbsp;
  <a href="https://github.com/RFT-SIRM/SIRM-Core"><img src="docs/badges/sirm-core.svg" width="151" height="31" alt="SIRM-Core execution and evidence control"></a>&nbsp;&nbsp;
  <a href="https://github.com/RFT-SIRM/SIRM-Security"><img src="docs/badges/sirm-security.svg" width="151" height="31" alt="SIRM-Security post-quantum protection"></a>&nbsp;&nbsp;
  <a href="docs/API.md"><img src="docs/badges/exact-domains.svg" width="151" height="31" alt="Exact Q and Q(i) domains"></a>
</p>

<p align="center">
  <a href="docs/ARCHITECTURE.md#proof-and-evidence-boundary"><img src="docs/badges/proof-v2.svg" width="151" height="31" alt="ARITHION proof-object version 2 dual verification"></a>&nbsp;&nbsp;
  <a href="docs/SECURITY.md"><img src="docs/badges/ml-kem.svg" width="151" height="31" alt="ML-KEM-1024 post-quantum key establishment"></a>&nbsp;&nbsp;
  <a href="docs/SECURITY.md"><img src="docs/badges/ml-dsa.svg" width="151" height="31" alt="ML-DSA-87 post-quantum digital signatures"></a>&nbsp;&nbsp;
  <a href="docs/DEPLOYMENT.md"><img src="docs/badges/local-first.svg" width="151" height="31" alt="Loopback-first local deployment"></a>&nbsp;&nbsp;
  <a href="LICENSE"><img src="docs/badges/license.svg" width="151" height="31" alt="BUSL-1.1 source available"></a>
</p>

<p align="center">
  <img src="docs/assets/sirm-studio-banner.svg" width="100%" alt="SIRM-Studio integration architecture: exact computation, evidence control, and post-quantum security">
</p>

<p align="center">
  <strong>THREE ENGINES. ONE CONTROLLED WORKSPACE. EVIDENCE THAT KEEPS ITS BOUNDARIES.</strong>
</p>

SIRM-Studio is the application and integration layer for the RFT-SIRM software stack. It brings the existing mathematical, execution, and cryptographic components into one local workspace:

**ARITHION computes. SIRM-Core controls and classifies evidence. SIRM-Security signs and seals the resulting artifact. SIRM-Studio connects the workflow.**

This repository is an executable local gateway, not a claim that a complete multi-user enterprise platform or a live language-model service already exists.

## The integrated stack

| Layer | Project | Responsibility in this system |
|---|---|---|
| Mathematical engine | [ARITHION](https://github.com/RFT-SIRM/ARITHION) | Typed exact computation and proof-object v2 verification primitives. |
| Execution and evidence | [SIRM-Core](https://github.com/RFT-SIRM/SIRM-Core) | Validates bounded task contracts, invokes the pinned ARITHION adapter, performs dual proof checking, and records audit outcomes. |
| Cryptographic protection | [SIRM-Security](https://github.com/RFT-SIRM/SIRM-Security) | ML-KEM-1024 key establishment, ML-DSA-87 signatures, signed-and-sealed messages, and authenticated stream containers. |
| Application gateway | **SIRM-Studio** | Presents the local operator workspace, forwards supported tasks to SIRM-Core, and can package accepted results through SIRM-Security. |

### What runs today

- **Exact computation:** scalar expressions over Q and Q(i), and finite matrix addition, multiplication, and trace, through the capabilities currently exposed by SIRM-Core.
- **Proof verification:** canonical ARITHION proof-object v2 bytes are checked by the primary kernel and the independent Fraction-based verifier. The assumption context remains part of the result.
- **Evidence-preserving responses:** EXACT_COMPUTATION, KERNEL_CHECKED, and CONDITIONALLY_KERNEL_CHECKED remain distinct. A computed value is not silently promoted to a theorem.
- **Post-quantum result packaging:** when an operator configures a signing seed and recipient ML-KEM public key, Studio uses SIRM-Security's signed-and-sealed envelope for accepted results.
- **Local operator interface:** a browser dashboard and JSON API run on loopback and communicate with the separately started SIRM-Core service.
- **Live integration coverage:** CI starts the pinned SIRM-Core build and exercises Studio's HTTP API against real Q and Q(i) computations through the ARITHION adapter.

### What is deliberately not claimed

- No external or local language-model provider is connected in this release. SIRM-Core exposes a provider-neutral protocol, not live provider implementations.
- No arbitrary model-generated Python, shell command, or executable tool call is accepted.
- No universal mathematical correctness, error-free automation, or proof of arbitrary user statements is claimed.
- No hosted multi-tenant SaaS, identity provider, user authentication, remote access security, FIPS 140-3 validation, or independent cryptographic audit is supplied by this repository.
- A SHA-256 audit chain is tamper-evident local history, not a digital signature, trusted timestamp, or immutable external ledger.

The exact implemented capabilities and their limits are described in [Architecture](docs/ARCHITECTURE.md) and [API](docs/API.md).

## Runtime flow

~~~mermaid
flowchart LR
    U[Operator] --> S[SIRM-Studio]
    S --> C[SIRM-Core]
    C --> A[ARITHION]
    A --> C
    C --> E[Evidence-labelled result]
    E --> S
    S -->|optional configured envelope| Q[SIRM-Security]
    Q --> X[Signed-and-sealed artifact]
~~~

The language-model edge is a future extension. When implemented, a provider may propose a structured task; it will not be the authority for execution or evidence labels. Every proposal must pass the same task schema, capability registry, and resource limits as a direct request.

## Start the local workspace

Requirements: Python 3.11 or newer. The pinned SIRM-Core and SIRM-Security dependencies are installed from their public Git repositories.

Terminal 1 — start the existing SIRM-Core runtime:

~~~bash
python -m pip install "git+https://github.com/RFT-SIRM/SIRM-Core.git@77badf579f305140605f67cd3c3eb4a8bf0f3324"
python -m sirm_core serve
~~~

Terminal 2 — install and start SIRM-Studio:

~~~bash
git clone https://github.com/RFT-SIRM/SIRM-Studio.git
cd SIRM-Studio
python -m pip install -e ".[test]"
python -m sirm_studio serve
~~~

Open **http://127.0.0.1:8770**. Studio expects SIRM-Core at **http://127.0.0.1:8765** by default. Set SIRM_CORE_URL to another loopback URL when required; remote Core URLs are rejected in this build.

Run the tests:

~~~bash
python -m pytest -q
ruff check src tests
~~~

## Enable signed-and-sealed exports

The cryptographic export path is disabled until the operator explicitly supplies key material. Studio never creates production keys automatically and never sends private keys to the browser.

Generate a local key bundle:

~~~bash
python -m sirm_studio keys create --output-dir .sirm-studio-keys
~~~

Configure the Studio process with these paths:

~~~bash
export SIRM_STUDIO_SIGNING_SEED_FILE="$PWD/.sirm-studio-keys/studio-signing.private.seed"
export SIRM_STUDIO_RECIPIENT_KEM_PUBLIC_KEY_FILE="$PWD/.sirm-studio-keys/recipient-kem.public"
python -m sirm_studio serve
~~~

Keep recipient-kem.private.seed and studio-signing.private.seed secret and outside version control. The recipient private seed is needed by the recipient to open the envelope; the Studio signing public key is needed to verify the sender. See [Security and key handling](docs/SECURITY.md) before using real data.

## Operator API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Studio, SIRM-Core, and cryptographic-configuration status. |
| GET | /api/capabilities | The live capability document returned by SIRM-Core. |
| POST | /api/compute | Submit one supported structured mathematical task. |
| POST | /api/verify | Submit canonical proof-object v2 text for dual verification. |
| POST | /api/secure/compute | Compute and return a signed-and-sealed result artifact. |
| POST | /api/secure/verify | Verify a proof object and seal the accepted verification response. |

All endpoints are local operator interfaces. The service binds to loopback only, accepts only the local `127.0.0.1` or `localhost` Host value on its configured port, and rejects upstream redirects. See [API reference](docs/API.md) for request and response examples.

## From research system to commercial integration

SIRM-Studio is intended to become the visible application surface for controlled research workflows and later customer-specific integrations. The credible commercial path is staged:

1. **Technical evaluation:** demonstrate bounded exact calculations, proof-object checking, traceable outcomes, and recipient-bound evidence packaging.
2. **Controlled pilot:** define a narrow customer workflow, input schema, accepted evidence classes, key ownership, retention policy, and operator responsibilities.
3. **Production integration:** only after independent security review, deployment hardening, identity and access controls, operational monitoring, backup/recovery design, and written license grants for every applicable component.

Candidate domains include quantitative research, reproducible engineering calculations, regulated-document evidence workflows, and internal R&D. These are integration targets, not certified or validated use cases. Unsupported financial instruments, arbitrary structural safety analysis, and production-critical calculations must not be represented as supported merely because the stack can perform exact arithmetic.

The licensing boundaries matter: SIRM-Studio, SIRM-Core, and SIRM-Security use BUSL-1.1 with no Additional Use Grant in their current licensed versions; ARITHION is separately licensed under Apache-2.0. See [Commercial and licensing model](docs/COMMERCIAL.md) and each component's own license. A Studio license does not override the licenses of its dependencies.

## Project documents

- [Architecture and trust boundaries](docs/ARCHITECTURE.md)
- [API reference and examples](docs/API.md)
- [Security model and cryptographic lifecycle](docs/SECURITY.md)
- [Local deployment](docs/DEPLOYMENT.md)
- [Commercial integration model](docs/COMMERCIAL.md)
- [Roadmap and release gates](docs/ROADMAP.md)
- [Component and license inventory](NOTICE.md)
- [Changelog](CHANGELOG.md)
- [Security policy](SECURITY.md)

---

<p align="center"><strong>RFT — Resonant Field Theory &nbsp;·&nbsp; SIRM — Synthetic Intelligence Reasoning Model</strong></p>
