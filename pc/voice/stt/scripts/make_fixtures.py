"""Generate synthetic WAV fixtures into fixtures/generated/ (git-ignored).

Nothing here is a real voice. The "speech" clips are tone sweeps so they are
loud enough to pass the silence check; the fake backend maps each file name
to its Egyptian Arabic sentence from stt/examples.py.

    python scripts/make_fixtures.py
"""

import struct
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stt.audio import write_wav  # noqa: E402
from stt.examples import EXAMPLES  # noqa: E402

RATE = 16000


def tone(seconds=1.2, f0=220.0, f1=660.0, rate=RATE, amp=0.3):
    t = np.arange(int(seconds * rate)) / rate
    freq = f0 + (f1 - f0) * t / seconds
    sig = amp * np.sin(2 * np.pi * np.cumsum(freq) / rate)
    return (sig * 32767).astype(np.int16)


def make_all(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    made = []

    for i, (name, _text, _en) in enumerate(EXAMPLES):
        made.append(write_wav(out / name, tone(f0=200 + 30 * i)))

    # near-silent clip: a bit of low noise, well under the silence threshold
    rng = np.random.default_rng(0)
    quiet = rng.normal(0, 20, RATE * 2).astype(np.int16)
    made.append(write_wav(out / "quiet.wav", quiet))

    # loud clip the fake backend has no answer for -> empty transcription
    made.append(write_wav(out / "unknown_words.wav", tone(f0=500, f1=300)))

    # valid but not in the exchange format: stereo, 44.1 kHz
    st = tone(rate=44100)
    stereo = np.column_stack([st, st]).reshape(-1)
    with wave.open(str(out / "stereo_44k.wav"), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(stereo.astype("<i2").tobytes())
    made.append(out / "stereo_44k.wav")

    # 8-bit, 8 kHz
    t8 = tone(rate=8000)
    u8 = ((t8.astype(np.int32) >> 8) + 128).astype(np.uint8)
    with wave.open(str(out / "pcm8_8k.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(1)
        wf.setframerate(8000)
        wf.writeframes(u8.tobytes())
    made.append(out / "pcm8_8k.wav")

    # broken inputs
    (out / "empty.wav").write_bytes(b"")
    (out / "not_audio.wav").write_text("this is not a wav file\n")
    (out / "fake.mp3").write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x00" + b"\x00" * 64)
    with wave.open(str(out / "no_frames.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
    made.append(write_wav(out / "too_long.wav", np.zeros(RATE * 20, dtype=np.int16) + 1000))
    made += [out / "empty.wav", out / "not_audio.wav", out / "fake.mp3", out / "no_frames.wav"]

    # truncated / bad-header WAVs, all built from a valid clip
    good = write_wav(out / "_base.wav", tone(seconds=0.5)).read_bytes()
    (out / "_base.wav").unlink()
    (out / "truncated_1byte.wav").write_bytes(good[:-1])     # half a sample missing
    (out / "truncated_frame.wav").write_bytes(good[:-2])     # one full frame missing
    zero = bytearray(good)
    zero[24:28] = struct.pack("<I", 0)                       # sample rate
    zero[28:32] = struct.pack("<I", 0)                       # byte rate
    (out / "zero_rate.wav").write_bytes(bytes(zero))
    made += [out / "truncated_1byte.wav", out / "truncated_frame.wav", out / "zero_rate.wav"]
    return made


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else ROOT / "fixtures" / "generated"
    files = make_all(target)
    print(f"wrote {len(files)} files to {target}")
