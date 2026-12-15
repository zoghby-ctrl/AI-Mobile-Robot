"""Assemble the engineer and owner archives without copying the working tree."""
from pathlib import Path
import hashlib
import zipfile

ROOT = Path(__file__).resolve().parents[2]

OUT = ROOT / "build/handoff"
KIT = ROOT / "firmware/Board-sketches"
SKETCH = KIT / "RobotDirect/RobotDirect.ino"

CAM = ROOT / "firmware/Board-sketches/RobotCamera"
PDF = ROOT / "firmware/main-controller/ECU-Wiring-Direct.pdf"


def audio_client():
    reader = (ROOT / "pc/robot_voice/controller.py").read_text(encoding="utf-8")
    body = reader[reader.index("SAMPLE_RATE ="):reader.index("def open_serial_port")] + reader[reader.index("def decode_mulaw"):]
    return Path(__file__).with_name("monitor.py").read_text(encoding="utf-8").replace("# READ_FRAME", body)


def bundle(path, assets):
    # Ship Windows text consistently even when building from a Linux checkout.
    assets = {name: (data if name.endswith(".pdf") else
                     data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
              for name, data in assets.items()}
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in assets.items():
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(assets)
        for name, data in assets.items():
            assert archive.read(name) == data
    print(path.name, path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest()[:12])


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    code = SKETCH.read_bytes()
    audio = audio_client()
    compile(audio, "ListenCheck.py", "exec")
    standalone = OUT / "RobotDirect/RobotDirect.ino"
    standalone.parent.mkdir(exist_ok=True)
    standalone.write_bytes(code)
    client = ("Start-Robot-USB.cmd", "pc/agent/chat.py", "pc/intent/parser.py")
    client += tuple("pc/robot_voice/" + name for name in (
        "__init__.py", "__main__.py", "answers.py", "cache_answers.py", "controller.py",
        "knowledge.py", "prepare_voice.py", "presentation.py", "search.py", "speech.py",
        "Setup-once.cmd", "voice-requirements.txt"))
    bundle(OUT / "ECU-Engineer-Direct.zip", {
        **{"Optional-PC/"+name:(ROOT/name).read_bytes() for name in client},
        "Optional-PC/SETUP.txt": Path(__file__).with_name("voice.txt").read_bytes(),
        "01-Wiring-and-checkout.pdf": PDF.read_bytes(),
        "RobotDirect/RobotDirect.ino": code,
        "Optional-PC/ListenCheck.py": audio.encode("utf-8"),
    })
    camera = {f"RobotCamera/{name}": (CAM / name).read_bytes() for name in (
        "RobotCamera.ino", "app_httpd.cpp", "camera_index.h", "camera_pins.h",
        "LICENSE-APACHE-2.0.txt", "partitions.csv")}
    camera["START-HERE.txt"] = Path(__file__).with_name("camera.txt").read_bytes()
    bundle(OUT / "ECU-ESP32-CAM-Only.zip", camera)
