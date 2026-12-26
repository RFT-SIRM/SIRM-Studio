# SIRM-Studio API reference

All routes are served by the local Studio process, default address http://127.0.0.1:8770. The service accepts JSON requests only and is loopback-only.

## GET /api/health

Returns Studio, SIRM-Core, security-key, and model-provider status.

Example fields:

~~~json
{
  "service": "SIRM-Studio",
  "version": "0.1.0",
  "status": "READY",
  "deployment": "LOOPBACK_ONLY",
  "core": {
    "status": "READY",
    "service": "SIRM-Core"
  },
  "security": {
    "status": "NOT_CONFIGURED",
    "algorithms": []
  },
  "model_provider": {
    "status": "NOT_CONFIGURED"
  }
}
~~~

READY means that the Core health endpoint reported READY. If Core is unavailable, Studio remains locally reachable and reports DEGRADED.

## GET /api/capabilities

Returns the live SIRM-Core capability document under upstream, plus the Studio route inventory. The Core capability registry is the source of truth; the Studio route list is not a promise that every route is enabled by current configuration.

## POST /api/compute

The request body is the same structured task accepted by SIRM-Core POST /v1/compute.

Exact rational addition example:

~~~json
{
  "kind": "scalar-expression",
  "field": "Q",
  "expression": {
    "op": "add",
    "left": {"op": "q", "numerator": "1", "denominator": "3"},
    "right": {"op": "q", "numerator": "2", "denominator": "5"}
  }
}
~~~

The upstream response is returned with its status, exact result, evidence classification, engine metadata, and trace. Studio does not change the response's evidence label.

## POST /api/verify

The request must contain exactly one field, proof_object, whose value is the canonical ARITHION proof-object v2 JSON text.

~~~json
{
  "proof_object": "{\"format\":\"...\",\"version\":2}"
}
~~~

The abbreviated value above is only a structural illustration, not a valid proof object. Use an actual canonical proof artifact generated for the pinned ARITHION proof-object v2 format.

The response is supplied by SIRM-Core and may be KERNEL_CHECKED, CONDITIONALLY_KERNEL_CHECKED, or REJECTED. The assumptions and checker results remain visible.

## POST /api/secure/compute

Request body: the same task object as POST /api/compute.

Studio forwards the task to SIRM-Core. Only a successful EXACT_COMPUTATION response can be packaged. If SIRM-Security key material is absent, the route returns SECURITY_NOT_CONFIGURED.

Success returns:

- run identifier and original evidence metadata;
- sender and recipient key identifiers;
- algorithm description and associated-data string;
- the canonical SIRM-Security sealed envelope;
- SHA-256 digest of the packaged plaintext;
- plaintext_result_returned=false.

The plaintext mathematical result is not included in this route's response. The encrypted envelope contains the signed evidence package.

## POST /api/secure/verify

Request body: the same proof_object object as POST /api/verify. Only KERNEL_CHECKED and CONDITIONALLY_KERNEL_CHECKED responses can be sealed. The conditional evidence label and assumption counts remain inside the signed payload.

## Errors

Studio uses JSON error objects with a machine-readable error_detail.code. Common HTTP statuses:

| Status | Meaning |
|---|---|
| 400 | Invalid JSON, duplicate fields, floating-point input, malformed task, or invalid proof request |
| 403 | Host header is not the local Studio address and configured port |
| 404 | Unknown Studio route |
| 411 | Missing Content-Length |
| 413 | Request exceeds the configured body or proof limit |
| 415 | Content-Type is not application/json |
| 422 | Upstream request rejected or evidence class is not eligible for secure packaging |
| 502 | SIRM-Core is unavailable, redirects, exceeds the 8 MiB response limit, or returns an unusable response |
| 503 | Secure export is not configured or unavailable |

Studio does not accept JSON floating-point literals for task inputs. Use canonical integer strings for rational numerator and denominator fields, as required by SIRM-Core.
