"""Orchestration boundary between the Studio HTTP layer and SIRM-Core."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from sirm_studio import __version__
from sirm_studio.jsonutil import JSONInputError, canonical_json_bytes


MAX_TASK_BYTES = 2 * 1024 * 1024
MAX_CORE_RESPONSE_BYTES = 8 * 1024 * 1024
PROOF_ACCEPTED_STATUSES = {"KERNEL_CHECKED", "CONDITIONALLY_KERNEL_CHECKED"}


class _RejectRedirects(HTTPRedirectHandler):
    """Do not let a loopback Core endpoint redirect the Studio client elsewhere."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class CoreTransportError(RuntimeError):
    """SIRM-Core cannot be reached or returned an invalid response."""


class GatewayError(RuntimeError):
    """A safe, machine-readable Studio API error."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class CoreClient:
    """Small JSON-only client for the loopback SIRM-Core HTTP interface."""

    def __init__(self, base_url: str, timeout_seconds: float = 20.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._opener = build_opener(_RejectRedirects())

    @staticmethod
    def _decode(payload: bytes) -> dict[str, Any]:
        try:
            value = json.loads(payload.decode("utf-8", errors="strict"))
        except (UnicodeDecodeError, ValueError, RecursionError) as exc:
            raise CoreTransportError("SIRM-Core returned an invalid JSON response") from exc
        if not isinstance(value, dict):
            raise CoreTransportError("SIRM-Core response must be a JSON object")
        return value

    @staticmethod
    def _read_response(response: Any) -> dict[str, Any]:
        content_length = response.headers.get("Content-Length")
        if content_length is not None:
            try:
                declared_length = int(content_length)
            except ValueError as exc:
                raise CoreTransportError("SIRM-Core returned an invalid Content-Length") from exc
            if declared_length < 0 or declared_length > MAX_CORE_RESPONSE_BYTES:
                raise CoreTransportError("SIRM-Core response exceeds the 8 MiB response limit")

        payload = response.read(MAX_CORE_RESPONSE_BYTES + 1)
        if len(payload) > MAX_CORE_RESPONSE_BYTES:
            raise CoreTransportError("SIRM-Core response exceeds the 8 MiB response limit")
        return CoreClient._decode(payload)

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        data = canonical_json_bytes(body) if body is not None else None
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = Request(
            self.base_url + path,
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with self._opener.open(request, timeout=self.timeout_seconds) as response:
                return response.status, self._read_response(response)
        except HTTPError as exc:
            if 300 <= exc.code < 400:
                raise CoreTransportError(
                    "SIRM-Core redirect responses are rejected"
                ) from exc
            return exc.code, self._read_response(exc)
        except (URLError, TimeoutError, OSError) as exc:
            raise CoreTransportError(
                "SIRM-Core is unavailable; start its local service and check SIRM_CORE_URL"
            ) from exc

    def get(self, path: str) -> tuple[int, dict[str, Any]]:
        return self._request("GET", path)

    def post(self, path: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        return self._request("POST", path, body)


class StudioGateway:
    """Compose Core operations and optional SIRM-Security result packaging."""

    def __init__(self, core: CoreClient, security: Any) -> None:
        self.core = core
        self.security = security

    def health(self) -> dict[str, Any]:
        try:
            status_code, core_health = self.core.get("/v1/health")
            core_ready = status_code == 200 and core_health.get("status") == "READY"
            core_state = {
                "status": "READY" if core_ready else "DEGRADED",
                "service": core_health.get("service", "SIRM-Core"),
                "version": core_health.get("version"),
                "arithion": core_health.get("arithion"),
                "audit": core_health.get("audit"),
            }
        except CoreTransportError as exc:
            core_ready = False
            core_state = {"status": "NOT_CONNECTED", "detail": str(exc)}

        return {
            "service": "SIRM-Studio",
            "version": __version__,
            "status": "READY" if core_ready else "DEGRADED",
            "deployment": "LOOPBACK_ONLY",
            "core": core_state,
            "security": self.security.status(),
            "model_provider": {
                "status": "NOT_CONFIGURED",
                "detail": (
                    "The provider-neutral extension point exists upstream; live "
                    "provider adapters are not part of this release."
                ),
            },
        }

    def capabilities(self) -> dict[str, Any]:
        try:
            status_code, document = self.core.get("/v1/capabilities")
        except CoreTransportError as exc:
            raise GatewayError(503, "CORE_UNAVAILABLE", str(exc)) from exc
        if status_code != 200:
            raise GatewayError(
                503,
                "CORE_CAPABILITIES_UNAVAILABLE",
                "SIRM-Core did not return capabilities",
            )
        return {
            "service": "SIRM-Studio",
            "schema_version": 1,
            "upstream": document,
            "studio_routes": [
                "compute",
                "verify-proof-object-v2",
                "secure-compute",
                "secure-verify-proof-object-v2",
            ],
            "model_provider": "NOT_CONFIGURED",
        }

    @staticmethod
    def _validate_task(task: Any) -> dict[str, Any]:
        if not isinstance(task, dict):
            raise GatewayError(400, "INVALID_TASK", "task must be a JSON object")
        try:
            encoded = canonical_json_bytes(task)
        except JSONInputError as exc:
            raise GatewayError(400, "INVALID_TASK", str(exc)) from exc
        if len(encoded) > MAX_TASK_BYTES:
            raise GatewayError(413, "TASK_TOO_LARGE", "task exceeds the 2 MiB request limit")
        return task

    def compute(self, task: Any) -> tuple[int, dict[str, Any]]:
        task_object = self._validate_task(task)
        try:
            return self.core.post("/v1/compute", task_object)
        except CoreTransportError as exc:
            raise GatewayError(502, "CORE_UNAVAILABLE", str(exc)) from exc

    def verify(self, proof_object: Any) -> tuple[int, dict[str, Any]]:
        if not isinstance(proof_object, str):
            raise GatewayError(
                400,
                "INVALID_PROOF_OBJECT",
                "proof_object must be canonical JSON text",
            )
        if len(proof_object.encode("utf-8")) > MAX_TASK_BYTES:
            raise GatewayError(413, "PROOF_TOO_LARGE", "proof object exceeds the 2 MiB limit")
        try:
            return self.core.post(
                "/v1/verify/proof-object-v2",
                {"proof_object": proof_object},
            )
        except CoreTransportError as exc:
            raise GatewayError(502, "CORE_UNAVAILABLE", str(exc)) from exc

    def secure_compute(self, task: Any) -> dict[str, Any]:
        status_code, response = self.compute(task)
        if status_code != 200:
            raise GatewayError(
                status_code,
                str(response.get("error_detail", {}).get("code", "COMPUTATION_REJECTED")),
                str(response.get("error", "SIRM-Core rejected the computation")),
            )
        if response.get("status") != "EXACT_COMPUTATION":
            raise GatewayError(
                422,
                "UNEXPECTED_EVIDENCE_CLASS",
                "Only an EXACT_COMPUTATION response can use the secure-compute route",
            )
        return self._seal_response("exact-computation", response)

    def secure_verify(self, proof_object: Any) -> dict[str, Any]:
        status_code, response = self.verify(proof_object)
        if status_code != 200:
            raise GatewayError(
                status_code,
                str(response.get("error_detail", {}).get("code", "PROOF_REJECTED")),
                str(response.get("error", "SIRM-Core rejected the proof object")),
            )
        if response.get("status") not in PROOF_ACCEPTED_STATUSES:
            raise GatewayError(
                422,
                "PROOF_NOT_ACCEPTED",
                "SIRM-Core did not return an accepted proof-verification evidence class",
            )
        return self._seal_response("proof-verification", response)

    def _seal_response(self, kind: str, response: dict[str, Any]) -> dict[str, Any]:
        if not self.security.enabled:
            raise GatewayError(
                503,
                "SECURITY_NOT_CONFIGURED",
                (
                    "Configure the Studio signing seed and recipient KEM public key "
                    "to enable secure exports"
                ),
            )
        run_id = response.get("run_id")
        if not isinstance(run_id, str) or not run_id:
            raise GatewayError(
                502,
                "CORE_RESPONSE_INVALID",
                "SIRM-Core response has no run identifier",
            )

        package = {
            "format": "sirm-studio-evidence-package",
            "version": 1,
            "kind": kind,
            "created_at_utc": datetime.now(UTC).isoformat(),
            "core_response": response,
        }
        payload = canonical_json_bytes(package)
        associated_data = f"SIRM-Studio/evidence/v1/{kind}/{run_id}".encode("ascii")
        try:
            sealed = self.security.seal(payload, associated_data=associated_data)
        except (OSError, TypeError, ValueError) as exc:
            raise GatewayError(
                503,
                "SECURE_EXPORT_FAILED",
                "SIRM-Security could not seal the evidence package",
            ) from exc

        evidence = response.get("evidence")
        return {
            "status": "SEALED",
            "run_id": run_id,
            "evidence": evidence,
            "engine": response.get("engine"),
            "sealed_artifact": sealed,
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "payload_format": package["format"],
            "payload_version": package["version"],
            "plaintext_result_returned": False,
        }
