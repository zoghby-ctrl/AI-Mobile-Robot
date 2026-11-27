#!/usr/bin/env python3
"""DISPOSABLE FIXTURE - this is NOT the simulator.

A tiny stand-in that follows protocols/README.md so the black-box checks can be
developed and run before the real simulator (issue #21) merges. Delete or ignore
it once the checks pass against the real simulator.

Standard library only. Binds to loopback.

    python3 pc/qa/fixtures/fake_sim.py --port 8765
"""
import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HEARTBEAT_TIMEOUT_MS = 1000
ENVELOPE = {"version", "seq", "timestamp_ms", "expires_ms", "action", "confidence"}
ACTION_ARGS = {
    "stop": set(), "move": {"linear_mps"}, "turn": {"angular_rps"},
    "look": {"pan_deg", "tilt_deg"}, "gesture": {"gesture"},
    "speak": {"text"}, "set_emotion": {"emotion"},
}
GESTURES = {"wave", "greeting", "none"}
EMOTIONS = {"idle", "happy", "thinking", "confused", "alert", "sad"}
RANGES = {"linear_mps": (-0.25, 0.25), "angular_rps": (-0.8, 0.8),
          "pan_deg": (-60, 60), "tilt_deg": (-30, 30)}


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_int(v):
    return _is_num(v) and (isinstance(v, int) or v.is_integer())


def schema_valid(cmd):
    if not isinstance(cmd, dict):
        return False
    action = cmd.get("action")
    if not isinstance(action, str) or action not in ACTION_ARGS:
        return False
    if set(cmd) - (ENVELOPE | ACTION_ARGS[action]):
        return False
    required = {"version", "seq", "timestamp_ms", "expires_ms", "action"} | ACTION_ARGS[action]
    if not required <= set(cmd):
        return False
    if not (_is_int(cmd["version"]) and cmd["version"] == 1):
        return False
    if not (_is_int(cmd["seq"]) and cmd["seq"] >= 0):
        return False
    if not (_is_int(cmd["timestamp_ms"]) and cmd["timestamp_ms"] >= 0):
        return False
    if not (_is_int(cmd["expires_ms"]) and 1 <= cmd["expires_ms"] <= 2000):
        return False
    if "confidence" in cmd and not (_is_num(cmd["confidence"]) and 0 <= cmd["confidence"] <= 1):
        return False
    for key, (low, high) in RANGES.items():
        if key in cmd and not (_is_num(cmd[key]) and low <= cmd[key] <= high):
            return False
    if "gesture" in cmd and cmd["gesture"] not in GESTURES:
        return False
    if "emotion" in cmd and cmd["emotion"] not in EMOTIONS:
        return False
    if "text" in cmd and not (isinstance(cmd["text"], str) and len(cmd["text"]) <= 240):
        return False
    return True


class Sim:
    def __init__(self):
        self.lock = threading.Lock()
        self.status = {"simulated": True, "heartbeat_ok": False, "moving": False,
                       "linear_mps": 0.0, "angular_rps": 0.0, "last_action": None,
                       "last_seq": None, "emotion": "idle"}
        self.heartbeat_at = None
        self.motion_until = None

    def _halt(self):
        self.status.update(moving=False, linear_mps=0.0, angular_rps=0.0)
        self.motion_until = None

    def _tick(self, mono):
        ok = self.heartbeat_at is not None and mono - self.heartbeat_at < HEARTBEAT_TIMEOUT_MS
        self.status["heartbeat_ok"] = ok
        if not ok or (self.motion_until is not None and mono >= self.motion_until):
            self._halt()

    @staticmethod
    def _ack(http, reason=None):
        return http, {"accepted": reason is None, "reason": reason}

    def get_status(self):
        with self.lock:
            self._tick(time.monotonic() * 1000)
            return 200, dict(self.status)

    def post(self, path, raw):
        with self.lock:
            mono = time.monotonic() * 1000
            unix = int(time.time() * 1000)
            self._tick(mono)
            try:
                body = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return self._ack(400, "invalid_json")
            if path == "/heartbeat":
                if not isinstance(body, dict) or body:
                    return self._ack(400, "invalid_heartbeat")
                self.heartbeat_at = mono
                self.status["heartbeat_ok"] = True
                return self._ack(200)
            if not schema_valid(body):
                return self._ack(400, "invalid_command")
            action = body["action"]
            if action == "stop":
                self._halt()
                self.status["last_action"] = "stop"
                return self._ack(200)
            if action in ("look", "speak"):
                return self._ack(409, "unsupported_action")
            last = self.status["last_seq"]
            if last is not None and body["seq"] <= last:
                return self._ack(409, "duplicate_seq")
            if action in ("move", "turn"):
                if body["timestamp_ms"] > unix:
                    return self._ack(409, "future_command")
                remaining = body["expires_ms"] - (unix - body["timestamp_ms"])
                if remaining <= 0:
                    return self._ack(409, "expired_command")
                if not self.status["heartbeat_ok"]:
                    return self._ack(409, "heartbeat_timeout")
                self.motion_until = mono + remaining
                lin = float(body["linear_mps"]) if action == "move" else 0.0
                ang = float(body["angular_rps"]) if action == "turn" else 0.0
                self.status.update(linear_mps=lin, angular_rps=ang,
                                   moving=lin != 0 or ang != 0)
            if action == "set_emotion":
                self.status["emotion"] = body["emotion"]
            self.status["last_action"] = action
            self.status["last_seq"] = body["seq"]
            return self._ack(200)


def make_handler(sim, verbose):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, http, payload):
            data = json.dumps(payload).encode()
            self.send_response(http)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/status":
                self._send(*sim.get_status())
            else:
                self._send(404, {"accepted": False, "reason": "not_found"})

        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if self.path in ("/heartbeat", "/command"):
                self._send(*sim.post(self.path, raw))
            else:
                self._send(404, {"accepted": False, "reason": "not_found"})

        def log_message(self, fmt, *args):
            if verbose:
                super().log_message(fmt, *args)

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(Sim(), args.verbose))
    print(f"fake_sim (DISPOSABLE FIXTURE) listening on http://{args.host}:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
