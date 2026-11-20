# Loading WAV files and converting them to the exchange format:
# mono, 16-bit signed PCM, 16 kHz.
#
# Anything else that is still a plain PCM WAV gets converted here:
#   - stereo / multi-channel  -> averaged to mono
#   - 8, 24 or 32-bit samples -> scaled to 16-bit
#   - other sample rates      -> linear interpolation to 16 kHz
# Linear interpolation is good enough for speech at these rates. If quality
# ever matters more, swap it for scipy.signal.resample_poly.

import wave
from pathlib import Path

import numpy as np

from .errors import AudioInputError

TARGET_RATE = 16000
MAX_SECONDS = 15.0       # this is for short commands, not dictation
QUIET_RMS = 100          # int16 RMS below this is treated as silence (~ -50 dBFS)


def load_wav(path):
    """Read a WAV file and return (samples as int16 numpy array, info dict)."""
    p = Path(path)
    if not p.exists():
        raise AudioInputError(f"File not found: {p}")
    if not p.is_file():
        raise AudioInputError(f"Not a file: {p}")
    if p.stat().st_size == 0:
        raise AudioInputError(f"File is empty: {p}")

    try:
        with wave.open(str(p), "rb") as wf:
            channels = wf.getnchannels()
            width = wf.getsampwidth()
            rate = wf.getframerate()
            n_frames = wf.getnframes()

            # check the header before reading any audio data
            if rate <= 0:
                raise AudioInputError(f"Invalid sample rate {rate} Hz in {p.name}")
            if channels <= 0:
                raise AudioInputError(f"Invalid channel count {channels} in {p.name}")
            if width not in (1, 2, 3, 4):
                raise AudioInputError(f"Unsupported sample width {width} bytes in {p.name}")
            if n_frames == 0:
                raise AudioInputError(f"WAV file has no audio frames: {p.name}")
            duration = n_frames / float(rate)
            if duration > MAX_SECONDS:
                raise AudioInputError(
                    f"Clip is {duration:.1f}s long, the limit is {MAX_SECONDS:.0f}s"
                )

            raw = wf.readframes(n_frames)
    except (wave.Error, EOFError) as e:
        # the wave module only reads uncompressed PCM, so MP3/OGG/float WAVs
        # and random files all end up here
        raise AudioInputError(
            f"Unsupported or corrupt audio in {p.name}: {e}. "
            "Expected an uncompressed PCM .wav file."
        ) from e

    # the header promises n_frames; if the file was cut short we get fewer bytes
    expected = n_frames * channels * width
    if len(raw) != expected:
        raise AudioInputError(
            f"Truncated WAV {p.name}: header says {expected} bytes of audio, "
            f"file has {len(raw)}"
        )

    samples = _to_int16(raw, width)
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1).astype(np.int16)

    converted = []
    if channels != 1:
        converted.append(f"{channels}ch->mono")
    if width != 2:
        converted.append(f"{width * 8}bit->16bit")
    if rate != TARGET_RATE:
        samples = resample(samples, rate, TARGET_RATE)
        converted.append(f"{rate}Hz->{TARGET_RATE}Hz")

    info = {
        "source_rate": rate,
        "source_channels": channels,
        "source_bits": width * 8,
        "duration_s": round(duration, 3),
        "converted": converted,
    }
    return samples, info


def _to_int16(raw, width):
    if width == 1:
        # 8-bit WAV is unsigned, centered on 128
        a = np.frombuffer(raw, dtype=np.uint8).astype(np.int16)
        return ((a - 128) << 8).astype(np.int16)
    if width == 2:
        return np.frombuffer(raw, dtype="<i2").copy()
    if width == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        # take the top two bytes of each little-endian 24-bit sample
        return (b[:, 1].astype(np.int16) | (b[:, 2].astype(np.int16) << 8)).astype(np.int16)
    if width == 4:
        a = np.frombuffer(raw, dtype="<i4")
        return (a >> 16).astype(np.int16)
    raise AudioInputError(f"Unsupported sample width: {width} bytes")


def resample(samples, src_rate, dst_rate):
    if src_rate == dst_rate or len(samples) == 0:
        return samples
    n_out = int(round(len(samples) * dst_rate / float(src_rate)))
    x_old = np.linspace(0.0, 1.0, num=len(samples), endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=n_out, endpoint=False)
    out = np.interp(x_new, x_old, samples.astype(np.float32))
    return np.clip(np.round(out), -32768, 32767).astype(np.int16)


def rms(samples):
    if len(samples) == 0:
        return 0.0
    return float(np.sqrt(np.mean(samples.astype(np.float64) ** 2)))


def is_quiet(samples, threshold=QUIET_RMS):
    return rms(samples) < threshold


def write_wav(path, samples, rate=TARGET_RATE):
    """Save int16 mono samples. Used by the recorder and the fixture generator."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(np.asarray(samples, dtype="<i2").tobytes())
    return p
