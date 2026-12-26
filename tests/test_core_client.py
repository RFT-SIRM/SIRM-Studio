from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.error import HTTPError

import pytest

from sirm_studio.gateway import CoreClient, CoreTransportError, MAX_CORE_RESPONSE_BYTES


class RedirectAndLimitHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/target")
            self.end_headers()
            return
        if self.path == "/oversized":
            self.send_response(200)
            self.send_header("Content-Length", str(MAX_CORE_RESPONSE_BYTES + 1))
            self.end_headers()
            return
        if self.path == "/target":
            self.server.target_hits += 1
            payload = b'{"status":"SHOULD_NOT_BE_REACHED"}'
            self.send_response(200)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        return


def test_core_client_rejects_redirects_without_following_them():
    server = ThreadingHTTPServer(("127.0.0.1", 0), RedirectAndLimitHandler)
    server.target_hits = 0
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        client = CoreClient("http://127.0.0.1:" + str(server.server_address[1]))
        with pytest.raises(CoreTransportError, match="redirect"):
            client.get("/redirect")
        assert server.target_hits == 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def test_core_client_rejects_oversized_response_before_reading_body():
    server = ThreadingHTTPServer(("127.0.0.1", 0), RedirectAndLimitHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        client = CoreClient("http://127.0.0.1:" + str(server.server_address[1]))
        with pytest.raises(CoreTransportError, match="8 MiB"):
            client.get("/oversized")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
