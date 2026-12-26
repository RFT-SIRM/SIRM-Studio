import json
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.request import Request, urlopen

from sirm_studio.gateway import StudioGateway
from sirm_studio.server import create_handler


class FakeCore:
    def get(self, path):
        if path == "/v1/health":
            return 200, {"service": "SIRM-Core", "status": "READY"}
        return 200, {"service": "SIRM-Core", "capabilities": []}

    def post(self, path, body):
        return 200, {
            "run_id": "http-run",
            "status": "EXACT_COMPUTATION",
            "result": {"numerator": "11", "denominator": "15"},
            "trace": [],
        }


class FakeSecurity:
    enabled = False

    def status(self):
        return {"status": "NOT_CONFIGURED"}


def test_local_http_health_and_compute_routes():
    gateway = StudioGateway(FakeCore(), FakeSecurity())
    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(gateway))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:" + str(server.server_address[1])
    try:
        with urlopen(base + "/api/health", timeout=3) as response:
            health = json.loads(response.read())
        assert health["service"] == "SIRM-Studio"
        assert health["core"]["status"] == "READY"

        request = Request(
            base + "/api/compute",
            data=b'{"kind":"scalar-expression"}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=3) as response:
            result = json.loads(response.read())
        assert result["status"] == "EXACT_COMPUTATION"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
