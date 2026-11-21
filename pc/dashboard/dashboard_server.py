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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import error as urlerror
from urllib import request as urlrequest

HERE = Path(__file__).resolve().parent
DEFAULT_SIM_URL = "http://127.0.0.1:8765"
DEFAULT_PORT = 8766
LIVE_TIMEOUT_S = 1.0
MAX_BODY = 64 * 1024


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


FIELD_CHECKS = {
    "simulated": lambda v: isinstance(v, bool),
    "heartbeat_ok": lambda v: isinstance(v, bool),
    "moving": lambda v: isinstance(v, bool),
    "linear_mps": _is_num,
    "angular_rps": _is_num,
    "last_action": lambda v: v is None or isinstance(v, str),
    "last_seq": lambda v: v is None or (isinstance(v, int) and not isinstance(v, bool)),
    "emotion": lambda v: isinstance(v, str),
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
    return None


def envelope(source, state, status=None, reason=None, label=None):
    return {"source": source, "state": state, "status": status,
            "reason": reason, "frame_label": label,
            "server_time_ms": int(time.time() * 1000)}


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
                env = sample.read() if sample else fetch_live(sim_url)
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
