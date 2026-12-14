"""Render the reviewed answers before a presentation. No user audio is cached."""

import hashlib
from io import BytesIO
import wave
from .knowledge import SPOKEN
from .prepare_voice import DEFAULT
from .speech import language, synthesize_wav


def main():
    directory = DEFAULT / "presentation"
    directory.mkdir(exist_ok=True)
    count = 0
    for reply in sorted(SPOKEN):
        target = directory / (hashlib.sha256(reply.encode()).hexdigest() + ".wav")
        try:
            data = synthesize_wav(reply, DEFAULT)
        except RuntimeError:
            if language(reply) == "ar":
                print(
                    "Arabic voice unavailable. Install Windows Hoda to cache Arabic replies."
                )
                continue
            raise
        with wave.open(BytesIO(data)) as clip:
            if (
                clip.getframerate() != (22050 if language(reply) == "ar" else 24000)
                or not clip.getnframes()
            ):
                raise RuntimeError("Kokoro unavailable. Check the voice installation.")
        if not target.is_file() or target.read_bytes() != data:
            target.write_bytes(data)
        count += 1
    print(f"Ready. Verified {count} of {len(SPOKEN)} replies.")


if __name__ == "__main__":
    main()
