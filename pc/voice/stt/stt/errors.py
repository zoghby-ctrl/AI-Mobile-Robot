class STTError(Exception):
    """Base class for everything this module raises on purpose."""


class AudioInputError(STTError):
    """The file is missing, not a WAV, empty, too long, or otherwise unusable."""


class BackendError(STTError):
    """The speech-to-text backend is missing or failed while transcribing."""
