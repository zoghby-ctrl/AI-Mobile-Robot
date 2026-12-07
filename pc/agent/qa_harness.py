"""Shared offline helpers for the Egyptian Arabic Q&A checks (issue #47).

Everything here is loopback-only and needs no model, network or hardware.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Thread

FIXTURES = Path(__file__).with_name("fixtures") / "qa_examples.json"


def load_examples() -> dict:
    return json.loads(FIXTURES.read_text(encoding="utf-8"))


def fake_backend_for(behavior: str, text: str = ""):
    """Return an injectable ``fake_backend`` that misbehaves in one named way."""

    def backend(**_kwargs):
        if behavior == "raise":
            raise RuntimeError("Simulated model failure")
        if behavior == "timeout":
            raise TimeoutError("Simulated model timeout")
        if behavior == "empty":
            return ""
        if behavior == "whitespace":
            return " \n\t "
        if behavior == "none":
            return None
        if behavior == "text":
            return text
        raise ValueError(f"Unknown fake behavior: {behavior}")

    return backend


class StubState:
    def __init__(self):
        self.payloads = []
        self.slow_request_received = Event()
        self.release_slow_request = Event()


@contextmanager
def ollama_stub(ok_text: str):
    """Loopback Ollama-compatible server.

    POST /api/chat answers ``ok_text``; /empty returns blank content; /error
    returns HTTP 500; /slow accepts the request and holds the reply back.
    Yields ``(base_url, state)``.
    """
    state = StubState()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def _send(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            state.payloads.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            if self.path == "/slow":
                state.slow_request_received.set()
                state.release_slow_request.wait(5)
                return
            if self.path == "/empty":
                self._send(200, {"message": {"content": ""}})
            elif self.path == "/error":
                self._send(500, {"error": "Simulated server error"})
            else:
                self._send(200, {"message": {"content": ok_text}})

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", state
        finally:
            state.release_slow_request.set()
            server.shutdown()
            worker.join()


STUB_PATHS = {"empty": "/empty", "error": "/error", "slow": "/slow"}
