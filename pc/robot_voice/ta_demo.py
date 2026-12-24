"""Local Ollama conversation, stationary greeter and optional USB controls."""
import subprocess
import sys
from .answers import OLLAMA_MODEL, post_json, model_options
from .identity import PERSONA, introduction, spoken_name
from .speech import GREETING, greeting_audio
from . import servo_only

BASE = "http://127.0.0.1:11434/api/"
SYSTEM = PERSONA + (
    "Answer in the visitor's language in one or two short spoken sentences. "
    "The Uno animates your TFT eyes. An ESP32 uses an ultrasonic sensor to detect nearby objects. "
    "The laptop provides your microphone and audio. "
    "This is a stationary conversation. You cannot command hardware, "
    "see sensors or verify motion. A separate controller handles distance. "
    "Never pretend to have performed an action."
)
HELP = """
  Ask any question to run local Qwen Instruct.
  greet     use both USB boards to greet nearby visitors and talk
  mic       record 5 seconds with the laptop mic for AI only
  talk      hands-free laptop conversation, say stop or press Esc
  talk face animated eyes on the Uno or laptop if the Uno is absent
  mute      text replies only       sound    laptop speech
  model     show local model        clear    reset conversation
  usb       connect the main ESP32 for keyboard gestures
            RD6 adds distance, wheels, auto talk, preview and roam
  quit      exit
"""

def listen(canceled=None, show=None):
    from .direct import recognizer, laptop_clip
    model = recognizer()
    clip = laptop_clip(canceled, on_open=(lambda: show(b"L")) if show else None)
    if show:
        show(b"T")
    segments, _ = model.transcribe(clip, vad_filter=True, beam_size=2,
                                   condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segments).strip()


def speak(text, show=None):
    import winsound
    from .speech import synthesize_wav
    wav = greeting_audio() if text == GREETING else synthesize_wav(spoken_name(text))
    if show:
        show(b"S")
    winsound.PlaySound(wav, winsound.SND_MEMORY | winsound.SND_NODEFAULT)


class Chat:
    def __init__(self):
        self.history = []
        self.audio = True

    def answer(self, question):
        user = {"role": "user", "content": question}
        reply = introduction(question) or self._ask_model(user)
        self.history = (self.history + [user, {"role": "assistant", "content": reply}])[-6:]
        return reply

    def _ask_model(self, user):
        data = post_json(BASE+"chat", {
            "model": OLLAMA_MODEL, "stream": False, "think": False,
            "keep_alive": "20m",
            "options": dict(model_options(), num_ctx=1536, num_predict=90),
            "messages": [{"role": "system", "content": SYSTEM}, *self.history, user]
        }, timeout=100)
        reply = " ".join(data["message"]["content"].split())
        if not reply:
            raise ValueError("Empty model response")
        return reply

    def __call__(self, line):
        word = line.casefold()
        if not word:
            return
        if word in ("talk", "talk face"):
            from .autonomy import conversation
            try:
                conversation(self, use_face=word.endswith(" face"))
            except (RuntimeError, ImportError, OSError) as error:
                print("Face or audio link unavailable.", error)
            return
        if word == "mic":
            try:
                line = listen()
            except Exception as error:
                print("Laptop mic unavailable. Type a question.", error)
                return
            print("Heard:", line or "No speech detected")
            if not line:
                return
            # Speech is always data, even if it sounds like a console command.
        elif word == "model":
            print("Local Ollama", BASE, OLLAMA_MODEL)
            return
        elif word in ("mute", "sound"):
            self.audio = word == "sound"
            print("Laptop speech on." if self.audio else "Text only.")
            return
        elif word == "clear":
            self.history.clear()
            print("Conversation cleared.")
            return
        elif word in ("auto", "auto face", "auto talk", "auto talk face", "wheels", "preview", "roam", "sensor") or word in servo_only.DIRECTIONS or word in servo_only.RANGE:
            print("Use usb with RD6 firmware for greetings, wheel controls and distance.")
            return
        elif word in ("unlock", "ready", "stop", "!", "status", "usb", "help") or word.removesuffix(" ready") in servo_only.WORDS:
            print(HELP)
            return
        print("Thinking...", flush=True)
        try:
            reply = self.answer(line)
        except Exception as error:
            print("No local reply. Check Ollama and the installed model.", error)
            return
        print(f"ARC   {reply}")
        if self.audio:
            try:
                speak(reply)
            except Exception as error:
                print("Laptop speech unavailable. Text still works.", error)


def prepare_greeter(chat):
    from .direct import recognizer
    print("Preparing local voice. The laptop mic opens after a visitor is greeted.")
    recognizer()
    if chat.audio:
        greeting_audio()
    try:
        post_json(BASE+"chat", {
            "model": OLLAMA_MODEL, "messages": [], "stream": False, "keep_alive": "20m",
            "options": dict(model_options(), num_ctx=1536, num_predict=90),
        }, timeout=90)
    except Exception as error:
        raise RuntimeError(f"Cannot load {OLLAMA_MODEL} locally. Check Ollama. {error}") from error


def greeter(chat, *, test_greeting=False):
    """Connect both USB boards without entering any manual control mode."""
    from .autonomy import run
    if not sys.stdin.isatty():
        raise RuntimeError("Start the greeter in a terminal.")
    print("Keep motor and servo power isolated, V5 disconnected and the sensor buck on.")
    prepare_greeter(chat)
    with servo_only.main_board() as board:
        servo_only.stop(board)
        servo_only.status(board)
        if not board.rd6 or not board.sonar35:
            raise RuntimeError("Use the RD6 ESP32 with TRIG G14 and ECHO G35.")
        print("Motion locked. Connecting the Uno display...")
        run(board, chat, use_face=True, talk=True, require_uno=True, test_greeting=test_greeting)


def main():
    if sys.argv[1:] in (["--wifi-eyes"], ["--wifi-talk"], ["--wifi-greet"], ["--wifi-pair"], ["--wifi-auto"]):
        from .wifi_eyes import run
        run(sys.argv[1][7:])
        return
    print("ARC   |   ECU Robot   |   Local Ollama   |  ", OLLAMA_MODEL)
    try:
        subprocess.run(["ollama", "show", OLLAMA_MODEL], timeout=25, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("Model installed. USB motion starts locked.")
    except (OSError, subprocess.SubprocessError):
        print("Could not verify Ollama. USB controls remain available.")
    chat = Chat()
    if sys.argv[1:] in (["--greet"], ["--test-greeting"]):
        greeter(chat, test_greeting=sys.argv[1] == "--test-greeting")
        return
    print(HELP)
    while True:
        line = input("AI > ").strip()
        if line.casefold() == "quit":
            return
        if line.casefold() == "greet":
            try:
                greeter(chat)
            except (RuntimeError, OSError, ValueError, ImportError) as error:
                print("Greeter unavailable.", error)
            continue
        if line.casefold() == "usb":
            try:
                servo_only.main(chat)
                return
            except (RuntimeError, OSError, ValueError, ImportError) as error:
                print("Switch off motor and servo power. USB unavailable.", error)
                print("AI chat is still available.")
        else:
            chat(line)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("Stopped. Switch off motor and servo power.")
    except (RuntimeError, OSError, ValueError, ImportError) as error:
        sys.exit(f"Greeter stopped. {error}")
