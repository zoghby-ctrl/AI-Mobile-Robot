from __future__ import annotations

import re
from typing import Any


_ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670]")
_TATWEEL_RE = re.compile(r"\u0640+")
_NON_WORD_SPACE_RE = re.compile(r"[^\w\s\u0600-\u06FF]")
_MULTI_SPACE_RE = re.compile(r"\s+")

_NEGATION_PATTERNS = (
    r"\bلا\b",
    r"\bمش\b",
    r"\bما\b",
    r"\bبلاش\b",
    r"\bاوعى\b",
    r"\bأوعى\b",
    r"\bممنوع\b",
    r"\bتوقف عن\b",
)

_STOP_PATTERNS = (
    r"\bقف\b",
    r"\bاقف\b",
    r"\bوقف\b",
    r"\bاستنى\b",
    r"\bاستني\b",
    r"\bانتظر\b",
    r"\bاهدى\b",
    r"\bاهدا\b",
    r"\bبس\b",
)

_GESTURE_PATTERNS = (
    r"\bلوح\b",
    r"\bسلم\b",
    r"\bباي\b",
    r"\bاشارة\b",
    r"\bإشارة\b",
    r"\bحرك ايدك\b",
    r"\bارفع ايدك\b",
)

_EMOTION_PATTERNS = (
    r"\bابتسم\b",
    r"\bاضحك\b",
    r"\bمبسوط\b",
    r"\bفرحان\b",
    r"\bزعلان\b",
    r"\bغضبان\b",
    r"\bمستغرب\b",
    r"\bمندهش\b",
    r"\bحزين\b",
)

_MOVE_PATTERNS = (
    r"\bاتحرك\b",
    r"\bتحرك\b",
    r"\bامشي\b",
    r"\bامش\b",
    r"\bروح\b",
    r"\bارجع\b",
    r"\bلف\b",
    r"\bدور\b",
    r"\bقدم\b",
    r"\bتقدم\b",
    r"\bتاخر\b",
    r"\bتأخر\b",
    r"\bيمين\b",
    r"\bشمال\b",
    r"\bيسار\b",
)

_QUESTION_RE = re.compile(r"(\?|؟|\bينفع\b|\bممكن\b|\bهل\b|\bازاي\b|\bإزاي\b|\bليه\b|\bايه\b|\bإيه\b)")


def normalize_egyptian_arabic(text: str | None) -> str:
    if not text:
        return ""

    cleaned = text.strip().lower()
    cleaned = _ARABIC_DIACRITICS_RE.sub("", cleaned)
    cleaned = _TATWEEL_RE.sub("", cleaned)

    # توحيد أشكال الحروف العربية الشائعة
    cleaned = re.sub(r"[إأآا]", "ا", cleaned)
    cleaned = cleaned.replace("ى", "ي")
    cleaned = cleaned.replace("ؤ", "و")
    cleaned = cleaned.replace("ئ", "ي")
    cleaned = cleaned.replace("ة", "ه")

    # إزالة نفي مدمج شائع في العامية مثل "ماتتحركش" أو "متتحركش"
    cleaned = re.sub(r"\bم[ات]تحركش\b", "ما تتحركش", cleaned)
    cleaned = re.sub(r"\bم[ات]مشيش\b", "ما تمشيش", cleaned)

    cleaned = _NON_WORD_SPACE_RE.sub(" ", cleaned)
    cleaned = _MULTI_SPACE_RE.sub(" ", cleaned).strip()
    return cleaned


def _matches_any(patterns: tuple[str, ...], text: str) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def classify(text: str | None) -> dict[str, Any]:
    raw = text or ""
    normalized = normalize_egyptian_arabic(raw)

    if not normalized:
        return {
            "kind": "clarify",
            "action": None,
            "args": {},
            "reply": "ممكن تقول الأمر تاني بشكل أوضح؟",
        }

    has_negation = _matches_any(_NEGATION_PATTERNS, normalized) or bool(
        re.search(r"\b\w+ش\b", normalized)
    )
    is_question = bool(_QUESTION_RE.search(raw)) or bool(_QUESTION_RE.search(normalized))

    # أوامر مباشرة واضحة
    if not has_negation and not is_question:
        if _matches_any(_STOP_PATTERNS, normalized):
            return {
                "kind": "command",
                "action": "stop",
                "args": {},
                "reply": "تمام، هقف دلوقتي.",
            }

        if _matches_any(_GESTURE_PATTERNS, normalized):
            return {
                "kind": "command",
                "action": "gesture",
                "args": {"gesture": "wave"},
                "reply": "حاضر، هلوّح بإيدي.",
            }

        if _matches_any(_EMOTION_PATTERNS, normalized):
            emotion = "happy"
            if any(w in normalized for w in ("زعلان", "حزين")):
                emotion = "sad"
            elif any(w in normalized for w in ("غضبان",)):
                emotion = "angry"
            elif any(w in normalized for w in ("مستغرب", "مندهش")):
                emotion = "surprised"
            return {
                "kind": "command",
                "action": "set_emotion",
                "args": {"emotion": emotion},
                "reply": "تمام، غيرت تعبير الوجه.",
            }

    # نفي حركة أو أمر حركة غامض/سؤال حركة -> توضيح
    if _matches_any(_MOVE_PATTERNS, normalized):
        return {
            "kind": "clarify",
            "action": None,
            "args": {},
            "reply": "تقصد إيه بالظبط بخصوص الحركة؟ وضّحلي التفاصيل.",
        }

    if has_negation:
        return {
            "kind": "clarify",
            "action": None,
            "args": {},
            "reply": "ممكن توضّحلي إيه اللي مش عايزني أعمله؟",
        }

    # كلام عام / أسئلة غير حركية -> chat
    if is_question or len(normalized.split()) >= 3:
        return {
            "kind": "chat",
            "action": None,
            "args": {},
            "reply": "تمام، أنا معاك. تحب نتكلم في إيه؟",
        }

    return {
        "kind": "clarify",
        "action": None,
        "args": {},
        "reply": "ممكن تقول الأمر تاني بشكل أوضح؟",
    }


if __name__ == "__main__":
    samples = [
        "قف",
        "لوّح بإيدك",
        "ابتسم",
        "ما تتحركش شمال",
        "اتحرك",
        "إيه رأيك في تطبيق الروبوتات في المعامل يا دكتور؟",
    ]
    for s in samples:
        print(s, "->", classify(s))
