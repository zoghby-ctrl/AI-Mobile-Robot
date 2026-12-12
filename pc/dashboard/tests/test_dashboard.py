import json
import sys
import tempfile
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
    def test_reject_inconsistent_or_out_of_range_telemetry(self):
        moving = dict(GOOD, moving=True, heartbeat_ok=True, linear_mps=0.25, last_action="move")
        self.assertIsNone(ds.validate_status(moving))
        for patch in ({"linear_mps": 0.3}, {"angular_rps": 0.1}, {"moving": False},
                      {"last_seq": -1}, {"linear_mps": 10**500}, {"simulated": False},
                      {"last_action": "stop"}, {"heartbeat_ok": False}):
            with self.subTest(patch=patch):
                self.assertIsNotNone(ds.validate_status({**moving, **patch}))

    def test_good(self): self.assertIsNone(ds.validate_status(GOOD))
    def test_missing(self):
        d = dict(GOOD); del d["emotion"]; self.assertIn("emotion", ds.validate_status(d))
    def test_bool_is_not_number(self):
        self.assertIn("linear_mps", ds.validate_status({**GOOD, "linear_mps": True}))
    def test_not_object(self): self.assertIsNotNone(ds.validate_status([1]))
    def test_optional_stop_reason(self):
        self.assertIsNone(ds.validate_status({**GOOD, "stop_reason": "operator stop"}))
        self.assertIn("stop_reason", ds.validate_status({**GOOD, "stop_reason": 4}))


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


class TransitionHistoryTests(unittest.TestCase):
    def make_env(self, state="ok", status=None, reason=None, timestamp=1000):
        return {"source": "sample", "state": state, "status": status,
                "reason": reason, "server_time_ms": timestamp}

    def test_identical_snapshots_do_not_duplicate_events(self):
        history = ds.TransitionHistory(clock=lambda: 1234)
        env = self.make_env(status=GOOD)
        first = history.observe(env)
        second = history.observe(env)
        self.assertEqual(first, second)
        self.assertEqual([e["kind"] for e in second], ["connected"])

    def test_disconnect_and_recovery_keep_history_and_use_fresh_status(self):
        history = ds.TransitionHistory()
        history.observe(self.make_env(status={**GOOD, "moving": True, "last_action": "move"}, timestamp=10))
        lost = history.observe(self.make_env("disconnected", reason="link lost", timestamp=20))
        recovered = history.observe(self.make_env(status={**GOOD, "moving": False, "last_action": "wave"}, timestamp=30))
        kinds = [event["kind"] for event in recovered]
        self.assertIn("disconnected", kinds)
        self.assertEqual(kinds[-3:], ["connected", "stopped", "action"])
        self.assertEqual(recovered[-3]["timestamp_ms"], 30)
        self.assertEqual(lost[-1]["reason"], "link lost")

    def test_motion_stop_action_and_stop_reason(self):
        history = ds.TransitionHistory()
        history.observe(self.make_env(status=GOOD, timestamp=1))
        history.observe(self.make_env(status={**GOOD, "moving": True, "last_action": "move"}, timestamp=2))
        events = history.observe(self.make_env(status={**GOOD, "moving": False, "last_action": "stop", "stop_reason": "obstacle"}, timestamp=3))
        self.assertEqual([e["kind"] for e in events], ["connected", "moving", "action", "stopped", "action"])
        self.assertEqual(events[-2]["reason"], "obstacle")

    def messages(self, *envs):
        history = ds.TransitionHistory()
        for env in envs:
            events = history.observe(env)
        return [event["message"] for event in events]

    def test_invalid_response_does_not_repeat_connected(self):
        good = self.make_env(status=GOOD)
        self.assertEqual(self.messages(good, self.make_env("invalid"), good), ["Connected"])

    def test_recovery_reports_stop_and_does_not_repeat_old_action(self):
        moving = self.make_env(status={**GOOD, "moving": True, "last_action": "move"})
        stopped = self.make_env(status={**GOOD, "last_action": "move"})
        self.assertEqual(
            self.messages(moving, self.make_env("disconnected"), stopped),
            ["Connected", "Moving", "Action: move", "Disconnected", "Connected", "Stopped"])

    def test_history_is_bounded(self):
        history = ds.TransitionHistory(limit=3)
        for index in range(5):
            history.observe(self.make_env("disconnected", reason=f"loss {index}", timestamp=index))
            history.previous_state = "ok"  # model a recovery between link-loss events
        self.assertEqual(len(history.events), 3)
        self.assertEqual(history.events[-1]["reason"], "loss 4")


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

    def test_repeated_sample_polling_does_not_duplicate_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "one_frame.json"
            path.write_text(json.dumps({"frames": [{"label": "steady", "status": GOOD}]}))
            base = self.start("sample", sample_path=path)
        first = json.load(urllib.request.urlopen(base + "/api/status"))
        second = json.load(urllib.request.urlopen(base + "/api/status"))
        self.assertEqual(first["frame_label"], second["frame_label"])
        self.assertEqual(first["events"], second["events"])
    def test_sample_covers_all_states(self):
        src = ds.SampleSource(ds.HERE / "fixtures" / "sample_status.json")
        states = set()
        for i in range(len(src.frames)):
            src.start = time.monotonic() - i * src.frame_seconds - 0.1
            states.add(src.read()["state"])
        self.assertEqual(states, {"ok", "disconnected", "invalid"})
        labels = {frame.get("label") for frame in src.frames}
        self.assertTrue({"wave gesture", "simulated connection loss", "recovered connection"}.issubset(labels))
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
