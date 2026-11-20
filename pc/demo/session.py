"""Route rehearsal inputs and keep the heartbeat independent of Q&A."""

from threading import Event, Lock, Thread
import time

from .interaction import DEMO_MOVE_MS, DEMO_SPEED_MPS, classify
from .localhost import LocalServiceError


HEARTBEAT_INTERVAL = 0.25
TYPED_ACTIONS = {
    "stop": {}, "gesture": {"gesture": "wave"}, "set_emotion": {"emotion": "happy"},
    "move": {"linear_mps": DEMO_SPEED_MPS},
}


class DemoSession:
    def __init__(self, robot, chat, *, intent=classify):
        self._robot = robot
        self._chat = chat
        self._intent = intent
        self._seq = -1
        self._command_lock = Lock()
        self._heartbeat_lock = Lock()
        self._paused = False
        self._closed = Event()
        self._worker = Thread(target=self._keep_alive, name="demo-heartbeat", daemon=True)

    def start(self):
        self._robot.heartbeat()
        self._worker.start()
        if self._chat.model:
            Thread(target=self._chat.warmup, name="demo-model-warmup", daemon=True).start()

    def close(self):
        self._closed.set()
        self._worker.join(timeout=2)

    def _keep_alive(self):
        while not self._closed.wait(HEARTBEAT_INTERVAL):
            with self._heartbeat_lock:
                if not self._paused:
                    try:
                        self._robot.heartbeat()
                    except LocalServiceError:
                        # The next tick retries. A missed beat is visible in status.
                        pass

    def status(self):
        return {
            **self._robot.status(),
            "heartbeat_paused": self._paused,
            "simulator_source": self._robot.source,
            "chat_mode": "ollama" if self._chat.model else "offline",
            "model_state": self._chat.state,
        }

    def ask(self, text, *, simulate_timeout=False, history=()):
        intent = self._intent(text)
        kind = intent["kind"]
        if kind == "chat":
            return {
                "kind": "chat",
                **self._chat.reply(text, simulate_timeout=simulate_timeout, history=history),
            }
        if kind == "command":
            action, args = intent["action"], intent["args"]
            if isinstance(action, str) and action in TYPED_ACTIONS and args == TYPED_ACTIONS[action]:
                return self._run_intent(action, args, intent["reply"])
        return {
            "kind": "clarify", "text": intent["reply"] or "محتاج أمر أوضح.",
            "trace": ["Checked the current phrase", "Sent no command to the simulator"],
        }

    def _run_intent(self, action, args, reply):
        trace = ["Matched a supported command"]
        if action == "move" and self._robot.source != "built-in":
            return {
                "kind": "command", "action": action,
                "accepted": False, "reason": "built-in-preview-only",
                "text": "الحركة بالكلام متاحة في المحاكي المدمج بس.",
                "trace": [*trace, "Kept the motion preview on the built-in simulator"],
            }
        duration_ms = DEMO_MOVE_MS if action == "move" else 800
        with self._command_lock:
            receipt = self._submit(action, args, expires_ms=duration_ms)
        trace.append("Received the simulator acknowledgment" if receipt["accepted"] else "Simulator rejected the command")
        result = {
            "kind": "command", "action": action,
            "text": reply if receipt["accepted"] else "المحاكي ما نفذش الأمر.",
            "trace": trace, **receipt,
        }
        if action == "move" and receipt["accepted"]:
            result["duration_ms"] = duration_ms
        return result

    def _submit(self, action, args, *, expires_ms=800):
        # Call with the command lock held. Stop does not need a status round trip
        # and must work even when the heartbeat is paused.
        if action != "stop":
            last_seq = self._robot.status().get("last_seq")
            if type(last_seq) is int:
                self._seq = max(self._seq, last_seq)
            self._seq += 1
        message = {
            "version": 1, "seq": max(self._seq, 0), "timestamp_ms": time.time_ns() // 1_000_000,
            "expires_ms": expires_ms, "action": action, **args,
        }
        return self._robot.command(message)

    def stop(self):
        with self._command_lock:
            return self._submit("stop", {})

    def demonstrate_link_loss(self):
        with self._command_lock, self._heartbeat_lock:
            self._robot.heartbeat()
            receipt = self._submit("move", {"linear_mps": 0.12}, expires_ms=1900)
            if receipt["accepted"]:
                self._paused = True
            return receipt

    def reconnect(self):
        with self._heartbeat_lock:
            self._robot.heartbeat()
            self._paused = False
        return {"accepted": True, "reason": None}
