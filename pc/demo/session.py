"""Route rehearsal inputs and keep the heartbeat independent of Q&A."""

from threading import Event, Lock, Thread
import time

from pc.intent.parser import classify

from .localhost import InvalidReply, LocalServiceError
from .robot import EMOTIONS, PreviewRobot, rejected


HEARTBEAT_INTERVAL = 0.25
WATCHDOG_DEMO_SPEED = 0.12
WATCHDOG_DEMO_TTL_MS = 1900
TYPED_ACTIONS = {
    "stop": ({},),
    "gesture": ({"gesture": "wave"}, {"gesture": "greeting"}),
    "set_emotion": tuple({"emotion": value} for value in EMOTIONS),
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
        self._verified = False
        self._closed = Event()
        self._worker = Thread(target=self._keep_alive, name="demo-heartbeat", daemon=True)

    def start(self):
        self._send_heartbeat()
        self._worker.start()
        if self._chat.model:
            Thread(target=self._chat.warmup, name="demo-model-warmup", daemon=True).start()

    def close(self):
        self._closed.set()
        self._worker.join(timeout=2)

    def _send_heartbeat(self):
        # A late simulator must not block startup. Verify its v1 status before
        # the first POST and again after an outage. Never replay commands.
        try:
            if not self._verified:
                self._robot.status()
            self._robot.heartbeat()
        except LocalServiceError:
            self._verified = False
        else:
            self._verified = True

    def _keep_alive(self):
        while not self._closed.wait(HEARTBEAT_INTERVAL):
            with self._heartbeat_lock:
                if self._paused:
                    self._robot.tick()
                else:
                    self._send_heartbeat()

    def status(self):
        try:
            robot_status = self._robot.status()
        except LocalServiceError as error:
            # A simulator outage does not take the conversation service offline.
            status = {"simulator_available": False}
            if isinstance(error, InvalidReply):
                status["simulator_error"] = "invalid"
        else:
            status = {**robot_status, "simulator_available": True}
        return {
            **status,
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
            if isinstance(action, str) and action in TYPED_ACTIONS and args in TYPED_ACTIONS[action]:
                return self._run_intent(action, args, intent["reply"])
        return {
            "kind": "clarify", "text": intent["reply"] or "محتاج أمر أوضح.",
            "trace": ["Checked the current phrase", "Sent no command to the simulator"],
        }

    def _run_intent(self, action, args, reply):
        trace = ["Matched a supported command"]
        if action == "stop":
            receipt = self.stop()
        else:
            with self._command_lock:
                receipt = self._submit(action, args)
        trace.append("Received the simulator acknowledgment" if receipt["accepted"] else "Simulator rejected the command")
        return {
            "kind": "command", "action": action, "args": args,
            "text": reply if receipt["accepted"] else "المحاكي ما نفذش الأمر.",
            "trace": trace, **receipt,
        }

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
        if not isinstance(self._robot, PreviewRobot):
            return rejected("built-in-preview-only")
        with self._command_lock, self._heartbeat_lock:
            if self._paused:
                return rejected("heartbeat-already-paused")
            self._robot.heartbeat()
            receipt = self._submit(
                "move", {"linear_mps": WATCHDOG_DEMO_SPEED}, expires_ms=WATCHDOG_DEMO_TTL_MS,
            )
            if receipt["accepted"]:
                self._paused = True
            return receipt

    def reconnect(self):
        with self._heartbeat_lock:
            if self._paused and self._robot.status()["heartbeat_ok"]:
                return rejected("watchdog-pending")
            self._robot.heartbeat()
            self._paused = False
        return {"accepted": True, "reason": None}
