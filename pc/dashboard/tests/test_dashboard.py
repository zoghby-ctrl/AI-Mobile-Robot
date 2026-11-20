import json
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dashboard_server as ds  # noqa: E402

GOOD = {"simulated": True, "heartbeat_ok": False, "moving": False, "linear_mps": 0.0,
        "angular_rps": 0.0, "last_action": None, "last_seq": None, "emotion": "idle"}


def fake_sim(body, code=200):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(code)
            self.end_headers()
            self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())
        def log_message(self, *a): pass
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


class Validate(unittest.TestCase):
    def test_good(self): self.assertIsNone(ds.validate_status(GOOD))
    def test_missing(self):
        d = dict(GOOD); del d["emotion"]; self.assertIn("emotion", ds.validate_status(d))
    def test_bool_is_not_number(self):
        self.assertIn("linear_mps", ds.validate_status({**GOOD, "linear_mps": True}))
    def test_not_object(self): self.assertIsNotNone(ds.validate_status([1]))


class Live(unittest.TestCase):
    def test_ok(self):
        srv, url = fake_sim(GOOD); self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
        e = ds.fetch_live(url); self.assertEqual(e["state"], "ok"); self.assertEqual(e["source"], "live")
    def test_invalid_json(self):
        srv, url = fake_sim(b"nope"); self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
        self.assertEqual(ds.fetch_live(url)["state"], "invalid")
    def test_bad_schema(self):
        srv, url = fake_sim({"simulated": True}); self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
        self.assertEqual(ds.fetch_live(url)["state"], "invalid")
    def test_http_error(self):
        srv, url = fake_sim(b"x", 500); self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
        self.assertEqual(ds.fetch_live(url)["state"], "invalid")
    def test_unreachable(self):
        e = ds.fetch_live("http://127.0.0.1:1")
        self.assertEqual(e["state"], "disconnected"); self.assertIsNone(e["status"])


class Server(unittest.TestCase):
    def start(self, mode, **kw):
        srv = ds.make_server(mode, port=0, **kw)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
        return f"http://127.0.0.1:{srv.server_port}"

    def test_sample_labelled(self):
        base = self.start("sample")
        e = json.load(urllib.request.urlopen(base + "/api/status"))
        self.assertEqual(e["source"], "sample")
    def test_sample_covers_all_states(self):
        src = ds.SampleSource(ds.HERE / "fixtures" / "sample_status.json")
        states = set()
        for i in range(len(src.frames)):
            src.start = time.monotonic() - i * src.frame_seconds - 0.1
            states.add(src.read()["state"])
        self.assertEqual(states, {"ok", "disconnected", "invalid"})
    def test_read_only(self):
        base = self.start("sample")
        req = urllib.request.Request(base + "/api/status", data=b"{}", method="POST")
        with self.assertRaises(urllib.error.HTTPError) as c: urllib.request.urlopen(req)
        self.assertEqual(c.exception.code, 405)
    def test_page_served(self):
        base = self.start("sample")
        self.assertIn(b"Robot status", urllib.request.urlopen(base + "/").read())


if __name__ == "__main__":
    unittest.main()
