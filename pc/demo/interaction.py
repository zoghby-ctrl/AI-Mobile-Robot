"""Use the team's Egyptian Arabic Q&A backend from the browser rehearsal."""

from pc.agent import chat
from pc.intent.parser import normalize_egyptian_arabic

from .localhost import LocalServiceError, request_json


def _simulate_timeout(**_):
    raise TimeoutError("Rehearsal model timeout")


def offline_answer(question, context):
    phrase = normalize_egyptian_arabic(question)
    if any(topic in phrase for topic in ("واي فاي", "wifi", "الاتصال", "النبض")):
        return "لو الاتصال قطع، المحاكي بيوقف العجل بعد حوالي ثانية. لما يرجع، العجل بيفضل واقف لحد ما ييجي أمر جديد."
    return chat.offline_fallback(question, context)


class Chat:
    def __init__(self, model=None, port=11434):
        self.model = model
        self.port = port
        self.state = "warming" if model else "offline"

    def warmup(self):
        try:
            status, result = request_json(
                self.port, "/api/chat",
                {"model": self.model, "messages": [], "keep_alive": "15m", "stream": False},
                timeout=45.0,
            )
            ready = status == 200 and result.get("done") is True
        except LocalServiceError:
            ready = False
        if self.state == "warming":
            self.state = "ready" if ready else "unavailable"

    def reply(self, question, *, simulate_timeout=False, history=()):
        context = {"recent_conversation": history} if history else None
        fake_backend = None
        if simulate_timeout:
            fake_backend = _simulate_timeout
        elif not self.model:
            fake_backend = offline_answer

        result = chat.reply(
            question, context=context, model=self.model or chat.DEFAULT_MODEL,
            ollama_url=f"http://127.0.0.1:{self.port}/api/chat", fake_backend=fake_backend,
        )
        backend = result["backend"]
        if backend == "ollama" and not any("ء" <= letter <= "ي" for letter in result["text"]):
            result["backend"] = backend = "fallback"
        if backend == "fallback":
            result["text"] = offline_answer(question, context)
        if simulate_timeout:
            trace = "Displayed the offline caption after a simulated timeout"
        elif not self.model:
            trace = "Checked the project's offline notes"
        elif backend == "ollama":
            self.state = "ready"
            trace = "Received a reply from the local model"
        else:
            self.state = "unavailable"
            trace = "Displayed the offline caption when the local model was unavailable"
        return {**result, "trace": ["Selected conversation", trace]}
