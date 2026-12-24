"""Supervised, short front-sonar trials. No reversal or continuous drive."""
import re
import sys
import time
from dataclasses import dataclass

from . import servo_only as usb
from .autonomy import measure


@dataclass
class Planner:
    bursts: int = 0
    pivots: int = 0

    def next_action(self, samples):
        # Each decision needs a new window. Do not average a close obstacle away.
        if len(samples) != 3 or any(cm is None or not 2 <= cm <= 400 for cm in samples):
            return None, "missing or invalid reading"
        if min(samples) < 60:
            return None, "front object too close"
        if max(samples) - min(samples) > 12 or min(samples) < 100 <= max(samples):
            return None, "inconsistent readings"
        if self.bursts >= 5:
            return None, "trial complete"
        if min(samples) >= 100:
            choice = "STEP"
        elif self.pivots < 2:
            choice = "PIVOT"
            self.pivots += 1
        else:
            return None, "no clear route after two right pivots"
        self.bursts += 1
        return choice, "forward" if choice == "STEP" else "pivot right"


def key_pressed():
    import msvcrt
    if msvcrt.kbhit():
        msvcrt.getwch()
        return True
    return False


class EndTrial(Exception):
    pass


def run(port, *, preview):
    """Only an interactive operator can start a powered trial."""
    if not sys.stdin.isatty():
        raise RuntimeError("Use the keyboard for navigation.")
    usb.stop(port)
    initial = usb.status(port)
    if not port.rd6 or not port._usb_boot or not port.sonar35:
        raise RuntimeError("Navigation needs the RD6 G14/G35 firmware with onboard range checks.")
    if not preview:
        print("Supervised trial. Up to five 100 ms bursts, including at most two right pivots.")
        print("Verify wheel polarity and distance first. Keep servos off and cutoff in reach.")
        print("Use a clear level area with room on all sides, no ledges and slack secured USB.")
        print("Any key requests a stop. A front echo cannot check the sides or detect drops.")
        if input("Type ROAM only after these checks > ") != "ROAM":
            print("Canceled.")
            return
    else:
        print("Preview only. No drive pulses. Any key ends the preview.")
    start = time.monotonic()
    plan = Planner()
    last = initial

    def check():
        if key_pressed():
            raise EndTrial("operator stop")
        if time.monotonic() - start > 10:
            raise EndTrial("trial timed out")

    def pause(seconds):
        target = time.monotonic() + seconds
        while time.monotonic() < target:
            check()
            time.sleep(.015)

    try:
        pause(.65)
        while plan.bursts < 5:
            readings = []
            for _ in range(3):
                check()
                readings.append(measure(port))
                if readings[-1] is None or readings[-1] < 60:
                    raise EndTrial("no valid echo" if readings[-1] is None else "front object too close")
                pause(.09)
            action, reason = plan.next_action(readings)
            print(f"Front {readings} cm. {reason}.")
            if not action:
                return
            now = usb.status(port)
            if now[:4] != last[:4] or now[4] < last[4]:
                raise EndTrial("unexpected controller state")
            check()
            if not preview:
                # Short deadline and fresh ECHO are enforced again by the ESP32.
                port.write(f"PREP {action}\n".encode())
                token = re.fullmatch(rf"TOKEN {action} ([0-9A-F]{{8}})",
                                     usb.read_reply(port, "TOKEN ", .3))
                if not token:
                    raise EndTrial("unexpected confirmation")
                check()
                port.write(f"GO {action} {token[1]}\n".encode())
                if usb.read_reply(port, "PULSE ", .5) != f"PULSE {action} 100":
                    raise EndTrial("unexpected pulse")
                check()
                if usb.read_reply(port, "DONE ", .6) != f"DONE {action} stopped":
                    raise EndTrial("no stop acknowledgement")
                last = usb.status(port)
                if last[:3] != initial[:3] or last[3] != initial[3]+plan.bursts or last[4] < now[4]:
                    raise EndTrial("unexpected output count")
            pause(.6)
    except EndTrial as error:
        print("Stopping.", error)
    finally:
        usb.stop(port)
        print("Trial ended. Wheels locked. Turn wheel power off.")
