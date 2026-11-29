"""Laptop robot simulator (issue #21). Python 3.11+, standard library only.

Run:  python pc/simulator/simulator.py [--port 8765]
Binds to 127.0.0.1 only. All state is in memory; movement is simulated.
"""
import argparse
from contextlib import contextmanager
import json
import logging
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Condition, Event, Thread

log = logging.getLogger("simulator")

DEFAULT_PORT = 8765
MAX_REQUEST_BYTES = 16 * 1024  # Maximum accepted HTTP request body (16 KiB)
NS_PER_MS = 1_000_000
HEARTBEAT_WINDOW_NS = 1000 * NS_PER_MS
ENVELOPE = {"version", "seq", "timestamp_ms", "expires_ms", "action"}
ACTION_ARGS = {
    "stop": set(),
    "move": {"linear_mps"},
    "turn": {"angular_rps"},
    "gesture": {"gesture"},
    "set_emotion": {"emotion"},
    "look": {"pan_deg", "tilt_deg"},
    "speak": {"text"},
}
BOUNDS = {
    "linear_mps": (-0.25, 0.25),
    "angular_rps": (-0.8, 0.8),
    "pan_deg": (-60, 60),
    "tilt_deg": (-30, 30),
    "confidence": (0, 1),
}
GESTURES = ("wave", "greeting", "none")
EMOTIONS = ("idle", "happy", "thinking", "confused", "alert", "sad")


class Clock:
    """Injectable clock: wall time (Unix ms) for timestamps, monotonic for lifetimes."""

    def monotonic_ns(self):
        return time.monotonic_ns()

    def unix_ms(self):
        return time.time_ns() // NS_PER_MS


class Rejected(Exception):
    def __init__(self, http_status, reason):
        self.http_status, self.reason = http_status, reason


def _refuse(reason):
    return Rejected(409, reason)


def _int(value):
    return type(value) is int or (type(value) is float and value.is_integer())


def _valid_command(body):
    if not isinstance(body, dict):
        return False
    action = body.get("action")
    if not isinstance(action, str) or action not in ACTION_ARGS:
        return False
    if body.keys() - {"confidence"} != ENVELOPE | ACTION_ARGS[action]:
        return False
    if any(not _int(body[key]) for key in ("version", "seq", "timestamp_ms", "expires_ms")):
        return False
    if body["version"] != 1 or min(body["seq"], body["timestamp_ms"]) < 0:
        return False
    if not 1 <= body["expires_ms"] <= 2000:
        return False
    for key in BOUNDS.keys() & body.keys():
        low, high = BOUNDS[key]
        if type(body[key]) not in (int, float) or not low <= body[key] <= high:
            return False
    if action == "gesture":
        return body["gesture"] in GESTURES
    if action == "set_emotion":
        return body["emotion"] in EMOTIONS
    if action == "speak":
        return isinstance(body["text"], str) and len(body["text"]) <= 240
    return True


class Simulator:
    def __init__(self, clock=None):
        self.clock = clock or Clock()
        self._changed = Condition()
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
                and now - self.last_heartbeat < HEARTBEAT_WINDOW_NS)

    def _halt(self):
        self.linear = self.angular = 0.0
        self.motion_deadline = None

    def _tick(self):
        now = self.clock.monotonic_ns()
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

    @contextmanager
    def watchdog(self):
        stopped = Event()
        worker = Thread(target=self._run_watchdog, args=(stopped,), name="simulator-watchdog")
        worker.start()
        try:
            yield
        finally:
            with self._changed:
                stopped.set()
                self._changed.notify()
            worker.join()

    def _run_watchdog(self, stopped):
        with self._changed:
            while not stopped.is_set():
                now = self._tick()
                deadline = self.motion_deadline
                if self._heartbeat_ok(now):
                    heartbeat_deadline = self.last_heartbeat + HEARTBEAT_WINDOW_NS
                    deadline = heartbeat_deadline if deadline is None else min(deadline, heartbeat_deadline)
                # A heartbeat, motion command, STOP or shutdown can change the next deadline.
                timeout = None if deadline is None else (deadline - now) / 1_000_000_000
                self._changed.wait(timeout)

    def heartbeat(self, body):
        with self._changed:
            now = self._tick()
            if body != {}:
                log.info("action=heartbeat_rejected reason=invalid_heartbeat")
                return 400, {"accepted": False, "reason": "invalid_heartbeat"}
            if not self._heartbeat_ok(now) and self.last_heartbeat is not None:
                log.info("action=heartbeat_restored (a fresh command is required to move)")
            self.last_heartbeat = now
            self.hb_lost_logged = False
            self._changed.notify()
            log.debug("action=heartbeat_received")
            return 200, {"accepted": True, "reason": None}

    def status(self):
        with self._changed:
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
        with self._changed:
            try:
                name, seq = self._apply(body)
            except Rejected as r:
                log.info("action=command_rejected http=%d reason=%s", r.http_status, r.reason)
                return r.http_status, {"accepted": False, "reason": r.reason}
            self._changed.notify()
            log.info("action=command_accepted command=%s seq=%s linear_mps=%s angular_rps=%s emotion=%s",
                     name, seq, self.linear, self.angular, self.emotion)
            return 200, {"accepted": True, "reason": None}

    def _apply(self, body):
        now = self._tick()
        if not _valid_command(body):
            raise Rejected(400, "invalid_command")
        name, seq = body["action"], int(body["seq"])

        if name == "stop":
            self._halt()
            self.last_action = "stop"
            return name, seq

        if name in ("look", "speak"):
            raise _refuse("unsupported_action")
        if self.last_seq is not None and seq <= self.last_seq:
            raise _refuse("duplicate_seq")

        if name in ("move", "turn"):
            age_ms = self.clock.unix_ms() - int(body["timestamp_ms"])
            if age_ms < 0:
                raise _refuse("future_command")
            remaining_ms = int(body["expires_ms"]) - age_ms
            if remaining_ms <= 0:
                raise _refuse("expired_command")
            if not self._heartbeat_ok(now):
                raise _refuse("heartbeat_timeout")
            self.linear = float(body.get("linear_mps", 0))
            self.angular = float(body.get("angular_rps", 0))
            self.motion_deadline = now + remaining_ms * NS_PER_MS if self.linear or self.angular else None
        elif name == "set_emotion":
            self.emotion = body["emotion"]
        self.last_action, self.last_seq = name, seq
        return name, seq


def _reject_json_constant(value):
    raise ValueError(f"{value} is not a JSON value")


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
            digits = raw_length.lstrip("0") or "0"
            length = MAX_REQUEST_BYTES + 1 if len(digits) > len(str(MAX_REQUEST_BYTES)) else int(digits)

        if length > MAX_REQUEST_BYTES:
            log.info("action=request_rejected path=%s reason=payload_too_large size=%d",
                     self.path, length)
            return self._send(413, {"accepted": False, "reason": "payload_too_large"})

        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"), parse_constant=_reject_json_constant)
        except (ValueError, RecursionError):
            log.info("action=request_rejected path=%s reason=invalid_json", self.path)
            return self._send(400, {"accepted": False, "reason": "invalid_json"})
        handler = self.sim.heartbeat if self.path == "/heartbeat" else self.sim.command
        self._send(*handler(body))


class SimulatorServer(ThreadingHTTPServer):
    def __init__(self, sim, port):
        self.sim = sim
        handler = type("BoundHandler", (Handler,), {"sim": sim})
        super().__init__(("127.0.0.1", port), handler)

    def serve_forever(self, poll_interval=0.5):
        with self.sim.watchdog():
            super().serve_forever(poll_interval)


def make_server(sim, port=DEFAULT_PORT):
    return SimulatorServer(sim, port)


def main():
    ap = argparse.ArgumentParser(description="Laptop robot simulator")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--verbose", action="store_true", help="also log heartbeats")
    args = ap.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(message)s")
    with make_server(Simulator(), args.port) as server:
        log.info("action=server_started url=http://127.0.0.1:%d (simulated robot)", server.server_port)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            log.info("action=server_stopped")


if __name__ == "__main__":
    main()
