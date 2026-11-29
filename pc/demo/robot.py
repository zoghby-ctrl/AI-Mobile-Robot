"""Preview state and interchangeable robot transports for the rehearsal."""

import math
from threading import Lock
import time

from .localhost import LocalServiceError, request_json


WATCHDOG_SECONDS = 1.0
ENVELOPE = {"version", "seq", "timestamp_ms", "expires_ms", "action"}
ARGUMENTS = {
    "stop": set(), "gesture": {"gesture"}, "set_emotion": {"emotion"},
    "move": {"linear_mps"}, "turn": {"angular_rps"},
}


def bounded_number(value, limit):
    return type(value) in (int, float) and -limit <= value <= limit and math.isfinite(value)


def command_is_valid(message):
    action = message.get("action")
    if not isinstance(action, str) or action not in ARGUMENTS:
        return False
    if set(message) != ENVELOPE | ARGUMENTS[action]:
        return False
    if any(type(message[key]) is not int for key in ("version", "seq", "timestamp_ms", "expires_ms")):
        return False
    if message["version"] != 1 or min(message["seq"], message["timestamp_ms"]) < 0:
        return False
    if not 1 <= message["expires_ms"] <= 2000:
        return False
    if action == "gesture":
        return message["gesture"] in ("wave", "greeting", "none")
    if action == "set_emotion":
        return message["emotion"] in ("idle", "happy", "thinking", "confused", "alert", "sad")
    if action == "move":
        return bounded_number(message["linear_mps"], 0.25)
    if action == "turn":
        return bounded_number(message["angular_rps"], 0.8)
    return True


def accepted():
    return {"accepted": True, "reason": None}


def rejected(reason):
    return {"accepted": False, "reason": reason}


class PreviewRobot:
    """In-memory rehearsal preview with no hardware transport."""

    source = "built-in"

    def __init__(self, *, monotonic=time.monotonic, wall_seconds=time.time):
        self._now = monotonic
        self._wall_seconds = wall_seconds
        self._lock = Lock()
        self._heartbeat = None
        self._motion_until = None
        self._linear = 0.0
        self._angular = 0.0
        self._last_action = None
        self._last_seq = None
        self._emotion = "idle"
        self._stop_reason = None

    def _heartbeat_ok(self, now):
        return self._heartbeat is not None and now - self._heartbeat < WATCHDOG_SECONDS

    def _halt(self, reason):
        self._linear = self._angular = 0.0
        self._motion_until = None
        self._stop_reason = reason

    def _expire_motion(self, now):
        if self._motion_until is None:
            return
        if not self._heartbeat_ok(now):
            self._halt("heartbeat-lost")
        elif now >= self._motion_until:
            self._halt("command-expired")

    def heartbeat(self):
        with self._lock:
            now = self._now()
            self._expire_motion(now)
            self._heartbeat = now

    def tick(self):
        with self._lock:
            self._expire_motion(self._now())

    def status(self):
        with self._lock:
            now = self._now()
            self._expire_motion(now)
            return {
                "simulated": True, "heartbeat_ok": self._heartbeat_ok(now),
                "moving": bool(self._linear or self._angular), "linear_mps": self._linear,
                "angular_rps": self._angular, "last_action": self._last_action,
                "last_seq": self._last_seq, "emotion": self._emotion,
                "stop_reason": self._stop_reason,
            }

    def command(self, message):
        if not command_is_valid(message):
            return rejected("invalid-command")
        with self._lock:
            now = self._now()
            self._expire_motion(now)
            action = message["action"]
            if action == "stop":
                self._halt("explicit-stop")
                self._last_action = action
                return accepted()

            if self._last_seq is not None and message["seq"] <= self._last_seq:
                return rejected("stale-sequence")
            if action in ("move", "turn"):
                age_ms = int(self._wall_seconds() * 1000) - message["timestamp_ms"]
                remaining = message["expires_ms"] - age_ms
                if age_ms < 0 or remaining <= 0:
                    return rejected("invalid-timestamp" if age_ms < 0 else "expired-command")
                if not self._heartbeat_ok(now):
                    return rejected("heartbeat-lost")
                self._linear = message.get("linear_mps", 0.0)
                self._angular = message.get("angular_rps", 0.0)
                self._motion_until = now + remaining / 1000
                self._stop_reason = None
            elif action == "set_emotion":
                self._emotion = message["emotion"]

            self._last_action = action
            self._last_seq = message["seq"]
            return accepted()


class LoopbackRobot:
    """Adapter for the team's simulator on the same laptop."""

    source = "external"

    def __init__(self, port):
        self._port = port

    def status(self):
        code, data = request_json(self._port, "/status")
        if code != 200 or data.get("simulated") is not True:
            raise LocalServiceError("No simulation status from the local robot service")
        return data

    def heartbeat(self):
        code, data = request_json(self._port, "/heartbeat", {})
        if code != 200 or data.get("accepted") is not True:
            raise LocalServiceError("The local simulator did not accept its heartbeat")

    def command(self, message):
        code, data = request_json(self._port, "/command", message)
        if code not in (200, 400, 409) or type(data.get("accepted")) is not bool:
            raise LocalServiceError("The local simulator did not return a command result")
        return data
