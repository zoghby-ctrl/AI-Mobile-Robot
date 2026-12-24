"""Select the RD5 servo console or the earlier RD4 and Uno showcase."""

from contextlib import ExitStack
import sys
import time

from .direct import action, actuate, request
from . import servo_only


FACE = {"eyes": b"A", "idle": b"I", "listen": b"L", "think": b"T",
        "speak": b"S", "screen": b"O", "rotate": b"R", "invert": b"N"}
GESTURES = (b"@0w", b"@2w", b"@3w")
HELP = """
  eyes       cycle the four expressions     idle       normal eyes
  listen     green            think         amber      speak      purple
  screen     color bars       rotate        flip TFT   invert     invert colors
  head       short pan        wave          right wave left arm   left wave
  stop       release pulses   status        check USB  quit       exit
  Wheel commands are disabled. Each gesture needs a fresh typed READY.
"""


def find_device(devices, vid, pid):
    matches = [d.device for d in devices if (d.vid, d.pid) == (vid, pid)]
    if len(matches) > 1:
        raise RuntimeError(f"Multiple devices match {vid:04x}:{pid:04x}. Connect only the demo boards.")
    return matches[0] if matches else None


def connect(stack, name, face):
    import serial
    port = serial.Serial(None, 115200, timeout=0.4, write_timeout=1)
    port.dtr = port.rts = False
    port.port = name
    stack.enter_context(port)
    time.sleep(2.5 if face else 3)
    prefix = b"RD4FACE 1 " if face else (b"RD4 ", b"RD5 USB ", b"RD6 USB ")
    response = request(port, b"?", prefix, timeout=4)
    print(name, response)
    rd5 = response.startswith(("RD5 USB ", "RD6 USB "))
    if not face and not rd5:
        request(port, b"!", b"STOP pulses off, wheels locked")
    return port, rd5


def stop(robot, face):
    if robot is not None:
        robot.write(b"!")
    if face is not None:
        face.write(b"I")


def gesture(robot, face, cmd):
    if cmd not in GESTURES:
        raise ValueError("Unknown joint.")
    state = request(robot, b"?", b"RD4 ")
    if "servo=ready drive=locked" not in state:
        stop(robot, face)
        raise RuntimeError("RD4 does not report configured servos and locked wheels.")
    print("Use a verified separate servo supply and common ground. Disconnect wheel power.")
    print("Support the joint, keep hands clear and have the physical cutoff ready.")
    try:
        # Start locked each time, including for a typed request.
        if not actuate(robot, cmd, False):
            return
        if face is not None:
            face.write(b"S")
        deadline = time.monotonic() + 2.5
        while time.monotonic() < deadline:
            if robot.read_until(b"\n", size=256).strip() == b"DONE pulses off":
                print("Pulse finished. Check the joint visually.")
                return
        raise RuntimeError("No end-of-pulse confirmation. Cut servo power and inspect the joint.")
    finally:
        stop(robot, face)


def console(robot, face):
    print(HELP)
    if face is None:
        print("Uno absent. Face commands unavailable.")
    else:
        face.write(b"A")
    if robot is None:
        print("Display only. Connect RD4 by USB and restart for joint controls.")
    while True:
        word = input("Showcase > ").strip().casefold()
        if word == "quit":
            break
        if word in FACE:
            if face is None:
                print("Connect the Uno and restart.")
            else:
                face.write(FACE[word])
            continue
        cmd = action(word)
        if cmd == b"!":
            stop(robot, face)
            print("Stop sent.")
        elif word == "status":
            if face is not None:
                print(request(face, b"?", b"RD4FACE 1 "))
            if robot is not None:
                print(request(robot, b"?", b"RD4 "))
        elif cmd in GESTURES:
            if robot is None:
                print("No ESP32. No gesture sent.")
            else:
                gesture(robot, face, cmd)
        else:
            print(HELP)


def main():
    from serial.tools import list_ports
    devices = list(list_ports.comports())
    esp = find_device(devices, 0x10C4, 0xEA60)
    with ExitStack() as stack:
        robot = None
        if esp:
            robot, rd5 = connect(stack, esp, False)
            if rd5:
                print("USB mode. Start with V5 disconnected and wheel power off.")
                try:
                    return servo_only.console(robot)
                finally:
                    servo_only.stop(robot)
        uno = find_device(devices, 0x2341, 0x0043)
        if not (uno or esp):
            raise RuntimeError("Connect the main ESP32 or the Uno and retry.")
        face = None
        if uno:
            try:
                face, _ = connect(stack, uno, True)
            except (OSError, RuntimeError) as error:
                if not esp:
                    raise
                print(f"Uno unavailable ({error}). Continuing with RD4 only.")
        try:
            console(robot, face)
        finally:
            stop(robot, face)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(f"Cut servo power. {error}")
