"""Laptop robot simulator (issue #21). Python 3.11+, standard library only.

Run:  python pc/simulator/simulator.py [--port 8765]
Binds to 127.0.0.1 only. All state is in memory; movement is simulated.
"""
import argparse
import json
import logging
import math
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import RLock

log = logging.getLogger("simulator")

DEFAULT_PORT = 8765
MAX_REQUEST_BYTES = 16 * 1024  # Maximum accepted HTTP request body (16 KiB)
HEARTBEAT_WINDOW_S = 1.0
MAX_LINEAR_MPS = 0.5
MAX_ANGULAR_RPS = 1.5
GESTURES = ("wave", "greeting", "none")
COMMANDS = ("stop", "move", "turn", "gesture", "set_emotion")


class Clock:
    """Injectable clock: wall time (Unix ms) for timestamps, monotonic for lifetimes."""

    def monotonic(self):
        return time.monotonic()

    def unix_ms(self):
        return int(time.time() * 1000)


class Rejected(Exception):
    def __init__(self, http_status, reason):
        self.http_status, self.reason = http_status, reason


def _bad(reason):
    return Rejected(400, reason)


def _refuse(reason):
    return Rejected(409, reason)


def _int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _num(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


class Simulator:
    def __init__(self, clock=None):
        self.clock = clock or Clock()
        self.lock = RLock()
        self.last_heartbeat = None
        self.hb_lost_logged = False
        self.linear = 0.0
        self.angular = 0.0
        self.motion_deadline = None
        self.last_action = None
        self.last_seq = None
        self.emotion = "idle"

    def _heartbeat_ok(self, now):
        return (self.last_heartbeat is not None
                and now - self.last_heartbeat <= HEARTBEAT_WINDOW_S)

    def _halt(self):
        self.linear = self.angular = 0.0
        self.motion_deadline = None

    def _tick(self):
        now = self.clock.monotonic()
        moving = self.linear != 0.0 or self.angular != 0.0
        if self.last_heartbeat is not None and not self._heartbeat_ok(now):
            if not self.hb_lost_logged:
                self.hb_lost_logged = True
                log.info("action=watchdog_stop was_moving=%s", moving)
            self._halt()
        elif moving and self.motion_deadline is not None and now >= self.motion_deadline:
            log.info("action=motion_expired")
            self._halt()
        return now

    def heartbeat(self, body):
        with self.lock:
            if body != {}:
                log.info("action=heartbeat_rejected reason=invalid_heartbeat")
                return 400, {"accepted": False, "reason": "invalid_heartbeat"}
            now = self._tick()
            if not self._heartbeat_ok(now) and self.last_heartbeat is not None:
                log.info("action=heartbeat_restored (a fresh command is required to move)")
            self.last_heartbeat = now
            self.hb_lost_logged = False
            log.debug("action=heartbeat_received")
            return 200, {"accepted": True, "reason": None}

    def status(self):
        with self.lock:
            now = self._tick()
            return {
                "simulated": True,
                "heartbeat_ok": self._heartbeat_ok(now),
                "moving": self.linear != 0.0 or self.angular != 0.0,
                "linear_mps": self.linear,
                "angular_rps": self.angular,
                "last_action": self.last_action,
                "last_seq": self.last_seq,
                "emotion": self.emotion,
            }

    def command(self, body):
        with self.lock:
            try:
                name, seq = self._apply(body)
            except Rejected as r:
                log.info("action=command_rejected http=%d reason=%s", r.http_status, r.reason)
                return r.http_status, {"accepted": False, "reason": r.reason}
            log.info("action=command_accepted type=%s seq=%s linear_mps=%s angular_rps=%s emotion=%s",
                     name, seq, self.linear, self.angular, self.emotion)
            return 200, {"accepted": True, "reason": None}

    def _apply(self, body):
        now = self._tick()
        name, seq, ts, expires, params = self._parse(body)

        if name == "stop":
            self._halt()
            self.last_action = "stop"
            return name, seq

        age_ms = self.clock.unix_ms() - ts
        if age_ms < 0:
            raise _refuse("future_timestamp")
        remaining_ms = expires - age_ms
        if remaining_ms <= 0:
            raise _refuse("expired")
        if self.last_seq is not None and seq <= self.last_seq:
            raise _refuse("duplicate_seq")
        if not self._heartbeat_ok(now):
            raise _refuse("heartbeat_timeout")

        if name == "move":
            self.linear, self.angular = params["linear_mps"], 0.0
        elif name == "turn":
            self.linear, self.angular = 0.0, params["angular_rps"]
        elif name == "set_emotion":
            self.emotion = params["emotion"]
        if name in ("move", "turn"):
            self.motion_deadline = now + remaining_ms / 1000.0
            if self.linear == 0.0 and self.angular == 0.0:
                self.motion_deadline = None
        self.last_action, self.last_seq = name, seq
        return name, seq

    def _parse(self, body):
        if not isinstance(body, dict):
            raise _bad("invalid_envelope")
        name = body.get("type", body.get("command"))
        if not isinstance(name, str):
            raise _bad("invalid_envelope")

        # If supplied, version must be an actual integer (not bool or float) equal to 1.
        if "version" in body and (not _int(body["version"]) or body["version"] != 1):
            raise _bad("unsupported_version")

        if name not in COMMANDS:
            raise _bad("unknown_command")
        seq, ts, expires = body.get("seq"), body.get("timestamp_ms"), body.get("expires_ms")
        if not _int(seq) or seq < 0:
            raise _bad("invalid_seq")
        if not _int(ts) or ts < 0:
            raise _bad("invalid_timestamp")
        if not _int(expires) or expires <= 0:
            raise _bad("invalid_expires")
        params = body.get("payload", body)
        if not isinstance(params, dict):
            raise _bad("invalid_envelope")
        if name == "move":
            v = params.get("linear_mps")
            if not _num(v):
                raise _bad("invalid_linear_mps")
            if abs(v) > MAX_LINEAR_MPS:
                raise _bad("linear_mps_out_of_range")
            params = {"linear_mps": float(v)}
        elif name == "turn":
            v = params.get("angular_rps")
            if not _num(v):
                raise _bad("invalid_angular_rps")
            if abs(v) > MAX_ANGULAR_RPS:
                raise _bad("angular_rps_out_of_range")
            params = {"angular_rps": float(v)}
        elif name == "gesture":
            if params.get("gesture") not in GESTURES:
                raise _bad("invalid_gesture")
        elif name == "set_emotion":
            e = params.get("emotion")
            if not isinstance(e, str) or not e.strip() or len(e) > 32:
                raise _bad("invalid_emotion")
            params = {"emotion": e}
        return name, seq, ts, expires, params


class Handler(BaseHTTPRequestHandler):
    sim = None

    def log_message(self, fmt, *args):
        log.debug("http " + fmt, *args)

    def _send(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/status":
            self._send(200, self.sim.status())
        else:
            self._send(404, {"accepted": False, "reason": "not_found"})

    def do_POST(self):
        if self.path not in ("/heartbeat", "/command"):
            return self._send(404, {"accepted": False, "reason": "not_found"})

        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            length = 0
        else:
            if not raw_length.isascii() or not raw_length.isdecimal():
                log.info("action=request_rejected path=%s reason=invalid_content_length", self.path)
                return self._send(400, {"accepted": False, "reason": "invalid_content_length"})
            length = int(raw_length)

        if length > MAX_REQUEST_BYTES:
            log.info("action=request_rejected path=%s reason=payload_too_large size=%d",
                     self.path, length)
            return self._send(413, {"accepted": False, "reason": "payload_too_large"})

        try:
            body = json.loads(self.rfile.read(length) or b"null")
        except (ValueError, UnicodeDecodeError):
            log.info("action=request_rejected path=%s reason=invalid_json", self.path)
            return self._send(400, {"accepted": False, "reason": "invalid_json"})
        handler = self.sim.heartbeat if self.path == "/heartbeat" else self.sim.command
        self._send(*handler(body))


def make_server(sim, port=DEFAULT_PORT, host="127.0.0.1"):
    handler = type("BoundHandler", (Handler,), {"sim": sim})
    return ThreadingHTTPServer((host, port), handler)


def main():
    ap = argparse.ArgumentParser(description="Laptop robot simulator")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--verbose", action="store_true", help="also log heartbeats")
    args = ap.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(message)s")
    server = make_server(Simulator(), args.port)
    log.info("action=server_started url=http://127.0.0.1:%d (simulated robot)", args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("action=server_stopped")


if __name__ == "__main__":
    main()
