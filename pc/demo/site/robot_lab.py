"""Serve the portable Robot Lab on loopback with optional, local robot speech."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import subprocess
import socket
import time
import atexit
from urllib.parse import urlsplit
import webbrowser

HERE = Path(__file__).resolve().parent


def speech():
    project = Path(os.environ.get("ECU_ROBOT_ROOT") or HERE.parent.parent.parent)
    module = project / "pc/demo"
    if not (module / "voice.py").is_file():
        return None, None
    sys.path.insert(0, str(project))
    try:
        from pc.demo.voice import Voice

        voice = Voice()
        if voice.playback:
            return voice, (module / "web/listen-worklet.js").read_bytes()
    except (ImportError, OSError) as error:
        print("Optional laptop speech unavailable.", error)
    return None, None


class RobotLab(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def _allowed(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def _send(self, status, data=b"", mime="text/plain"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(data)
        except ConnectionError:
            pass

    def do_GET(self):
        if not self._allowed():
            return self._send(403)
        path = urlsplit(self.path).path
        if path in {"/", "/index.html"}:
            return self._send(200, self.server.page, "text/html; charset=utf-8")
        if path == "/listen-worklet.js" and self.server.worklet:
            return self._send(200, self.server.worklet, "text/javascript")
        self._send(404)

    def do_POST(self):
        if not self._allowed() or self.headers.get("Origin") != "http://" + self.headers["Host"]:
            return self._send(403)
        voice = self.server.voice
        if not voice or self.path not in {"/api/speech", "/api/transcribe"}:
            return self._send(404)
        mic = self.path == "/api/transcribe"
        mime = "application/octet-stream" if mic else "application/json"
        try:
            size = int(self.headers.get("Content-Length", 0))
            if self.headers.get_content_type() != mime or not 0 < size <= (256000 if mic else 4096):
                raise ValueError
            self.connection.settimeout(4)
            data = self.rfile.read(size)
            if len(data) != size:
                raise ValueError
            if mic:
                text = voice.transcribe(data, self.headers.get("X-Speech-Language"),
                                        self.headers.get("X-Prompt-Group", "project"))
                return self._send(200, json.dumps({"text": text}).encode(), "application/json")
            payload = json.loads(data)
            token = payload.get("id") if isinstance(payload, dict) else None
            caption = token.get("caption") if isinstance(token, dict) else None
            if not isinstance(caption, str) or not 0 < len(caption.strip()) <= 800:
                raise ValueError
            self._send(200, voice.audio(voice.remember(caption)), "audio/wav")
        except (OSError, ValueError):
            self._send(400, b'{"error":"Invalid speech request."}', "application/json")
        except RuntimeError:
            self._send(503, b'{"error":"Local speech unavailable."}', "application/json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8014)
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--page", type=Path, default=HERE / "index.html")
    parser.add_argument("--low-memory", action="store_true")
    args = parser.parse_args()
    page = args.page.read_bytes()
    if args.low_memory:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        address = f"127.0.0.1:{port}"
        env = dict(os.environ, LLAMA_ARG_REPACK="0", LLAMA_ARG_WARMUP="0",
                   OLLAMA_HOST=address, OLLAMA_NO_CLOUD="1", OLLAMA_NUM_PARALLEL="1",
                   OLLAMA_NOPRUNE="1", CUDA_VISIBLE_DEVICES="-1")
        child = subprocess.Popen(["ollama", "serve"], env=env, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        atexit.register(child.terminate)
        for _ in range(100):
            if child.poll() is not None:
                raise RuntimeError("Local Ollama failed to start.")
            with socket.socket() as check:
                check.settimeout(0.15)
                if check.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.1)
        page = page.replace(b"127.0.0.1:11434/api/chat", (address + "/api/chat").encode())
        page = page.replace(b"let gpuLayers = 12;", b"let gpuLayers = 0;")
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), RobotLab)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), RobotLab)
    with server:
        server.voice, server.worklet = speech()
        if server.voice:
            flags = b" data-local-voice" + (b" data-whisper" if server.voice.microphone else b"")
            page = page.replace(b"<html ", b"<html" + flags + b" ", 1)
        server.page = page
        url = f"http://127.0.0.1:{server.server_port}/index.html"
        print("ECU Robot Lab", url)
        print("Local Whisper and speech enabled." if server.voice and server.voice.microphone
              else "Type questions or select a recorded prompt.")
        print("Keep this window open. Press Ctrl+C to stop.", flush=True)
        if not args.no_open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
