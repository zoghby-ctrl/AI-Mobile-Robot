import hashlib
import io
import json
import tempfile
import unittest
import wave
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from pc.voice.tts import reply_with_optional_speech
from pc.voice.tts.demo_caption import FIXTURES, main
from pc.voice.tts.fake_backend import FakeBackend, synthesize_wav


REPLIES = json.loads(FIXTURES.read_text(encoding="utf-8"))["replies"]


class RecordingBackend(FakeBackend):
    def __init__(self):
        self.captions = []

    def synthesize(self, text, output_path):
        self.captions.append(text)
        super().synthesize(text, output_path)


class TestCaptionRecovery(unittest.TestCase):
    def assert_fixture_wav(self, output, reply):
        expected = reply["expected_wav"]
        self.assertEqual(output.name, reply["filename"])
        self.assertEqual(output.stem, reply["reply_id"])
        with wave.open(str(output), "rb") as audio:
            self.assertEqual(audio.getnchannels(), expected["channels"])
            self.assertEqual(audio.getsampwidth(), expected["sample_width_bytes"])
            self.assertEqual(audio.getframerate(), expected["sample_rate_hz"])
            self.assertEqual(audio.getcomptype(), expected["compression"])
            self.assertEqual(audio.getnframes(), expected["frame_count"])
            frames = audio.readframes(audio.getnframes())
            self.assertEqual(len(frames), expected["frame_count"] * 2)
            self.assertTrue(any(frames), "The fake tone must not be silent")
        self.assertEqual(hashlib.sha256(output.read_bytes()).hexdigest(), expected["sha256"])

    def test_golden_wavs_match_reply_filenames_and_original_captions(self):
        with tempfile.TemporaryDirectory() as directory:
            for reply in REPLIES:
                with self.subTest(reply=reply["reply_id"]):
                    backend = RecordingBackend()
                    output = Path(directory) / reply["filename"]
                    result = reply_with_optional_speech(reply["caption"], output, provider=backend)
                    self.assertEqual(backend.captions, [reply["caption"]])
                    self.assertEqual(result["text"], reply["caption"])
                    self.assertEqual(result["speech"]["path"], str(output))
                    self.assertGreaterEqual(result["speech"]["latency_ms"], 0)
                    self.assertEqual(result["status"], "audio_ready")
                    self.assertIsNone(result["speech_error"])
                    self.assert_fixture_wav(output, reply)

    def test_injected_playback_success_returns_original_caption(self):
        with tempfile.TemporaryDirectory() as directory:
            for reply in REPLIES:
                with self.subTest(reply=reply["reply_id"]):
                    output = Path(directory) / reply["filename"]
                    playback = Mock(return_value=None)
                    result = reply_with_optional_speech(reply["caption"], output,
                        provider="fake", play_audio=True, playback=playback)
                    playback.assert_called_once_with(str(output))
                    self.assertEqual(result["text"], reply["caption"])
                    self.assertEqual(result["status"], "played")
                    self.assertIsNone(result["speech_error"])
                    self.assert_fixture_wav(output, reply)

    def test_synthesis_exception_keeps_caption_and_skips_playback(self):
        with tempfile.TemporaryDirectory() as directory:
            reply = REPLIES[0]
            output = Path(directory) / reply["filename"]
            backend = Mock()
            backend.synthesize.side_effect = RuntimeError("Injected synthesis failure")
            playback = Mock()
            result = reply_with_optional_speech(reply["caption"], output,
                provider=backend, play_audio=True, playback=playback)
            self.assertEqual(backend.synthesize.call_args.args[0], reply["caption"])
            self.assertEqual(result["text"], reply["caption"])
            self.assertEqual(result["status"], "synthesis_failed")
            self.assertIsNone(result["speech"])
            self.assertIn("Injected synthesis failure", result["speech_error"])
            self.assertFalse(output.exists())
            playback.assert_not_called()

    def test_playback_exception_keeps_caption_and_valid_generated_wav(self):
        with tempfile.TemporaryDirectory() as directory:
            reply = REPLIES[0]
            output = Path(directory) / reply["filename"]
            playback = Mock(side_effect=RuntimeError("Injected playback failure"))
            result = reply_with_optional_speech(reply["caption"], output,
                provider="fake", play_audio=True, playback=playback)
            playback.assert_called_once_with(str(output))
            self.assertEqual(result["text"], reply["caption"])
            self.assertEqual(result["status"], "playback_failed")
            self.assertEqual(result["speech_error"], "Injected playback failure")
            self.assertEqual(result["speech"]["path"], str(output))
            self.assert_fixture_wav(output, reply)

    def test_playback_false_is_a_reported_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            reply = REPLIES[0]
            result = reply_with_optional_speech(reply["caption"], Path(directory) / reply["filename"],
                provider="fake", play_audio=True, playback=Mock(return_value=False))
            self.assertEqual(result["text"], reply["caption"])
            self.assertEqual(result["status"], "playback_failed")
            self.assertEqual(result["speech_error"], "Playback callback reported failure.")

    def test_playback_is_skipped_when_not_requested(self):
        with tempfile.TemporaryDirectory() as directory:
            playback = Mock()
            reply = REPLIES[0]
            result = reply_with_optional_speech(reply["caption"], Path(directory) / reply["filename"],
                provider="fake", playback=playback)
            self.assertEqual(result["status"], "audio_ready")
            playback.assert_not_called()

    def test_default_playback_remains_available_without_callback(self):
        with tempfile.TemporaryDirectory() as directory, patch("pc.voice.tts.fake_backend.play_wav") as play:
            reply = REPLIES[0]
            output = Path(directory) / reply["filename"]
            result = reply_with_optional_speech(reply["caption"], output, provider="fake", play_audio=True)
            play.assert_called_once_with(str(output))
            self.assertEqual(result["status"], "played")

    def test_default_playback_exception_returns_caption(self):
        with tempfile.TemporaryDirectory() as directory, patch("pc.voice.tts.fake_backend.play_wav",
                side_effect=RuntimeError("No playback device")):
            reply = REPLIES[0]
            result = reply_with_optional_speech(reply["caption"], Path(directory) / reply["filename"],
                provider="fake", play_audio=True)
            self.assertEqual(result["text"], reply["caption"])
            self.assertEqual(result["status"], "playback_failed")
            self.assertEqual(result["speech_error"], "No playback device")

    def test_failed_new_reply_never_returns_old_reply_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / REPLIES[0]["filename"]
            synthesize_wav(REPLIES[0]["caption"], output, provider="fake")
            original = output.read_bytes()
            backend = Mock()
            backend.synthesize.side_effect = RuntimeError("Cannot synthesize new reply")
            result = reply_with_optional_speech(REPLIES[1]["caption"], output, provider=backend)
            self.assertEqual(result["text"], REPLIES[1]["caption"])
            self.assertEqual(result["status"], "synthesis_failed")
            self.assertIsNone(result["speech"])
            self.assertEqual(output.read_bytes(), original)

    def test_empty_playback_exception_has_nonempty_error(self):
        with tempfile.TemporaryDirectory() as directory:
            reply = REPLIES[0]
            result = reply_with_optional_speech(reply["caption"], Path(directory) / reply["filename"],
                provider="fake", play_audio=True, playback=Mock(side_effect=RuntimeError()))
            self.assertEqual(result["status"], "playback_failed")
            self.assertEqual(result["speech_error"], "RuntimeError")

    def test_demo_flags_reproduce_all_outcomes_without_devices_or_credentials(self):
        expected = {"success": "played", "synthesis-failure": "synthesis_failed", "playback-failure": "playback_failed"}
        with tempfile.TemporaryDirectory() as directory, patch("pc.voice.tts.fake_backend.play_wav") as real_play:
            for reply in REPLIES:
                for case, status in expected.items():
                    with self.subTest(reply=reply["reply_id"], case=case), redirect_stdout(io.StringIO()) as stream:
                        exit_code = main(["--case", case, "--reply-id", reply["reply_id"], "--output-dir", directory])
                    result = json.loads(stream.getvalue())
                    self.assertEqual(exit_code, 0)
                    self.assertEqual(result["reply_id"], reply["reply_id"])
                    self.assertEqual(result["text"], reply["caption"])
                    self.assertEqual(result["status"], status)
            real_play.assert_not_called()


if __name__ == "__main__":
    unittest.main()
