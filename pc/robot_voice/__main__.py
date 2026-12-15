"""Ask the ECU robot a question using the keyboard or its USB microphone."""

import argparse
from contextlib import ExitStack
from functools import partial
from pathlib import Path
import sys
import time
import wave

from .answers import OLLAMA_MODEL, cloud_credentials, get_answer
from .controller import capture_microphone, open_serial_port
from .prepare_voice import DEFAULT, prepare
from .speech import voice_reply
from .presentation import CARDS
from . import search


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pc.robot_voice", description=__doc__)
    parser.add_argument("--port", help="DevKit serial port, e.g. COM5")
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument(
        "--typed", action="store_true", help="Use keyboard input and spoken replies"
    )
    inputs.add_argument("--text-only", action="store_true", help="Use keyboard and captions only")
    parser.add_argument("--mic-language", choices=("auto", "en", "ar"), default="auto",
                        help="Detect speech automatically or lock Whisper to English or Arabic")
    parser.add_argument("--hands-free", action="store_true",
                        help="Repeat five-second USB microphone turns until Ctrl+C or three empty clips")
    parser.add_argument("--assets", type=Path, default=DEFAULT, help="Local speech model directory")
    parser.add_argument("--model", help="Use open chat with this installed Ollama model")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--ollama", action="store_true", help="Opt into open-ended local chat")
    modes.add_argument(
        "--cloud", action="store_true", help="Send text to OpenAI before trying Ollama"
    )
    modes.add_argument(
        "--facts", action="store_true", help="Use the project fact card without any model requests"
    )
    args = parser.parse_args(argv)
    if args.hands_free and (args.text_only or args.typed or args.cloud):
        parser.error("--hands-free is for the local USB microphone")
    return args


def load_speech(assets: Path, typed: bool):
    if sys.platform != "win32":
        raise RuntimeError("Playback requires Windows. Use --text-only for captions.")
    voice = partial(voice_reply, assets=assets)
    if typed:
        return voice, None
    prepare(assets, check=True, group_only="whisper")
    from faster_whisper import WhisperModel

    whisper = WhisperModel(
        str(assets / "whisper"), device="cpu", compute_type="int8", local_files_only=True
    )
    return voice, whisper


def listen(port, whisper, mic_language="auto") -> str:
    print("Speak now.", flush=True)
    try:
        clip = capture_microphone(port)
    except RuntimeError as error:
        print(error)
        return ""
    port.write(b"T")
    segments, _ = whisper.transcribe(
        clip, language=None if mic_language == "auto" else mic_language,
        vad_filter=True, beam_size=3, condition_on_previous_text=False
    )
    question = " ".join(segment.text.strip() for segment in segments).strip()
    if not question:
        print("No speech detected. Try again.")
    return question


def speak(voice, reply: str, port) -> None:
    import winsound

    try:
        wav = voice(reply)
    except RuntimeError as error:
        print(f"{error} Keeping the caption on screen.")
        return
    if port:
        port.write(b"S")
    winsound.PlaySound(wav, winsound.SND_MEMORY | winsound.SND_NODEFAULT)


def conversation(port, voice, whisper, cloud, model, mic_language="auto", project_search=None,
                 hands_free=False) -> None:
    history = []
    prompt = "Press Enter to speak for five seconds: " if whisper else "Question: "
    if voice and not whisper:
        for index, (question, _) in enumerate(CARDS, 1):
            print(f"  {index}. {question}")
        print("Choose a number or type a question.")
    missed = 0
    if hands_free:
        print("USB microphone active. Speak when prompted. Ctrl+C stops the session.")
    else:
        print("Ready. Type /quit to exit.")
    try:
        while True:
            entry = "" if hands_free else input(prompt).strip()
            if entry == "/quit":
                return
            if whisper:
                question = listen(port, whisper, mic_language)
                if not question:
                    port.write(b"I")
                    missed += 1
                    if hands_free and missed >= 3:
                        print("Stopped after three empty or failed captures.")
                        return
                    continue
                missed = 0
            else:
                if not entry:
                    continue
                question = entry
                if port:
                    port.write(b"T")

            print("You:", question)
            if project_search is not None:
                backend, reply = project_search(question)
            else:
                source, prepared = search.answer(question)
                if model and not cloud and source != "Unverified":
                    backend, reply = "Project answer", prepared
                else:
                    backend, reply = get_answer(question, history, cloud, model)
            print(f"{backend}: {reply}")
            if project_search is None:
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
            if hands_free:
                time.sleep(0.45)
    finally:
        if port:
            port.write(b"I")


def main(argv=None) -> None:
    args = parse_arguments(argv)
    cloud = cloud_credentials() if args.cloud else None
    voice, whisper = (None, None) if args.text_only else load_speech(args.assets, args.typed)
    model = None if args.facts else (args.model or OLLAMA_MODEL)
    project_search = None
    if not (args.ollama or args.model or args.cloud or args.facts):
        print("Offline project Q&A. Loading local search...", flush=True)
        project_search = search.load(args.assets)
    with ExitStack() as stack:
        port = None
        if whisper or args.port:
            port = stack.enter_context(open_serial_port(args.port))
            time.sleep(2)  # The DevKit resets on open.
        conversation(port, voice, whisper, cloud, model, args.mic_language, project_search,
                     hands_free=args.hands_free)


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
