"""Offline regression tests. No serial device, audio stack or network required."""

from contextlib import redirect_stdout
import hashlib
import json
from io import BytesIO, StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import wave

from pc.agent.chat import offline_fallback
from pc.robot_voice import __main__ as app, answers, controller, prepare_voice as assets, speech


class Port:
    def __init__(self, data):
        self.data = BytesIO(data)
        self.written = bytearray()

    def reset_input_buffer(self):
        pass

    def write(self, command):
        self.written.extend(command)

    def read_until(self, separator, size):
        assert separator == b"\n"
        return self.data.readline(size)

    def read(self, count):
        return self.data.read(min(127, count))  # deliberately fragmented


HEADER = b"Range: no echo\r\nECU_AUDIO_MULAW_8000 40000\r\n"
AUDIO = bytes(range(256)) * 156 + bytes(64)


class MicrophoneTest(unittest.TestCase):
    def test_exact_binary_payload_after_telemetry(self):
        port = Port(HEADER + AUDIO + b"ECU_AUDIO_OK\r\nRange: no echo\r\n")
        with wave.open(controller.capture_microphone(port)) as audio:
            self.assertEqual(audio.getparams()[:4], (1, 2, 8000, 40000))
            self.assertEqual(audio.readframes(40000), controller.decode_mulaw(AUDIO))
        self.assertEqual(port.written, b"B")
        self.assertEqual(port.data.read(), b"Range: no echo\r\n")
        self.assertEqual(
            controller.decode_mulaw(b"\x00\x80\x7f\xff"),
            b"\x84\x82\x7c\x7d\x00\x00\x00\x00",
        )

    def test_bad_frames_never_reach_whisper(self):
        for data in (
            b"MIC_UNAVAILABLE\r\n",
            HEADER + AUDIO + b"ECU_AUDIO_FAULT\r\n",
            HEADER + AUDIO + b"Range: no echo\r\n",
        ):
            with self.subTest(data=data[-20:]), self.assertRaises(RuntimeError):
                controller.capture_microphone(Port(data))

    def test_missing_header_and_truncated_capture_time_out(self):
        for data, times in ((b"", [0, 5]), (HEADER + b"short", [0, 1, 2, 3, 4, 14])):
            with patch.object(controller.time, "monotonic", side_effect=times):
                with self.assertRaises(RuntimeError):
                    controller.capture_microphone(Port(data))


class AnswerTest(unittest.TestCase):
    def test_ollama_never_uses_cloud_even_with_key(self):
        with (
            patch.dict(os.environ, OPENAI_API_KEY="dummy"),
            patch.object(
                answers, "post_json", return_value={"message": {"content": " أهلاً "}}
            ) as post,
            patch("builtins.input", side_effect=["سؤال", "/quit"]),
            redirect_stdout(StringIO()) as output,
        ):
            app.main(["--text-only", "--ollama"])
        self.assertIn("Ollama: أهلاً", output.getvalue())
        self.assertEqual(post.call_count, 1)
        self.assertEqual(post.call_args.args[0], "http://127.0.0.1:11434/api/chat")
        self.assertNotIn("api_key", post.call_args.kwargs)

    def test_fact_mode_touches_no_optional_services(self):
        with (
            patch.object(answers, "post_json") as post,
            patch.object(app, "open_serial_port") as serial,
            patch.object(app, "load_speech") as load,
            patch("builtins.input", side_effect=["", "المحاكي بيوضح إيه؟", "/quit"]),
            redirect_stdout(StringIO()) as output,
        ):
            app.main(["--text-only", "--facts"])
        post.assert_not_called()
        serial.assert_not_called()
        load.assert_not_called()
        self.assertIn(
            "Offline fact card: " + offline_fallback("المحاكي بيوضح إيه؟"), output.getvalue()
        )

    def test_cloud_sends_only_three_previous_turns(self):
        turns = [{"role": "user", "content": str(i)} for i in range(12)]
        cloud_reply = {
            "output": [
                {"type": "reasoning"},
                {"type": "message", "content": [{"type": "output_text", "text": "أهلاً"}]},
            ]
        }
        with patch.object(answers, "post_json", return_value=cloud_reply) as post:
            result = answers.get_answer("سؤال", turns, ("chosen", "dummy"), "local")
        self.assertEqual(result, ("OpenAI", "أهلاً"))
        payload = post.call_args.args[1]
        self.assertEqual(payload["input"], turns[-6:] + [{"role": "user", "content": "سؤال"}])
        self.assertEqual(payload["model"], "chosen")
        self.assertFalse(payload["store"])

    def test_fallback_handles_invalid_replies_without_printing_secrets(self):
        for error in (TimeoutError("private"), {"output": None}, {}):
            with (
                patch.object(answers, "post_json", side_effect=[error, {"message": None}]) as post,
                redirect_stdout(StringIO()) as output,
            ):
                result = answers.get_answer("question", [], ("chosen", "private"), "local")
            self.assertEqual(result, ("Offline fact card", "I don’t have a verified answer for that yet."))
            self.assertNotIn("private", output.getvalue())
            self.assertEqual(post.call_count, 2)
            self.assertNotIn("private", str(post.call_args))

    def test_cloud_requires_model_and_explicit_credentials(self):
        with patch.dict(os.environ, clear=True):
            with self.assertRaisesRegex(RuntimeError, "ROBOT_CLOUD_MODEL"):
                answers.cloud_credentials()
            os.environ["ROBOT_CLOUD_MODEL"] = "chosen"
            with (
                patch.object(answers.sys.stdin, "isatty", return_value=False),
                self.assertRaisesRegex(RuntimeError, "interactive"),
            ):
                answers.cloud_credentials()
            with (
                patch.object(answers.sys.stdin, "isatty", return_value=True),
                patch.object(answers.getpass, "getpass", return_value=""),
            ):
                self.assertIsNone(answers.cloud_credentials())

    def test_face_returns_to_idle_after_a_failed_reply(self):
        port = Port(HEADER + AUDIO + b"ECU_AUDIO_OK\r\n")
        whisper = Mock()
        whisper.transcribe.return_value = ([Mock(text="المحاكي بيوضح إيه؟")], None)
        with (
            patch("builtins.input", side_effect=[""]),
            patch.object(app, "speak", side_effect=RuntimeError("No speaker")),
            redirect_stdout(StringIO()),
            self.assertRaisesRegex(RuntimeError, "No speaker"),
        ):
            app.conversation(port, Mock(), whisper, None, None)
        self.assertEqual(port.written, b"BTI")


class BilingualTest(unittest.TestCase):
    def test_offline_language_follows_the_question(self):
        for question, phrase in (
            ("What does the simulator demonstrate?", "wave, smile and stop"),
            ("What can the robot do?", "answer questions"),
            ("المحاكي بيوضح إيه؟", "المحاكي"),
        ):
            backend, reply = answers.get_answer(question, [], None, None)
            self.assertEqual(backend, "Offline fact card")
            self.assertIn(phrase, reply)

    def test_wrong_language_reply_uses_matching_fact_card(self):
        with patch.object(answers, "post_json", return_value={"message": {"content": "أهلاً"}}):
            backend, reply = answers.get_answer("What does the simulator demonstrate?", [], None, "local")
        self.assertEqual(backend, "Offline fact card")
        self.assertIn("wave, smile and stop", reply)

    def test_cpu_mode_and_language_per_turn(self):
        with (
            patch.dict(os.environ, ECU_VOICE_CPU="1"),
            patch.object(answers, "post_json", return_value={"message": {"content": "Hello"}}) as post,
        ):
            answers.get_answer("Hi", [{"role": "user", "content": "أهلا"}], None, "local")
            payload = post.call_args.args[1]
            self.assertIn("American English", payload["messages"][0]["content"])
            self.assertEqual(payload["options"]["num_gpu"], 0)

    def test_voice_selection_and_literal_stdin(self):
        for text, expected in (("Hello <test>", "enUS_ZiraM"), ("أهلاً بيك", "arEG_Hoda")):
            with (
                patch.dict(os.environ, SystemRoot="Windows"),
                patch.object(speech.subprocess, "CREATE_NO_WINDOW", 0, create=True),
                patch.object(speech.subprocess, "run", return_value=Mock(
                    returncode=0, stdout=bytes(100)
                )) as run,
            ):
                data = speech.synthesize_wav(text)
            request = json.loads(run.call_args.kwargs["input"])
            self.assertTrue(request["voice"].endswith(expected))
            self.assertEqual(request["text"], text)
            self.assertNotIn(text, " ".join(run.call_args.args[0]))
            with wave.open(BytesIO(data)) as wav:
                self.assertEqual(wav.getparams()[:4], (1, 2, 22050, 50))

    def test_stage_questions_skip_model(self):
        with patch.object(answers, "post_json") as post:
            for number, (prompt, reply) in enumerate(app.CARDS, 1):
                for question in (str(number), prompt):
                    self.assertEqual(answers.get_answer(question, [], None, "local"),
                                     ("Offline fact card", reply))
            post.assert_not_called()

    def test_hands_free_skips_enter_and_stops_on_three_empty_turns(self):
        port = Port((HEADER + AUDIO + b"ECU_AUDIO_OK\r\n") * 5)
        whisper = Mock()
        whisper.transcribe.side_effect = [
            ([Mock(text="Camera")], None), ([Mock(text="كاميرا")], None),
            ([], None), ([], None), ([], None),
        ]
        with (
            patch("builtins.input", side_effect=AssertionError("unexpected keyboard wait")),
            patch.object(app.time, "sleep"),
            patch.object(app, "speak", side_effect=lambda _, text, p: p.write(b"S")) as speak,
            patch.object(answers, "post_json") as post,
            redirect_stdout(StringIO()),
        ):
            app.conversation(port, Mock(), whisper, None, answers.OLLAMA_MODEL, hands_free=True)
        post.assert_not_called()
        self.assertEqual(speak.call_count, 2)
        self.assertEqual(bytes(port.written), b"BTSIBTSIBTIBTIBTII")

    def test_microphone_language(self):
        whisper = Mock()
        whisper.transcribe.return_value = ([Mock(text="hello")], None)
        with patch.object(app, "capture_microphone"):
            for choice, expected in (("auto", None), ("en", "en"), ("ar", "ar")):
                app.listen(Mock(), whisper, choice)
                self.assertEqual(whisper.transcribe.call_args.kwargs["language"], expected)


class SetupTest(unittest.TestCase):
    def test_interrupted_download_preserves_previous_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "model.bin"
            path.write_bytes(b"old")
            digest = hashlib.sha256(b"new").hexdigest()
            for data in (b"", b"bad", b"excess", KeyboardInterrupt()):
                response = Mock()
                response.read.side_effect = [data, b""]
                with patch.object(assets, "urlopen") as fetch:
                    fetch.return_value.__enter__.return_value = response
                    with self.assertRaises((ValueError, KeyboardInterrupt)):
                        assets.download(path, "test", 3, digest)
                self.assertEqual(path.read_bytes(), b"old")
                self.assertEqual(list(Path(temp).iterdir()), [path])
            with patch.object(assets, "urlopen", return_value=BytesIO(b"new")):
                assets.download(path, "test", 3, digest)
            self.assertEqual(path.read_bytes(), b"new")

    def test_existing_verified_assets_and_check_mode_require_no_network(self):
        manifest = {"piper/voice": (3, hashlib.sha256(b"new").hexdigest())}
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(assets, "ASSETS", manifest),
            patch.object(assets, "urlopen") as fetch,
        ):
            root = Path(temp)
            with self.assertRaisesRegex(RuntimeError, "Missing or damaged"):
                assets.prepare(root, check=True)
            (root / "piper").mkdir()
            (root / "piper/voice").write_bytes(b"new")
            assets.prepare(root)
            fetch.assert_not_called()
