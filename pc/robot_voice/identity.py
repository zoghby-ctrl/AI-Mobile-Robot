"""ARC's name is a fact about the robot, independent of the chat model."""
import re


INTRO = "I'm ARC, the ECU robot."
GREETING = f"Hi! {INTRO} What would you like to ask me?"
PERSONA = (
    "You are ARC, the ECU robot built by students at Egyptian Chinese University. "
    "Introduce yourself as ARC, the ECU robot. Your name is spelled A-R-C. "
    "Qwen is your language model and runs locally through Ollama on the laptop. "
    "Mention that software only when asked about your technology. "
    "Do not invent an expansion for ARC. "
)


def introduction(question: str) -> str | None:
    """Match entire requests, leaving questions like 'who are you talking to?' alone."""
    key = re.sub(r"[^\w]+", " ", question.casefold().replace("’", "").replace("'", "")).strip()
    key = re.sub(r"^(?:hello |hey |hi )?(?:(?:arc|ark|robot) )?", "", key)
    key = re.sub(r" (?:please|arc|ark|robot)$", "", key)
    if key in {
        "who are you", "who are u", "who r u", "what are you", "who exactly are you",
        "whats your name", "what is your name", "what s your name", "what are you called",
        "introduce yourself", "can you introduce yourself", "tell me your name",
        "what should i call you", "tell me who you are", "tell me about yourself",
    }:
        return INTRO
    if key in {"how do you spell your name", "spell your name"}:
        return "A, R, C."
    arabic = key.translate(str.maketrans("أإآ", "ااا"))
    if arabic in {"انت مين", "انتا مين", "مين انت", "من انت", "اسمك ايه", "ايه اسمك",
                  "ما اسمك", "عرف نفسك", "عرفني بنفسك", "انت اسمك ايه", "اسمك اية"}:
        return "أنا آرك، روبوت الجامعة المصرية الصينية."
    return None


def spoken_name(text: str) -> str:
    """Keep the written name uppercase while saying Arc and spelling out ECU."""
    return re.sub(r"\bARC\b", "Arc", re.sub(r"\bECU\b", "E C U", text))
