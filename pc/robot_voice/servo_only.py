"""USB controls for RD5 and RD6. No model or speech input reaches motion."""
from contextlib import closing, contextmanager
import re
import sys
import time


JOINTS = {"HEAD": 0, "LEFT": 1, "WAVE": 2}
DIRECTIONS = {"forward": "FORWARD", "backward": "BACKWARD", "reverse": "BACKWARD",
              "left": "TURNLEFT", "right": "TURNRIGHT",
              "turn left": "TURNLEFT", "turn right": "TURNRIGHT"}
RANGE = ("distance", "range", "ultrasonic")
DRIVE_HELP = """
  distance           read the front sensor in cm (no automatic braking)
  sensor             inspect trigger and echo timing at the ESP32
  auto               stationary greeting, Enter exits
  auto talk          greet, then listen and answer by laptop mic
  auto talk face     include the tested Uno display over its own USB
  preview            watch navigation decisions with wheels locked
  roam               supervised automatic test, maximum five 100 ms bursts
  wheels             enter wheel mode with WHEELS, 60 s idle timeout
  forward  backward  left  right     one 240 ms burst per typed command
  stop               lock both modes before switching between them
"""
WORDS = {"head": "HEAD", "move your head": "HEAD", "left arm": "LEFT",
         "wave": "WAVE", "right arm": "WAVE", "move your hand": "WAVE",
         "raise your hand": "WAVE"}
HELP = """
  unlock           type READY once for this session
  head             small head turn and return (G16)
  wave             small right-arm wave       (G33)
  left arm         small left-arm wave        (G32)
  status     show pin counters            stop / !   stop and disarm
  quit       stop and close USB
Only power a checked, clear joint. Keep the cutoff in reach.
If anything moves on its own or buzzes, switch servo power OFF immediately.
When locked, individual gestures ask for confirmation. Enter cancels.
Press Esc or ! during motion to request a stop. This does not cut power.
"""


def read_reply(port, prefix, timeout=2.5, interruptible=False):
    until = time.monotonic() + timeout
    line = bytearray()
    while time.monotonic() < until:
        if interruptible and sys.platform == "win32" and sys.stdin.isatty():
            import msvcrt
            if msvcrt.kbhit() and msvcrt.getwch() in ("!", "\x1b"):
                raise InterruptedError("Operator stop.")
        part = port.read_until(b"\n", size=200)
        line.extend(part)
        if len(line) > 240:
            raise RuntimeError("Invalid controller response.")
        if not part.endswith(b"\n"):
            continue
        reply = line.strip().decode("ascii", "replace")
        line.clear()
        if reply.startswith(("FAULT", "DENIED")):
            raise RuntimeError(reply)
        if reply.startswith(prefix):
            return reply
    raise RuntimeError("No matching reply. No automatic retry.")


def status(port):
    port.reset_input_buffer()
    port.write(b"?")
    line = read_reply(port, ("RD5 USB ", "RD6 USB "))
    port.rd6 = line.startswith("RD6 USB ")
    match = re.fullmatch(
        r"(?:RD5 USB state=IDLE drive=disabled|RD6 USB state=IDLE drive=locked) "
        r"edges=(\d+),(\d+),(\d+) levels=000 done=(\d+) up=(\d+)(?: boot=([A-F0-9]{8}))?(?: sonar=14/35)?",
        line)
    if not match:
        raise RuntimeError("Controller not idle or unexpected signal. " + line)
    boot = match[6]
    previous = vars(port).get("_usb_boot", boot)
    if boot != previous:
        raise RuntimeError("ESP32 restarted. Reconnect with motion power off.")
    port._usb_boot = boot
    port.sonar35 = line.endswith(" sonar=14/35")
    return tuple(map(int, match.groups()[:5]))


def describe(counters):
    head, left, right, done, up = counters
    print(f"Idle, pins low. Pulses  head {head}  left {left}  right {right}. "
          f"Completed {done}. Uptime {up/1000:.1f}s.")


def stop(port):
    port.write(b"!")


def gesture(port, joint, *, confirmed=False, drive=False):
    if drive:
        if not confirmed or joint not in DIRECTIONS.values() or not port.rd6:
            raise ValueError("Drive locked.")
    elif joint not in JOINTS:
        raise ValueError("Unknown joint.")
    before = status(port)
    if not confirmed:
        print("Check wheel power is disconnected and the joint is clear. Keep cutoff in reach.")
        if input(f"Type READY for one {joint} movement, Enter cancels > ") != "READY":
            stop(port)
            print("Canceled.")
            return
    try:
        check = status(port)
        if check[:4] != before[:4] or check[4] < before[4]:
            raise RuntimeError("Board restarted or signals changed. Gesture canceled.")
        port.write(f"PREP {joint}\n".encode())
        reply = read_reply(port, "TOKEN ", 1.4)
        token = re.fullmatch(rf"TOKEN {joint} ([0-9A-F]{{8}})", reply)
        if not token:
            raise RuntimeError("Unexpected confirmation. Gesture canceled.")
        port.write(f"GO {joint} {token[1]}\n".encode())
        duration = 240 if drive else 1200
        end = "stopped" if drive else "edges=60 low=1"
        if read_reply(port, "PULSE ", 1.5, True) != f"PULSE {joint} {duration}":
            raise RuntimeError("Unexpected pulse response.")
        if read_reply(port, "DONE ", 2.4, True) != f"DONE {joint} {end}":
            raise RuntimeError("Unexpected completion response.")
        after = status(port)
        expected = list(before[:4])
        if not drive:
            expected[JOINTS[joint]] += 60
        expected[3] += 1
        if list(after[:4]) != expected or after[4] < check[4]:
            raise RuntimeError("Pulse count changed unexpectedly.")
        print(f"{joint} pulse ended. Check motion visually.")
    finally:
        stop(port)


def console(port, chat=None):
    port.timeout = 0.07
    stop(port)
    time.sleep(0.25)
    before = status(port)
    time.sleep(1)
    now = status(port)
    if before[:4] != now[:4] or now[4] < before[4]:
        raise RuntimeError("Unstable controller at startup.")
    describe(now)
    print(HELP)
    if port.rd6:
        print("RD6 sonar TRIG G14, ECHO G35 through divider." if port.sonar35 else "Older RD6 pin map. Check firmware.")
        print(DRIVE_HELP)
    if chat:
        print("Ask a question or type mic for Ollama. Type quit to close.")
    unlocked = None
    wheels = None
    while True:
        line = input("Wheels > " if wheels else "Gestures > " if unlocked else "Locked > ").strip()
        word = line.casefold()
        if wheels and time.monotonic() - wheels[1] >= 60:
            wheels = None
            stop(port)
            print("Wheel mode timed out.")
        if word == "quit":
            break
        if word in ("stop", "!"):
            unlocked = None
            wheels = None
            stop(port)
            print("Stop requested. Gestures locked.")
        elif port.rd6 and word in ("roam", "preview"):
            if wheels or unlocked:
                print("Type stop first. Automatic navigation has a separate interlock.")
                continue
            if sys.stdin.isatty():
                from .navigation import run
                run(port, preview=word == "preview")
        elif port.rd6 and word in ("auto", "auto face", "auto talk", "auto talk face"):
            if wheels or unlocked:
                print("Type stop and cut motion power first.")
                continue
            from .autonomy import run
            if chat and sys.stdin.isatty():
                print("Leave motion power disconnected. Use auto face only with a tested shield.")
                run(port, chat, word.endswith(" face"), talk="talk" in word.split())
            else:
                print("Use Start-TA-Demo.cmd and type usb for autonomous greetings.")
        elif port.rd6 and word == "sensor":
            if wheels or unlocked:
                print("Type stop before the wiring check.")
                continue
            from .autonomy import diagnose
            diagnose(port)
        elif port.rd6 and word in RANGE:
            from .autonomy import measure
            cm = measure(port)
            print("No valid echo" if cm is None else f"Front distance {cm:.1f} cm")
        elif port.rd6 and word == "wheels" and sys.stdin.isatty():
            if unlocked:
                print("Stop and cut servo power first.")
                continue
            wheels = None
            print("Check motor wiring, clear the path, secure USB and keep cutoff in reach.")
            print("First test with wheels lifted and servos unpowered. No collision protection.")
            if input("Type WHEELS to enable typed directions > ") == "WHEELS":
                wheels = (status(port), time.monotonic())
        elif port.rd6 and word in DIRECTIONS:
            if not wheels or not sys.stdin.isatty():
                print("Drive locked. Type wheels for checkout.")
                continue
            last, when = wheels
            current = status(port)
            if (current[:4] != last[:4] or current[4] < last[4]
                    or abs(current[4]-last[4] - (time.monotonic()-when)*1000) > 1500):
                raise RuntimeError("Unexpected signal or reset. Drive canceled.")
            gesture(port, DIRECTIONS[word], confirmed=True, drive=True)
            wheels = (status(port), time.monotonic())
        elif wheels:
            if word == "status":
                describe(status(port))
            else:
                print("Type stop to lock wheels before chat or gestures.", DRIVE_HELP)
        elif word == "unlock" and sys.stdin.isatty():
            unlocked = None
            print("Only after checkout. Wheels disconnected, joints clear, cutoff in reach.")
            if input("Type READY once to unlock typed gestures > ") == "READY":
                unlocked = (status(port), time.monotonic())
                print("Type head or wave. Stop locks gestures.")
        elif word == "status":
            describe(status(port))
        elif word in WORDS or (line.endswith(" READY") and word[:-6] in WORDS):
            if not sys.stdin.isatty():
                print("Use the keyboard for gestures.")
                continue
            inline = line.endswith(" READY")
            if unlocked:
                last, when = unlocked
                current = status(port)
                if (current[:4] != last[:4] or current[4] < last[4]
                        or abs(current[4]-last[4] - (time.monotonic()-when)*1000) > 1500):
                    raise RuntimeError("Unexpected signal or reset. Motion canceled.")
            gesture(port, WORDS[word[:-6] if inline else word], confirmed=inline or bool(unlocked))
            if unlocked:
                unlocked = (status(port), time.monotonic())
        elif chat and word in ("talk", "talk face") and unlocked:
            print("Type stop and cut motion power before hands-free mode.")
        elif chat and word == "help":
            print(HELP)
            if port.rd6:
                print(DRIVE_HELP)
            chat("help")
        elif chat:
            chat(line)
        else:
            print(HELP)


@contextmanager
def main_board():
    import serial
    from serial.tools import list_ports
    devices = [d.device for d in list_ports.comports() if (d.vid, d.pid) == (0x10C4, 0xEA60)]
    if len(devices) != 1:
        raise RuntimeError("Connect the single main ESP32 by USB and reopen this launcher.")
    port = serial.Serial(None, 115200, timeout=0.07, write_timeout=0.5)
    port.dtr = port.rts = False
    port.port = devices[0]
    with closing(port):
        port.open()
        print("Main ESP32 on", port.port)
        try:
            time.sleep(1.8)
            yield port
        finally:
            stop(port)


def main(chat=None):
    if not sys.stdin.isatty():
        raise RuntimeError("Open Start-Servos.cmd in an interactive terminal.")
    print("Start with the buck off, all motion power and V5 disconnected. Connect ESP32 USB.")
    if input("Press Enter to connect, or type anything to exit > "):
        return
    with main_board() as port:
        console(port, chat)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("Stopped. Switch off servo power.")
    except (RuntimeError, OSError, ValueError) as error:
        sys.exit(f"Cut servo power. {error}")
