# Optional laptop microphone recording. Needs sounddevice
# (pip install -r requirements-real.txt). Nothing else in this module
# depends on it, so the WAV path keeps working without a mic.

from pathlib import Path

from .audio import TARGET_RATE, write_wav
from .errors import STTError


def record_wav(out_path, seconds=4.0, rate=TARGET_RATE):
    try:
        import sounddevice as sd
    except ImportError as e:
        raise STTError(
            "Microphone recording needs sounddevice: "
            "pip install -r requirements-real.txt (or pass a WAV file instead)"
        ) from e

    print(f"Recording {seconds:.1f}s... speak now")
    try:
        data = sd.rec(int(seconds * rate), samplerate=rate, channels=1, dtype="int16")
        sd.wait()
    except Exception as e:
        raise STTError(f"Microphone recording failed: {e}") from e
    print("Done.")
    return write_wav(Path(out_path), data.reshape(-1), rate)
