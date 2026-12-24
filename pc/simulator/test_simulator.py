"""Deterministic checks using a fake clock."""
from contextlib import closing, contextmanager
from http.client import HTTPConnection
import json
import logging
from pathlib import Path
from threading import Event, Thread
import unittest

if __package__:
    from . import simulator as s
else:
    import simulator as s

logging.disable(logging.CRITICAL)


class FakeClock:
    def __init__(self):
        self.mono, self.wall = 100_000, 1_700_000_000_000

    def monotonic_ns(self):
        return self.mono * 1_000_000

    def unix_ms(self):
        return self.wall

    def advance(self, seconds):
        elapsed_ms = round(seconds * 1000)
        self.mono += elapsed_ms
        self.wall += elapsed_ms


class SimTest(unittest.TestCase):
    def setUp(self):
        self.c = FakeClock()
        self.sim = s.Simulator(self.c)

    def cmd(self, name, seq, expires=2000, age=0, **params):
        body = {"version": 1, "action": name, "seq": seq,
                "timestamp_ms": self.c.wall - age, "expires_ms": expires, **params}
        return self.sim.command(body)

    def beat(self):
        self.assertEqual(self.sim.heartbeat({}), (200, {"accepted": True, "reason": None}))

    def test_startup_status(self):
        self.assertEqual(self.sim.status(), {
            "simulated": True, "heartbeat_ok": False, "moving": False, "linear_mps": 0.0,
            "angular_rps": 0.0, "last_action": None, "last_seq": None, "emotion": "idle"})

    def test_move_needs_heartbeat_then_works(self):
        self.assertEqual(self.cmd("move", 1, linear_mps=0.2),
                         (409, {"accepted": False, "reason": "heartbeat_timeout"}))
        self.beat()
        self.assertEqual(self.cmd("move", 1, linear_mps=0.2)[0], 200)
        st = self.sim.status()
        self.assertTrue(st["moving"])
        self.assertEqual(st["linear_mps"], 0.2)
        self.assertEqual(st["last_seq"], 1)

    def test_movement_ends_at_remaining_lifetime(self):
        self.beat()
        self.cmd("move", 1, expires=1000, age=400, linear_mps=0.2)
        self.c.advance(0.5); self.beat()
        self.assertTrue(self.sim.status()["moving"])
        self.c.advance(0.2)
        self.assertFalse(self.sim.status()["moving"])

    def test_heartbeat_loss_stops_and_needs_fresh_command(self):
        self.beat()
        self.assertEqual(self.cmd("turn", 1, expires=2000, angular_rps=0.8)[0], 200)
        self.c.advance(1.0)
        self.beat()  # A heartbeat at the exact deadline cannot preserve the old motion.
        st = self.sim.status()
        self.assertTrue(st["heartbeat_ok"])
        self.assertEqual((st["linear_mps"], st["angular_rps"]), (0.0, 0.0))
        self.assertFalse(self.sim.status()["moving"])
        self.assertEqual(self.cmd("turn", 1, angular_rps=0.8)[1]["reason"], "duplicate_seq")
        self.assertEqual(self.cmd("turn", 2, angular_rps=0.8)[0], 200)
        self.assertTrue(self.sim.status()["moving"])

    def test_rejections_do_not_change_state(self):
        self.beat(); self.cmd("move", 5, linear_mps=0.1)
        before = self.sim.status()
        cases = [
            ("duplicate_seq", 409, self.cmd("move", 5, expires=100, age=200, linear_mps=0.2)),
            ("expired_command", 409, self.cmd("move", 6, expires=100, age=200, linear_mps=0.2)),
            ("future_command", 409, self.cmd("move", 7, age=-50, linear_mps=0.2)),
            ("invalid_command", 400, self.cmd("move", 8, linear_mps=0.251)),
            ("invalid_command", 400, self.cmd("fly", 9)),
            ("invalid_command", 400, self.cmd("move", "x", linear_mps=0.1)),
            ("invalid_command", 400, self.cmd("gesture", 10, gesture="dance")),
        ]
        for code, status, response in cases:
            self.assertEqual(response, (status, {"accepted": False, "reason": code}))
        self.assertEqual(self.sim.status(), before)

    def test_stop_is_immediate_even_stale_or_disconnected(self):
        self.beat(); self.cmd("move", 3, linear_mps=0.2)
        self.c.advance(5)
        self.assertEqual(self.cmd("stop", 1, expires=10, age=9999)[0], 200)
        st = self.sim.status()
        self.assertFalse(st["moving"])
        self.assertEqual(st["last_seq"], 3)
        self.assertEqual(st["last_action"], "stop")

    def test_malformed_bodies_are_400(self):
        bodies = (None, [], "x", {"action": 5}, {"action": "stop"},
                  {"version": 2, "action": "stop", "seq": 1,
                   "timestamp_ms": 1, "expires_ms": 1})
        for body in bodies:
            self.assertEqual(self.sim.command(body)[0], 400)
        self.assertEqual(self.sim.heartbeat({"a": 1})[0], 400)

    def test_gesture_and_emotion(self):
        self.beat()
        self.assertEqual(self.cmd("gesture", 1, gesture="wave")[0], 200)
        self.assertEqual(self.cmd("set_emotion", 2, emotion="happy")[0], 200)
        st = self.sim.status()
        self.assertEqual((st["emotion"], st["last_action"], st["last_seq"]),
                         ("happy", "set_emotion", 2))

    def test_version_must_be_numeric_one(self):
        self.beat()
        for bad_version in (True, "1", 2, None):
            body = {"version": bad_version, "action": "stop", "seq": 1,
                    "timestamp_ms": self.c.wall, "expires_ms": 1000}
            self.assertEqual(self.sim.command(body),
                             (400, {"accepted": False, "reason": "invalid_command"}))
        body["version"] = 1.0  # JSON Schema treats integer-valued numbers as integers.
        self.assertEqual(self.sim.command(body)[0], 200)

    def test_version_is_required(self):
        body = {"action": "stop", "seq": 0,
                "timestamp_ms": self.c.wall, "expires_ms": 1000}
        self.assertEqual(self.sim.command(body)[0], 400)

    def test_legacy_envelopes_are_rejected(self):
        self.beat()
        body = {"version": 1, "seq": 1, "timestamp_ms": self.c.wall, "expires_ms": 500}
        self.assertEqual(self.sim.command({**body, "type": "stop"})[0], 400)
        self.assertEqual(self.sim.command({**body, "action": "stop", "payload": {}})[0], 400)


@contextmanager
def serving(simulator):
    with s.make_server(simulator, port=0) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join()


def request(connection, method, path, raw=None):
    connection.request(method, path, body=raw, headers={"Content-Type": "application/json"})
    response = connection.getresponse()
    return response.status, json.load(response)


class ProtocolTest(unittest.TestCase):
    def test_replay_shared_http_fixtures(self):
        root = Path(__file__).resolve().parents[2]
        fixtures = json.loads((root / "protocols/fixtures/scenarios.json").read_text(encoding="utf-8"))
        for scenario in fixtures["scenarios"]:
            clock = FakeClock()
            with serving(s.Simulator(clock)) as port, closing(HTTPConnection("127.0.0.1", port, timeout=2)) as http:
                for step in scenario["steps"]:
                    with self.subTest(scenario=scenario["name"], step=step["name"]):
                        spec, expected = step["request"], step["expected"]
                        clock.mono, clock.wall = spec["monotonic_ms"], spec["unix_ms"]
                        raw = spec.get("raw_body")
                        if "body" in spec:
                            raw = json.dumps(spec["body"])
                        self.assertEqual(
                            request(http, spec["method"], spec["path"], raw),
                            (expected["http"], expected["body"]),
                        )
                        self.assertEqual(request(http, "GET", "/status"), (200, expected["status"]))

    def test_watchdog_stops_without_requests(self):
        self.assert_unattended_stop(expires_ms=1900, wait_seconds=1.6)

    def test_motion_expiry_stops_without_requests(self):
        self.assert_unattended_stop(expires_ms=150, wait_seconds=0.8)

    def assert_unattended_stop(self, expires_ms, wait_seconds):
        stopped = Event()

        class ObservedSimulator(s.Simulator):
            def _halt(self):
                was_moving = bool(self.linear or self.angular)
                super()._halt()
                if was_moving:
                    stopped.set()

        simulator = ObservedSimulator()
        with serving(simulator) as port, closing(HTTPConnection("127.0.0.1", port, timeout=2)) as http:
            accepted = 200, {"accepted": True, "reason": None}
            self.assertEqual(request(http, "POST", "/heartbeat", "{}"), accepted)
            move = {"version": 1, "action": "move", "seq": 1, "timestamp_ms": simulator.clock.unix_ms(),
                    "expires_ms": expires_ms, "linear_mps": 0.2}
            self.assertEqual(request(http, "POST", "/command", json.dumps(move)), accepted)

            # Check the worker's state transition before sending any more requests.
            self.assertTrue(stopped.wait(wait_seconds), "motion stayed active without requests")
            self.assertEqual((simulator.linear, simulator.angular), (0.0, 0.0))
            self.assertEqual(request(http, "POST", "/heartbeat", "{}"), accepted)
            _, status = request(http, "GET", "/status")
            self.assertFalse(status["moving"])
            self.assertEqual((status["last_action"], status["last_seq"]), ("move", 1))


if __name__ == "__main__":
    unittest.main()
