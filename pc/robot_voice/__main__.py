"""Ask the ECU robot a question using the keyboard or its USB microphone."""

import argparse
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path
import sys
import time
import wave

from .answers import OLLAMA_MODEL, cloud_credentials, get_answer
from .controller import capture_microphone, open_serial_port
from .prepare_voice import DEFAULT, VOICE, prepare


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pc.robot_voice", description=__doc__)
    parser.add_argument("--port", help="DevKit serial port, e.g. COM5")
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument(
        "--typed", action="store_true", help="Use keyboard input and spoken replies"
    )
    inputs.add_argument("--text-only", action="store_true", help="Use keyboard and captions only")
    parser.add_argument("--assets", type=Path, default=DEFAULT, help="Whisper and Piper directory")
    parser.add_argument("--model", default=OLLAMA_MODEL, help="Installed Ollama model tag")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--cloud", action="store_true", help="Send text to OpenAI before trying Ollama"
    )
    modes.add_argument(
        "--facts", action="store_true", help="Use the project fact card without any model requests"
    )
    return parser.parse_args(argv)


def load_speech(assets: Path, typed: bool):
    if sys.platform != "win32":
        raise RuntimeError("Playback requires Windows. Use --text-only for captions.")
    prepare(assets, check=True, typed=typed)
    from piper_tts import PiperVoice

    voice = PiperVoice.load(str(assets / "piper" / f"{VOICE}.onnx"))
    if typed:
        return voice, None
    from faster_whisper import WhisperModel

    whisper = WhisperModel(
        str(assets / "whisper"), device="cpu", compute_type="int8", local_files_only=True
    )
    return voice, whisper


def listen(port, whisper) -> str:
    print("Speak now.", flush=True)
    try:
        clip = capture_microphone(port)
    except RuntimeError as error:
        print(error)
        return ""
    port.write(b"T")
    segments, _ = whisper.transcribe(
        clip, language="ar", vad_filter=True, beam_size=3, condition_on_previous_text=False
    )
    question = " ".join(segment.text.strip() for segment in segments).strip()
    if not question:
        print("No speech detected. Try again.")
    return question


def speak(voice, reply: str, port) -> None:
    import winsound

    wav = BytesIO()
    with wave.open(wav, "wb") as output:
        voice.synthesize_wav(reply, output)
    if port:
        port.write(b"S")
    winsound.PlaySound(wav.getvalue(), winsound.SND_MEMORY | winsound.SND_NODEFAULT)


def conversation(port, voice, whisper, cloud, model) -> None:
    history = []
    prompt = "Press Enter to speak for five seconds: " if whisper else "Question: "
    print("Ready. Type /quit to exit.")
    try:
        while True:
            entry = input(prompt).strip()
            if entry == "/quit":
                return
            if whisper:
                question = listen(port, whisper)
                if not question:
                    port.write(b"I")
                    continue
            else:
                if not entry:
                    continue
                question = entry
                if port:
                    port.write(b"T")

            print("You:", question)
            backend, reply = get_answer(question, history, cloud, model)
            print(f"{backend}: {reply}")
            history = (
                history
                + [
                    {"role": "user", "content": question},
                    {"role": "assistant", "content": reply},
                ]
            )[-6:]
            if voice:
                speak(voice, reply, port)
            if port:
                port.write(b"I")
    finally:
        if port:
            port.write(b"I")


def main(argv=None) -> None:
    args = parse_arguments(argv)
    cloud = cloud_credentials() if args.cloud else None
    voice, whisper = (None, None) if args.text_only else load_speech(args.assets, args.typed)
    with ExitStack() as stack:
        port = None
        if whisper or args.port:
            port = stack.enter_context(open_serial_port(args.port))
            time.sleep(2)  # The DevKit resets on open.
        conversation(port, voice, whisper, cloud, None if args.facts else args.model)


if __name__ == "__main__":
    # Redirected Windows streams otherwise use the local ANSI code page, which
    # can crash the first Arabic answer when running from PowerShell or CI.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if stream and not stream.isatty():
            stream.reconfigure(encoding="utf-8")
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass
    except ImportError as error:
        sys.exit(f"Missing speech dependency. Run Setup-once.cmd. {error}")
    except (OSError, RuntimeError, ValueError, wave.Error) as error:
        sys.exit(str(error))
