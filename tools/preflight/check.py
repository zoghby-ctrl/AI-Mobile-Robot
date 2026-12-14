"""Check the offline browser rehearsal without opening a browser or a device."""
import argparse
from pathlib import Path
import shlex
import socket
import sys

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = (
    "pc/demo/__main__.py", "pc/demo/interaction.py", "pc/demo/localhost.py",
    "pc/demo/web/conversation.mjs", "pc/demo/web/listen-worklet.js",
    "pc/demo/voice.py", "pc/demo/web/voice.mjs", "pc/robot_voice/knowledge.py",
    "pc/robot_voice/search.py", "pc/robot_voice/speech.py", "pc/robot_voice/prepare_voice.py",
    "pc/robot_voice/presentation.py",
    "pc/demo/robot.py", "pc/demo/session.py", "pc/intent/parser.py", "pc/agent/chat.py",
    "pc/demo/web/index.html", "pc/demo/web/demo.css", "pc/demo/web/demo.js", "pc/demo/web/mark.svg",
    "pc/demo/web/face-link.mjs", "pc/demo/web/studio.mjs", "pc/demo/web/robot.mesh.gz",
    "pc/demo/web/robot.webp", "pc/demo/web/fonts/manrope.woff2",
    "pc/demo/web/fonts/plex-arabic.woff2", "pc/demo/web/fonts/plex-arabic-bold.woff2",
)


def checkout_error(root):
    if sys.version_info < (3, 11):
        return "Install Python 3.11 or later and run this check again."
    for name in REQUIRED:
        try:
            with (root / name).open("rb") as asset:
                if asset.read(1):
                    continue
        except OSError:
            pass
        return f"Restore missing, unreadable or empty file {name} in {root}."
    entry = root / REQUIRED[0]
    try:
        compile(entry.read_bytes(), str(entry), "exec")
    except (SyntaxError, OSError) as error:
        return f"Repair {entry} before launching ({error})."
    return None


def port_error(port):
    with socket.socket() as probe:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            probe.bind(("127.0.0.1", port))
            probe.listen(1)
        except OSError as error:
            return str(error)
    return None


def check(root, port):
    if not 1 <= port <= 65535:
        return "Choose a --port between 1 and 65535."
    problem = checkout_error(root)
    if problem:
        return problem
    error = port_error(port)
    if error:
        for offset in range(1, 21):
            alternate = (port - 1 + offset) % 65535 + 1
            if not port_error(alternate):
                return (f"Cannot use 127.0.0.1:{port} ({error}). Retry with --port {alternate}.\n"
                        + launch_instructions(root, alternate))
        return f"Cannot use 127.0.0.1:{port} ({error}). Retry with a different --port."
    return None


def launch_instructions(root, port):
    lines = ["The port is available now and may be taken before launch."]
    if Path.cwd().resolve() != root:
        if sys.platform == "win32":
            lines.append("Set-Location -LiteralPath '" + str(root).replace("'", "''") + "'")
        else:
            lines.append("cd " + shlex.quote(str(root)))
    launcher = "python" if sys.platform == "win32" else "python3"
    lines.append(f"{launcher} -m pc.demo --open --port {port}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8008)
    args = parser.parse_args(argv)
    error = check(ROOT, args.port)
    if error:
        print(error, file=sys.stderr)
        return 1
    print("Ready.", launch_instructions(ROOT, args.port))
    return 0


if __name__ == "__main__":
    sys.exit(main())
