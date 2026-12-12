"""Model replies are spoken text. Only the controller chooses OLED commands."""

import getpass
from http.client import HTTPException
import json
import os
import sys
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import warnings

from pc.agent.chat import MAX_REPLY_CHARS, offline_fallback

OLLAMA_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
INSTRUCTIONS = (
    "Answer as the ECU student robot in short, natural Egyptian Arabic, at most two sentences. "
    "Do not claim to move or see anything. The wheel motors are disconnected. "
    "You can converse, show animated eyes, and use the head microphone."
)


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


def _caption(text: str) -> str:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty or invalid reply")
    return " ".join(text.split())[:MAX_REPLY_CHARS]


def get_answer(
    question: str, history: list[dict], cloud: tuple[str, str] | None, model: str | None
) -> tuple[str, str]:
    turns = history[-6:] + [{"role": "user", "content": question}]
    errors = (OSError, HTTPException, ValueError, KeyError, TypeError)

    if cloud:
        cloud_model, key = cloud
        try:
            response = post_json(
                "https://api.openai.com/v1/responses",
                {
                    "model": cloud_model,
                    "instructions": INSTRUCTIONS,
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
            return "OpenAI", _caption(text)
        except errors as error:
            print("Cloud unavailable. Trying Ollama.", type(error).__name__)

    if model:
        try:
            response = post_json(
                "http://127.0.0.1:11434/api/chat",
                {
                    "model": model,
                    "stream": False,
                    "keep_alive": "20m",
                    "messages": [{"role": "system", "content": INSTRUCTIONS}] + turns,
                    "options": {"num_predict": 120, "temperature": 0.4},
                },
                timeout=45,
            )
            return "Ollama", _caption(response["message"]["content"])
        except errors as error:
            print("Local model unavailable.", type(error).__name__)

    return "Offline fact card", offline_fallback(question)
