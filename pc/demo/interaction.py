"""Egyptian Arabic intent routing and optional local Q&A."""

import re
import time
import unicodedata

from .localhost import LocalServiceError, request_json


ARABIC_FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ـ": ""})
DEMO_SPEED_MPS = 0.12
DEMO_MOVE_MS = 900

QUESTION_WORDS = {
    "ليه", "ازاي", "ايه", "وايه", "يعني", "مين", "امتي", "امتا", "فين", "وهل",
    "هل", "لو", "طب", "اشرح", "افرض", "تفتكر", "اقترح", "قولي", "احكيلي",
    "why", "how", "what", "when", "where", "could", "would", "explain", "if",
}
MOTION_WORDS = {
    "اتحرك", "تتحرك", "تتحركش", "تحرك", "اتحركت", "بيتحرك", "امشي", "تمشي", "لف",
    "ارجع", "حرك", "تحركش", "قف", "اقف", "وقف", "استني", "توقف", "stop", "move",
}


def normalize(text):
    folded = unicodedata.normalize("NFKC", text).translate(ARABIC_FOLD)
    unmarked = "".join(letter for letter in folded if unicodedata.category(letter) != "Mn")
    return " ".join(unmarked.strip(" .!،…").lower().split())


def classify(text):
    phrase = normalize(text)
    # A question may mention a command without asking us to execute it.
    words = phrase.split()
    question = "؟" in phrase or "?" in phrase or bool(words and words[0] in QUESTION_WORDS)
    if not question and phrase in {"قف", "اقف", "وقف", "استني", "توقف", "وقف يا روبوت", "stop"}:
        return {
            "kind": "command", "action": "stop", "args": {},
            "reply": "تمام، وقفت.",
        }
    if not question and phrase in {"حرك ايدك", "ممكن تحرك ايدك", "حرك ايدك يا روبوت", "سلم بايدك"}:
        return {
            "kind": "command", "action": "gesture", "args": {"gesture": "wave"},
            "reply": "تمام، دي حركة إيدي في المحاكاة.",
        }
    if not question and phrase in {"اتحرك", "تحرك", "اتحرك يا روبوت", "اتحرك شويه", "امشي شويه"}:
        return {
            "kind": "command", "action": "move", "args": {"linear_mps": DEMO_SPEED_MPS},
            "reply": "هتحرك حركة قصيرة في المحاكاة وبعدها هقف.",
        }
    if not question and phrase in {"ابتسم", "ابتسم يا روبوت", "اضحك", "smile"}:
        return {
            "kind": "command", "action": "set_emotion", "args": {"emotion": "happy"},
            "reply": "أهو ابتسمت!",
        }

    # Mixed and negated command phrases stay out of the simulator.
    if not question and MOTION_WORDS.intersection(words):
        return {
            "kind": "clarify", "action": None, "args": {},
            "reply": "ما بعتّش أمر حركة. لو عايز تجرب، قول «اتحرك»، «حرك إيدك» أو «قف».",
        }
    return {"kind": "chat", "action": None, "args": {}, "reply": ""}


FACTS = (
    (("واي فاي", "wifi", "الاتصال", "الاشاره", "النبض", "اللينك", "النت فصل"),
     "عشان لو الاتصال قطع، الروبوت ما يكمّلش الحركة لوحده. المحاكي بيوقف العجل بعد حوالي ثانية، وبعد ما الاتصال يرجع بيستنى أمر جديد."),
    (("مكان ضيق", "مساحه ضيقه", "المكان ضيق"),
     "ابدأ بتحريك الإيد على الشاشة. لو هتجرب العجل بعد كده، اختار مكان فاضي وجرّب حركة قصيرة عشان يبقى عندك مساحة توقف."),
    (("esp32", "المتحكم", "اللابتوب", "الكمبيوتر", "الموتور", "الموتورات"),
     "اللابتوب بيفهم الكلام وبيجهّز الرد، والمتحكم هو اللي يتحكم في الموتورات. كده إيقاف العجل مش مستني الموديل يخلّص التفكير."),
    (("شاشه", "الشاشه", "oled", "وشك"),
     "الوش اللي شايفه محاكاة. الشاشة اللي مخططين نركبها OLED مقاس ٢٫٤٢ بوصة."),
    (("بطاريه", "البطاريه", "شحنه", "قياس"),
     "لسه ما قسناش ده على الروبوت الحقيقي. هنقدر نقول رقم بعد ما نركب القطع ونجربها."),
    (("محاكاه", "الهاردوير", "القطع", "ركبتوا"),
     "ده عرض للسوفتوير. العجل والوش بيتحركوا على الشاشة، وتجربة القطع الفعلية لسه قدامنا."),
    (("اسمك", "نفسك", "بنفسك", "مين انت", "المشروع"),
     "أنا روبوت مشروع الفريق. النسخة دي شغالة على اللابتوب كمحاكاة، تقدر تكلمني بالمصري وتسألني عن المشروع."),
)

SYSTEM = (
    "You're a university team's demo robot. Answer the visitor's latest question in natural "
    "Egyptian Arabic, even if it is a new topic. Give the useful conclusion first. For a "
    "why/how question, explain the main reason with a simple example when helpful. "
    "Write only the answer in one to three short sentences, with no notes about your thinking. "
    "Project facts: the laptop runs language understanding, this is a simulation, and the "
    "planned robot has four wheels, a 2.42-inch OLED, and two arms. The simulated controller "
    "stops the wheels after about one second without heartbeats and waits for a fresh command. "
    "Don't claim that you executed an action or measured anything on the hardware. "
    "Don't invent project details. Answer uncertain questions honestly. "
    "Use words Egyptians say in everyday speech, like عشان، ده، كده، بنعمل، ولما، مش. "
    "Avoid formal phrases like عندما، لذلك، إنّ، يتعيّن. Answer directly and avoid repeated words. "
    "Example: لو الواي فاي فصل، المتحكم نفسه بيوقف العجل بعد حوالي ثانية. "
    "ولما الاتصال يرجع، الروبوت بيستنى أمر جديد."
)
MODEL_OPTIONS = {
    "num_ctx": 2048,
    "num_predict": 112,
    "temperature": 0.2,
    "repeat_penalty": 1.15,
    "repeat_last_n": 96,
}


def offline_answer(question):
    words = re.sub(r"[^\w\s]", " ", normalize(question))
    tokens = set(words.split())
    for patterns, answer in FACTS:
        if any(pattern in words if " " in pattern else pattern in tokens for pattern in patterns):
            return answer
    return "السؤال ده مش في المعلومات اللي عندي في وضع الأوفلاين. ممكن تسألني عن المشروع، الشاشة أو إيقاف الحركة."


class Chat:
    def __init__(self, model=None, port=11434):
        self.model = model
        self.port = port
        self.state = "warming" if model else "offline"

    def warmup(self):
        if not self.model:
            return
        try:
            status, result = request_json(
                self.port, "/api/chat",
                {
                    "model": self.model, "messages": [], "keep_alive": "15m",
                    "stream": False, "think": False, "options": MODEL_OPTIONS,
                },
                timeout=45.0,
            )
        except LocalServiceError:
            status = 503
            result = {}
        # A concurrent successful reply is a stronger readiness signal.
        if self.state == "warming":
            self.state = "ready" if status == 200 and result.get("done") is True else "unavailable"

    def reply(self, question, *, simulate_timeout=False, history=()):
        started = time.monotonic()
        backend = "fake"
        trace = ["Selected conversation"]
        if simulate_timeout:
            backend = "fallback"
            answer = "خدمة الرد اتأخرت. نقدر نكمل بالكتابة أو نجرب السؤال تاني."
            trace.extend(("Simulated a response timeout", "Displayed the offline fallback"))
        elif self.model:
            trace.append("Asked the local language model")
            try:
                answer = self._ask_ollama(question, history)
                backend = "ollama"
                trace.append("Received an Arabic answer")
            except LocalServiceError:
                backend = "fallback"
                answer = "الموديل ما طلعش رد مناسب دلوقتي. " + offline_answer(question)
                trace.append("Used offline fallback when the model reply was unavailable")
        else:
            answer = offline_answer(question)
            trace.append("Checked the project's offline notes")
        return {
            "text": answer, "backend": backend,
            "latency_ms": round(1000 * (time.monotonic() - started)),
            "trace": trace,
        }

    def _ask_ollama(self, question, history):
        messages = [
            {"role": "system", "content": SYSTEM},
            *history,
            {"role": "user", "content": question},
        ]
        try:
            status, result = request_json(
                self.port, "/api/chat",
                {
                    "model": self.model, "stream": False, "think": False,
                    "options": MODEL_OPTIONS, "keep_alive": "15m", "messages": messages,
                },
                timeout=14.0,
            )
        except LocalServiceError:
            self.state = "unavailable"
            raise
        if status != 200:
            self.state = "unavailable"
            raise LocalServiceError("The model was unavailable")
        self.state = "ready"
        message = result.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise LocalServiceError("The model returned no answer")
        answer = content.strip()
        if not 1 <= len(answer) <= 480:
            raise LocalServiceError("The answer was empty or too long")
        letters = [letter for letter in answer if letter.isalpha()]
        arabic = sum("\u0600" <= letter <= "\u06ff" for letter in letters)
        if not arabic or 3 * arabic < 2 * len(letters) or "<think>" in answer.lower():
            raise LocalServiceError("The model reply was not in Arabic")
        words = normalize(answer)
        if re.search(r"\b(\w+)(?:\s+\1){2,}\b", words):
            raise LocalServiceError("The model reply repeats the same word")
        return answer
