
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pc.voice.tts.fake_backend import (
    AzureSpeechBackend,
    FakeBackend,
    synthesize_wav,
    reply_with_optional_speech,
)


class BrokenBackend:
    def synthesize(self, text, output_path):
        raise RuntimeError("Simulated backend failure")


class CallbackBackend:
    def __init__(self, write):
        self.write = write

    def synthesize(self, text, output_path):
        self.write(output_path)


class TestFakeBackend(unittest.TestCase):

    def test_synthesize_wav(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "test.wav"

            result = synthesize_wav("أهلاً بيك", output, provider="fake")

            self.assertTrue(output.exists())
            self.assertEqual(result["path"], str(output))
            self.assertGreaterEqual(result["latency_ms"], 0)

            with wave.open(str(output), "rb") as wav:
                self.assertEqual(wav.getnchannels(), 1)
                self.assertEqual(wav.getsampwidth(), 2)
                self.assertEqual(wav.getframerate(), 16000)
                self.assertEqual(wav.getcomptype(), "NONE")

    def test_empty_text(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "test.wav"

            with self.assertRaises(ValueError):
                synthesize_wav("", output, provider="fake")

    def test_text_fallback(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "test.wav"

            result = reply_with_optional_speech(
                "أهلاً بيك",
                output,
                provider=BrokenBackend()
            )

            self.assertEqual(result["text"], "أهلاً بيك")
            self.assertIsNone(result["speech"])
            self.assertIsNotNone(result["speech_error"])

    def test_invalid_output_preserves_existing_wav_and_skips_playback(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "test.wav"
            synthesize_wav("أهلاً بيك", output, provider="fake")
            original = output.read_bytes()
            writers = {
                "missing": lambda _path: None,
                "malformed": lambda path: path.write_bytes(b"not a WAV"),
                "wrong format": lambda path: path.write_bytes(
                    original[:24] + (8000).to_bytes(4, "little") + original[28:]
                ),
                "truncated": lambda path: path.write_bytes(original[:-2]),
            }
            for case, writer in writers.items():
                with self.subTest(case=case), patch(
                    "pc.voice.tts.fake_backend.play_wav"
                ) as play:
                    result = reply_with_optional_speech(
                        "أهلاً بيك", output, play_audio=True,
                        provider=CallbackBackend(writer),
                    )
                    self.assertEqual(result["text"], "أهلاً بيك")
                    self.assertIsNone(result["speech"])
                    self.assertTrue(result["speech_error"])
                    self.assertEqual(output.read_bytes(), original)
                    play.assert_not_called()
            self.assertEqual(list(Path(temp_dir).iterdir()), [output])

    def test_valid_new_output_replaces_existing_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "test.wav"
            output.write_bytes(b"old")
            result = synthesize_wav("أهلاً بيك", output, provider=FakeBackend())
            self.assertEqual(result["path"], str(output))
            with wave.open(str(output), "rb") as audio:
                self.assertGreater(audio.getnframes(), 0)

    def test_azure_cancellation_details_are_reported(self):
        config = SimpleNamespace(set_speech_synthesis_output_format=lambda _fmt: None)
        cancellation = SimpleNamespace(
            reason="cancelled",
            cancellation_details=SimpleNamespace(error_details="test cancellation"),
        )
        sdk = SimpleNamespace(
            SpeechConfig=lambda **_kwargs: config,
            SpeechSynthesisOutputFormat=SimpleNamespace(Riff16Khz16BitMonoPcm="riff16"),
            audio=SimpleNamespace(AudioOutputConfig=lambda **_kwargs: None),
            SpeechSynthesizer=lambda **_kwargs: SimpleNamespace(
                speak_text_async=lambda _text: SimpleNamespace(get=lambda: cancellation)
            ),
            ResultReason=SimpleNamespace(SynthesizingAudioCompleted="done"),
        )
        services = SimpleNamespace(speech=sdk)
        modules = {
            "azure": SimpleNamespace(cognitiveservices=services),
            "azure.cognitiveservices": services,
            "azure.cognitiveservices.speech": sdk,
        }
        with patch.dict("sys.modules", modules), patch.dict(
            "os.environ", {"AZURE_SPEECH_KEY": "test-key", "AZURE_SPEECH_REGION": "test-region"}
        ):
            with self.assertRaisesRegex(RuntimeError, "test cancellation"):
                AzureSpeechBackend().synthesize("أهلاً بيك", Path("unused.wav"))


if __name__ == "__main__":
    unittest.main()
