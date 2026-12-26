"""End-to-end checks against the pinned SIRM-Core service started by CI."""

from __future__ import annotations

import json
import os
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import Request, urlopen

import pytest

from sirm_studio.config import Settings
from sirm_studio.gateway import CoreClient, StudioGateway
from sirm_studio.security import SecurityMaterial
from sirm_studio.server import create_handler


pytestmark = pytest.mark.skipif(
    os.environ.get("SIRM_STUDIO_INTEGRATION") != "1",
    reason="live SIRM-Core integration is enabled in CI",
)


@pytest.fixture
def studio_url():
    settings = Settings()
    gateway = StudioGateway(
        CoreClient(settings.core_url, settings.timeout_seconds),
        SecurityMaterial.from_settings(settings),
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(gateway))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def _post_task(studio_url: str, task: dict) -> dict:
    request = Request(
        studio_url + "/api/compute",
        data=json.dumps(task, separators=(",", ":")).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=15) as response:
        return json.loads(response.read())


def test_live_health_and_capability_inventory(studio_url):
    with urlopen(studio_url + "/api/health", timeout=5) as response:
        health = json.loads(response.read())
    assert health["core"]["status"] == "READY"
    assert health["core"]["arithion"]["version"] == "0.2.1"

    with urlopen(studio_url + "/api/capabilities", timeout=5) as response:
        document = json.loads(response.read())
    capability_ids = {item["id"] for item in document["upstream"]["capabilities"]}
    assert "scalar-expression:Q" in capability_ids
    assert "matrix:trace:Q(i)" in capability_ids


def test_live_studio_api_computes_exact_rational_sum(studio_url):
    result = _post_task(
        studio_url,
        {
            "kind": "scalar-expression",
            "field": "Q",
            "expression": {
                "op": "add",
                "left": {"op": "q", "numerator": "1", "denominator": "3"},
                "right": {"op": "q", "numerator": "2", "denominator": "5"},
            },
        },
    )
    assert result["status"] == "EXACT_COMPUTATION"
    assert result["result"]["value"] == {"numerator": "11", "denominator": "15"}
    assert result["engine"]["version"] == "0.2.1"
    assert result["trace"]


def test_live_studio_api_computes_gaussian_rational_trace(studio_url):
    def q(numerator, denominator="1"):
        return {"numerator": str(numerator), "denominator": str(denominator)}

    zero = {"real": q(0), "imag": q(0)}
    result = _post_task(
        studio_url,
        {
            "kind": "matrix",
            "operation": "trace",
            "field": "Q(i)",
            "left": [
                [{"real": q(1), "imag": q(1)}, zero],
                [zero, {"real": q(3), "imag": q(-1)}],
            ],
        },
    )
    assert result["status"] == "EXACT_COMPUTATION"
    assert result["result"]["value"] == {"real": q(4), "imag": q(0)}
    assert result["engine"]["version"] == "0.2.1"
