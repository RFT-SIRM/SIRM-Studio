import pytest

from sirm_studio.gateway import GatewayError, StudioGateway


class FakeCore:
    def __init__(self, compute_response=None, proof_response=None):
        self.compute_response = compute_response or (
            200,
            {
                "run_id": "run-001",
                "status": "EXACT_COMPUTATION",
                "result": {"numerator": "11", "denominator": "15"},
                "evidence": {"label": "EXACT_COMPUTATION"},
                "engine": {"name": "ARITHION", "version": "0.2.1"},
                "trace": [],
            },
        )
        self.proof_response = proof_response or (
            200,
            {
                "run_id": "proof-001",
                "status": "KERNEL_CHECKED",
                "evidence": {"label": "KERNEL_CHECKED", "assumption_count": 0},
                "engine": {"name": "ARITHION"},
                "trace": [],
            },
        )
        self.calls = []

    def get(self, path):
        self.calls.append(("GET", path))
        if path == "/v1/health":
            return 200, {"service": "SIRM-Core", "status": "READY"}
        if path == "/v1/capabilities":
            return 200, {"service": "SIRM-Core", "capabilities": []}
        raise AssertionError(path)

    def post(self, path, body):
        self.calls.append(("POST", path, body))
        if path == "/v1/compute":
            return self.compute_response
        if path == "/v1/verify/proof-object-v2":
            return self.proof_response
        raise AssertionError(path)


class FakeSecurity:
    enabled = True

    def status(self):
        return {"status": "READY"}

    def seal(self, payload, *, associated_data):
        return {
            "sender_key_id": "sender-id",
            "recipient_key_id": "recipient-id",
            "associated_data": associated_data.decode("ascii"),
            "envelope": {"ciphertext": "test-only-envelope"},
            "payload_length": len(payload),
        }


def test_health_reports_upstream_state_without_claiming_provider_connection():
    core = FakeCore()
    gateway = StudioGateway(core, FakeSecurity())
    health = gateway.health()
    assert health["status"] == "READY"
    assert health["core"]["status"] == "READY"
    assert health["model_provider"]["status"] == "NOT_CONFIGURED"


def test_capabilities_are_forwarded_from_core():
    gateway = StudioGateway(FakeCore(), FakeSecurity())
    document = gateway.capabilities()
    assert document["upstream"]["service"] == "SIRM-Core"
    assert "secure-compute" in document["studio_routes"]


def test_compute_forwards_structured_task_without_relabelling_evidence():
    core = FakeCore()
    gateway = StudioGateway(core, FakeSecurity())
    status, result = gateway.compute({"kind": "scalar-expression"})
    assert status == 200
    assert result["status"] == "EXACT_COMPUTATION"
    assert core.calls[0] == ("POST", "/v1/compute", {"kind": "scalar-expression"})


def test_secure_compute_returns_envelope_not_plaintext_result():
    gateway = StudioGateway(FakeCore(), FakeSecurity())
    result = gateway.secure_compute({"kind": "scalar-expression"})
    assert result["status"] == "SEALED"
    assert result["plaintext_result_returned"] is False
    assert "result" not in result
    assert result["sealed_artifact"]["envelope"]["ciphertext"] == "test-only-envelope"


def test_secure_compute_fails_closed_when_key_material_is_absent():
    class DisabledSecurity:
        enabled = False

        def status(self):
            return {"status": "NOT_CONFIGURED"}

    gateway = StudioGateway(FakeCore(), DisabledSecurity())
    with pytest.raises(GatewayError, match="Configure"):
        gateway.secure_compute({"kind": "scalar-expression"})


def test_secure_compute_never_seals_rejected_or_unexpected_evidence():
    core = FakeCore(
        compute_response=(
            200,
            {"run_id": "run-002", "status": "UNSUPPORTED", "error": "operation unavailable"},
        )
    )
    gateway = StudioGateway(core, FakeSecurity())
    with pytest.raises(GatewayError, match="EXACT_COMPUTATION"):
        gateway.secure_compute({"kind": "scalar-expression"})


def test_secure_verify_preserves_conditional_evidence_class():
    proof = {
        "run_id": "proof-conditional",
        "status": "CONDITIONALLY_KERNEL_CHECKED",
        "evidence": {"label": "CONDITIONALLY_KERNEL_CHECKED", "assumption_count": 1},
        "trace": [],
    }
    core = FakeCore(proof_response=(200, proof))
    gateway = StudioGateway(core, FakeSecurity())
    result = gateway.secure_verify('{"format":"proof-object-v2"}')
    assert result["status"] == "SEALED"
    assert result["evidence"]["label"] == "CONDITIONALLY_KERNEL_CHECKED"
    assert core.calls[0] == (
        "POST",
        "/v1/verify/proof-object-v2",
        {"proof_object": '{"format":"proof-object-v2"}'},
    )


def test_verify_rejects_non_text_proof_object():
    gateway = StudioGateway(FakeCore(), FakeSecurity())
    with pytest.raises(GatewayError, match="canonical JSON text"):
        gateway.verify({"not": "text"})
