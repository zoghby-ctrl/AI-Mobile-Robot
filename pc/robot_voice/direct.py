"""Offline RobotDirect 04 console. Only explicit operator requests can reach actuators."""

import argparse
from contextlib import closing, contextmanager
from functools import lru_cache
from io import BytesIO
import re
import select
import socket
import sys
import time
import wave

from .answers import OLLAMA_MODEL, get_answer
from .controller import capture_microphone, open_serial_port
from .prepare_voice import DEFAULT, prepare
from .speech import pcm_to_wav, voice_reply


class WifiPort:
    """Same byte protocol as USB, on the DevKit's private access point."""

    def __init__(self):
        self.sock = socket.create_connection(("192.168.4.1", 8240), timeout=3)
        self.sock.settimeout(0.4)
        self.pending = bytearray()

    def close(self):
        self.sock.close()

    def write(self, data):
        self.sock.sendall(data)

    def reset_input_buffer(self):
        self.pending.clear()
        while select.select([self.sock], [], [], 0)[0]:
            if not self.sock.recv(4096):
                raise ConnectionError("Robot disconnected.")

    def _receive(self):
        try:
            chunk = self.sock.recv(4096)
        except socket.timeout:
            return False
        if not chunk:
            raise ConnectionError("Robot disconnected.")
        self.pending.extend(chunk)
        return True

    def read(self, count):
        if not self.pending:
            self._receive()
        chunk = bytes(self.pending[:count])
        del self.pending[:count]
        return chunk

    def read_until(self, separator, size):
        while separator not in self.pending and len(self.pending) < size:
            if not self._receive():
                return b""
        end = self.pending.find(separator)
        return self.read(min(end + len(separator), size) if end >= 0 else size)


def request(port, data, prefix, timeout=3):
    port.reset_input_buffer()
    port.write(data)
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        line = port.read_until(b"\n", size=256).strip()
        if data in (b"O", b"V") and line.startswith(b"SPI GPIO readback mismatch mask "):
            print(line.decode("ascii", "replace"))
        if line.startswith(prefix):
            return line.decode("ascii", "replace")
        if line.startswith((b"DENIED", b"FAULT", b"AP startup failed", b"AP mode failed")):
            raise RuntimeError(line.decode("ascii", "replace"))
    raise RuntimeError("No RD4 response. Check the board, link and firmware. No automatic retry.")


# Match whole phrases. Never extract motor instructions from sentences, AI text,
# quoted commands or protocol strings. A transcript cannot unlock motion.
ACTIONS = {
    b"!": ("stop", "قف", "اقف", "وقف", "توقف", "استنى", "ستوب"),
    b"O": ("screen", "test screen", "شغل الشاشة", "اختبر الشاشة"),
    b"A": ("eyes", "animate", "حرك عينك", "حرك عينيك"),
    b"I": ("idle", "normal", "عادي"),
    b"?": ("status", "distance", "المسافة", "الحالة"),
    b"@0w": ("head", "shake your head", "move your head", "حرك راسك"),
    b"@0g": ("quick head", "حرك راسك بسرعة"),
    b"@2g": ("quick left", "حرك ايدك الشمال بسرعة"),
    b"@3g": ("quick right", "حرك ايدك اليمين بسرعة"),
    b"@0l": ("look left", "بص شمال", "بص يسار"),
    b"@0r": ("look right", "بص يمين"),
    b"@0c": ("center", "look ahead", "بص قدام"),
    b"@2w": ("left arm", "wave left", "move your left hand", "raise your left hand",
              "حرك ايدك الشمال", "ارفع ايدك الشمال"),
    b"@3w": ("right arm", "wave right", "wave", "move your hand", "move ur hand",
              "raise your hand", "move your right hand", "raise your right hand",
              "حرك ايدك", "حرك يدك", "حرك ايدك اليمين", "ارفع ايدك",
              "ارفع ايدك اليمين", "لوح", "سلم علينا"),
    b"#AF": ("left wheel", "العجلة الشمال"),
    b"#BF": ("right wheel", "العجلة اليمين"),
    b"#FF": ("forward", "move forward", "امشي قدام", "اتحرك قدام"),
    b"#FR": ("reverse", "move back", "ارجع ورا"),
    b"#TF": ("turn right", "لف يمين"),
    b"#TR": ("turn left", "لف شمال"),
}


def normalize(text):
    text = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", text)
    text = text.casefold().translate(str.maketrans("أإآىة", "ااايه"))
    return " ".join(text.split()).rstrip(".!،,")


COMMANDS = {normalize(phrase): cmd for cmd, phrases in ACTIONS.items() for phrase in phrases}


def action(text):
    if text.strip() == "!":
        return b"!"
    return COMMANDS.get(normalize(text))


def actuate(port, cmd, servos, *, spoken=False):
    if cmd not in ACTIONS:
        raise ValueError("Unsupported action.")
    if cmd == b"!":
        port.write(b"!")
        print("Stop sent. Gestures locked.")
        return False
    if cmd == b"?":
        print(request(port, b"?", b"RD4 "))
    elif cmd == b"O":
        print(request(port, b"O", b"OLED "))
    elif cmd.startswith((b"@", b"#")):
        if cmd.startswith(b"#"):
            print("Wheels lifted, driver wiring verified, cutoff ready.")
            if input(f"Type WHEELS for one {ACTIONS[cmd][0]} test, Enter cancels > ") != "WHEELS":
                return servos
            request(port, b"#ARM\n", b"ARMED ")
        elif not servos or spoken:
            if not servos:
                print("Support the joints, check clearance and power, and secure the wheels.")
            label = ACTIONS[cmd][0]
            if cmd in (b"@2w", b"@3w"):
                print(f"Small {label} wave (1.2 seconds).")
            if input(f"Type READY for {label}, Enter cancels > ") != "READY":
                print(f"Canceled. To retry, type {label} and wait for the READY prompt.")
                return servos
            servos = True
        print(request(port, cmd + b"\n", b"PULSE " + cmd + b" "))
    else:
        port.write(cmd)
    return servos


@contextmanager
def closing_audio(device):
    try:
        yield device
    finally:
        device.terminate()


def laptop_clip(canceled=None, on_open=None):
    import pyaudio

    with closing_audio(pyaudio.PyAudio()) as audio:
        rate = int(audio.get_default_input_device_info()["defaultSampleRate"])
        with closing(audio.open(format=pyaudio.paInt16, channels=1, rate=rate,
                                input=True, frames_per_buffer=1024)) as stream:
            print("Speak now into the laptop mic (5 s).", flush=True)
            if on_open:
                on_open()
            raw = bytearray()
            for i in range(0, rate * 5, 1024):
                if canceled and canceled():
                    raise InterruptedError("Listening canceled.")
                raw.extend(stream.read(min(1024, rate * 5 - i), exception_on_overflow=False))
    return BytesIO(pcm_to_wav(raw, rate))


@lru_cache(maxsize=1)
def recognizer():
    from faster_whisper import WhisperModel

    prepare(DEFAULT, check=True, group_only="whisper")
    return WhisperModel(str(DEFAULT / "whisper"), device="cpu", compute_type="int8",
                        local_files_only=True)


def hear(port, source, language):
    model = recognizer()
    port.write(b"L")
    if source == "robot":
        print("Speak now into the robot mic (5 s).", flush=True)
        clip = capture_microphone(port)
    else:
        clip = laptop_clip()
    port.write(b"T")
    result, _ = model.transcribe(clip, language=None if language == "auto" else language,
                                 vad_filter=True, beam_size=3, condition_on_previous_text=False)
    return " ".join(part.text.strip() for part in result).strip()


def mic_check(port):
    import winsound
    from array import array

    print("Robot mic test. Quiet for 1 second, then speak for 4 seconds. Playback follows.")
    clip = capture_microphone(port)
    with wave.open(clip) as wav:
        samples = array("h", wav.readframes(40000))
    peaks = [max(map(abs, samples[i:i+8000])) for i in range(0, len(samples), 8000)]
    print("Peak per second out of 32768:", *peaks)
    if max(peaks) < 32:
        print("Almost flat. Try slot, mic again, or use laptop.")
    else:
        winsound.PlaySound(clip.getvalue(), winsound.SND_MEMORY | winsound.SND_NODEFAULT)


HELP = """
  screen     white flash, RD4 test card, then eyes
  pins       try next OLED SPI profile (0 normal, 1 CLK/DIN, 2 CS/DC)
  eyes       cycle expressions       idle       normal eyes
  status     range and mic levels     mic        robot mic test + playback
  slot       switch auto / A / B      pair       private Wi-Fi details via USB
  head       small pan test           center     pan neutral
  left arm   small left wave          wave       small right wave
  move your hand / raise your hand    small right wave
  Type READY only when prompted. Spoken gestures always need confirmation.
  look left / look right              stop or ! stop and lock gestures
  laptop / robot   choose mic for Enter. Type questions for local Qwen.
  help       this list                quit       stop and exit
  For wheel tests only after checkout, see the controller guide.
"""


def console(port, wireless=False, language="auto"):
    print(request(port, b"\n?", b"RD4 ", timeout=5))
    print(HELP)
    servos = False
    source = "laptop"
    history = []
    while True:
        entry = input(f"Command, question or Enter for {source} mic > ").strip()
        if entry == "quit":
            return
        if entry == "help":
            print(HELP)
            continue
        if entry in ("robot", "laptop"):
            source = entry
            continue
        if entry in ("pair", "forget"):
            if wireless:
                print("Use USB to manage the hotspot.")
            else:
                print(request(port, b"P", b"Private AP ", 6) if entry == "pair" else
                      request(port, b"X", b"Wi-Fi off"))
            continue
        if entry == "slot":
            print(request(port, b"M", b"RD4 "))
            continue
        if entry == "pins":
            print(request(port, b"V", b"OLED "))
            continue
        if entry == "mic":
            try:
                mic_check(port)
            except (RuntimeError, wave.Error) as error:
                print(f"{error} Type laptop to use the PC microphone.")
            finally:
                port.write(b"I")
            continue
        spoken = not entry
        if spoken:
            try:
                entry = hear(port, source, language)
            except (ImportError, RuntimeError, OSError, wave.Error) as error:
                print(f"{error} Try typing a command.")
                continue
            finally:
                port.write(b"I")
            if not entry:
                print("No speech detected. Try typing a command.")
                continue
            print("Heard:", entry)
        if normalize(entry) == "ready":
            print("No gesture pending. Request a gesture first, then type READY at its prompt.")
            continue
        cmd = action(entry)
        if cmd:
            try:
                servos = actuate(port, cmd, servos, spoken=spoken)
            except RuntimeError as error:
                port.write(b"!")
                servos = False
                print(error)
            continue
        if entry.startswith(("@", "#", "/")):
            print("Use the named commands in help.")
            continue
        port.write(b"T")
        try:
            backend, reply = get_answer(entry, history, None, OLLAMA_MODEL, rd4=True)
            print(f"{backend}: {reply}")
            history = (history + [{"role": "user", "content": entry},
                                  {"role": "assistant", "content": reply}])[-6:]
            import winsound
            wav = voice_reply(reply, DEFAULT)
            port.write(b"S")
            winsound.PlaySound(wav, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
        except (ImportError, RuntimeError, wave.Error) as error:
            print(f"Speech unavailable. {error}")
        finally:
            port.write(b"I")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    link = parser.add_mutually_exclusive_group()
    link.add_argument("--wifi", action="store_true")
    link.add_argument("--port", help="USB data cable, e.g. COM5. Auto-selects a single port.")
    parser.add_argument("--language", choices=("en", "ar", "auto"), default="auto")
    args = parser.parse_args()
    with closing(WifiPort() if args.wifi else open_serial_port(args.port)) as port:
        if not args.wifi:
            time.sleep(2.5)  # many boards reset on open
        try:
            console(port, args.wifi, args.language)
        finally:
            try:
                port.write(b"!I")
            except OSError:
                pass


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass
    except (ImportError, OSError, ValueError, RuntimeError, wave.Error) as error:
        sys.exit(str(error))
