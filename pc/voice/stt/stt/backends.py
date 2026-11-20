# Speech-to-text backends.
#
# A backend is any object with:
#     name: str
#     transcribe(samples: np.ndarray[int16], sample_rate: int) -> str
#
# FakeBackend needs nothing installed and is what the tests and the demo use.
# WhisperBackend is the real Arabic-capable one (faster-whisper, runs locally
# on CPU). It is imported lazily so the rest of the module works without it.

import os

import numpy as np

from .errors import BackendError


class FakeBackend:
    """Returns scripted text instead of listening to the audio.

    responses: dict of {file name: text}. The file name is passed in through
    set_source() by transcribe_wav, so a fixture like go_forward.wav can be
    mapped to the sentence it is supposed to contain.
    """

    name = "fake"

    def __init__(self, responses=None, default="", fail_with=None):
        self.responses = dict(responses or {})
        self.default = default
        self.fail_with = fail_with
        self.calls = []
        self._source = None

    def set_source(self, filename):
        self._source = filename

    def transcribe(self, samples, sample_rate):
        self.calls.append((self._source, len(samples), sample_rate))
        if self.fail_with is not None:
            raise self.fail_with
        return self.responses.get(self._source, self.default)


class WhisperBackend:
    """faster-whisper running locally. Arabic is set as the language because
    auto-detect sometimes picks the wrong language on very short clips."""

    name = "whisper"

    def __init__(self, model_size=None, model_dir=None, language="ar",
                 device="cpu", compute_type="int8"):
        self.model_size = model_size or os.environ.get("STT_WHISPER_MODEL", "small")
        self.model_dir = model_dir or os.environ.get("STT_MODEL_DIR")
        self.language = language
        self.device = device
        self.compute_type = compute_type
        self._model = None

    def _load(self):
        if self._model is not None:
            return self._model
        try:
            from faster_whisper import WhisperModel
        except ImportError as e:
            raise BackendError(
                "faster-whisper is not installed. "
                "Run: pip install -r requirements-real.txt"
            ) from e
        try:
            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
                download_root=self.model_dir,
            )
        except Exception as e:
            raise BackendError(f"Could not load Whisper model '{self.model_size}': {e}") from e
        return self._model

    def transcribe(self, samples, sample_rate):
        model = self._load()
        audio = samples.astype(np.float32) / 32768.0
        try:
            segments, _ = model.transcribe(
                audio,
                language=self.language,
                beam_size=5,
                vad_filter=True,
            )
            return " ".join(s.text.strip() for s in segments).strip()
        except Exception as e:
            raise BackendError(f"Whisper failed: {e}") from e


def make_backend(name=None):
    name = (name or os.environ.get("STT_BACKEND") or "fake").lower()
    if name == "fake":
        from .examples import FAKE_RESPONSES
        return FakeBackend(responses=FAKE_RESPONSES)
    if name == "whisper":
        return WhisperBackend()
    raise BackendError(f"Unknown backend '{name}'. Use 'fake' or 'whisper'.")
