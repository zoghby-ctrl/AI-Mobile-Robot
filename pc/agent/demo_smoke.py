from __future__ import annotations

import os
from typing import Any, Dict, Optional

from chat import DEFAULT_MODEL, DEFAULT_OLLAMA_URL, reply


def _failing_fake_backend(question: str, context: Optional[Dict[str, Any]] = None) -> str:
    raise RuntimeError("Simulated model failure during smoke test")


def run_smoke_demo() -> None:
    ollama_url = os.getenv("OLLAMA_URL", DEFAULT_OLLAMA_URL)
    model = os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)

    cases = [
        ("Known fact (simulation vs hardware)", "إيه الفرق بين العتاد المخطط والمحاكاة الحالية؟", None),
        ("Unseen question", "لو الروبوت قابل عتبة باب في ممر ضيق نعمل إيه؟", {"room": "corridor"}),
    ]

    print(f"Running Q&A smoke demo (ollama_url={ollama_url}, model={model})...")
    for label, q, ctx in cases:
        res = reply(q, context=ctx, ollama_url=ollama_url, model=model, timeout_sec=1.5)
        print(f"[{label}] backend={res['backend']} latency_ms={res['latency_ms']} -> {res['text']}")

    try:
        out = reply(
            "إيه حالة البطارية دلوقتي؟",
            fake_backend=_failing_fake_backend,
        )
        print(f"[Simulated failure] backend={out['backend']} latency_ms={out['latency_ms']} -> {out['text']}")
    except Exception as exc:
        fallback_out = reply(
            "إيه حالة البطارية دلوقتي؟",
            ollama_url="http://127.0.0.1:0/api/chat",
            timeout_sec=0.2,
        )
        print(
            f"[Simulated failure -> {exc}] backend={fallback_out['backend']} "
            f"latency_ms={fallback_out['latency_ms']} -> {fallback_out['text']}"
        )


if __name__ == "__main__":
    run_smoke_demo()