"""Use prepared bilingual answers and optionally the team’s local chat backend."""

import time

from pc.agent import chat
from pc.robot_voice import answers, search
from pc.robot_voice.knowledge import ARABIC, FACTS
from pc.robot_voice.speech import language
from pc.intent.parser import normalize_egyptian_arabic

from .localhost import LocalServiceError, request_json


def offline_answer(question, context, lookup=search.answer):
    phrase = normalize_egyptian_arabic(question)
    if phrase == "المحاكي بيوضح ايه":
        return chat.offline_fallback(question, context)
    source, caption = lookup(question)
    if source == "Unverified" and language(question) == "ar":
        return chat.offline_fallback(question, context)
    return caption


class Chat:
    def __init__(self, model=None, port=11434, *, lookup=search.answer):
        self.lookup = lookup
        self.model = model
        self.port = port
        self.state = "warming" if model else "offline"

    def warmup(self):
        try:
            status, result = request_json(
                self.port, "/api/chat",
                {"model": self.model, "messages": [], "keep_alive": "20m", "stream": False,
                 "options": answers.model_options()},
                timeout=45.0,
            )
            ready = status == 200 and result.get("done") is True
        except LocalServiceError:
            ready = False
        if self.state == "warming":
            self.state = "ready" if ready else "unavailable"

    def reply(self, question, *, simulate_timeout=False, history=()):
        context = {"recent_conversation": history} if history else None
        start = time.perf_counter()
        # Keep verified project prompts deterministic in both modes. Only send
        # open questions to the laptop model, never a simulator or serial command.
        backend = "fake"
        source, text = search.answer(question)
        if simulate_timeout:
            backend = "fallback"
            text = offline_answer(question, context, self.lookup)
            trace = "Displayed the offline caption after a simulated timeout"
        elif not self.model:
            text = offline_answer(question, context, self.lookup)
            trace = "Matched against the project’s prepared answers"
        elif source != "Unverified" or search.UNSUPPORTED.search(search.normalize(question)) or (
            language(question) == "ar" and search.unsupported_arabic(question)
        ):
            backend = "prepared"
            trace = "Used the reviewed project answer on this laptop"
        else:
            label, text = answers.get_answer(question, list(history), None, self.model,
                                             port=self.port, timeout=15)
            if label == "Ollama":
                backend = "ollama"
                self.state = "ready"
                trace = f"Answered locally by {self.model}"
            else:
                backend = "fallback"
                self.state = "unavailable"
                text = offline_answer(question, context, self.lookup)
                trace = "Displayed an offline answer after the local model failed to reply"
        result = dict(backend=backend, text=text, latency_ms=round((time.perf_counter() - start)*1000, 1))
        if backend == "ollama":
            result["model"] = self.model
        if result["text"] in (FACTS["camera"].answer, ARABIC["camera"][1]):
            result["topic"] = "camera"
        return {**result, "trace": ["Selected conversation", trace]}
