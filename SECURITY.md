# Security policy

## Scope

This repository is an early local-first integration gateway. It is not a hardened public network service.

## Reporting a vulnerability

Do not publish private keys, customer data, access tokens, or an exploitable proof of concept in a public issue. Use GitHub's private vulnerability reporting for this repository if it is enabled. Otherwise contact the repository owner through the public RFT-SIRM GitHub profile and request a private reporting route.

Include the affected commit, Python version, operating system, exact reproduction steps, and observed impact. Redact secrets and customer information.

## Supported security expectations

- The Studio HTTP listener must bind to loopback and validate the Host header against the local address and configured port.
- The Core service URL must also be loopback in this release; redirects are rejected and upstream response bodies are capped at 8 MiB.
- JSON POST routes require the application/json media type.
- Private seeds must remain outside version control and have restrictive filesystem permissions.
- Provider output is not trusted input and no model-provider adapter is enabled by default.
- A successful exact computation is not a theorem.
- A cryptographic envelope protects and authenticates bytes under its configured keys; it does not establish the real-world identity of a key owner.

## Known deployment limitations

There is no Studio authentication, authorization, tenant separation, TLS termination, remote-access gateway, key rotation service, hardware-backed key custody, or independent security audit in this release. Do not expose the service directly to an untrusted network or use it as a production security boundary.
