import argparse
import os
import sys

from chat import DEFAULT_MODEL, DEFAULT_OLLAMA_URL, MAX_REPLY_CHARS, PROJECT_FACTS, reply
from qa_harness import STUB_PATHS, fake_backend_for, load_examples, ollama_stub


QUESTIONS = (
    ("Known fact", "إيه حالة العتاد والهاردوير في المشروع دلوقتي؟", None),
    ("Unseen question", "لو الروبوت قابل عتبة باب في ممر ضيق نعمل إيه؟", {"room": "ممر"}),
)


def _expect(label, result, backend):
    print(f"[{label}] backend={result['backend']} latency_ms={result['latency_ms']} -> {result['text']}")
    assert result["backend"] == backend, f"Expected backend={backend!r} for {label}"
    assert 0 < len(result["text"]) <= MAX_REPLY_CHARS
    assert result["latency_ms"] >= 0


def _failing_fake_backend(**_kwargs):
    raise RuntimeError("Simulated model failure")


def _run_fixture_checks():
    """Replay the fixture examples: every known and unknown question under every failure."""
    examples = load_examples()
    ordinary = examples["ordinary_replies"]
    with ollama_stub(ordinary["stub_text"]) as (url, _state):
        for question in examples["questions"]:
            for mode in examples["failure_modes"]:
                label = f"{question['id']} / {mode['id']}"
                if mode["via"] == "fake":
                    result = reply(question["question"], question["context"],
                                   fake_backend=fake_backend_for(mode["behavior"]))
                else:
                    result = reply(question["question"], question["context"],
                                   ollama_url=url + STUB_PATHS[mode["behavior"]], timeout_sec=0.25)
                assert result["backend"] == "fallback", f"{label}: expected fallback"
                assert result["text"] == question["offline_caption"], f"{label}: unexpected caption"
                assert set(result) == {"backend", "text", "latency_ms"}, f"{label}: result shape changed"
            print(f"[{question['id']}] {len(examples['failure_modes'])} failure modes -> fallback: {question['offline_caption']}")


def _run_offline_checks():
    _run_fixture_checks()
    known = reply(QUESTIONS[0][1], fake_backend=_failing_fake_backend)
    _expect("Known fact with failing fake", known, "fallback")
    assert PROJECT_FACTS["hardware_status"] in known["text"]

    unseen = reply(QUESTIONS[1][1], context=QUESTIONS[1][2], fake_backend=_failing_fake_backend)
    _expect("Unseen question with failing fake", unseen, "fallback")
    assert PROJECT_FACTS["unknown_or_unmeasured"] in unseen["text"]

    long_answer = "ده رد تجريبي. " * MAX_REPLY_CHARS
    capped = reply("إيه المشروع؟", fake_backend=lambda **_kwargs: long_answer)
    _expect("Capped fake response", capped, "fake")
    assert capped["text"].endswith("...")

    ordinary = load_examples()["ordinary_replies"]
    with ollama_stub(ordinary["stub_text"]) as (url, state):
        received = reply(QUESTIONS[0][1], ollama_url=f"{url}/api/chat")
        _expect("Ollama-compatible stub", received, "ollama")
        prompt = state.payloads[0]["messages"][0]["content"]
        assert all(fact in prompt for fact in PROJECT_FACTS.values())

        timed_out = reply(QUESTIONS[1][1], ollama_url=f"{url}/slow", timeout_sec=0.25)
        _expect("Delayed local service", timed_out, "fallback")
        assert state.slow_request_received.is_set(), "The timeout check never reached the local service"


def run_smoke_demo(*, live=False):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    _run_offline_checks()
    if live:
        url = os.getenv("OLLAMA_URL", DEFAULT_OLLAMA_URL)
        model = os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)
        timeout = float(os.getenv("OLLAMA_TIMEOUT_SEC", "15.0"))
        for label, question, context in QUESTIONS:
            result = reply(question, context, ollama_url=url, model=model, timeout_sec=timeout)
            _expect(f"Live Ollama: {label}", result, "ollama")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check the Arabic Q&A module on this laptop.")
    parser.add_argument("--live", action="store_true", help="also require a reply from installed Ollama")
    run_smoke_demo(live=parser.parse_args().live)
