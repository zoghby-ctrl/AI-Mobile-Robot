from __future__ import annotations

import json
import re
import time
from typing import Any, Callable
from urllib import request


DEFAULT_OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "qwen3:4b"
DEFAULT_TIMEOUT_SEC = 15.0
MAX_REPLY_CHARS = 280

PROJECT_FACTS = {
    "hardware_status": "الفريق اشترى قطع الروبوت، ولسه بيركبها ويختبرها بالتدريج.",
    "current_simulation": "العرض الحالي محاكاة على اللابتوب، والردود النصية ما بتشغّلش الروبوت.",
    "simulator_demonstrates": (
        "المحاكي بيوضح إن اللابتوب بيفهم الأمر وينفّذ حرك يدك أو ابتسم أو قف، "
        "وإن العجل بيقف بعد حوالي ثانية لو النبض انقطع. ده على اللابتوب، مش على الروبوت الحقيقي."
    ),
    "fallback_caption_meaning": (
        "كابشن الاحتياطي معناه إن الموديل المحلي ما ردش أو رده كان فاضي أو اتأخر، "
        "فعرضنا رد جاهز من ملاحظات الفريق. ده نص بس ومفيش أمر اتبعت للمحاكي."
    ),
    "release_features": (
        "النسخة دي بتعرض حرك يدك وابتسم وقف في المحاكي، وطلب توضيح لو الأمر مش واضح، "
        "وإجابات مكتوبة ومسموعة، وتجربة قطع الاتصال. الحركة الحقيقية لسه ما اتجربتش على الروبوت."
    ),
    "unknown_or_unmeasured": "المعلومة دي لسه مش مؤكدة عندي، ومش هخمن.",
}

SYSTEM_PROMPT = (
    "أنت مساعد مشروع الروبوت المتحرك بالذكاء الاصطناعي. "
    "رد بالعامية المصرية الطبيعية في جملة أو جملتين. استخدم حقائق المشروع التالية، "
    "وفرّق بين شراء القطع واختبار الروبوت الحقيقي. "
    "لو معلومة مش متأكدة أو قياس لسه ما اتعملش، قول كده من غير تخمين. "
    "خلي الرد نصي ومن غير أوامر حركة.\n"
    + "\n".join(PROJECT_FACTS.values())
)


def _cap_text(text: str) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= MAX_REPLY_CHARS:
        return cleaned
    return cleaned[:MAX_REPLY_CHARS - 3].rstrip() + "..."


_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_ARABIC_FOLD = str.maketrans("إأآىؤئة", "ااايويه")


def _fold(text: str) -> str:
    """Casefold and unify Arabic spellings so matching ignores accents and hamza/ya/ta-marbuta."""
    return _DIACRITICS_RE.sub("", text.casefold()).translate(_ARABIC_FOLD)


# Match complete rehearsal questions. A shared word such as "version" or
# "simulator" alone cannot answer a question about an unmeasured property.
def _prompt_key(text: str) -> str:
    return " ".join(re.findall(r"\w+", _fold(text)))


_OFFLINE_PROMPTS = {
    _prompt_key(prompt): fact
    for fact, prompts in (
        ("fallback_caption_meaning", (
            "يعني إيه chat fallback", "يعني إيه fallback", "يعني إيه الرد الاحتياطي",
            "الكابشن الاحتياطي معناه إيه", "what does a fallback caption mean",
        )),
        ("release_features", (
            "إيه الميزات اللي النسخة دي بتعرضها", "إيه مميزات النسخة دي",
            "النسخة دي بتعرض إيه", "which features can this release show",
        )),
        ("simulator_demonstrates", (
            "المحاكي بيوضح إيه", "المحاكي بيعرض إيه", "إيه اللي بيوضحه المحاكي",
            "simulator بيوضح", "what does the simulator demonstrate",
        )),
    )
    for prompt in prompts
}
_HARDWARE_WORDS = tuple(_fold(word) for word in (
    "هاردوير", "عتاد", "شراء", "hardware", "محاكاة", "simulation",
    "اشتر", "اشتريت", "القطع",
))


def offline_fallback(question: str, context: dict[str, Any] | None = None) -> str:
    fact = _OFFLINE_PROMPTS.get(_prompt_key(question))
    if fact:
        return _cap_text(PROJECT_FACTS[fact])
    question = _fold(question)
    if any(word in question for word in _HARDWARE_WORDS):
        return _cap_text(f"{PROJECT_FACTS['hardware_status']} {PROJECT_FACTS['current_simulation']}")
    room = context.get("room") if context else None
    if room:
        return _cap_text(f"بخصوص المكان ({room})، {PROJECT_FACTS['unknown_or_unmeasured']}")
    return PROJECT_FACTS["unknown_or_unmeasured"]


def _call_ollama(
    question: str,
    context: dict[str, Any] | None,
    ollama_url: str,
    model: str,
    timeout_sec: float,
) -> str:
    user_content = question
    if context:
        user_content = f"Context: {json.dumps(context, ensure_ascii=False)}\nQuestion: {question}"
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
    }
    req = request.Request(
        ollama_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=timeout_sec) as response:
        parsed = json.load(response)
    message = parsed.get("message") or {}
    return message.get("content") or parsed.get("response") or ""


def reply(
    question: str,
    context: dict[str, Any] | None = None,
    ollama_url: str = DEFAULT_OLLAMA_URL,
    model: str = DEFAULT_MODEL,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
    fake_backend: Callable[..., str] | None = None,
) -> dict[str, Any]:
    start = time.perf_counter()
    backend = "fake" if fake_backend is not None else "ollama"
    try:
        if fake_backend is not None:
            raw_text = fake_backend(question=question, context=context)
        else:
            raw_text = _call_ollama(question, context, ollama_url, model, timeout_sec)
        if not isinstance(raw_text, str) or not raw_text.strip():
            raise ValueError("Empty or invalid model reply")
        text = _cap_text(raw_text)
    except Exception:
        # Keep a failing model or injected backend from interrupting the rehearsal.
        backend = "fallback"
        text = offline_fallback(question, context)
    return {
        "backend": backend,
        "text": text,
        "latency_ms": round((time.perf_counter() - start) * 1000, 1),
    }
