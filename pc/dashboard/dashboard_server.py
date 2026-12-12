"""Read-only status dashboard for the simulated robot (issue #29).

Python standard library only. Serves a local page plus /api/status.
It only ever sends GET /status to the simulator; it never sends commands.
Modes:
  sample  cycles through fixtures/sample_status.json (all data is mock)
  live    polls GET <simulator-url>/status
"""
import argparse
import json
import math
import time
from collections import deque
from threading import Lock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import error as urlerror
from urllib import request as urlrequest

HERE = Path(__file__).resolve().parent
DEFAULT_SIM_URL = "http://127.0.0.1:8765"
DEFAULT_PORT = 8766
LIVE_TIMEOUT_S = 1.0
MAX_BODY = 64 * 1024
MAX_HISTORY = 50


def _is_num(v):
    return type(v) is int or (type(v) is float and math.isfinite(v))


FIELD_CHECKS = {
    "simulated": lambda v: v is True,
    "heartbeat_ok": lambda v: isinstance(v, bool),
    "moving": lambda v: isinstance(v, bool),
    "linear_mps": lambda v: _is_num(v) and abs(v) <= 0.25,
    "angular_rps": lambda v: _is_num(v) and abs(v) <= 0.8,
    "last_action": lambda v: v in (None, "stop", "gesture", "set_emotion", "move", "turn"),
    "last_seq": lambda v: v is None or (type(v) is int and v >= 0),
    "emotion": lambda v: v in ("idle", "happy", "thinking", "confused", "alert", "sad"),
}


def validate_status(obj):
    """Return None if obj matches the /status shape, else a reason string."""
    if not isinstance(obj, dict):
        return "response is not a JSON object"
    for key, check in FIELD_CHECKS.items():
        if key not in obj:
            return f"missing field: {key}"
        if not check(obj[key]):
            return f"invalid value for field: {key}"
    linear, angular = obj["linear_mps"], obj["angular_rps"]
    if (linear and angular) or obj["moving"] != bool(linear or angular):
        return "inconsistent moving flag or speeds"
    if obj["moving"] and (not obj["heartbeat_ok"] or obj["last_action"] == "stop"):
        return "motion reported after stop or heartbeat loss"
    if "stop_reason" in obj and obj["stop_reason"] is not None and not isinstance(obj["stop_reason"], str):
        return "invalid value for field: stop_reason"
    return None


def envelope(source, state, status=None, reason=None, label=None):
    return {"source": source, "state": state, "status": status,
            "reason": reason, "frame_label": label,
            "server_time_ms": int(time.time() * 1000)}


class TransitionHistory:
    """Derive a bounded event history from successive read-only status envelopes."""
    def __init__(self, limit=MAX_HISTORY, clock=None):
        self.events = deque(maxlen=limit)
        self.clock = clock or (lambda: int(time.time() * 1000))
        self.previous_state = None
        self.previous_moving = None
        self.previous_action = None

    def observe(self, env):
        state = env.get("state")
        status = env.get("status") if state == "ok" else None
        timestamp_ms = env.get("server_time_ms")
        if timestamp_ms is None:
            timestamp_ms = self.clock()

        def add(kind, message, reason=None):
            event = {"kind": kind, "message": message, "timestamp_ms": timestamp_ms}
            if reason:
                event["reason"] = str(reason)
            self.events.append(event)

        if state in ("ok", "disconnected") and state != self.previous_state:
            if state == "ok":
                add("connected", "Connected")
            else:
                add("disconnected", "Disconnected", env.get("reason"))

        # Last seen values survive gaps (disconnected or invalid), so recovery
        # reports only what differs and an old action is not logged as new.
        if status is not None:
            moving = status["moving"]
            action = status["last_action"]
            if moving and not self.previous_moving:
                add("moving", "Moving")
            elif not moving and self.previous_moving:
                add("stopped", "Stopped", status.get("stop_reason"))
            if action is not None and action != self.previous_action:
                add("action", f"Action: {action}")
            self.previous_moving = moving
            self.previous_action = action

        # An invalid response says nothing about the link; keep the last link state.
        if state in ("ok", "disconnected"):
            self.previous_state = state
        return list(self.events)


def fetch_live(sim_url, timeout=LIVE_TIMEOUT_S):
    """state: ok | disconnected (unreachable/timeout) | invalid (bad response)."""
    try:
        with urlrequest.urlopen(sim_url.rstrip("/") + "/status", timeout=timeout) as resp:
            body = resp.read(MAX_BODY + 1)
    except urlerror.HTTPError as e:
        return envelope("live", "invalid", reason=f"simulator returned HTTP {e.code}")
    except (urlerror.URLError, OSError) as e:
        return envelope("live", "disconnected", reason=f"cannot reach simulator: {getattr(e, 'reason', e)}")
    if len(body) > MAX_BODY:
        return envelope("live", "invalid", reason="response too large")
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return envelope("live", "invalid", reason="response is not valid JSON")
    problem = validate_status(data)
    if problem:
        return envelope("live", "invalid", reason=problem)
    return envelope("live", "ok", status=data)


class SampleSource:
    def __init__(self, path):
        spec = json.loads(Path(path).read_text(encoding="utf-8"))
        self.frames = spec["frames"]
        self.frame_seconds = float(spec.get("frame_seconds", 3))
        self.start = time.monotonic()

    def read(self):
        idx = int((time.monotonic() - self.start) / self.frame_seconds) % len(self.frames)
        frame = self.frames[idx]
        label = frame.get("label")
        if frame.get("disconnect"):
            return envelope("sample", "disconnected", reason="sample frame: simulated connection loss", label=label)
        data = frame.get("raw_invalid", frame.get("status"))
        problem = validate_status(data)
        if problem:
            return envelope("sample", "invalid", reason=f"sample frame: {problem}", label=label)
        return envelope("sample", "ok", status=data, label=label)


STATIC = {"/": ("index.html", "text/html; charset=utf-8")}


def make_server(mode, port=DEFAULT_PORT, sim_url=DEFAULT_SIM_URL, sample_path=None):
    sample = SampleSource(sample_path or HERE / "fixtures" / "sample_status.json") if mode == "sample" else None
    history = TransitionHistory()
    history_lock = Lock()

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, ctype, body):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/api/status":
                # Read and record together so an older reply cannot be recorded last.
                with history_lock:
                    env = sample.read() if sample else fetch_live(sim_url)
                    env["events"] = history.observe(env)
                self._send(200, "application/json", json.dumps(env).encode())
            elif path == "/api/mode":
                self._send(200, "application/json", json.dumps({"mode": mode}).encode())
            elif path in STATIC:
                name, ctype = STATIC[path]
                self._send(200, ctype, (HERE / name).read_bytes())
            else:
                self._send(404, "text/plain", b"not found")

        def _read_only(self):
            self._send(405, "text/plain", b"dashboard is read-only")

        do_POST = do_PUT = do_DELETE = do_PATCH = _read_only

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--mode", choices=["sample", "live"], default="sample")
    p.add_argument("--port", type=int, default=DEFAULT_PORT, help="dashboard port")
    p.add_argument("--simulator-url", default=DEFAULT_SIM_URL, help="live mode only")
    a = p.parse_args()
    srv = make_server(a.mode, a.port, a.simulator_url)
    label = "SAMPLE DATA (mock)" if a.mode == "sample" else f"live, polling {a.simulator_url}/status"
    print(f"Dashboard on http://127.0.0.1:{a.port}  [{label}]  Ctrl+C to stop")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
