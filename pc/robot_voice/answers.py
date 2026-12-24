"""Model replies are spoken text. Only the controller chooses OLED commands."""

import getpass
from http.client import HTTPException
import json
import os
import sys
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import warnings

from pc.agent.chat import MAX_REPLY_CHARS, offline_fallback
from .identity import PERSONA, introduction
from .speech import language
from .presentation import lookup

OLLAMA_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
RD4_INSTRUCTIONS = PERSONA + (
    "Give at most two short "
    "spoken sentences. The main ESP32 handles the OLED eyes, microphone, ultrasonic sensor, "
    "head pan and two shoulders. The camera lens is decorative. The laptop runs Whisper, "
    "Qwen and plays the sound locally, connected by USB data cable or the ESP32's private "
    "Wi-Fi hotspot. No internet is needed. Dedicated commands like 'wave' and 'look left' "
    "request short gestures. Wheel tests require manual confirmation. Your replies cannot "
    "control hardware. Never claim to see, move or verify a physical result. Do not invent "
    "specifications or measurements."
)
INSTRUCTIONS = (
    "You are the ECU student robot at Egyptian Chinese University. "
    "Never invent a name, job, or project details. Keep answers to two short spoken sentences. "
    "You can chat, show animated eyes and use a head microphone. "
    "The laptop simulator demonstrates waving, smiling and stopping. "
    "The wheel motors are disconnected. Never claim to move or see. "
    "This stationary build uses one ESP32-WROOM for the OLED, digital microphone, "
    "range sensor and four manual servo checks. The laptop handles AI and sound. "
    "Use a friendly, calm tone. No sarcasm, emoji, markup or stage directions. "
    "If asked for undocumented specifications or test results, say they are unverified."
)


def fact_card(question: str) -> str:
    if intro := introduction(question):
        return intro
    if language(question) == "ar":
        return offline_fallback(question)
    key = " ".join(question.casefold().split()).rstrip("?.!")
    cards = {
        "what can the robot do": (
            "I can answer questions and show expressions. "
            "The laptop simulator can wave, smile and stop."
        ),
        "what does the simulator demonstrate": (
            "The simulator can wave, smile and stop. If the heartbeat drops, "
            "the simulated wheels stop after about a second."
        ),
        "what does a fallback caption mean": (
            "The local model didn’t respond in time or returned no usable answer. "
            "You’re seeing a prepared reply from the team."
        ),
        "which features can this release show": (
            "We can demonstrate waving, smiling, stopping, clarification, "
            "offline answers and connection loss in the simulator."
        ),
    }
    if "hardware" in key or "simulation" in key:
        return "The team is assembling and testing the parts. This demo runs on a laptop."
    return cards.get(key, "I don’t have a verified answer for that yet.")


def cloud_credentials() -> tuple[str, str] | None:
    """Called only when the operator explicitly selected --cloud."""
    model = os.getenv("ROBOT_CLOUD_MODEL", "").strip()
    if not model:
        raise RuntimeError("Set ROBOT_CLOUD_MODEL to an available Responses API model.")
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        if not sys.stdin.isatty():
            raise RuntimeError("Use an interactive terminal for the hidden API key prompt.")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                key = getpass.getpass("OpenAI API key (hidden; Enter for local only): ").strip()
            except getpass.GetPassWarning as error:
                raise RuntimeError("Cannot hide the API key in this terminal.") from error
    return (model, key) if key else None


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def post_json(url: str, payload: dict, timeout: int, api_key: str | None = None) -> dict:
    # Never forward transcripts or authorization headers via proxies or redirects.
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers)
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    with opener.open(request, timeout=timeout) as response:
        data = response.read(1_048_577)
    if len(data) > 1_048_576:
        raise ValueError("Unexpected response size")
    return json.loads(data)


def _caption(text: str, expected: str) -> str:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty or invalid reply")
    if language(text) != expected:
        raise ValueError("Unexpected reply language")
    return " ".join(text.split())[:MAX_REPLY_CHARS]


def model_options() -> dict:
    options = {"num_predict": 100, "temperature": 0.25, "num_ctx": 4096}
    if os.getenv("ECU_VOICE_CPU") == "1":
        options.update(num_gpu=0, num_ctx=768, num_batch=32, num_thread=4, use_mmap=True)
    return options


def get_answer(
    question: str, history: list[dict], cloud: tuple[str, str] | None, model: str | None,
    *, port: int = 11434, timeout: int = 45, rd4: bool = False
) -> tuple[str, str]:
    if rd4 and (intro := introduction(question)):
        return "ARC", intro
    prepared = None if rd4 else lookup(question)
    if prepared and cloud is None:
        return "Offline fact card", prepared
    expected = language(question)
    instructions = (RD4_INSTRUCTIONS if rd4 else INSTRUCTIONS) + (
        " Reply only in colloquial Egyptian Arabic using Arabic script. اتكلم بالمصري ببساطة ومن غير تريقة."
        if expected == "ar" else " Reply only in conversational American English."
    )
    turns = history[-6:] + [{"role": "user", "content": question}]
    errors = (OSError, HTTPException, ValueError, KeyError, TypeError)

    if cloud:
        cloud_model, key = cloud
        try:
            response = post_json(
                "https://api.openai.com/v1/responses",
                {
                    "model": cloud_model,
                    "instructions": instructions,
                    "input": turns,
                    "max_output_tokens": 160,
                    "store": False,
                },
                timeout=20,
                api_key=key,
            )
            text = " ".join(
                content["text"]
                for item in response["output"]
                if isinstance(item, dict) and item.get("type") == "message"
                for content in item.get("content", [])
                if isinstance(content, dict) and content.get("type") == "output_text"
            )
            return "OpenAI", _caption(text, expected)
        except errors as error:
            print("Cloud unavailable. Trying Ollama.", type(error).__name__)

    if model:
        try:
            response = post_json(
                f"http://127.0.0.1:{port}/api/chat",
                {
                    "model": model,
                    "stream": False,
                    "keep_alive": "2m" if os.getenv("ECU_VOICE_CPU") == "1" else "20m",
                    "messages": [{"role": "system", "content": instructions}] + (
                        turns[-3:] if os.getenv("ECU_VOICE_CPU") == "1" else turns
                    ),
                    "options": model_options(),
                    **({"think": False} if model == OLLAMA_MODEL else {}),
                },
                timeout=timeout,
            )
            return "Ollama", _caption(response["message"]["content"], expected)
        except errors as error:
            print("Local model unavailable.", type(error).__name__)

    if rd4:
        return "Offline", ("الموديل المحلي مش متاح. جرب أمر مباشر زي حرك إيدك."
                           if expected == "ar" else
                           "Local chat is unavailable. Direct commands like wave still work.")
    return "Offline fact card", fact_card(question)
