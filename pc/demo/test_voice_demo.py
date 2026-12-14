"""Exercise the bilingual demo with no audio hardware, downloads or models."""

from functools import partial
from http.client import HTTPConnection
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from pc.demo.__main__ import DemoHandler
from pc.demo.interaction import Chat
from pc.demo.robot import PreviewRobot
from pc.demo.session import DemoSession
from pc.demo.test_rehearsal import serve
from pc.demo.voice import MAX_PCM_BYTES, PROMPTS, Voice
from pc.robot_voice.knowledge import ARABIC, FACTS, SPOKEN
from pc.robot_voice.search import MENU


class PromptTests(unittest.TestCase):
    def setUp(self):
        self.demo = DemoSession(PreviewRobot(), Chat())
        self.demo.start()
        self.addCleanup(self.demo.close)

    def test_exact_actions_and_no_wheel_movement(self):
        self.assertEqual(PROMPTS["actions"][0][0], "حرك يدك")
        expected = ("wave", "happy", "greeting", "thinking", "confused", "alert", "sad", "idle")
        for pair, value in zip(PROMPTS["actions"], expected, strict=True):
            for phrase in pair:
                with self.subTest(phrase=phrase):
                    result = self.demo.ask(phrase)
                    self.assertTrue(result["accepted"])
                    self.assertIn(result["text"], SPOKEN)
                    if value in ("wave", "greeting"):
                        self.assertEqual(result["args"], {"gesture": value})
                    else:
                        self.assertEqual(self.demo.status()["emotion"], value)
                    self.assertFalse(self.demo.status()["moving"])
        for phrase in ("قف", "Stop"):
            self.assertEqual(self.demo.ask(phrase)["action"], "stop")

    def test_questions_match_the_intended_card_in_both_languages(self):
        before = self.demo.status()
        for group, topics in {
            "present": ("overview", "identity", "capabilities", "recognition", "offline",
                        "watchdog", "answers", "training"),
            "project": ("simulation", "mobility", "colors", "pieces", "boards",
                        "distance", "camera", "voice"),
        }.items():
            for pair, key in zip(PROMPTS[group], topics, strict=True):
                for phrase, answer in zip(pair, (ARABIC[key][1], FACTS[key].answer), strict=True):
                    with self.subTest(phrase=phrase):
                        result = self.demo.ask(phrase)
                        self.assertEqual(result["kind"], "chat")
                        self.assertEqual(result["text"], answer)
                        self.assertIn(answer, SPOKEN)
        for number, topic in enumerate(MENU, 1):
            self.assertEqual(self.demo.ask(str(number))["text"], FACTS[topic].answer)
        self.assertEqual(self.demo.status(), before)

    def test_mentions_negation_and_sequences_never_execute(self):
        before = self.demo.status()
        for phrase in (
            "حرك يدك؟", "ما تحركش يدك", "«انتبه»", "فكر وابتسم", "متزعلش",
            "Don’t move your hand", "“Smile”", "Stop and smile", "Say hello?",
        ):
            self.assertNotEqual(self.demo.ask(phrase)["kind"], "command", phrase)
        self.assertEqual(self.demo.status(), before)


class AudioRouteTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.voice = Voice(Path(temp.name))
        self.voice.playback = True
        self.demo = DemoSession(PreviewRobot(), Chat())
        self.port = self.enterContext(serve(partial(DemoHandler, demo=self.demo, voice=self.voice)))

    def post(self, route, payload, **extra):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=3)
        if isinstance(payload, dict):
            data, kind = json.dumps(payload).encode(), "application/json"
        else:
            data, kind = payload, "application/octet-stream"
        try:
            conn.request("POST", "/api/" + route, data, {"Content-Type": kind, **extra})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_camera_shorthand_and_questions_return_the_camera_topic_and_audio(self):
        for phrase, answer in (
            ("Camera", FACTS["camera"].answer),
            ("What camera do you use?", FACTS["camera"].answer),
            ("كاميرا", ARABIC["camera"][1]),
            ("الكاميرا بتعمل إيه؟", ARABIC["camera"][1]),
        ):
            with self.subTest(phrase=phrase):
                status, body = self.post("ask", {"text": phrase})
                self.assertEqual(status, 200)
                result = json.loads(body)
                self.assertEqual(result["text"], answer)
                self.assertEqual(result["topic"], "camera")
                self.assertTrue(result["speech_id"])

    def test_transcript_only_then_explicit_send_and_replay(self):
        before = self.demo.status()
        self.voice.transcribe = Mock(return_value="حرك يدك")
        status, body = self.post("transcribe", b"\0\0" * 1000, **{"X-Speech-Language": "ar"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"text": "حرك يدك"})
        self.assertEqual(self.demo.status(), before)
        status, body = self.post("ask", json.loads(body))
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["args"], {"gesture": "wave"})
        with patch("pc.demo.voice.synthesize_wav", return_value=b"RIFF") as render:
            self.assertEqual(self.post("speech", {"id": result["speech_id"]}), (200, b"RIFF"))
            self.assertEqual(self.post("speech", {"text": "Arbitrary speech"})[0], 400)
            render.assert_called_once_with(result["text"], self.voice.root)

    def test_reject_bad_or_foreign_input_before_recognition(self):
        for audio in (b"", b"x", b"x" * (MAX_PCM_BYTES + 2), {}):
            self.assertEqual(self.post("transcribe", audio)[0], 400)
        self.assertEqual(self.post("transcribe", b"xx", Origin="https://other.invalid")[0], 403)
        self.assertEqual(self.post("transcribe", b"xx", **{"X-Speech-Language": "xx"})[0], 400)
        self.assertEqual(self.post("transcribe", b"xx", **{"X-Speech-Language": "en"})[0], 503)
        self.assertIsNone(self.demo.status()["last_seq"])
