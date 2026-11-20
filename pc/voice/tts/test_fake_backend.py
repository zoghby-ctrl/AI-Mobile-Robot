
import tempfile
import unittest
import wave
from pathlib import Path

from fake_backend import (
    synthesize_wav,
    reply_with_optional_speech,
)


class BrokenBackend:
    def synthesize(self, text, output_path):
        raise RuntimeError("Simulated backend failure")


class TestFakeBackend(unittest.TestCase):

    def test_synthesize_wav(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "test.wav"

            result = synthesize_wav("أهلاً بيك", output)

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
                synthesize_wav("", output)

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


if __name__ == "__main__":
    unittest.main()
