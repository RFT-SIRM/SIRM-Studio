import json
from http.server import ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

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


@pytest.fixture
def studio_url():
    gateway = StudioGateway(FakeCore(), FakeSecurity())
    server = ThreadingHTTPServer(("127.0.0.1", 0), create_handler(gateway))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:" + str(server.server_address[1])
    try:
        yield base
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_local_http_health_and_compute_routes(studio_url):
    with urlopen(studio_url + "/api/health", timeout=3) as response:
        health = json.loads(response.read())
    assert health["service"] == "SIRM-Studio"
    assert health["core"]["status"] == "READY"

    request = Request(
        studio_url + "/api/compute",
        data=b'{"kind":"scalar-expression"}',
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=3) as response:
        result = json.loads(response.read())
    assert result["status"] == "EXACT_COMPUTATION"


def test_localhost_alias_is_accepted_for_the_bound_port(studio_url):
    port = studio_url.rsplit(":", 1)[1]
    request = Request(studio_url + "/api/health", headers={"Host": f"localhost:{port}"})
    with urlopen(request, timeout=3) as response:
        assert response.status == 200


def test_non_local_host_header_is_rejected(studio_url):
    request = Request(studio_url + "/api/health", headers={"Host": "untrusted.example"})
    with pytest.raises(HTTPError) as error:
        urlopen(request, timeout=3)
    assert error.value.code == 403
    payload = json.loads(error.value.read())
    assert payload["error_detail"]["code"] == "HOST_NOT_ALLOWED"


def test_wrong_host_port_is_rejected(studio_url):
    request = Request(studio_url + "/api/health", headers={"Host": "127.0.0.1:1"})
    with pytest.raises(HTTPError) as error:
        urlopen(request, timeout=3)
    assert error.value.code == 403


def test_jsonp_media_type_is_not_accepted(studio_url):
    request = Request(
        studio_url + "/api/compute",
        data=b'{"kind":"scalar-expression"}',
        headers={"Content-Type": "application/jsonp"},
        method="POST",
    )
    with pytest.raises(HTTPError) as error:
        urlopen(request, timeout=3)
    assert error.value.code == 415
    payload = json.loads(error.value.read())
    assert payload["error_detail"]["code"] == "UNSUPPORTED_MEDIA_TYPE"
