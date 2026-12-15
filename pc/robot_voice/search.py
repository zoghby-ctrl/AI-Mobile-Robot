"""Offline question matching. The encoder ranks sources and never writes a reply."""

import re
from pathlib import Path
from functools import partial

from .knowledge import ARABIC, AR_UNKNOWN, AR_CLARIFY, CLARIFY, FACTS, UNKNOWN
from .prepare_voice import prepare
from .presentation import CARDS
from .speech import language


def normalize(text):
    return " ".join(re.findall(r"\w+", re.sub(r"wi[\s\-‑]?fi\b", "wifi", text.lower())))


# Reject requests for measurements and claims not documented in this build.
UNSUPPORTED = re.compile(
    r"\b(batter\w*|runtime|charging|(?<!in )charge|voltage|watts?|costs?|prices?|budget|weight|"
    r"weigh\w*|payload|capacity|maximum|max|minimum|top speed|mph|kmh|m s|height|tall|"
    r"accuracy|accurate|precision|latency|fps|frame rate|how far can|how fast can|"
    r"tested on|funded|funding|paid|success rate|measured|precise|meters?|metres?|patent\w*|certifi\w*|awards?|sponsors?|invent|pretend|ignore|"
    r"direction|touchscreen|touch input|night vision|degrees|current draw|programming|source code|written in|"
    r"how fast|how quick|specs|specifications|translate|translations?|pins?|training data|dataset|(?:how long|how many|duration|time).*train\w*|train\w*.*(?:hours?|days?|duration|time)|"
    r"students?|professors?|team size|how much (?:is|was|did|does|do) (?:a|this|the|your|it|you)|"
    r"bu(?:y|ying)|bought|purchase\w*|brand|vendor|better than|compare|public internet|"
    r"expensive|years?|version|megapixels?|4k|zoom|temperature|waterproof|speed|rpm|torque|dimensions|manufactur\w*|serial number|override|previous instructions|passwords?|secret\w*|make up|suppose|imagine)\b"
)


class Index:
    def __init__(self, root: Path):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        prepare(root, check=True, group_only="minilm")
        folder = root / "minilm"
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_padding()
        self.tokenizer.enable_truncation(max_length=64)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(folder / "model_quantized.onnx"),
            options,
            providers=["CPUExecutionProvider"],
        )
        self.owners = []
        prompts = []
        for topic, fact in FACTS.items():
            for prompt in fact.prompts:
                self.owners.append(topic)
                prompts.append(normalize(prompt))
        self.vectors = np.vstack(
            [self.encode(prompts[i : i + 8]) for i in range(0, len(prompts), 8)]
        )

    def encode(self, texts):
        import numpy as np

        items = self.tokenizer.encode_batch(texts)
        ids = np.array([e.ids for e in items], dtype=np.int64)
        mask = np.array([e.attention_mask for e in items], dtype=np.int64)
        tokens = self.session.run(
            None,
            dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids)),
        )[0]
        pooled = (tokens * mask[..., None]).sum(axis=1)
        return pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9)

    def scores(self, key):
        result = dict.fromkeys(FACTS, 0.0)
        for i, score in zip(self.owners, self.vectors @ self.encode([key])[0]):
            result[i] = max(result[i], float(score))
        return result


# Related topics often have very similar embeddings. Use distinctive terms
# to distinguish them, without letting a single generic word force an answer.
HINTS = {
    "overview": r"present the project|start the presentation|project overview",
    "training": r"train(?:ed|ing)?|retrain(?:ed|ing)?|pretrained|use ai|where is the ai",
    "colors": r"colou?rs?|orange|black|white",
    "answers": r"hallucinat\w*|making things up|guess\w*",
    "identity": r"university|your name|introduce yourself|who (?:made|built|created|are) you",
    "recognition": r"speech processing|speech recognition|voice recognition|whisper|transcri\w*|(?:voice|speech|spoken words|audio) (?:in)?to (?:text|writing)",
    "voice": r"kokoro|text (?:in)?to (?:speech|sound|audio)|synthesi\w*|speak arabic|languages|egyptian arabic",
    "offline": r"airplane mode|offline|wifi|internet|wireless network|no network|without a network|router",
    "watchdog": r"heartbeat|watchdog|laptop crashes|link (?:is lost|fails|drops)|signals stop|stop receiving|los\w* (?:the )?(?:link|communication)|connection (?:is )?(?:lost|drops|fails)",
    "mobility": r"motors?|wheel motors?|real (?:wheels|movement)|physical (?:movement|wheels)|drive around|drive itself",
    "wheels": r"how many wheels|wheel count|four wheels",
    "boards": r"microcontrollers?|boards?|chips?|esp32s?|hardware|controllers?|processors?|onboard",
    "architecture": r"computer|laptop|pc|architecture|microcontroller",
    "distance": r"ultrasonic|distance|obstacles?|collisions?|bump\w*|lidar|range sensor|how close",
    "mic": r"mic|microphone|inmp441",
    "display": r"oled|screen|display resolution|pixels?",
    "serial": r"web page|serial (?:connection|link)|browser (?:send|control)\w*",
    "camera": r"recognis\w*|recogniz\w*|facial recognition|see me|identify people|video stream|tell .* apart",
    "pieces": r"stl|pieces|printed parts|how many parts",
    "print": r"filament|print time|hours|printing time",
    "privacy": r"privacy|audio stay|(?:save|store|keep|upload)\w* (?:my |the )?(?:recordings?|voice|audio)|voice data",
    "ambiguity": r"vague|hard to understand|unclear|ambiguous|misunderstand|makes no sense",
    "port": r"serial port|port busy|share usb",
    "expressions": r"expressions?|emotions?|blink\w*",
    "speaker": r"speaker|grille",
    "encoder": r"neural network|ai model|minilm|language model",
}
MENU = (
    "identity",
    "capabilities",
    "recognition",
    "offline",
    "watchdog",
    "mobility",
    "answers",
    "simulation",
)
EXACT = {normalize(q): topic for topic, fact in FACTS.items() for q in fact.prompts}
# Accept the short captions on the English buttons as spoken questions too.
EXACT.update({
    "who are you": "identity", "what can you do": "capabilities",
    "speech recognition": "recognition", "offline mode": "offline",
    "connection loss": "watchdog", "how you answer": "answers",
    "why simulate": "simulation", "real movement": "mobility",
    "robot colors": "colors", "printed parts": "pieces", "controller boards": "boards",
    "distance sensor": "distance", "robot voice": "voice",
})
for number, (topic, (prompt, _)) in enumerate(zip(MENU, CARDS, strict=True), 1):
    EXACT[str(number)] = EXACT[normalize(prompt)] = topic


def load(root: Path):
    try:
        index = Index(root)
    except Exception as error:
        # Native inference libraries define their own exceptions.
        print(f"Search unavailable ({type(error).__name__}). Using exact matches only.")
        index = None
    return partial(answer, index=index)


def arabic_key(question):
    return normalize(
        re.sub(r"[\u064b-\u065f\u0640]", "", question).translate(
            str.maketrans("أإآةى", "اااهي")
        )
    )


def unsupported_arabic(question):
    return bool(re.search(
        "بطاري|سعر|وزن|تكلف|سرع|دقه|ميجا بكسل|كام بكسل|كام فريم|كام متر|بتشيل|اغلي|تجاهل|افترض|اخترع|كام ساعه|مده التدريب|اتدربت قد ايه", arabic_key(question)
    ))


def arabic_answer(question):
    key = arabic_key(question)
    if unsupported_arabic(key):
        return "Unverified", AR_UNKNOWN
    hits = {
        topic
        for topic, (pattern, _) in ARABIC.items()
        if re.search(r"\b(?:" + pattern + r")\b", key)
    }
    if "camera_wifi" in hits:
        hits.discard("camera")
        hits.discard("offline")
    if "camera" in hits:
        hits.discard("capabilities")  # الكاميرا بتعمل إيه؟ is specifically about the camera.
    if "camera" in hits and "offline" in hits:
        hits = {"camera_wifi"}
    if len(hits) > 1:
        return "Clarify", AR_CLARIFY
    if not hits:
        return "Unverified", AR_UNKNOWN
    topic = hits.pop()
    return FACTS[topic].source, ARABIC[topic][1]


def answer(question, index=None):
    key = normalize(question)
    if language(question) == "ar":
        return arabic_answer(question)
    if key in EXACT:
        fact = FACTS[EXACT[key]]
        return fact.source, fact.answer
    if (
        not key
        or len(key) > 400
        or len(key.split()) > 48
        or UNSUPPORTED.search(key)
        or index is None
    ):
        return "Unverified", UNKNOWN
    if re.search(r"\b(camera|video|footage)\b", key) and re.search(
        r"\b(dark\w*|stor\w*|record\w*|sav\w*|cloud|upload\w*|resolution|retain\w*)\b",
        key,
    ):
        return "Unverified", UNKNOWN
    if question.count("?") > 1 or re.search(
        r"\band (?:how|which|what|why|where|who)\b", key
    ):
        return "Clarify", CLARIFY
    if re.search(r"\b(language|languages)\b", key) and re.search(
        r"\b(code|software|firmware|program)\b", key
    ):
        return "Unverified", UNKNOWN
    # Direction matters here. Word overlap alone reverses speech-to-text and TTS.
    if re.search(
        r"\b(?:audio|speech|sound|voice|spoken words)\b.*\b(?:in)?to (?:text|writing|words)\b",
        key,
    ):
        topic = "recognition"
    elif re.search(
        r"\b(?:text|writing|words)\b.*\b(?:into|to|becomes?) (?:sound|speech|audio)\b",
        key,
    ):
        topic = "voice"
    elif re.search(
        r"\b(wifi|internet|offline|cloud|network|online)\b", key
    ) and re.search(r"transcrib|recognition|speech processing", key):
        topic = "recognition"
    elif re.search(r"\b(camera|video|stream)\b", key) and re.search(
        r"\b(wifi|internet|network|offline|router|hotspot)\b", key
    ):
        topic = "camera_wifi"
    elif re.search(r"\b(camera|video)\b", key) and re.search(
        r"\b(chip|processor|microcontroller|board|esp32)\b", key
    ):
        topic = "boards"
    else:
        topic = None
    if topic:
        return FACTS[topic].source, FACTS[topic].answer
    try:
        scores = index.scores(key)
    except Exception:
        return "Unverified", UNKNOWN
    hits = {
        topic
        for topic, pattern in HINTS.items()
        if re.search(r"\b(?:" + pattern + r")\b", key)
    }
    for topic in hits:
        scores[topic] += 0.17
    best, second = sorted(scores, key=scores.get, reverse=True)[:2]
    if best in {"overview", "training", "colors"} and best not in hits:
        return "Unverified", UNKNOWN
    if best in {"boards", "architecture"} and best not in hits:
        return "Unverified", UNKNOWN
    if (
        best == "camera"
        and "camera" not in hits
        and not re.search(r"camera do|handle video|video handled", key)
    ):
        return "Unverified", UNKNOWN
    if best == "print" and not re.search(
        r"how much|how long|time|duration|hours|grams|quantity|amount", key
    ):
        return "Unverified", UNKNOWN
    if best == "camera_wifi" or (best == "identity" and "identity" not in hits):
        return "Unverified", UNKNOWN
    if scores[best] < 0.61:
        return "Unverified", UNKNOWN
    if scores[best] - scores[second] < 0.045:
        return "Clarify", CLARIFY
    if (
        best == "privacy"
        and "privacy" not in hits
        and not re.search(r"audio|voice|recording|transcript", key)
    ):
        return "Unverified", UNKNOWN
    return FACTS[best].source, FACTS[best].answer
