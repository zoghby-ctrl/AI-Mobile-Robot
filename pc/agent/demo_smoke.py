import os
import sys

from chat import DEFAULT_MODEL, DEFAULT_OLLAMA_URL, reply


def _configure_utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _failing_fake_backend(*args, **kwargs):
    raise RuntimeError("Simulated model failure during smoke test")


def run_smoke_demo() -> None:
    _configure_utf8_output()
    ollama_url = os.getenv("OLLAMA_URL", DEFAULT_OLLAMA_URL)
    model = os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)
    qwen_timeout_sec = float(os.getenv("OLLAMA_TIMEOUT_SEC", "15.0"))

    cases = [
        ("Known fact (hardware status)", "إيه حالة العتاد والهاردوير في المشروع دلوقتي؟", None),
        ("Unseen question", "لو الروبوت قابل عتبة باب في ممر ضيق نعمل إيه؟", {"room": "corridor"}),
    ]

    print(f"Running Q&A smoke demo (ollama_url={ollama_url}, model={model})...")
    for label, q, ctx in cases:
        res = reply(q, context=ctx, ollama_url=ollama_url, model=model, timeout_sec=qwen_timeout_sec)
        assert isinstance(res, dict) and {"backend", "text", "latency_ms"} <= res.keys()
        assert res["text"].strip(), f"Empty reply text for {label}"
        print(f"[{label}] backend={res['backend']} latency_ms={res['latency_ms']} -> {res['text']}")

    # 1) Injected failing fake backend must be caught inside reply() and fall back cleanly
    fallback_out = reply(
        "إيه حالة البطارية دلوقتي؟",
        ollama_url=ollama_url,
        model=model,
        timeout_sec=qwen_timeout_sec,
        fake_backend=_failing_fake_backend,
    )
    assert fallback_out["backend"] == "fallback", (
        f"Expected backend='fallback' for failing fake_backend, got {fallback_out['backend']!r}"
    )
    assert fallback_out["text"].strip(), "Expected non-empty fallback text"
    print(
        f"[Simulated failing fake_backend -> fallback] backend={fallback_out['backend']} "
        f"latency_ms={fallback_out['latency_ms']} -> {fallback_out['text']}"
    )

    # 2) Timeout / cold-start fallback check
    timeout_out = reply(
        "إيه حالة البطارية دلوقتي؟",
        ollama_url="http://127.0.0.1:9/api/chat",
        model=model,
        timeout_sec=0.2,
    )
    assert timeout_out["backend"] == "fallback", (
        f"Expected backend='fallback' on timeout, got {timeout_out['backend']!r}"
    )
    assert timeout_out["text"].strip(), "Expected non-empty timeout fallback text"
    print(
        f"[Timeout/cold-start fallback] backend={timeout_out['backend']} "
        f"latency_ms={timeout_out['latency_ms']} -> {timeout_out['text']}"
    )


if __name__ == "__main__":
    run_smoke_demo()