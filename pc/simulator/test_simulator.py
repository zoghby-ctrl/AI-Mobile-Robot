"""Deterministic checks using a fake clock."""
import logging
import unittest

import simulator as s

logging.disable(logging.CRITICAL)


class FakeClock:
    def __init__(self):
        self.mono, self.wall = 100.0, 1_700_000_000_000

    def monotonic(self):
        return self.mono

    def unix_ms(self):
        return self.wall

    def advance(self, seconds):
        self.mono += seconds
        self.wall += int(seconds * 1000)


class SimTest(unittest.TestCase):
    def setUp(self):
        self.c = FakeClock()
        self.sim = s.Simulator(self.c)

    def cmd(self, name, seq, expires=2000, age=0, **params):
        body = {"version": 1, "type": name, "seq": seq,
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
        self.cmd("turn", 1, expires=60000, angular_rps=1.0)
        self.c.advance(1.1)
        st = self.sim.status()
        self.assertFalse(st["heartbeat_ok"])
        self.assertEqual((st["linear_mps"], st["angular_rps"]), (0.0, 0.0))
        self.beat()
        self.assertFalse(self.sim.status()["moving"])
        self.assertEqual(self.cmd("turn", 1, angular_rps=1.0)[1]["reason"], "duplicate_seq")
        self.assertEqual(self.cmd("turn", 2, angular_rps=1.0)[0], 200)
        self.assertTrue(self.sim.status()["moving"])

    def test_rejections_do_not_change_state(self):
        self.beat(); self.cmd("move", 5, linear_mps=0.1)
        before = self.sim.status()
        cases = [
            ("duplicate_seq", 409, self.cmd("move", 5, linear_mps=0.3)),
            ("expired", 409, self.cmd("move", 6, expires=100, age=200, linear_mps=0.3)),
            ("future_timestamp", 409, self.cmd("move", 7, age=-50, linear_mps=0.3)),
            ("linear_mps_out_of_range", 400, self.cmd("move", 8, linear_mps=9)),
            ("unknown_command", 400, self.cmd("fly", 9)),
            ("invalid_seq", 400, self.cmd("move", "x", linear_mps=0.1)),
            ("invalid_gesture", 400, self.cmd("gesture", 10, gesture="dance")),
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
        bodies = (None, [], "x", {"type": 5}, {"type": "stop"},
                  {"version": 2, "type": "stop", "seq": 1,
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

    def test_version_must_be_integer_one_when_provided(self):
        self.beat()
        for bad_version in (True, 1.0, "1", 2, None):
            body = {"version": bad_version, "type": "stop", "seq": 1,
                    "timestamp_ms": self.c.wall, "expires_ms": 1000}
            self.assertEqual(self.sim.command(body),
                             (400, {"accepted": False, "reason": "unsupported_version"}))

    def test_version_may_be_omitted_for_legacy_envelope(self):
        body = {"type": "stop", "seq": 0,
                "timestamp_ms": self.c.wall, "expires_ms": 1000}
        self.assertEqual(self.sim.command(body)[0], 200)

    def test_payload_envelope_also_accepted(self):
        self.beat()
        body = {"version": 1, "type": "move", "seq": 1, "timestamp_ms": self.c.wall,
                "expires_ms": 500, "payload": {"linear_mps": 0.1}}
        self.assertEqual(self.sim.command(body)[0], 200)


if __name__ == "__main__":
    unittest.main()
