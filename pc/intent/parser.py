from __future__ import annotations

import re
from typing import Any


_ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_NON_WORD_RE = re.compile(r"[^\w\s]|_")
_ARABIC_FOLD = str.maketrans("إأآىؤئة", "ااايويه")
_STOP_CORRECTION_RE = re.compile(r"^لا\s*[,،]\s*")
_ROBOT_PREFIX = "يا روبوت "
_ROBOT_SUFFIXES = (" يا روبوت", " يا وحش")
_POLITE_FORMS = ("لو سمحت", "من فضلك")
# A quoted command is being mentioned, so it must not run.
_QUOTE_RE = re.compile(r"""["'`«»‹›‘’‚“”„]""")
_SEQUENCE_WORD = " وبعدين "
_VAGUE_PHRASES = {"اعمل الحركه دي"}

_STOP_PHRASES = {"قف", "اقف", "وقف", "استني", "انتظر", "توقف"}
_WAVE_PHRASES = {
    "لوح", "لوح بايدك", "لوح بيدك", "حرك ايدك", "ارفع ايدك", "سلم بايدك",
}
_HAPPY_PHRASES = {"ابتسم", "اضحك"}
_COMMAND_PHRASES = _STOP_PHRASES | _WAVE_PHRASES | _HAPPY_PHRASES
_QUESTION_WORDS = {
    "ينفع", "ممكن", "هل", "ازاي", "ليه", "ايه", "امتي", "فين", "مين",
}
_CLARIFICATION_WORDS = {
    "لا", "مش", "ما", "بلاش", "اوعي", "ممنوع",
    "اتحرك", "تحرك", "تتحرك", "امشي", "تمشي", "ارجع", "لف",
    "يمين", "شمال", "يسار", "تتحركش", "ماتتحركش", "متتحركش",
    "تمشيش", "ماتمشيش", "متمشيش", "متوقفش", "ماتوقفش",
}


def normalize_egyptian_arabic(text: str | None) -> str:
    if not text:
        return ""
    folded = _ARABIC_DIACRITICS_RE.sub("", text.lower()).translate(_ARABIC_FOLD)
    return " ".join(_NON_WORD_RE.sub(" ", folded).split())


def _without_address(phrase: str) -> str:
    phrase = phrase.removeprefix(_ROBOT_PREFIX)
    for suffix in _ROBOT_SUFFIXES:
        phrase = phrase.removesuffix(suffix)
    return phrase


def _without_politeness(phrase: str) -> str:
    for form in _POLITE_FORMS:
        phrase = phrase.removeprefix(f"{form} ").removesuffix(f" {form}")
    return phrase


def _command_phrase(normalized: str) -> str:
    # Address and polite words may come in either order around a command.
    phrase = _without_politeness(_without_address(normalized))
    return _without_address(phrase)


def _clarify() -> dict[str, Any]:
    return {
        "kind": "clarify", "action": None, "args": {},
        "reply": "ممكن توضّحلي قصدك؟",
    }


def classify(text: str | None) -> dict[str, Any]:
    raw = (text or "").strip()
    normalized = normalize_egyptian_arabic(raw)
    phrase = _command_phrase(normalized)
    words = set(phrase.split())
    if "?" in raw or "؟" in raw or words & _QUESTION_WORDS:
        return {"kind": "chat", "action": None, "args": {}, "reply": ""}

    # A spoken correction such as "لا، قف" still requests an explicit stop.
    correction = _STOP_CORRECTION_RE.sub("", raw)
    if correction != raw:
        stop_phrase = _command_phrase(normalize_egyptian_arabic(correction))
    else:
        stop_phrase = phrase
    quoted_command = bool(_QUOTE_RE.search(raw)) and (
        stop_phrase in _COMMAND_PHRASES or phrase in _COMMAND_PHRASES
    )
    sequence = _SEQUENCE_WORD in phrase and any(
        part in _COMMAND_PHRASES for part in phrase.split(_SEQUENCE_WORD)
    )
    # The conjunction و attaches to the second command in ordinary writing.
    first, conjunction, second = phrase.partition(" و")
    joined_commands = conjunction and first in _COMMAND_PHRASES and second.strip() in _COMMAND_PHRASES
    if quoted_command or sequence or joined_commands or phrase in _VAGUE_PHRASES:
        return _clarify()

    if stop_phrase in _STOP_PHRASES:
        return {
            "kind": "command", "action": "stop", "args": {},
            "reply": "تمام، هقف دلوقتي.",
        }
    if phrase in _WAVE_PHRASES:
        return {
            "kind": "command", "action": "gesture", "args": {"gesture": "wave"},
            "reply": "حاضر، هلوّح بإيدي.",
        }
    if phrase in _HAPPY_PHRASES:
        return {
            "kind": "command", "action": "set_emotion", "args": {"emotion": "happy"},
            "reply": "تمام، هبتسم.",
        }
    if len(words) < 3 or words & _CLARIFICATION_WORDS:
        return _clarify()
    return {"kind": "chat", "action": None, "args": {}, "reply": ""}


if __name__ == "__main__":
    for sample in ("قف", "لوّح بإيدك", "ابتسم", "ما تتحركش شمال", "ينفع تتحرك؟"):
        print(sample, "->", classify(sample))
