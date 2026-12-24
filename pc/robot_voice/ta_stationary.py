"""Battery-free TA demo. The only board we open is the known Uno face."""
from contextlib import ExitStack
import subprocess
import sys
import time
from . import autonomy, ta_demo
from .identity import GREETING


def open_face(stack):
    import serial
    from serial.tools.list_ports import comports
    from .direct import request
    for device in comports():
        if (device.vid, device.pid, device.serial_number) != (0x2341, 0x0043, "134484749393518157D7"):
            continue
        try:
            # The Uno bootloader resets on a normal USB open. Give the TFT
            # time to initialize before asking the running sketch to identify.
            port = stack.enter_context(serial.Serial(device.device, 115200, timeout=.45, write_timeout=.5))
            time.sleep(2.7)
            state = request(port, b"?", b"RD4FACE 1 ")
            if "A5=active" in state:
                raise RuntimeError("Close the other ARC Wi-Fi session first.")
            print("ARC eyes on", device.device)
            return port
        except (RuntimeError, OSError) as error:
            print("Uno unavailable.", error)
            break
    print("Using the laptop eyes instead. F toggles full screen.")
    from .local_face import window
    return stack.enter_context(window()).stdin


def cues(port):
    def show(code):
        if code not in (b"I", b"L", b"T", b"S"):
            raise ValueError("Invalid face state")
        port.write(code)
    return show


def run(chat, show):
    show(b"I")
    try:
        while True:
            line = input("\nEnter to greet and listen, type a question, or Q to quit > ").strip()
            if line.casefold() in ("q", "quit", "exit"):
                return
            if not line:
                chat.history.clear()
                autonomy._say(GREETING, chat, show)
                autonomy._talk(chat, show, autonomy.exit_key)
                continue
            show(b"T")
            try:
                reply = chat.answer(line)
                autonomy._say(reply, chat, show)
            except Exception as error:
                print("Local reply unavailable.", error)
            finally:
                show(b"I")
    finally:
        show(b"I")


def main():
    print("ARC  |  ECU robot  |  Stationary TA demo")
    print("Leave battery, motor and servo power disconnected. USB only.")
    print("No drive controls. Laptop audio. Green = talk, amber = thinking, purple = speaking.")
    chat = ta_demo.Chat()
    try:
        subprocess.run(["ollama", "show", ta_demo.OLLAMA_MODEL], timeout=35,
                       check=True, stdout=subprocess.DEVNULL)
        ta_demo.prepare_greeter(chat)
    except Exception as error:
        print("Voice or local model warm-up failed. Try a typed question.", error)
    with ExitStack() as stack:
        run(chat, cues(open_face(stack)))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("Stopped.")
    except (OSError, RuntimeError, ImportError) as error:
        sys.exit(f"Stationary demo stopped. {error}")
