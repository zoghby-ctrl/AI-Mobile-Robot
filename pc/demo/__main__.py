"""Start the demo on a local browser with Python 3.11 or later."""

import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import webbrowser

from pc.robot_voice import search
from pc.robot_voice.prepare_voice import DEFAULT

from .voice import MAX_PCM_BYTES, Voice
from .interaction import Chat
from .localhost import LocalServiceError
from .robot import LoopbackRobot, PreviewRobot
from .session import DemoSession


STATIC = Path(__file__).with_name("web")
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/mark.svg": ("mark.svg", "image/svg+xml"),
    "/demo.css": ("demo.css", "text/css; charset=utf-8"),
    "/demo.js": ("demo.js", "application/javascript; charset=utf-8"),
    "/listen-worklet.js": ("listen-worklet.js", "application/javascript; charset=utf-8"),
    "/conversation.mjs": ("conversation.mjs", "application/javascript; charset=utf-8"),
    "/voice.mjs": ("voice.mjs", "application/javascript; charset=utf-8"),
    "/face-link.mjs": ("face-link.mjs", "application/javascript; charset=utf-8"),
    "/studio.mjs": ("studio.mjs", "application/javascript; charset=utf-8"),
    "/robot.mesh": ("robot.mesh.gz", "application/octet-stream"),
    "/robot.webp": ("robot.webp", "image/webp"),
    "/fonts/manrope.woff2": ("fonts/manrope.woff2", "font/woff2"),
    "/fonts/plex-arabic.woff2": ("fonts/plex-arabic.woff2", "font/woff2"),
    "/fonts/plex-arabic-bold.woff2": ("fonts/plex-arabic-bold.woff2", "font/woff2"),
}
MAX_TEXT_LENGTH = 200
MAX_HISTORY_TURNS = 4
MAX_HISTORY_LENGTH = 400


def read_history(data):
    history = data.get("history", [])
    if not isinstance(history, list) or len(history) > MAX_HISTORY_TURNS:
        raise ValueError("Send at most four conversation messages.")
    for turn in history:
        if (
            not isinstance(turn, dict)
            or set(turn) != {"role", "content"}
            or turn["role"] not in ("user", "assistant")
            or not isinstance(turn["content"], str)
            or not turn["content"].strip()
            or len(turn["content"]) > MAX_HISTORY_LENGTH
        ):
            raise ValueError("Each conversation message needs a user or assistant role and 1 to 400 characters.")
    return history


def rehearse_wav(demo, input_path, output_path):
    transcript = ""
    try:
        from pc.voice.stt.stt import STTError, transcribe_wav
    except ImportError:
        print("WAV transcription is unavailable. You can still type.")
    else:
        try:
            transcript = transcribe_wav(input_path)["text"]
        except STTError as error:
            print(f"WAV transcription failed: {error}")
    if 1 <= len(transcript) <= MAX_TEXT_LENGTH:
        print(f"Transcript: {transcript}")
        text = input("Press Enter to use the transcript, or type a replacement: ").strip() or transcript
    else:
        text = input("Type a message in Egyptian Arabic: ").strip()
    if not 1 <= len(text) <= MAX_TEXT_LENGTH:
        raise ValueError(f"Enter between 1 and {MAX_TEXT_LENGTH} characters.")

    result = demo.ask(text)
    print(result["text"])
    if output_path:
        from pc.voice.tts.fake_backend import reply_with_optional_speech

        audio = reply_with_optional_speech(result["text"], output_path, provider="fake")
        if audio["speech_error"]:
            print(f"Could not save the audio preview: {audio['speech_error']}")
        else:
            print(f"Saved a synthetic audio preview to {audio['speech']['path']}")


class DemoHandler(BaseHTTPRequestHandler):
    def __init__(self, *args, demo, voice=None, **kwargs):
        self.voice = voice or Voice()
        self.demo = demo
        super().__init__(*args, **kwargs)

    def log_message(self, *_args):
        # Avoid a line for every status poll.
        pass

    def _send(self, code, body, content_type, *, compressed=False):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if compressed:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # The user stopped playback or cancelled transcription.

    def _json(self, code, data):
        self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _allowed_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def do_GET(self):
        if not self._allowed_host():
            self._json(403, {"error": "Open the demo on its localhost address."})
        elif self.path in ASSETS:
            filename, content_type = ASSETS[self.path]
            try:
                data = (STATIC / filename).read_bytes()
            except OSError:
                self._json(404, {"error": "Missing demo asset. Run tools/preflight/check.py."})
                return
            self._send(200, data, content_type, compressed=filename.endswith(".gz"))
        elif self.path == "/favicon.ico":
            self._send(204, b"", "image/x-icon")
        elif self.path == "/api/voice":
            self._json(200, self.voice.options())
        elif self.path == "/api/status":
            self._json(200, self.demo.status())
        else:
            self._json(404, {"error": "Page not found."})

    def _read_json(self):
        if self.headers.get_content_type() != "application/json":
            raise ValueError("Expected application/json.")
        length = int(self.headers.get("Content-Length", "0"))
        if not 1 <= length <= 16384:
            raise ValueError("Request body is missing or too long.")
        self.connection.settimeout(2)
        try:
            data = json.loads(self.rfile.read(length))
        except (UnicodeError, OSError, ValueError) as error:
            raise ValueError("Could not read a complete JSON request.") from error
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object.")
        return data

    def _transcribe(self):
        if self.headers.get_content_type() != "application/octet-stream":
            raise ValueError("Expected raw 16-bit audio.")
        length = int(self.headers.get("Content-Length", "0"))
        self.connection.settimeout(3)
        if not 0 < length <= MAX_PCM_BYTES or length % 2:
            # Drain a slightly oversized clip before sending an error. Otherwise
            # Windows may reset a connection with unread incoming bytes.
            if 0 < length <= MAX_PCM_BYTES + 4096:
                try:
                    self.rfile.read(length)
                except OSError:
                    pass
            raise ValueError("Invalid audio length.")
        try:
            clip = self.rfile.read(length)
        except OSError as exc:
            raise ValueError("Could not read audio.") from exc
        if len(clip) != length:
            raise ValueError("Incomplete audio.")
        text = self.voice.transcribe(
            clip, self.headers.get("X-Speech-Language"), self.headers.get("X-Prompt-Group", "actions")
        )
        if len(text) > MAX_TEXT_LENGTH:
            raise ValueError("Transcript too long. Try a shorter phrase.")
        return {"text": text}

    def do_POST(self):
        origin = self.headers.get("Origin")
        if not self._allowed_host() or (origin and origin != "http://" + self.headers["Host"]):
            self._json(403, {"error": "Send commands from the demo page."})
            return

        try:
            if self.path == "/api/transcribe":
                self._json(200, self._transcribe())
                return
            data = self._read_json()
            if self.path == "/api/speech":
                self._send(200, self.voice.audio(data.get("id")), "audio/wav")
                return
            if self.path == "/api/ask":
                text = data.get("text")
                timeout = data.get("simulate_timeout", False)
                if not isinstance(text, str) or not 1 <= len(text.strip()) <= MAX_TEXT_LENGTH:
                    raise ValueError(f"Enter between 1 and {MAX_TEXT_LENGTH} characters.")
                if type(timeout) is not bool:
                    raise ValueError("simulate_timeout must be true or false.")
                result = self.demo.ask(text.strip(), simulate_timeout=timeout, history=read_history(data))
                if result.get("kind") == "chat":
                    from pc.robot_voice.knowledge import FACTS, ARABIC
                    if result["text"] in (FACTS["camera"].answer, ARABIC["camera"][1]):
                        result["topic"] = "camera"
                if self.voice.playback:
                    result["speech_id"] = self.voice.remember(result["text"])
            elif self.path == "/api/stop":
                result = self.demo.stop()
            elif self.path == "/api/link-loss":
                result = self.demo.demonstrate_link_loss()
            elif self.path == "/api/reconnect":
                result = self.demo.reconnect()
            else:
                self._json(404, {"error": "Action not found."})
                return
        except ValueError as error:
            self._json(400, {"error": str(error)})
        except LocalServiceError as error:
            self._json(503, {"error": str(error)})
        else:
            self._json(200, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8008, help="browser port (default: 8008)")
    parser.add_argument("--simulator-port", type=int, help="connect to the team's local simulator")
    parser.add_argument("--ollama-model", help="enable Q&A with a model already in local Ollama")
    parser.add_argument("--ollama-port", type=int, default=11434)
    parser.add_argument("--open", action="store_true", help="open the demo in your default browser")
    parser.add_argument("--wav-input", type=Path, help="confirm one WAV transcript in the terminal")
    parser.add_argument("--wav-output", type=Path, help="save a synthetic reply tone for the WAV rehearsal")
    args = parser.parse_args()
    ports = [args.port, args.ollama_port, args.simulator_port]
    if any(port is not None and not 1 <= port <= 65535 for port in ports):
        parser.error("ports must be between 1 and 65535")
    if args.simulator_port == args.port:
        parser.error("the demo and the simulator need separate ports")
    if args.wav_output and not args.wav_input:
        parser.error("--wav-output requires --wav-input")
    if args.wav_input and args.open:
        parser.error("--wav-input runs in the terminal and cannot be used with --open")
    if args.wav_output and args.wav_output.resolve() == args.wav_input.resolve():
        parser.error("the input and output WAV files need separate paths")

    try:
        robot = LoopbackRobot(args.simulator_port) if args.simulator_port is not None else PreviewRobot()
        voice = Voice()
        lookup = search.load(DEFAULT) if (DEFAULT / "minilm").is_dir() else search.answer
        demo = DemoSession(robot, Chat(args.ollama_model, args.ollama_port, lookup=lookup))
        if args.wav_input:
            demo.start()
            try:
                rehearse_wav(demo, args.wav_input, args.wav_output)
            finally:
                demo.close()
            return
        with ThreadingHTTPServer(("127.0.0.1", args.port), partial(DemoHandler, demo=demo, voice=voice)) as server:
            demo.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}"
                print(f"Robot rehearsal: {url}", flush=True)
                if args.open:
                    webbrowser.open(url)
                server.serve_forever()
            finally:
                demo.close()
    except KeyboardInterrupt:
        return
    except (OSError, LocalServiceError, EOFError, ValueError) as error:
        parser.exit(1, f"Could not run the demo: {error}\n")


if __name__ == "__main__":
    main()
