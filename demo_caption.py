"""Offline fixture entry point: no speakers, SDK, credentials or network."""

import argparse
import json
from pathlib import Path

from .fake_backend import reply_with_optional_speech


FIXTURES = Path(__file__).parent / "fixtures" / "replies.json"


class SynthesisFailure:
    def synthesize(self, text, output_path):
        raise RuntimeError("Injected synthesis failure")


def main(argv=None):
    replies = json.loads(FIXTURES.read_text(encoding="utf-8"))["replies"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("success", "synthesis-failure", "playback-failure"), default="success")
    parser.add_argument("--reply-id", choices=[reply["reply_id"] for reply in replies], default=replies[0]["reply_id"])
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "generated")
    args = parser.parse_args(argv)
    reply = next(reply for reply in replies if reply["reply_id"] == args.reply_id)
    result = reply_with_optional_speech(
        reply["caption"],
        args.output_dir / reply["filename"],
        provider=SynthesisFailure() if args.case == "synthesis-failure" else "fake",
        play_audio=True,
        playback=lambda _path: args.case != "playback-failure",
    )
    # ASCII escaping is portable across Windows terminals; JSON preserves the
    # original Arabic caption exactly when decoded by the integration owner.
    print(json.dumps({"reply_id": reply["reply_id"], **result}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
