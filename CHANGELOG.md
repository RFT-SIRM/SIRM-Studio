# Changelog

All notable changes to SIRM-Studio are documented here.

## 0.1.0 — Local computation and evidence workspace

- Establishes the local SIRM-Studio application gateway and browser operator workspace.
- Integrates the pinned SIRM-Core runtime and its ARITHION-backed exact computation and proof-verification routes.
- Adds optional ML-DSA-87 signed and ML-KEM-1024 recipient-sealed evidence packages through SIRM-Security.
- Enforces loopback Host validation, exact JSON media-type checks, bounded upstream response reads, and redirect rejection.
- Adds regression coverage for HTTP intake, upstream transport, command-line port validation, and signed-and-sealed round trips.
- Adds live CI integration checks against the pinned SIRM-Core service for exact Q and Q(i) computations.
- Publishes architecture, API, deployment, security, licensing, commercial-scope, and release-gate documentation.
- External provider adapters, public multi-user hosting, and production network deployment remain outside this release.
