    from __future__ import annotations

import json
import time
from typing import Any, Callable, Dict, Optional
from urllib import error, request

DEFAULT_OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "qwen3:4b"
DEFAULT_TIMEOUT_SEC = 15.0
MAX_REPLY_CHARS = 280

PROJECT_FACTS: Dict[str, Any] = {
    "hardware_status": [
        "تم شراء عتاد وهاردوير الروبوت بالفعل (hardware has been purchased)، مع الاستمرار في التوثيق والاختبار التدريجي للتفاصيل."
    ],
    "current_simulation": [
        "التشغيل الحالي يعتمد على المحاكاة/الاختبار بدون تنفيذ أوامر حركة أو أفعال فعلية من الـ Q&A."
    ],
    "unknown_or_unmeasured": [
        "القيام ده أو التفصيلة دي مش متأكدة عندي حالياً ومش هخمن."
    ],
}

SYSTEM_PROMPT = """أنت مساعد مشروع الروبوت المتحرك بالذكاء الاصطناعي.
رد بالعامية المصرية الطبيعية، وبشكل مختصر جداً (جملة أو جملتين بحد أقصى).
فرّق بوضوح بين حالة شراء الهاردوير والاختبار الحالي والمحاكاة.
لو في قيام ناقص أو معلومة مش مؤكدة، قول بصراحة إنها مش مؤكدة من غير تخمين.
الرد نصي فقط، وممنوع تماماً إصدار أو تنفيذ أي أمر أو حركة أو action."""


def _cap_text(text: str, max_chars: int = MAX_REPLY_CHARS) -> str:
    cleaned = " ".join((text or "").strip().split())
    if not cleaned:
        return "مش متأكد من الإجابة دلوقتي."
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 3].rstrip() + "..."


def offline_fallback(question: str, context: Optional[Dict[str, Any]] = None) -> str:
    q = (question or "").strip()
    ctx = context or {}

    if any(k in q for k in ("هاردوير", "عتاد", "شراء", "purchased", "hardware", "محاكاة", "simulation")):
        hardware_msg = PROJECT_FACTS["hardware_status"][0]
        sim_msg = PROJECT_FACTS["current_simulation"][0]
        return _cap_text(f"{hardware_msg} {sim_msg}")

    if ctx:
        room = ctx.get("room")
        if room:
            return _cap_text(
                f"بخصوص السياق الحالي ({room}): {PROJECT_FACTS['current_simulation'][0]} "
                f"{PROJECT_FACTS['unknown_or_unmeasured'][0]}"
            )

    return _cap_text(
        f"{PROJECT_FACTS['hardware_status'][0]} {PROJECT_FACTS['unknown_or_unmeasured'][0]}"
    )


def _call_ollama(
    question: str,
    context: Optional[Dict[str, Any]],
    ollama_url: str,
    model: str,
    timeout_sec: float,
) -> str:
    user_content = question if not context else f"Context: {json.dumps(context, ensure_ascii=False)}\nQuestion: {question}"
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
    }
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        ollama_url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=timeout_sec) as resp:
        raw = resp.read().decode("utf-8")
    parsed = json.loads(raw)
    message = parsed.get("message") or {}
    content = message.get("content") or parsed.get("response") or ""
    if not str(content).strip():
        raise ValueError("Empty response received from model backend")
    return str(content)


def reply(
    question: str,
    context: Optional[Dict[str, Any]] = None,
    ollama_url: str = DEFAULT_OLLAMA_URL,
    model: str = DEFAULT_MODEL,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    fake_backend: Optional[Callable[..., Any]] = None,
) -> Dict[str, Any]:
    start = time.perf_counter()
    try:
        if fake_backend is not None:
            raw_text = fake_backend(question=question, context=context)
        else:
            raw_text = _call_ollama(
                question=question,
                context=context,
                ollama_url=ollama_url,
                model=model,
                timeout_sec=timeout_sec,
            )
        text = _cap_text(str(raw_text))
        latency_ms = round((time.perf_counter() - start) * 1000, 1)
        return {
            "backend": "fake" if fake_backend is not None else "ollama",
            "text": text,
            "latency_ms": latency_ms,
        }
    except (error.URLError, TimeoutError, json.JSONDecodeError, ValueError, RuntimeError, Exception):
        fallback_text = offline_fallback(question=question, context=context)
        latency_ms = round((time.perf_counter() - start) * 1000, 1)
        return {
            "backend": "fallback",
            "text": fallback_text,
            "latency_ms": latency_ms,
        }