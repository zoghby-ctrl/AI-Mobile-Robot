import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from .backends import make_backend
from .errors import STTError
from .transcribe import transcribe_or_type


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m stt", description="Speech to text for robot commands")
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("transcribe", help="transcribe a WAV file")
    t.add_argument("wav", nargs="?", help="path to a .wav file (omit with --typed-fallback to just type)")
    t.add_argument("--backend", choices=["fake", "whisper"], default=None,
                   help="default: $STT_BACKEND or fake")
    t.add_argument("--typed-fallback", action="store_true",
                   default=os.environ.get("STT_TYPED_FALLBACK") == "1")

    r = sub.add_parser("record", help="record from the laptop mic, then transcribe")
    r.add_argument("--seconds", type=float, default=4.0)
    r.add_argument("--out", default=None, help="default: recordings/<timestamp>.wav (git-ignored)")
    r.add_argument("--backend", choices=["fake", "whisper"], default=None)
    r.add_argument("--typed-fallback", action="store_true",
                   default=os.environ.get("STT_TYPED_FALLBACK") == "1")

    args = ap.parse_args(argv)

    try:
        backend = make_backend(args.backend)
        if args.cmd == "record":
            from .record import record_wav
            out = args.out or Path("recordings") / (datetime.now().strftime("%Y%m%d_%H%M%S") + ".wav")
            wav = str(record_wav(out, seconds=args.seconds))
        else:
            wav = args.wav
        result = transcribe_or_type(wav, backend=backend, typed_fallback=args.typed_fallback)
    except STTError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
