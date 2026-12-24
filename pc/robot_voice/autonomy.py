"""Stationary autonomy. Only stop, status, range and sonar diagnostics use the ESP32."""
from contextlib import ExitStack
from dataclasses import dataclass
from types import SimpleNamespace
import re
import sys
import time

from . import servo_only as usb
from .identity import GREETING, INTRO


@dataclass
class Presence:
    present: bool = False
    streak: int = 0
    last_greeting: float = float("-inf")
    missing_since: float | None = None

    def update(self, cm, now):
        # In an open room the empty space behind a visitor may return no echo.
        # This timeout only re-arms a greeting. It never grants drive clearance.
        if cm is None or not 2 <= cm <= 400:
            self.streak = 0
            if self.missing_since is None:
                self.missing_since = now
            elif now - self.missing_since >= 4:
                self.present = False
            return False
        self.missing_since = None
        crossed = cm >= 120 if self.present else cm <= 80
        self.streak = min(3, self.streak + 1) if crossed else 0
        if self.streak < 3:
            return False
        if not self.present and now - self.last_greeting < 15:
            # Keep checking the new visitor. Latching "present" here silently
            # lost the entire visit if they arrived during the cooldown.
            return False
        self.streak = 0
        self.present = not self.present
        if self.present:
            self.last_greeting = now
            return True
        return False


def measure(port):
    usb.status(port)
    if not port.rd6:
        raise RuntimeError("Distance requires the RD6 USB sketch.")
    port.write(b"RANGE\n")
    line = usb.read_reply(port, "RANGE ", 1)
    match = re.fullmatch(r"RANGE (\d+\.\d) cm", line)
    if not match:
        if line in ("RANGE no valid echo", "RANGE wait"):
            return None
        raise RuntimeError("Unexpected range response")
    cm = float(match[1])
    return cm if 2 <= cm <= 400 else None


def sonar_trace(port):
    time.sleep(.15)
    usb.status(port)
    port.write(b"SONAR\n")
    return usb.read_reply(port, "SONAR ", 1)


def diagnose(port):
    usb.stop(port)
    for _ in range(4):
        print(sonar_trace(port))
    print("G14=010 means the ESP32 saw the trigger on its own pin.")
    print("G35=no-rise means no echo high was detected. Check sensor power, ground, TRIG and the ECHO path.")


def explain_missing_echo(port):
    """One extra ping per outage, for information only. Never trigger a greeting from it."""
    trace = sonar_trace(port)
    print(trace)
    if trace.endswith("G35=no-rise"):
        print("No pulse reached G35. With power off check sensor supply, common ground, G14 and the G35 divider.")
    elif trace.endswith("G35=no-fall"):
        print("Echo stayed high. Check for a flat target facing the sensor.")
    elif "high-before-trigger" in trace or "readback-failed" in trace:
        print("Unexpected pin level. Switch off all power before checking the wiring.")
    print("Press G without Enter to talk to ARC while the sensor is unavailable.")


def face_link(stack, *, required=False):
    from serial.tools import list_ports
    from .showcase import find_device, connect
    name = find_device(list_ports.comports(), 0x2341, 0x0043)
    if name:
        try:
            device = connect(stack, name, True)[0]
            return SimpleNamespace(write=device.write, closed=lambda: False)
        except (OSError, RuntimeError) as error:
            if required:
                raise RuntimeError("Cannot reach the TFT. Close Serial Monitor and check the Uno USB cable.") from error
            print("Uno unavailable.", error)
    if required:
        raise RuntimeError("Connect the Uno with the TFT using a second USB data cable.")
    print("Using laptop eyes. Close the face window to end the session.")
    from .local_face import window
    proc = stack.enter_context(window())
    def write(code):
        if proc.poll() is None:
            try:
                proc.stdin.write(code)
            except BrokenPipeError:
                pass
    return SimpleNamespace(write=write, closed=lambda: proc.poll() is not None)


def exit_key():
    import msvcrt
    return msvcrt.kbhit() and msvcrt.getwch() in ("\r", "\x1b", "!")


def _say(text, chat, show):
    print(text)
    if chat.audio:
        try:
            from .ta_demo import speak
            speak(text, show=show)
        except Exception as error:
            print("Speech unavailable.", error)


def _talk(chat, show, canceled, *, listener=None):
    """A transcript can end this loop or be a model question. Never parse it as a command."""
    from .ta_demo import listen
    silent = 0
    source = getattr(listener, "source", "Laptop")
    if listener:
        listen = listener
    print(f"{source} mic on for 5-second clips. Say stop, press Esc or wait for three silent clips.")
    try:
        while silent < 3:
            if canceled():
                return False
            question = listen(canceled, show=show)
            if canceled():
                return False
            if not question:
                silent += 1
                continue
            silent = 0
            print("Heard:", question)
            if question.casefold().strip(" .!?،؟") in (
                    "stop", "stop listening", "goodbye", "bye", "خلاص", "وقف", "توقف", "مع السلامة"):
                break
            print("Thinking...")
            reply = chat.answer(question)
            if canceled():
                return False
            _say(reply, chat, show)
        return True
    except InterruptedError:
        return False
    except Exception as error:
        print("Conversation stopped.", error)
        return False
    finally:
        print(f"{source} mic off.")
        show(b"I")


def conversation(chat, use_face=False):
    if not sys.stdin.isatty():
        print("Type talk in an interactive terminal to start the mic.")
        return
    with ExitStack() as stack:
        face = face_link(stack) if use_face else None
        _talk(chat, face.write if face else lambda code: None,
              lambda: (face and face.closed()) or exit_key())


def run(port, chat, use_face=False, *, talk=False, canceled=None, require_uno=False, test_greeting=False):
    interactive = require_uno and canceled is None
    if canceled is None:
        canceled = exit_key
    usb.stop(port)
    with ExitStack() as stack:
        face = face_link(stack, required=require_uno) if use_face else None
        if face:
            key_check = canceled
            canceled = lambda: face.closed() or key_check()
        def show(code):
            if face is not None:
                face.write(code)
        try:
            def explain():
                if port.sonar35:
                    explain_missing_echo(port)
            watch(chat, show, canceled, lambda: measure(port), explain, interactive=interactive,
                  talk=talk, use_face=use_face, test_greeting=test_greeting)
        finally:
            usb.stop(port)
            show(b"I")
            print("\nMonitoring ended. Controls locked.")


def watch(chat, show, canceled, read_cm, explain, *, interactive, talk, use_face, test_greeting,
          listener=None, detector=None):
    """Same visitor timing for the USB controller and the stationary Wi-Fi link."""
    if detector is None:
        detector = Presence()
    missing = 0
    trigger = test_greeting
    print("Ready. Come within 80 cm. Press Enter or Esc to end monitoring.")
    if interactive:
        print("Press G without Enter for a manual greeting and conversation.")
    if use_face and talk:
        print("Green = listening    Amber = thinking    Purple = speaking    Blue = idle")
    source = getattr(listener, "source", "Laptop")
    print(f"{source} mic activates after a greeting." if talk else "No microphone recording.")
    show(b"I")
    while True:
        if interactive:
            import msvcrt
            if msvcrt.kbhit():
                key = msvcrt.getwch()
                if key in ("\r", "\x1b", "!"):
                    break
                if key.casefold() == "g":
                    trigger = True
        elif canceled():
            break
        cm = read_cm()
        missing = missing + 1 if cm is None else 0
        was_present = detector.present
        now = time.monotonic()
        arrival = detector.update(cm, now)
        reading = "No valid echo" if cm is None else f"Front {cm:5.1f} cm"
        remaining = 15 - (now - detector.last_greeting)
        if detector.present:
            state = "Waiting for front to clear (120 cm or 4 s without echo)"
        elif remaining > 0:
            state = f"Next greeting in {remaining:.0f} s if still near"
        else:
            state = "Waiting for 3 readings within 80 cm"
        print(f"{reading} | {state}".ljust(73), end="\r", flush=True)
        if missing == 12 and not trigger:
            print("\nWaiting for a return. Check sensor power if a nearby hand gives no reading.")
            if interactive and explain:
                explain()
        if arrival or trigger:
            if trigger:
                print("\nManual greeting test. Sensor monitoring resumes after conversation.")
                trigger = False
                detector.present = True
                detector.streak = 0
                detector.last_greeting = now
                detector.missing_since = None
            else:
                print(f"\nAutomatic greeting at {cm:.1f} cm.")
            missing = 0
            _say(GREETING if talk else f"Hi! {INTRO}", chat, show)
            if talk:
                # Start each visitor with a private, empty conversation.
                original, chat.history = chat.history, []
                try:
                    if not _talk(chat, show, canceled, listener=listener):
                        break
                finally:
                    chat.history = original
        if was_present != detector.present:
            show(b"L" if detector.present and not talk else b"I")
        time.sleep(0.22)
