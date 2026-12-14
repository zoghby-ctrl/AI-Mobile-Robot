"""Build only the public demo. Never publish the repository or a voice model directory."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import wave

from pc.robot_voice.prepare_voice import DEFAULT
from .catalog import public_data

HERE = Path(__file__).resolve().parent
WEB = HERE.parent / "web"
OUT = HERE.parents[2] / "build" / "robot-public"
FILES = (
    "mark.svg", "demo.css", "demo.js", "face-link.mjs", "studio.mjs", "voice.mjs",
    "listen-worklet.js", "conversation.mjs", "robot.webp",
    "fonts/manrope.woff2", "fonts/plex-arabic.woff2", "fonts/plex-arabic-bold.woff2",
    "fonts/manrope-license.txt", "fonts/plex-license.txt",
)


def clip(lang, text):
    cache = DEFAULT / ("kemetone-replies" if lang == "ar" else "presentation")
    path = cache / (hashlib.sha256(text.encode()).hexdigest() + ".wav")
    if lang == "en" and not path.exists():
        from pc.robot_voice.speech import synthesize_wav
        cache.mkdir(exist_ok=True)
        audio = synthesize_wav(text, DEFAULT)
        if int.from_bytes(audio[24:28], "little") != 24000:
            raise ValueError("Install Kokoro Heart before building the public voices")
        path.write_bytes(audio)
    with wave.open(str(path), "rb") as reader:
        if (reader.getparams()[:3] != (1, 2, 24000) or reader.getnframes() < 3000
                or len(reader.readframes(reader.getnframes())) != 2 * reader.getnframes()):
            raise ValueError(f"Invalid voice clip: {path}")
    return path.read_bytes()


def build(out=OUT, *, get_clip=clip):
    data = public_data()
    files = {name: (WEB / name).read_bytes() for name in FILES}
    files["robot.mesh"] = gzip.decompress((WEB / "robot.mesh.gz").read_bytes())
    files["site.mjs"] = (HERE / "site.mjs").read_bytes()
    files["catalog.json"] = json.dumps(data, ensure_ascii=False).encode()
    html = (WEB / "index.html").read_text(encoding="utf-8")
    html = html.replace('<html lang="en">', '<html lang="en" data-hosted>')
    html, replacements = re.subn(r"<h3>OLED display</h3>.*?<h3>Simulation</h3>", """<h3>Voice credits</h3>
          <p><a href="https://huggingface.co/Rabe3/kemetone" target="_blank" rel="noopener">KemeTone</a> · Egyptian Arabic.
          <a href="https://huggingface.co/hexgrad/Kokoro-82M" target="_blank" rel="noopener">Kokoro Heart</a> · English.
          We prepared these robot replies using synthetic voices.</p>
          <h3>Simulation</h3>""", html, flags=re.S)
    if replacements != 1 or "data-hosted" not in html:
        raise ValueError("Check the hosted template against web/index.html")
    html = html.replace("Try an offline question", "Try a project question").replace("Laptop simulator", "Browser simulator")
    files["index.html"] = html.encode()
    files["_headers"] = (HERE / "_headers").read_bytes()
    for lang in ("en", "ar"):
        for key, caption in data[lang].items():
            files[f"speech/{lang}-{key}.wav"] = get_clip(lang, caption)
    if out.is_symlink():
        raise RuntimeError("Choose a regular directory for public assets")
    if out.exists():
        unexpected = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()} - files.keys()
        if unexpected or any(p.is_symlink() for p in out.rglob("*")):
            raise RuntimeError(f"Unexpected public assets: {unexpected}")
    for name, content in files.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    print(f"Built {len(files)} public files, {sum(map(len,files.values())) / 1e6:.1f} MB.")


if __name__ == "__main__":
    build()
