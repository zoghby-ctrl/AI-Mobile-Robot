import pytest

from pc.intent.parser import classify, normalize_egyptian_arabic


@pytest.mark.parametrize(
    ("phrase", "action", "args"),
    [
        ("قف", "stop", {}),
        ("استنى", "stop", {}),
        ("قف يا وحش", "stop", {}),
        ("لا، قف", "stop", {}),
        ("لوّح بإيدك", "gesture", {"gesture": "wave"}),
        ("حرك إيدك", "gesture", {"gesture": "wave"}),
        ("حرك، إيدك", "gesture", {"gesture": "wave"}),
        ("لـــوّح", "gesture", {"gesture": "wave"}),
        ("ابتسم", "set_emotion", {"emotion": "happy"}),
    ],
)
def test_explicit_commands(phrase, action, args):
    result = classify(phrase)
    assert (result["kind"], result["action"], result["args"]) == ("command", action, args)
    assert result["reply"]


@pytest.mark.parametrize(
    "phrase",
    [
        "",
        "متوقفش",
        "ما تتحركش شمال",
        "ماتتحركش شمال",
        "لوح واتحرك شمال",
        "اتحرك",
        "غضبان",
        "مندهش",
    ],
)
def test_ambiguous_or_unsupported_phrases_do_not_actuate(phrase):
    result = classify(phrase)
    assert (result["kind"], result["action"], result["args"]) == ("clarify", None, {})
    assert result["reply"]


@pytest.mark.parametrize(
    "phrase",
    [
        "الروبوت لوح بإيده امبارح",
        "هو وقف امبارح",
        "الروبوت كان مبسوط امبارح",
        "ينفع تتحرك؟",
        "ممكن تلوّح بإيدك؟",
        "إيه رأيك في تطبيق الروبوتات في المعامل يا دكتور؟",
    ],
)
def test_questions_and_statements_route_to_chat(phrase):
    assert classify(phrase) == {"kind": "chat", "action": None, "args": {}, "reply": ""}


def test_arabic_spelling_and_diacritics_variations():
    assert normalize_egyptian_arabic("إِلى") == normalize_egyptian_arabic("الي")
    assert normalize_egyptian_arabic("تــحــرك") == normalize_egyptian_arabic("تحرك")
