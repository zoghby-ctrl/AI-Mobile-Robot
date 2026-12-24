"""Stationary ARC Wi-Fi relay for face and range. No motion commands."""
from contextlib import closing, contextmanager
import re
import socket
import sys
import threading
import time

from . import autonomy
from .identity import GREETING

ADDRESS = ("192.168.4.1", 8247)
DEMO = ((b"I", "Blue / idle"), (b"L", "Green / listening"),
        (b"T", "Amber / thinking"), (b"S", "Purple / speaking"), (b"I", "Blue / idle"))


def pair():
    """Display the dedicated ARC access point credentials locally, only via USB."""
    import serial
    from serial.tools import list_ports
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise RuntimeError("Open the pair command in a private terminal.")
    boards = [d.device for d in list_ports.comports()
              if (d.vid, d.pid, d.serial_number) == (0x10C4, 0xEA60, "0001")]
    if len(boards) != 1:
        raise RuntimeError("Connect ARC's main ESP32 alone by USB.")
    port = serial.Serial(None, 115200, timeout=.35, write_timeout=.5)
    port.dtr = port.rts = False
    port.port = boards[0]
    with port:
        time.sleep(2.2)
        port.reset_input_buffer()
        port.write(b"P")
        limit = time.monotonic()+5
        while time.monotonic() < limit:
            result = port.readline().strip()
            if re.fullmatch(rb"Private Wi-Fi ARC-Eyes-[A-F0-9]{6} [|] password [A-Z2-9]{20} [|] 192[.]168[.]4[.]1", result):
                print(result.decode("ascii"))
                print("Join this network in Windows. It is local only. Keep this key private.")
                return
        raise RuntimeError("ARC Wi-Fi firmware did not respond. Close Serial Monitor.")


class EyeLink:
    def __init__(self, sock):
        self.sock = sock
        self.lock = threading.RLock()
        self.version = 1
        self.ended = threading.Event()
        self.last_range = ""

    def exchange(self, message, expected=None):
        with self.lock:
            if self.ended.is_set():
                raise ConnectionError("ARC eye link closed.")
            try:
                self.sock.sendall(message + b"\n")
                data = bytearray()
                limit = time.monotonic() + 2
                while len(data) < 48 and time.monotonic() < limit:
                    part = self.sock.recv(48 - len(data))
                    if not part:
                        raise ConnectionError("ARC disconnected.")
                    data.extend(part)
                    if b"\n" in data:
                        reply = bytes(data[:-1]).removesuffix(b"\r")
                        if data.endswith(b"\n") and b"\n" not in reply and (
                                expected is None or reply == expected):
                            return reply
                        break
                raise ConnectionError("Unexpected reply. Check the ARC-Eyes Wi-Fi connection.")
            except OSError:
                self.ended.set()
                raise

    def heartbeat(self):
        try:
            while not self.ended.wait(.22 if self.version == 2 else 1):
                self.exchange(b"PING", b"OK")
        except OSError:
            self.ended.set()

    def show(self, code):
        if code not in (b"I", b"L", b"T", b"S"):
            raise ValueError("Unknown eye state")
        self.exchange(b"FACE " + code, b"FACE " + code)

    def distance(self):
        result = self.exchange(b"RANGE")
        if result in (b"RANGE no-rise", b"RANGE no-fall", b"RANGE high", b"RANGE wait", b"RANGE invalid"):
            self.last_range = result.decode("ascii")
            return None
        matched = re.fullmatch(rb"RANGE (\d{1,4})", result)
        if not matched:
            raise ConnectionError("Invalid ARC range reply")
        mm = int(matched[1])
        return mm / 10 if 20 <= mm <= 4000 else None

    def explain(self):
        print(self.last_range, "on G35. Press G to greet manually.")


@contextmanager
def connect(address=ADDRESS):
    with closing(socket.create_connection(address, timeout=3)) as sock:
        sock.settimeout(2)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        link = EyeLink(sock)
        identity = link.exchange(b"ARC?")
        if identity not in (b"ARC EYES 1", b"ARC EYES 2"):
            raise ConnectionError("Unexpected device. Join ARC-Eyes first.")
        link.version = int(identity[-1:])
        worker = threading.Thread(target=link.heartbeat, daemon=True)
        worker.start()
        try:
            yield link
        finally:
            try:
                if not link.ended.is_set():
                    if link.version == 2:
                        link.exchange(b"STOP", b"STOPPED")
                    link.show(b"I")
            finally:
                link.ended.set()
                worker.join(timeout=2.5)


def run(mode):
    from .ta_demo import Chat, prepare_greeter
    if mode == "pair":
        pair()
        return
    if mode == "auto":
        from .wifi_auto import start
        start()
        return
    if mode not in ("eyes", "talk", "greet"):
        raise ValueError("Choose eyes, talk or greet.")
    print("Keep wheel and servo power disconnected. Connecting to ARC-Eyes...")
    with connect() as link:
        if mode == "eyes":
            print("Eye test only. No microphone or motion. Check the TFT for these colors.")
            for code, label in DEMO:
                link.show(code)
                print(label, flush=True)
                time.sleep(1.6)
            print("ESP32 acknowledged the requests. Only the screen can confirm the colors.")
            return
        if not sys.stdin.isatty():
            raise RuntimeError("Open the Wi-Fi launcher in CMD for voice mode.")
        chat = Chat()
        prepare_greeter(chat)
        def cancel():
            return link.ended.is_set() or autonomy.exit_key()
        if mode == "talk":
            print("ARC uses the laptop speakers and microphone. Talk when the eyes are green.")
            autonomy._say(GREETING, chat, link.show)
            autonomy._talk(chat, link.show, cancel)
        else:
            autonomy.watch(chat, link.show, cancel, link.distance, link.explain,
                           interactive=True, talk=True, use_face=True, test_greeting=False)
