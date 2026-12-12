"""Install missing speech assets, or verify the installed files offline."""

import argparse
import hashlib
from http.client import HTTPException
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import time
from urllib.request import urlopen

DATA_DIR = Path(os.getenv("LOCALAPPDATA") or Path.home())
DEFAULT = Path(os.getenv("ECU_VOICE_HOME") or DATA_DIR / "ECU-Robot-Voice")
VOICE = "ar_JO-kareem-medium"
BASE = {
    "whisper": "https://huggingface.co/Systran/faster-whisper-base/resolve/main/",
    "piper": "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/",
}
# Exact files from the tested handoff. Review upstream updates before changing these.
ASSETS = {
    "whisper/config.json": (
        2309,
        "56a6d8110d311f19c8f0471e562832c7527f146b567275bfca59fcf7c184da9a",
    ),
    "whisper/model.bin": (
        145217532,
        "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
    ),
    "whisper/tokenizer.json": (
        2203239,
        "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
    ),
    "whisper/vocabulary.txt": (
        459861,
        "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
    ),
    f"piper/{VOICE}.onnx": (
        63201294,
        "9e95cab07b679da603bba17c4dec7ab3111320571964ee95c0379603c086491e",
    ),
    f"piper/{VOICE}.onnx.json": (
        5024,
        "ea6d9b9d9076dbdb6bf5c98c6a141ef154959d2359709b37855727964e7d6c4d",
    ),
    "piper/MODEL_CARD": (283, "38e1e4f94c4cb9eda041a639096763a8c5681d0be5a5b3e22f990aed6bb4b86e"),
}


def valid(path: Path, size: int, digest: str) -> bool:
    if not path.is_file() or path.stat().st_size != size:
        return False
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() == digest


def download(path: Path, url: str, size: int, digest: str) -> None:
    """Publish only complete, verified files and clean up interrupted downloads."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False)
    partial = Path(temp.name)
    try:
        with temp as out, urlopen(url, timeout=120) as response:
            while block := response.read(1024 * 1024):
                if out.tell() + len(block) > size:
                    raise ValueError("Unexpected download size")
                out.write(block)
        if not valid(partial, size, digest):
            raise ValueError("Size or SHA-256 mismatch")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)


def prepare(root: Path, *, check: bool = False, typed: bool = False) -> None:
    for name, (size, digest) in ASSETS.items():
        group, filename = name.split("/")
        if typed and group == "whisper":
            continue
        path = root / name
        if valid(path, size, digest):
            continue
        if check:
            raise RuntimeError(f"Missing or damaged {path}. Run Setup-once.cmd.")
        print(f"Fetching {name} ...", flush=True)
        for attempt in range(3):
            try:
                download(path, BASE[group] + filename + "?download=true", size, digest)
                break
            except (OSError, HTTPException, ValueError) as error:
                if attempt == 2:
                    raise RuntimeError(f"Could not verify {name}: {error}") from error
                time.sleep(2**attempt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=DEFAULT)
    parser.add_argument("--check", action="store_true", help="Check files without downloading")
    args = parser.parse_args()
    try:
        prepare(args.assets, check=args.check)
    except (OSError, RuntimeError) as error:
        raise SystemExit(str(error))
    print("Verified speech assets in", args.assets)
