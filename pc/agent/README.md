# Task agent

Run one local LLM-backed planner through the laptop service. Convert user requests into a constrained plan over named skills, validate every field, ask for clarification on ambiguity, and verify task completion from fresh observations. Never send raw PWM or bypass firmware safety.

## Egyptian Arabic Q&A

From the repository root, run the smoke check with Python 3.10 or later.

    python pc/agent/demo_smoke.py

The smoke check uses an injected fake and a temporary loopback server. It verifies the fact card, output length, fallback for injected errors, and fallback when the local service accepts the request but delays its reply. It also replays every example in `fixtures/qa_examples.json`, so the same captions are checked on every laptop.

Run the repeatable unit tests the same way. They need no model download, internet or hardware.

    python -m unittest discover -s pc/agent -v

### Offline answers

The offline fact card covers the build status, what the simulator demonstrates, what a fallback caption means, and which features this release can show. The three rehearsal topics use complete questions and common variants. Matching ignores diacritics and hamza, ya and ta-marbuta spellings. Questions outside the recognized prompts and build-status terms get the unconfirmed-information caption instead of a guess. The facts come from the [demo README](../demo/README.md) and the [software demo walkthrough](../../docs/software-demo/README.md); keep them in step when those pages change.

`reply(question, context=None)` always returns `backend`, `text` and `latency_ms`, with `text` capped at 280 characters. `backend` is `fake` for an injected backend, `ollama` for a real local reply, and `fallback` when the backend raises, times out, returns an HTTP error, or returns blank text. A reply is text only. It never carries a robot command.

`fixtures/qa_examples.json` holds the known and unknown questions, their exact offline captions, and the failure modes. `qa_harness.py` provides the loopback Ollama-compatible stub and the misbehaving fakes shared by the unit tests and the smoke check.

To verify your installed model, start Ollama and run the same command with `--live`. The default tag is `qwen3:4b`. Set `OLLAMA_MODEL`, `OLLAMA_URL`, or `OLLAMA_TIMEOUT_SEC` to match your laptop. Live mode requires successful model replies and reports their latency for both questions.
