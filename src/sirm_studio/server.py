"""Loopback-only HTTP server and static operator dashboard."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from typing import Any
from urllib.parse import urlsplit

import sirm_studio.gateway as core_gateway
import sirm_studio.jsonutil as jsonutil


MAX_HTTP_BODY_BYTES = core_gateway.MAX_TASK_BYTES + 64 * 1024


def _json_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        indent=2,
    ).encode("utf-8")


def create_handler(gateway: core_gateway.StudioGateway):
    class StudioRequestHandler(BaseHTTPRequestHandler):
        server_version = "SIRM-Studio"
        sys_version = ""

        def _send(
            self,
            status_code: int,
            payload: bytes,
            content_type: str,
        ) -> None:
            self.send_response(status_code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data:; "
                "style-src 'self' 'unsafe-inline'; "
                "script-src 'self' 'unsafe-inline'; connect-src 'self'; "
                "object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
            )
            self.end_headers()
            self.wfile.write(payload)

        def _send_json(self, status_code: int, payload: dict[str, Any]) -> None:
            self._send(status_code, _json_bytes(payload), "application/json; charset=utf-8")

        def _local_host_allowed(self) -> bool:
            host_header = self.headers.get("Host")
            if not host_header or host_header != host_header.strip():
                return False
            try:
                parsed = urlsplit("//" + host_header)
                hostname = parsed.hostname
                supplied_port = parsed.port
            except ValueError:
                return False
            if (
                hostname not in {"127.0.0.1", "localhost"}
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
            ):
                return False
            effective_port = supplied_port if supplied_port is not None else 80
            return effective_port == self.server.server_port

        def _error(self, status_code: int, code: str, message: str) -> None:
            self._send_json(
                status_code,
                {
                    "status": "REJECTED",
                    "error": message,
                    "error_detail": {
                        "code": code,
                        "phase": "studio_gateway",
                        "retryable": status_code in {502, 503, 504},
                    },
                },
            )

        def do_GET(self) -> None:
            if not self._local_host_allowed():
                self._error(403, "HOST_NOT_ALLOWED", "Host must target the local Studio address")
                return
            path = urlsplit(self.path).path
            if path in {"/", "/ui", "/index.html"}:
                html = files("sirm_studio").joinpath("static/index.html").read_bytes()
                self._send(200, html, "text/html; charset=utf-8")
                return
            if path == "/api/health":
                self._send_json(200, gateway.health())
                return
            if path == "/api/capabilities":
                try:
                    self._send_json(200, gateway.capabilities())
                except core_gateway.GatewayError as exc:
                    self._error(exc.status_code, exc.code, str(exc))
                return
            self._error(404, "ENDPOINT_NOT_FOUND", "unknown Studio endpoint")

        def do_POST(self) -> None:
            if not self._local_host_allowed():
                self._error(403, "HOST_NOT_ALLOWED", "Host must target the local Studio address")
                return
            path = urlsplit(self.path).path
            if path not in {
                "/api/compute",
                "/api/verify",
                "/api/secure/compute",
                "/api/secure/verify",
            }:
                self._error(404, "ENDPOINT_NOT_FOUND", "unknown Studio endpoint")
                return

            content_type = self.headers.get("Content-Type", "")
            media_type = content_type.partition(";")[0].strip().lower()
            if media_type != "application/json":
                self._error(415, "UNSUPPORTED_MEDIA_TYPE", "Content-Type must be application/json")
                return

            length_text = self.headers.get("Content-Length")
            if length_text is None:
                self._error(411, "CONTENT_LENGTH_REQUIRED", "Content-Length is required")
                return
            try:
                length = int(length_text)
            except ValueError:
                self._error(400, "INVALID_CONTENT_LENGTH", "Content-Length must be an integer")
                return
            if length < 0 or length > MAX_HTTP_BODY_BYTES:
                self._error(
                    413,
                    "HTTP_BODY_LIMIT_EXCEEDED",
                    "request body exceeds the configured limit",
                )
                return

            raw = self.rfile.read(length)
            if len(raw) != length:
                self._error(
                    400,
                    "INCOMPLETE_REQUEST_BODY",
                    "request body ended before Content-Length",
                )
                return
            try:
                body = jsonutil.loads_request(raw)
            except jsonutil.JSONInputError as exc:
                self._error(400, "INVALID_JSON", str(exc))
                return

            try:
                if path in {"/api/compute", "/api/secure/compute"}:
                    if path == "/api/compute":
                        status, result = gateway.compute(body)
                    else:
                        result = gateway.secure_compute(body)
                        status = 200
                    self._send_json(status, result)
                    return

                if not isinstance(body, dict) or set(body) != {"proof_object"}:
                    self._error(400, "INVALID_PROOF_REQUEST", "body must contain only proof_object")
                    return
                if path == "/api/verify":
                    status, result = gateway.verify(body["proof_object"])
                    self._send_json(status, result)
                else:
                    self._send_json(200, gateway.secure_verify(body["proof_object"]))
            except core_gateway.GatewayError as exc:
                self._error(exc.status_code, exc.code, str(exc))
            except (TypeError, ValueError) as exc:
                self._error(400, "INVALID_REQUEST", str(exc))

        def log_message(self, format: str, *args: Any) -> None:
            # Avoid logging request paths, query strings, headers, or payloads.
            print("SIRM-Studio HTTP request handled.")

    return StudioRequestHandler


def serve(
    gateway: core_gateway.StudioGateway,
    *,
    host: str = "127.0.0.1",
    port: int = 8770,
) -> None:
    if host != "127.0.0.1":
        raise ValueError("this release can bind only to 127.0.0.1")
    server = ThreadingHTTPServer((host, port), create_handler(gateway))
    server.daemon_threads = True
    print(f"SIRM-Studio: http://{host}:{port}")
    print("SIRM-Core: " + gateway.core.base_url)
    print("Network binding: loopback only")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
