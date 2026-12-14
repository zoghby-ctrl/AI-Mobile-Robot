"""Decision table for issue #50: which wording may reach the simulator."""

import pytest

from pc.demo.session import TYPED_ACTIONS, DemoSession
from pc.intent.parser import classify
from pc.voice.stt.stt.examples import EXAMPLES


def command(action, args, reply):
    return {"kind": "command", "action": action, "args": args, "reply": reply}


STOP = command("stop", {}, "تمام، هقف دلوقتي.")
WAVE = command("gesture", {"gesture": "wave"}, "حاضر، هلوّح بإيدي.")
HAPPY = command("set_emotion", {"emotion": "happy"}, "تمام، هبتسم.")
CLARIFY = {"kind": "clarify", "action": None, "args": {}, "reply": "ممكن توضّحلي قصدك؟"}
CHAT = {"kind": "chat", "action": None, "args": {}, "reply": ""}

TABLE = {
    # STOP: spelling, punctuation, address, correction, polite forms
    "stop-plain": ("قف", STOP),
    "stop-alef": ("اقف", STOP),
    "stop-shadda": ("وقّف", STOP),
    "stop-kasra": ("قِف", STOP),
    "stop-exclamation": ("قف!", STOP),
    "stop-address": ("يا روبوت قف", STOP),
    "stop-correction": ("لا، قف", STOP),
    "stop-polite-before": ("لو سمحت قف", STOP),
    "stop-polite-after": ("قف من فضلك", STOP),
    # STOP: must not execute
    "stop-negated": ("ما تقفش", CLARIFY),
    "stop-negated-balash": ("بلاش تقف", CLARIFY),
    "stop-quoted": ('"قف"', CLARIFY),
    "stop-guillemets": ("«قف»", CLARIFY),
    "stop-correction-quoted": ('لا، "قف"', CLARIFY),
    "stop-reported": ('هو قال "قف"', CHAT),
    "stop-question": ("قف؟", CHAT),
    "stop-polite-negated": ("لو سمحت ما تقفش", CLARIFY),
    "stop-polite-quoted": ('لو سمحت "قف"', CLARIFY),
    # Wave
    "wave-plain": ("لوّح", WAVE),
    "wave-hand": ("لوّح بإيدك", WAVE),
    "wave-polite": ("لو سمحت لوّح بإيدك", WAVE),
    "wave-negated": ("ما تلوحش", CLARIFY),
    "wave-quoted": ("'لوّح'", CLARIFY),
    "wave-question": ("ممكن تلوّح بإيدك؟", CHAT),
    # Happy face
    "happy-smile": ("ابتسم", HAPPY),
    "happy-laugh": ("اضحك", HAPPY),
    "happy-polite": ("ابتسم من فضلك", HAPPY),
    "happy-negated": ("ما تبتسمش", CLARIFY),
    "happy-quoted": ("“ابتسم”", CLARIFY),
    "happy-statement": ("الروبوت كان مبسوط امبارح", CHAT),
    # Mixed and vague requests
    "mixed-wave-smile": ("لوّح وابتسم", CLARIFY),
    "mixed-wave-hand-smile": ("لوّح بإيدك وابتسم", CLARIFY),
    "mixed-stop-wave": ("قف، لوّح", CLARIFY),
    "mixed-wave-then-stop": ("لوّح وبعدين قف", CLARIFY),
    "vague-that-move": ("اعمل الحركة دي", CLARIFY),
    # Ordinary project talk
    "project-when": ("هنسلم المشروع امتى؟", CHAT),
    "project-code": ("فين الكود", CHAT),
    "project-happy": ("انا مبسوط من المشروع", CHAT),
}


class RecordingRobot:
    def __init__(self):
        self.messages = []

    def status(self):
        return {"last_seq": None}

    def command(self, message):
        self.messages.append(message)
        return {"accepted": True, "reason": None}


class OfflineChat:
    def reply(self, question, **_):
        return {"text": "", "backend": "fake"}


@pytest.mark.parametrize(("phrase", "expected"), TABLE.values(), ids=TABLE.keys())
def test_only_commands_reach_the_robot(phrase, expected):
    robot = RecordingRobot()
    DemoSession(robot, OfflineChat()).ask(phrase)
    if expected["kind"] != "command":
        assert robot.messages == []
        return
    assert expected["args"] in TYPED_ACTIONS[expected["action"]]
    [message] = robot.messages
    assert message["action"] == expected["action"]
    assert expected["args"].items() <= message.items()


@pytest.mark.parametrize(("phrase", "expected"), TABLE.values(), ids=TABLE.keys())
def test_decision_table(phrase, expected):
    assert classify(phrase) == expected


@pytest.mark.parametrize(
    ("name", "phrase"), [(name, text) for name, text, _ in EXAMPLES]
)
def test_voice_fixture_transcripts(name, phrase):
    result = classify(phrase)
    if name == "stop.wav":
        assert result == STOP
    else:
        assert (result["action"], result["args"]) == (None, {})
