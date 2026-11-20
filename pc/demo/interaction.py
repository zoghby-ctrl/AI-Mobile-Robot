"""Egyptian Arabic typed input and optional local Q&A."""

import json
import re
import time
import unicodedata

from .localhost import LocalServiceError, request_json


ARABIC_FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ـ": ""})


def normalize(text):
    folded = unicodedata.normalize("NFKC", text).translate(ARABIC_FOLD)
    unmarked = "".join(letter for letter in folded if unicodedata.category(letter) != "Mn")
    return " ".join(unmarked.strip(" .!،…").lower().split())


def classify(text):
    phrase = normalize(text)
    if phrase in {"قف", "اقف", "وقف", "استني", "توقف", "stop"}:
        return {
            "kind": "command", "action": "stop", "args": {},
            "reply": "تمام، وقفت.",
        }
    if phrase in {"لوح بايدك", "سلم بايدك", "لوح", "wave"}:
        return {
            "kind": "command", "action": "gesture", "args": {"gesture": "wave"},
            "reply": "أهو بسلم عليك بإيدي!",
        }
    if phrase in {"ابتسم", "ابتسم يا روبوت", "اضحك", "smile"}:
        return {
            "kind": "command", "action": "set_emotion", "args": {"emotion": "happy"},
            "reply": "أهو ابتسمت!",
        }

    # Only exact commands above can reach the robot. Mixed or negated phrases
    # get a response in the chat panel while the robot keeps its current state.
    if re.search(r"\b(?:اتحرك|تتحرك|تتحركش|امشي|لف|ارجع|تحرك)\b", phrase):
        return {
            "kind": "clarify", "action": None, "args": {},
            "reply": "مفيش أمر حركة اتبعت. جرّب تقول «قف»، «لوّح بإيدك» أو «ابتسم».",
        }
    return {"kind": "chat", "action": None, "args": {}, "reply": ""}


FACTS = (
    (("اسمك", "نفسك", "مين انت", "المشروع"), "أنا روبوت مشروع الفريق. النسخة دي شغالة على اللابتوب كمحاكاة لحد ما نركب القطع."),
    (("واي فاي", "الواي", "الاتصال", "الاشاره", "النبض"), "لو إشارة المتابعة وقفت، المحاكي بيوقف العجل. ولما الاتصال يرجع، الحركة محتاجة أمر جديد."),
    (("esp32", "المتحكم", "اللابتوب", "الكمبيوتر"), "اللابتوب بيفهم الكلام وبيجهّز الرد. المتحكم في الروبوت الحقيقي هيبقى مسؤول عن تحريك الموتور وإيقافه."),
    (("شاشه", "الشاشه", "oled", "وشك"), "الوش اللي شايفه محاكاة. الشاشة اللي مخططين نركبها OLED مقاس ٢٫٤٢ بوصة."),
    (("بطاريه", "البطاريه", "قد ايه", "شحنه", "قياس"), "لسه ما قسناش ده على الروبوت الحقيقي. هنقدر نقول رقم بعد ما نركب القطع ونجربها."),
    (("محاكاه", "الهاردوير", "الحقيقي", "القطع", "ركبتوا"), "ده عرض للسوفتوير. العجل والوش بيتحركوا على الشاشة، وتجربة القطع الفعلية لسه قدامنا."),
)

SYSTEM = (
    "أنت صوت روبوت جامعي في عرض محاكاة. رد بالمصري الطبيعي في جملة أو جملتين "
    "من غير إيموجي أو مقدمات. اكتب الرد في خانة answer بس. "
    "العرض دلوقتي على اللابتوب والقطع لسه ما اتركبتش. "
    "التصميم المخطط له أربع عجلات ووش OLED مقاس ٢٫٤٢ بوصة وإيدين للسلام. "
    "اللابتوب بيفهم الكلام والمتحكم هيبقى مسؤول عن الموتورات والإيقاف. "
    "ما تدعيش إن فيه حركة حقيقية أو قياسات بطارية. لو المعلومة مش أكيدة قول كده."
)
ANSWER_FORMAT = {
    "type": "object",
    "properties": {"answer": {"type": "string", "maxLength": 240}},
    "required": ["answer"],
    "additionalProperties": False,
}


def offline_answer(question):
    words = normalize(question).replace("؟", "")
    tokens = set(words.split())
    for patterns, answer in FACTS:
        if any(pattern in words if " " in pattern else pattern in tokens for pattern in patterns):
            return answer
    return "السؤال ده مش في المعلومات اللي عندي في وضع الأوفلاين. ممكن تسألني عن المشروع، الشاشة أو إيقاف الحركة."


class Chat:
    def __init__(self, model=None, port=11434):
        self.model = model
        self.port = port

    def reply(self, question, *, simulate_timeout=False):
        started = time.monotonic()
        backend = "fake"
        if simulate_timeout:
            backend = "fallback"
            answer = "خدمة الرد اتأخرت. نقدر نكمل بالكتابة أو نجرب السؤال تاني."
        elif self.model:
            try:
                answer = self._ask_ollama(question)
                backend = "ollama"
            except LocalServiceError:
                backend = "fallback"
                answer = "الموديل ما طلعش رد مناسب دلوقتي. " + offline_answer(question)
        else:
            answer = offline_answer(question)
        return {
            "text": answer, "backend": backend,
            "latency_ms": round(1000 * (time.monotonic() - started)),
        }

    def _ask_ollama(self, question):
        status, result = request_json(
            self.port, "/api/chat",
            {
                "model": self.model, "stream": False, "think": False, "format": ANSWER_FORMAT,
                "options": {"temperature": 0.3, "num_ctx": 2048, "num_predict": 120},
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": question},
                ],
            },
            timeout=8.0,
        )
        message = result.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if status != 200 or not isinstance(content, str):
            raise LocalServiceError("The model returned no answer")
        try:
            output = json.loads(content)
        except ValueError as error:
            raise LocalServiceError("The model returned an unstructured answer") from error
        answer = output.get("answer") if isinstance(output, dict) else None
        if not isinstance(answer, str) or not 1 <= len(answer.strip()) <= 240:
            raise LocalServiceError("The answer was empty or too long")
        letters = [letter for letter in answer if letter.isalpha()]
        arabic = sum("\u0600" <= letter <= "\u06ff" for letter in letters)
        if not arabic or 2 * arabic < len(letters):
            raise LocalServiceError("The model reply was not in Arabic")
        words = normalize(answer)
        if re.search(r"\b(\w+)(?:\s+\1){2,}\b", words):
            raise LocalServiceError("The model reply repeats the same word")
        return answer.strip()
