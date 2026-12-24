"""Windows-only mic and speaker check. Run with the servo supply OFF.
Install pyserial, then run py -3 tools/engineer/monitor.py COM5 using the actual DevKit port.
Close Serial Monitor first. No cloud services, file recording or servo commands.
"""
import sys
import time
from io import BytesIO
from array import array
import wave


# Insert the exact binary frame reader from the laptop voice controller here.
# READ_FRAME


def check(port, playback):
    port.write(b"I")
    try:
        print("Speak into the robot microphone now. Recording five seconds in memory.")
        clip = capture_microphone(port)
        port.write(b"T")
        with wave.open(clip, "rb") as sound:
            samples = array("h")
            samples.frombytes(sound.readframes(sound.getnframes()))
        peak = max(map(abs, samples))
        print(f"Received a complete frame. Peak {peak} of 32768.")
        if peak < 64:
            print("Very quiet. Check the mic wiring, VDD and left channel selection.")
        elif peak >= 32000:
            print("Near clipping. Speak farther from the mic.")
        port.write(b"S")
        playback(clip.getvalue())
        print("Playback finished. Verify the sound by ear.")
    finally:
        port.write(b"I")


def main():
    if sys.platform != "win32" or len(sys.argv) != 2:
        raise SystemExit("Use Windows and specify the actual USB port, e.g. py -3 tools/engineer/monitor.py COM5")
    import winsound
    import serial
    name = sys.argv[1].upper()
    if not name.startswith("COM") or not name[3:].isdigit():
        raise SystemExit("Specify the DevKit COM port.")
    input("Servo supply OFF, speaker volume low. Press Enter to capture and replay, or Ctrl+C to quit.")
    with serial.Serial(name, 115200, timeout=0.4, write_timeout=2) as port:
        time.sleep(2)
        check(port, lambda b: winsound.PlaySound(b, winsound.SND_MEMORY | winsound.SND_NODEFAULT))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, ImportError) as exc:
        raise SystemExit(str(exc)) from exc
