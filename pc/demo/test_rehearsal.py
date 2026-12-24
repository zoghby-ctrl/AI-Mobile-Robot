"""Hardware-free checks of the browser rehearsal through its real HTTP routes."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import partial
import gzip
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import struct
from threading import Event, Thread
import unittest
from unittest.mock import patch

from pc.demo.__main__ import ASSETS, DemoHandler
from pc.demo.interaction import Chat
from pc.demo.localhost import request_json
from pc.demo.robot import LoopbackRobot, PreviewRobot
from pc.demo.session import DemoSession
from pc.qa.fixtures.fake_sim import Sim, make_handler


@contextmanager
def serve(handler):
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join()


@contextmanager
def rehearsal(robot, chat, **options):
    session = DemoSession(robot, chat, **options)
    session.start()
    try:
        with serve(partial(DemoHandler, demo=session)) as port:
            def call(path, body=None):
                status, result = request_json(port, "/api/" + path, body, timeout=3)
                if status != 200:
                    raise AssertionError(f"{path}: HTTP {status} {result}")
                return result

            yield call
    finally:
        session.close()


class WatchedPreview(PreviewRobot):
    def __init__(self):
        super().__init__()
        self.watchdog_stopped = Event()

    def tick(self):
        super().tick()
        if self._stop_reason == "heartbeat-lost":
            self.watchdog_stopped.set()


class RecordingSimulator(Sim):
    def __init__(self):
        super().__init__()
        self.actions = []

    def post(self, path, raw):
        if path == "/command":
            self.actions.append(json.loads(raw)["action"])
        return super().post(path, raw)


class RehearsalTest(unittest.TestCase):
    def test_local_studio_assets_and_mesh_layout(self):
        with serve(partial(DemoHandler, demo=None)) as port:
            for path, (_, content_type) in ASSETS.items():
                with self.subTest(path=path):
                    connection = HTTPConnection("127.0.0.1", port, timeout=4)
                    self.addCleanup(connection.close)
                    connection.request("GET", path)
                    response = connection.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.getheader("Content-Type"), content_type)
                    data = response.read()
                    self.assertTrue(data)
                    if path == "/robot.mesh":
                        self.assertEqual(response.getheader("Content-Encoding"), "gzip")
                        mesh = gzip.decompress(data)
                        magic, vertices, indices = struct.unpack_from("<4sII", mesh)
                        self.assertEqual(magic, b"ECU1")
                        self.assertEqual(len(mesh), 12 + vertices * 12 + indices * 4)
                        self.assertGreater(vertices, 0)
                        self.assertEqual(indices % 3, 0)
                        groups = mesh[23:12+vertices*12:12]
                        self.assertEqual({v & 7 for v in groups}, set(range(8)))
                        self.assertEqual({v >> 3 for v in groups}, set(range(27)))
                        self.assertLess(max(mesh[22:12+vertices*12:12]), 35)
                        indices_array = struct.unpack_from(f"<{indices}I", mesh, 12 + vertices*12)
                        components = [groups[i] >> 3 for i in indices_array]
                        self.assertEqual(components, sorted(components))
                        self.assertEqual(components[::3], components[2::3])
                        self.assertLess(max(struct.unpack_from(f"<{indices}I", mesh, 12 + vertices * 12)), vertices)
                    elif path.endswith(".woff2"):
                        self.assertEqual(data[:4], b"wOF2")
                    elif path == "/robot.webp":
                        self.assertEqual(data[8:12], b"WEBP")

    def assert_stopped(self, status):
        self.assertFalse(status["moving"])
        self.assertEqual((status["linear_mps"], status["angular_rps"]), (0.0, 0.0))

    def test_typed_intent_and_offline_fallback(self):
        with rehearsal(PreviewRobot(), Chat()) as call:
            self.assertEqual(call("ask", {"text": "حرك إيدك"})["action"], "gesture")
            self.assertEqual(call("ask", {"text": "ابتسم"})["action"], "set_emotion")
            before = call("status")
            self.assertEqual(before["emotion"], "happy")
            self.assertEqual(call("ask", {"text": "ما تتحركش شمال"})["kind"], "clarify")
            self.assertEqual(call("ask", {"text": "اتحرك"})["kind"], "clarify")
            question = "إزاي نعرف إن الموتور هيستحمل وزن الروبوت؟"
            caption = call("ask", {"text": question})
            self.assertEqual((caption["kind"], caption["backend"]), ("chat", "fake"))
            fallback = call("ask", {"text": question, "simulate_timeout": True})
            self.assertEqual(fallback["backend"], "fallback")
            self.assertTrue(fallback["text"])
            self.assertEqual(call("status"), before)
            self.assert_stopped(before)

    def test_stop_and_watchdog_with_reconnect(self):
        robot = WatchedPreview()
        with rehearsal(robot, Chat()) as call:
            self.assertTrue(call("link-loss", {})["accepted"])
            self.assertTrue(call("status")["moving"])
            self.assertFalse(call("reconnect", {})["accepted"])
            last_seq = call("status")["last_seq"]
            self.assertEqual(call("ask", {"text": "لا، قف"})["action"], "stop")
            stopped = call("status")
            self.assert_stopped(stopped)
            self.assertEqual(stopped["last_seq"], last_seq)
            self.assertFalse(call("link-loss", {})["accepted"])

        robot = WatchedPreview()
        with rehearsal(robot, Chat()) as call:
            self.assertTrue(call("link-loss", {})["accepted"])
            self.assertTrue(call("status")["moving"])
            # No status requests are made while waiting for the watchdog.
            self.assertTrue(robot.watchdog_stopped.wait(1.6))
            self.assert_stopped(call("status"))
            self.assertTrue(call("reconnect", {})["accepted"])
            restored = call("status")
            self.assertTrue(restored["heartbeat_ok"])
            self.assert_stopped(restored)

    def test_external_simulator_receives_no_wheel_motion(self):
        simulator = RecordingSimulator()
        with serve(make_handler(simulator, False)) as port:
            with rehearsal(LoopbackRobot(port), Chat()) as call:
                self.assertEqual(call("status")["simulator_source"], "external")
                self.assertEqual(call("link-loss", {}), {
                    "accepted": False, "reason": "built-in-preview-only",
                })
                self.assertEqual(call("ask", {"text": "اتحرك"})["kind"], "clarify")
                self.assertEqual(simulator.actions, [])
                self.assertTrue(call("ask", {"text": "لوّح بإيدك"})["accepted"])
                self.assertTrue(call("stop", {})["accepted"])
                self.assertEqual(simulator.actions, ["gesture", "stop"])
                self.assert_stopped(call("status"))

    def test_simulator_status_recovers_while_offline_chat_stays_available(self):
        simulator = RecordingSimulator()
        with serve(make_handler(simulator, False)) as port:
            with rehearsal(LoopbackRobot(port), Chat()) as call:
                self.assertTrue(call("status")["simulator_available"])

                with patch.object(simulator, "get_status", return_value=(503, {})):
                    unavailable = call("status")
                    self.assertFalse(unavailable["simulator_available"])
                    self.assertEqual(unavailable["simulator_source"], "external")
                    self.assertNotIn("linear_mps", unavailable)
                    self.assertNotIn("heartbeat_ok", unavailable)
                    self.assertEqual(unavailable["chat_mode"], "offline")
                    caption = call("ask", {"text": "المحاكي بيوضح إيه؟"})
                    self.assertEqual((caption["kind"], caption["backend"]), ("chat", "fake"))
                    self.assertEqual(simulator.actions, [])

                recovered = call("status")
                self.assertTrue(recovered["simulator_available"])
                self.assert_stopped(recovered)

    def test_stop_and_heartbeat_during_model_wait(self):
        model_started, release_model = Event(), Event()

        class Model(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if request["messages"]:
                    model_started.set()
                    release_model.wait(5)
                body = json.dumps({"done": True, "message": {"content": "ده رد تجريبي بالمصري."}})
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body.encode("utf-8"))

        with serve(Model) as port:
            with rehearsal(PreviewRobot(), Chat("test-model", port)) as call:
                with ThreadPoolExecutor() as executor:
                    answer = executor.submit(call, "ask", {"text": "هو إيه سبب الاختبار ده؟"})
                    try:
                        self.assertTrue(model_started.wait(2))
                        self.assertTrue(call("stop", {})["accepted"])
                        self.assertFalse(answer.done())
                        self.assertFalse(release_model.wait(1.1))
                        self.assertTrue(call("status")["heartbeat_ok"])
                    finally:
                        release_model.set()
                    self.assertEqual(answer.result()["backend"], "ollama")
                    self.assert_stopped(call("status"))
