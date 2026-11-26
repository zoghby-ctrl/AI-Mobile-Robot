from pc.intent.parser import classify, normalize_egyptian_arabic


def test_gesture_wave_args():
    res = classify("لوّح بإيدك")
    assert res["kind"] == "command"
    assert res["action"] == "gesture"
    assert res["args"] == {"gesture": "wave"}


def test_negation_prevents_direct_command():
    res = classify("متوقفش")
    assert res["kind"] != "command"


def test_arabic_spelling_and_diacritics_variations():
    assert normalize_egyptian_arabic("إِلى") == normalize_egyptian_arabic("الي")
    assert normalize_egyptian_arabic("تــحــرك") == normalize_egyptian_arabic("تحرك")
    res = classify("لـــوّح")
    assert res["kind"] == "command"
    assert res["action"] == "gesture"
    assert res["args"] == {"gesture": "wave"}
