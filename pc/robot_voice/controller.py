"""RobotController's 115200-baud, one-byte command protocol."""

from array import array
from io import BytesIO
import sys
import time
import wave

SAMPLE_RATE = 8000
SAMPLES = SAMPLE_RATE * 5
HEADER = f"ECU_AUDIO_MULAW_{SAMPLE_RATE} {SAMPLES}".encode("ascii")


def open_serial_port(name: str | None):
    import serial
    from serial.tools import list_ports

    if not name:
        available = list(list_ports.comports())
        if len(available) != 1:
            for device in available:
                print(device.device, device.description)
            raise RuntimeError("Connect the DevKit or select it with --port COM5.")
        name = available[0].device
    return serial.Serial(name, 115200, timeout=0.4, write_timeout=2)


def decode_mulaw(payload: bytes) -> bytes:
    """Expand G.711 μ-law bytes into little-endian signed 16-bit PCM."""
    pcm = array("h")
    for value in payload:
        value ^= 0xFF
        magnitude = (((value & 0x0F) * 8 + 132) << ((value >> 4) & 0x07)) - 132
        pcm.append(-magnitude if value & 0x80 else magnitude)
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm.tobytes()


def capture_microphone(port) -> BytesIO:
    """Request a complete frame. Keep the returned WAV in memory."""
    port.reset_input_buffer()
    port.write(b"B")
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        line = port.read_until(b"\n", size=256).strip()
        if line == b"MIC_UNAVAILABLE":
            raise RuntimeError("The controller reports an I2S microphone fault.")
        if line == HEADER:
            break
    else:
        raise RuntimeError("No audio handshake. Check the port and RobotController version.")

    # μ-law samples can have any byte value, including newline and carriage return.
    audio = bytearray()
    deadline = time.monotonic() + 10
    while len(audio) < SAMPLES and time.monotonic() < deadline:
        audio.extend(port.read(min(512, SAMPLES - len(audio))))
    if len(audio) != SAMPLES:
        raise RuntimeError("Incomplete microphone frame. Check the USB connection.")
    trailer = port.read_until(b"\n", size=64).strip()
    if trailer == b"ECU_AUDIO_FAULT":
        raise RuntimeError("The controller reported a fault during capture. Check the mic.")
    if trailer != b"ECU_AUDIO_OK":
        raise RuntimeError("Invalid microphone trailer. Check the USB connection.")

    wav = BytesIO()
    with wave.open(wav, "wb") as output:
        output.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        output.writeframes(decode_mulaw(audio))
    wav.seek(0)
    return wav
