import sys
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from make_fixtures import make_all  # noqa: E402
from stt import (  # noqa: E402
    AudioInputError,
    BackendError,
    FakeBackend,
    STTError,
    WhisperBackend,
    transcribe_or_type,
    transcribe_wav,
)
from stt.audio import load_wav  # noqa: E402
from stt.examples import EXAMPLES, FAKE_RESPONSES  # noqa: E402


@pytest.fixture(scope="module")
def fx(tmp_path_factory):
    d = tmp_path_factory.mktemp("fixtures")
    make_all(d)
    return d


@pytest.fixture
def fake():
    return FakeBackend(responses=FAKE_RESPONSES)


@pytest.mark.parametrize("name,text,_en", EXAMPLES)
def test_examples_return_expected_text(fx, fake, name, text, _en):
    result = transcribe_wav(fx / name, backend=fake)
    assert result["text"] == text
    assert isinstance(result["latency_ms"], int) and result["latency_ms"] >= 0


def test_result_has_required_keys(fx, fake):
    result = transcribe_wav(fx / "stop.wav", backend=fake)
    assert set(result) == {"text", "latency_ms"}


def test_backend_gets_16k_mono_int16(fx, fake):
    transcribe_wav(fx / "stereo_44k.wav", backend=fake)
    _src, n, rate = fake.calls[-1]
    assert rate == 16000
    assert abs(n - int(1.2 * 16000)) <= 2


def test_conversion_info(fx):
    samples, info = load_wav(fx / "stereo_44k.wav")
    assert samples.dtype == np.int16
    assert "2ch->mono" in info["converted"]
    assert "44100Hz->16000Hz" in info["converted"]

    samples, info = load_wav(fx / "pcm8_8k.wav")
    assert "8bit->16bit" in info["converted"]
    assert "8000Hz->16000Hz" in info["converted"]

    _, info = load_wav(fx / "stop.wav")
    assert info["converted"] == []


def test_quiet_clip_skips_backend(fx, fake):
    result = transcribe_wav(fx / "quiet.wav", backend=fake)
    assert result["text"] == ""
    assert fake.calls == []


def test_empty_transcription(fx, fake):
    result = transcribe_wav(fx / "unknown_words.wav", backend=fake)
    assert result["text"] == ""
    assert len(fake.calls) == 1


@pytest.mark.parametrize("name", ["empty.wav", "not_audio.wav", "fake.mp3",
                                  "no_frames.wav", "too_long.wav", "missing.wav"])
def test_bad_input_gives_readable_error(fx, fake, name):
    with pytest.raises(AudioInputError) as e:
        transcribe_wav(fx / name, backend=fake)
    assert str(e.value)
    assert "Traceback" not in str(e.value)


def test_backend_crash_is_wrapped(fx):
    broken = FakeBackend(fail_with=RuntimeError("model exploded"))
    with pytest.raises(BackendError, match="model exploded"):
        transcribe_wav(fx / "stop.wav", backend=broken)


def test_backend_wrong_return_type(fx):
    class Bad:
        name = "bad"

        def transcribe(self, samples, rate):
            return 42

    with pytest.raises(BackendError):
        transcribe_wav(fx / "stop.wav", backend=Bad())


def test_whisper_missing_gives_install_hint(fx, monkeypatch):
    monkeypatch.setitem(sys.modules, "faster_whisper", None)
    with pytest.raises(BackendError, match="pip install"):
        transcribe_wav(fx / "stop.wav", backend=WhisperBackend())


def test_typed_fallback_off_raises(fx, fake):
    with pytest.raises(STTError):
        transcribe_or_type(fx / "not_audio.wav", backend=fake)


def test_typed_fallback_on_bad_file(fx, fake):
    r = transcribe_or_type(fx / "not_audio.wav", backend=fake,
                           typed_fallback=True, input_fn=lambda _p: " اقف ")
    assert r["text"] == "اقف"


def test_typed_fallback_on_empty_result(fx, fake):
    r = transcribe_or_type(fx / "quiet.wav", backend=fake,
                           typed_fallback=True, input_fn=lambda _p: "لف يمين")
    assert r["text"] == "لف يمين"


# regressions from review on #33

@pytest.mark.parametrize("name,msg", [
    ("truncated_1byte.wav", "Truncated WAV"),
    ("truncated_frame.wav", "Truncated WAV"),
    ("zero_rate.wav", "Invalid sample rate 0"),
])
def test_broken_header_or_payload(fx, fake, name, msg):
    with pytest.raises(AudioInputError, match=msg):
        transcribe_wav(fx / name, backend=fake)
    assert fake.calls == []


@pytest.mark.parametrize("name", ["truncated_1byte.wav", "truncated_frame.wav", "zero_rate.wav"])
def test_cli_readable_error(fx, name, capsys):
    from stt.__main__ import main
    code = main(["transcribe", str(fx / name), "--backend", "fake"])
    err = capsys.readouterr().err
    assert code == 1
    assert err.startswith("error: ")
    assert "Traceback" not in err and len(err.strip().splitlines()) == 1


@pytest.mark.parametrize("name", ["truncated_1byte.wav", "truncated_frame.wav", "zero_rate.wav"])
def test_cli_typed_fallback_still_asks(fx, name, monkeypatch, capsys):
    from stt.__main__ import main
    asked = []
    monkeypatch.setattr("builtins.input", lambda p: asked.append(p) or "اقف")
    code = main(["transcribe", str(fx / name), "--backend", "fake", "--typed-fallback"])
    out = capsys.readouterr().out
    assert code == 0
    assert asked and asked[0].startswith("Voice input failed")
    assert '"text": "اقف"' in out


def test_typed_fallback_not_used_when_voice_works(fx, fake):
    def boom(_p):
        raise AssertionError("should not ask for typing")

    r = transcribe_or_type(fx / "go_back.wav", backend=fake, typed_fallback=True, input_fn=boom)
    assert r["text"] == "ارجع لورا"


@pytest.mark.parametrize(("name", "expected"), [
    ("stop.wav", "اقف"),
    ("simulator_question.wav", "المحاكي بيوضح إيه؟"),
], ids=["mapped-command", "mapped-question"])
def test_rehearsal_transcript_format(fx, fake, name, expected):
    samples, info = load_wav(fx / name)
    assert (info["source_rate"], info["source_channels"], info["source_bits"]) == (16000, 1, 16)
    assert samples.ndim == 1 and samples.dtype == np.int16
    result = transcribe_or_type(fx / name, backend=fake, typed_fallback=True, input_fn=pytest.fail)
    assert set(result) == {"text", "latency_ms"}
    assert result["text"] == expected
    assert isinstance(result["latency_ms"], int) and result["latency_ms"] >= 0


@pytest.mark.parametrize(("name", "failure", "reason", "backend_calls"), [
    ("quiet.wav", None, "nothing was heard", 0),
    ("not_audio.wav", None, "Unsupported or corrupt audio", 0),
    ("stop.wav", RuntimeError("injected backend error"), "injected backend error", 1),
], ids=["silence", "corrupt-audio", "backend-error"])
def test_rehearsal_typed_recovery(fx, name, failure, reason, backend_calls):
    backend = FakeBackend(responses=FAKE_RESPONSES, fail_with=failure)
    type_reply = Mock(return_value="  ابتسم  ")
    result = transcribe_or_type(fx / name, backend=backend, typed_fallback=True, input_fn=type_reply)
    type_reply.assert_called_once()
    assert reason in type_reply.call_args.args[0]
    assert len(backend.calls) == backend_calls
    assert set(result) == {"text", "latency_ms"}
    assert result["text"] == "ابتسم"
    assert isinstance(result["latency_ms"], int) and result["latency_ms"] >= 0


@pytest.mark.parametrize(("name", "transcript", "replacement"), [
    ("stop.wav", "اقف", "المحاكي بيوضح إيه؟"),
    ("simulator_question.wav", "المحاكي بيوضح إيه؟", ""),
], ids=["replace-command", "accept-question"])
def test_rehearsal_reviews_before_submission(fx, monkeypatch, capsys, name, transcript, replacement):
    monkeypatch.syspath_prepend(str(ROOT.parents[2]))
    from pc.demo.__main__ import rehearse_wav

    monkeypatch.setenv("STT_BACKEND", "fake")
    demo = Mock()
    demo.ask.return_value = {"text": "تمام"}

    def review(prompt):
        demo.ask.assert_not_called()
        assert f"Transcript: {transcript}" in capsys.readouterr().out
        assert "type a replacement" in prompt
        return replacement

    monkeypatch.setattr("builtins.input", review)
    rehearse_wav(demo, fx / name, None)
    demo.ask.assert_called_once_with(replacement or transcript)
