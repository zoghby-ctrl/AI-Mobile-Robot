"""Exercise the hosted build and Worker offline, without voice models or deployment."""

import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from pc.robot_voice.speech import pcm_to_wav
from .build import HERE, build


def main():
    # Never mix test clips into the real deployment directory.
    silence = pcm_to_wav(bytes(9600), 24000)
    with TemporaryDirectory() as temp:
        build(Path(temp), get_clip=lambda lang, text: silence)
        return subprocess.run(
            ["node", "--test", HERE / "site.test.mjs"],
            env={**os.environ, "ROBOT_TEST_SITE": temp},
        ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
