from __future__ import annotations

import json
import time
from typing import Any, Callable, Dict, Optional
from urllib import error, request

DEFAULT_OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "qwen3:4b"
DEFAULT_TIMEOUT_SEC = 5.0
MAX_REPLY_CHARS = 280

# عدّل أو زوّد البنود هنا من README.md أو docs/ حسب مشروعك بالضبط
PROJECT_FACTS: Dict[str, Any] = {
    "planned_hardware": [
        "العتاد الفعلي للروبوت والمستشعرات والمحركات مخطط للمشروع ولم يتم تأكيد كل تفاصيله هنا بعد.",
    ],
    "current_simulation": [
        "التشغيل الحالي يعتمد على المحاكاة/الاختبار بدون تنفيذ أوامر حركة أو أفعال فعلية من الـ Q&A.",
    ],
    "unknown_or_unmeasured": "القياس ده أو التفصيلة دي مش متأكدة عندي حالياً ومش هخمّن.",
}

SYSTEM_PROMPT = """أنت مساعد مشروع الروبوت المتحرك بالذكاء الاصطناعي.
رد بالعامية المصرية الطبيعية، وبشكل مختصر جداً (جملة أو جملتين بحد أقصى).
فرّق بوضوح بين العتاد المخطط (planned hardware) والمحاكاة الحالية (current simulation).
لو في قياس ناقص أو معلومة مش مؤكدة، قول بصراحة إنها مش مؤكدة من غير تخمين.
الرد نصي فقط، وممنوع تماماً إصدار أو تنفيذ أي أمر أو حركة أو action."""


def _cap_text(text: str, max_chars: int = MAX_REPLY_CHARS) -> str:
    cleaned = " ".join((text or "").strip().split())
    if not cleaned:
        return "مش متأكد من الإجابة دلوقتي."
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 3].rstrip() + "..."


def _offline_fallback(question: str, context: Optional[Dict[str, Any]] = None) -> str:
    q = (question or "").strip().lower()

    if any(k in q for k in ["محاكاة", "simulation", "sim", "شغال ازاي", "وضع"]):
        sim_note = PROJECT_FACTS["current_simulation"][0]
        return _cap_text(f"حاليًا شغالين في وضع المحاكاة: {sim_note}")

    if any(k in q for k in ["هاردوير", "عتاد", "hardware", "مخطط", "بطارية", "حساس", "سنسور"]):
        hw_note = PROJECT_FACTS["planned_hardware"][0]
        return _cap_text(f"بخصوص العتاد المخطط: {hw_note}")

    if context and isinstance(context, dict) and context.get("note"):
        return _cap_text(f"حسب المعطيات المتاحة: {context['note']}")

    return _cap_text(
        f"{PROJECT_FACTS['unknown_or_unmeasured']} "
        f"اللي متأكد منه إننا شغالين في المحاكاة والعتاد مخطط."
    )


def _call_ollama(
    question: str,
    context: Optional[Dict[str, Any]],
    ollama_url: str,
    model: str,
    timeout_sec: float,
) -> str:
    user_content = question.strip()
    if context:
        user_content = f"السياق: {json.dumps(context, ensure_ascii=False)}\nالسؤال: {user_content}"

    payload = {
        "model": model,
        "stream": False,
        "options": {"temperature": 0.2},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
    }

    req = request.Request(
        url=ollama_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8")
    except (error.URLError, error.HTTPError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Ollama unavailable: {exc}") from exc

    data = json.loads(raw)
    message = data.get("message") or {}
    content = message.get("content") or data.get("response") or ""
    if not str(content).strip():
        raise RuntimeError("Empty response from Ollama")
    return str(content)


def reply(
    question: str,
    context: Optional[Dict[str, Any]] = None,
    *,
    fake_backend: Optional[Callable[[str, Optional[Dict[str, Any]]], str]] = None,
    ollama_url: str = DEFAULT_OLLAMA_URL,
    model: str = DEFAULT_MODEL,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    max_chars: int = MAX_REPLY_CHARS,
) -> Dict[str, Any]:
    """
    يرجع قاموس يحتوي على:
    - text: رد نصي مختصر بالعامية المصرية (بدون أي أوامر/أفعال)
    - backend: 'ollama' أو 'fake' أو 'fallback'
    - latency_ms: زمن التنفيذ بالمللي ثانية
    """
    start = time.perf_counter()

    if fake_backend is not None:
        text = _cap_text(fake_backend(question, context), max_chars=max_chars)
        backend = "fake"
    else:
        try:
            raw_text = _call_ollama(
                question=question,
                context=context,
                ollama_url=ollama_url,
                model=model,
                timeout_sec=timeout_sec,
            )
            text = _cap_text(raw_text, max_chars=max_chars)
            backend = "ollama"
        except Exception:
            text = _cap_text(_offline_fallback(question, context), max_chars=max_chars)
            backend = "fallback"

    latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
    return {
        "text": text,
        "backend": backend,
        "latency_ms": latency_ms,
    }