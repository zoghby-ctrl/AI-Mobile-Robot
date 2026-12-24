"""Hands-free, stationary visitor loop for ARC. No serial or motor commands."""
from contextlib import contextmanager
import re
import subprocess
import sys
import time
from . import autonomy, wifi_eyes
from .ta_demo import Chat, prepare_greeter, OLLAMA_MODEL

SSID = "ARC-Eyes-470968"


def wifi(*args):
    # Never ask Windows for keys. Use only a previously saved profile.
    return subprocess.run(["netsh", "wlan", *args], capture_output=True,
                          timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def network():
    info = wifi("show", "interfaces").stdout
    def field(label):
        m = re.search(rb"(?m)^\s*" + label + rb"[ \t]*:[ \t]*([^\r\n]+)", info)
        return m[1].strip() if m else b""
    return field(b"SSID"), field(b"Profile")


@contextmanager
def joined():
    # If the previous profile is unavailable, let the owner switch manually.
    original, profile = network()
    changed = False
    try:
        if original != SSID.encode():
            print(f"Waiting for {SSID}. Use Windows Wi-Fi to join if you haven't saved it yet.")
            if original and profile and profile.isascii():
                print("Trying the saved ARC profile. Internet may pause until you exit.")
                changed = wifi("connect", "name="+SSID).returncode == 0
        yield
    finally:
        if changed:
            now, _ = network()
            if now in (b"", SSID.encode()):
                wifi("connect", "name="+profile.decode("ascii"))
                print("Requested your previous Wi-Fi profile.")


def wait_or_stop(cancel, seconds):
    limit = time.monotonic() + seconds
    while time.monotonic() < limit:
        if cancel():
            return True
        time.sleep(.1)
    return False


def serve(chat, cancel, *, ready, connect=wifi_eyes.connect):
    detector = autonomy.Presence()
    waiting = False
    while not cancel():
        if not ready():
            if not waiting:
                print(f"Waiting for {SSID}. Esc to exit.")
                waiting = True
            if wait_or_stop(cancel, 2):
                return
            continue
        waiting = False
        try:
            with connect() as link:
                print("Connected to ARC. Visitor detection is on.")
                def interrupted():
                    return link.ended.is_set() or cancel()
                autonomy.watch(chat, link.show, interrupted, link.distance, link.explain,
                               interactive=True, talk=True, use_face=True,
                               test_greeting=False, detector=detector)
                if not link.ended.is_set():
                    return
        except OSError:
            pass
        # Never repeat a failed turn or keep a visitor's words after a drop.
        chat.history.clear()
        detector.streak = 0
        print("\nARC connection lost. Retrying in two seconds. Esc to exit.")
        if wait_or_stop(cancel, 2):
            return


def start():
    if not sys.stdin.isatty():
        raise RuntimeError("Open Start-ARC-Auto.cmd in a terminal.")
    print("Checking local Ollama and Qwen before connecting to ARC...")
    try:
        subprocess.run(["ollama","show",OLLAMA_MODEL], check=True, timeout=40,
                       stdout=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as error:
        raise RuntimeError(f"Start Ollama with {OLLAMA_MODEL} available locally.") from error
    chat = Chat()
    prepare_greeter(chat)
    with joined():
        serve(chat, autonomy.exit_key, ready=lambda: network()[0] == SSID.encode())
