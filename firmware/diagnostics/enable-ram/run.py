"""USB only. Disconnect driver leads from GPIO18/23 and all robot power first."""
import argparse
from pathlib import Path
import time
import esptool
from serial.tools.list_ports import comports

root = Path(__file__).resolve().parents[3]


def receive(uart, prefix, timeout):
    end = time.monotonic()+timeout
    while time.monotonic() < end:
        s = uart.read_until(b'\n', size=256).strip().decode('ascii','replace')
        if s.startswith(('ARC EN ', 'PULL ', 'rst:', 'waiting for download')):
            print(s, flush=True)
        if s.startswith(prefix):
            return s
    return ''


def reset(uart):
    uart.dtr = False
    uart.rts = True
    time.sleep(.15)
    uart.rts = False


def run(port):
    image = root / 'build/enable-ram/check.bin'
    if not image.is_file() or not any(p.device == port and (p.vid,p.pid) == (0x10c4,0xea60)
                                      for p in comports()):
        raise SystemExit('Missing image or adapter')
    with esptool.ESP32ROM(port) as chip:
        uart = chip._port
        uart.timeout = .35
        uart.dtr = uart.rts = False
        uart.reset_input_buffer()
        uart.write(b'E')
        if not receive(uart, 'ARC EN ', 3):
            raise SystemExit('Stationary firmware not identified')
        print('Ready to reset', flush=True)
        reset(uart)
        try:
            if not receive(uart, 'waiting for download', 2):
                raise SystemExit('Download mode unavailable')
            print('Release BOOT', flush=True)
            chip.connect(mode='no_reset', attempts=2)
            if chip.read_reg(chip.CHIP_DETECT_MAGIC_REG_ADDR) not in chip.CHIP_DETECT_MAGIC_VALUE:
                raise SystemExit('Wrong target')
            esptool.cmds.load_ram(chip, argparse.Namespace(filename=str(image)))
            uart.timeout = .35
            if not receive(uart, 'PULL ready', 4):
                raise SystemExit('No RAM check response')
            uart.write(b'?')
            if not receive(uart, 'PULL done', 5):
                raise SystemExit('Incomplete RAM check')
            print('Waiting for BOOT release before restarting', flush=True)
            time.sleep(14)
        finally:
            reset(uart)
            uart.timeout = .35
            if not receive(uart, 'ARC EN ', 4):
                raise SystemExit('Application unconfirmed. Release BOOT and tap EN, USB only.')
            time.sleep(1)
            uart.write(b'E')
            receive(uart, 'ARC EN ', 2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--isolated-usb-only', required=True, action='store_true')
    parser.add_argument('--port', required=True)
    run(parser.parse_args().port)
