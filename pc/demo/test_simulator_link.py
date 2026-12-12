"""Loopback failures must neither fake telemetry nor replay a command."""

from threading import Event
import unittest
from unittest.mock import patch

from pc.demo.interaction import Chat
from pc.demo.localhost import InvalidReply, LocalServiceError, request_json
from pc.demo.robot import LoopbackRobot
from pc.demo.session import DemoSession


STATUS = {
    "simulated": True, "heartbeat_ok": True, "moving": False,
    "linear_mps": 0.0, "angular_rps": 0.0, "last_seq": None,
    "last_action": None, "emotion": "idle",
}
ACK = {"accepted": True, "reason": None}


class SimulatorLinkTest(unittest.TestCase):
    def setUp(self):
        self.robot = LoopbackRobot(8765)
        self.session = DemoSession(self.robot, Chat())

    def test_late_simulator_receives_only_a_heartbeat_after_valid_status(self):
        online, live = Event(), Event()
        posts = []

        def service(port, path, data=None):
            if path == "/status":
                if not online.is_set():
                    raise LocalServiceError("not running")
                return 200, dict(STATUS, heartbeat_ok=live.is_set())
            posts.append((path, data))
            live.set()
            return 200, ACK

        with patch("pc.demo.robot.request_json", side_effect=service):
            self.session.start()
            try:
                self.assertFalse(self.session.status()["simulator_available"])
                self.assertEqual(self.session.ask("المحاكي بيوضح إيه؟")["kind"], "chat")
                self.assertEqual(posts, [])
                online.set()
                self.assertTrue(live.wait(2))
                self.assertTrue(self.session.status()["heartbeat_ok"])
                self.assertEqual(set(path for path, _ in posts), {"/heartbeat"})
            finally:
                self.session.close()

    def test_partial_and_inconsistent_snapshots_never_reach_the_browser(self):
        invalid = [{k: v for k, v in STATUS.items() if k != missing} for missing in STATUS]
        for field, value in (
            ("moving", 0), ("moving", True), ("heartbeat_ok", 1), ("simulated", False),
            ("linear_mps", True), ("linear_mps", float("nan")), ("angular_rps", float("inf")),
            ("last_seq", True), ("last_seq", -1), ("last_action", []), ("emotion", "grinning"),
            ("chat_mode", "ollama"),
        ):
            invalid.append({**STATUS, field: value})
        invalid.extend([
            dict(STATUS, linear_mps=0.26, moving=True),
            dict(STATUS, angular_rps=-0.81, moving=True),
            dict(STATUS, linear_mps=0.2, moving=True, heartbeat_ok=False),
            dict(STATUS, angular_rps=0.1, moving=True, last_action="stop"),
        ])
        for data in invalid:
            with self.subTest(data=data), patch("pc.demo.robot.request_json", return_value=(200, data)):
                status = self.session.status()
                self.assertFalse(status["simulator_available"])
                self.assertEqual(status["simulator_error"], "invalid")
                self.assertTrue(STATUS.keys().isdisjoint(status))

    def test_timeout_keeps_chat_available_then_shows_only_fresh_state(self):
        turning = dict(STATUS, last_action="turn", last_seq=7, angular_rps=-0.8, moving=True)
        with patch("pc.demo.robot.request_json", side_effect=[
            (200, turning), LocalServiceError("timeout"), (200, STATUS),
        ]) as request:
            self.assertTrue(self.session.status()["moving"])
            unavailable = self.session.status()
            self.assertFalse(unavailable["simulator_available"])
            self.assertNotIn("moving", unavailable)
            self.assertEqual(self.session.ask("المحاكي بيوضح إيه؟")["kind"], "chat")
            fresh = self.session.status()
            self.assertTrue(fresh["simulator_available"])
            self.assertFalse(fresh["moving"])
            self.assertIsNone(fresh["last_seq"])
            self.assertEqual(request.call_count, 3)

    def test_bad_status_blocks_gesture_but_stop_is_single_shot(self):
        with patch("pc.demo.robot.request_json", side_effect=[(200, {}), (200, ACK)]) as request:
            with self.assertRaises(InvalidReply):
                self.session.ask("لوّح بإيدك")
            self.assertEqual(self.session.stop(), ACK)
            self.assertEqual([call.args[1] for call in request.call_args_list], ["/status", "/command"])
            self.assertEqual(request.call_args.args[2]["action"], "stop")

    def test_failures_never_retry_a_command(self):
        for response in [
            (200, {"accepted": True}), (200, dict(ACK, accepted=1)),
            (200, dict(ACK, reason="bad")), (409, ACK), (400, dict(ACK, accepted=False)),
            (503, ACK), LocalServiceError("timeout"),
        ]:
            with self.subTest(response=response), patch("pc.demo.robot.request_json", side_effect=[response]) as request:
                with self.assertRaises(LocalServiceError):
                    self.session.stop()
                request.assert_called_once()

    def test_rejection_and_heartbeat(self):
        rejected = {"accepted": False, "reason": "duplicate_seq"}
        with patch("pc.demo.robot.request_json", side_effect=[(409, rejected), (200, {}), (200, ACK)]):
            self.assertEqual(self.robot.command({}), rejected)
            with self.assertRaises(InvalidReply):
                self.robot.heartbeat()
            self.robot.heartbeat()

    @patch("pc.demo.localhost.http.client.HTTPConnection")
    def test_transport_wraps_timeout_and_invalid_json(self, connection):
        client = connection.return_value
        client.getresponse.side_effect = TimeoutError
        with self.assertRaises(LocalServiceError):
            request_json(8765, "/status")
        client.close.assert_called_once()
        client.getresponse.side_effect = None
        reply = client.getresponse.return_value
        for raw, remaining in [
            (b'{"ok":true,"ok":false}', 0), (b"[]", 0), (b"{", 0), (b"{}", 15),
            (b" " * 65535 + b"{}", 0),
        ]:
            reply.length = remaining
            reply.read.return_value = raw
            with self.subTest(remaining=remaining), self.assertRaises(InvalidReply):
                request_json(8765, "/status")
