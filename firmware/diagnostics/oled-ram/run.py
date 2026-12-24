"""Load the bench image in RAM using esptool 4.8.1. USB only, motion power off."""
import argparse
from pathlib import Path
import time

import esptool


def receive(port, prefix, seconds):
    end = time.monotonic() + seconds
    buf = bytearray()
    while time.monotonic() < end:
        chunk = port.read_until(b"\n", size=256)
        buf.extend(chunk)
        if len(buf) > 512:
            buf.clear()
        if not chunk.endswith(b"\n"):
            continue
        line = buf.strip().decode("ascii", "replace")
        buf.clear()
        if line.startswith(("PANEL ", "RD4 ", "STOP ", "rst:", "OLED ", "waiting for download")):
            print(time.strftime("%H:%M:%S"), line, flush=True)
        if line.startswith(prefix):
            return line
    return ""


def run(port, tests):
    image = Path(__file__).resolve().parents[3] / "build" / "oled-ram" / "panel.bin"
    if not image.exists():
        raise SystemExit("Build the RAM image first.")
    with esptool.ESP32ROM(port) as chip:
        chip.connect(mode="no_reset", attempts=2)
        uart = chip._port
        try:
            esptool.cmds.load_ram(chip, argparse.Namespace(filename=str(image)))
            uart.timeout = 0.4
            if not receive(uart, "PANEL ready", 5):
                raise SystemExit("The RAM test did not start.")
            for key in tests:
                uart.write(key.encode())
                if not receive(uart, "PANEL done", 40):
                    raise SystemExit("No completion message from the RAM test.")
        finally:
            # A software reset can retain the download strap. Pulse EN with
            # BOOT released so the original RD4 sketch starts from flash.
            uart.dtr = False
            uart.rts = True
            time.sleep(0.15)
            uart.rts = False
            uart.timeout = 0.4
            if not receive(uart, "RD4 SPI TX only", 6):
                raise SystemExit("Release BOOT and tap EN to restart RD4.")
            uart.write(b"!")
            if not receive(uart, "STOP pulses off, wheels locked", 3):
                raise SystemExit("RD4 stop unconfirmed. Keep motor and servo power off.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--test", choices=["s", "r", "i", "si", "sri", "ssii"], default="s")
    args = parser.parse_args()
    run(args.port, args.test)
