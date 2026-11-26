# Task agent

Run one local LLM-backed planner through the laptop service. Convert user requests into a constrained plan over named skills, validate every field, ask for clarification on ambiguity, and verify task completion from fresh observations. Never send raw PWM or bypass firmware safety.

## Egyptian Arabic Q&A

From the repository root, run the smoke check with Python 3.10 or later.

    python pc/agent/demo_smoke.py

The smoke check uses an injected fake and a temporary loopback server. It verifies the fact card, output length, fallback for injected errors, and fallback when the local service accepts the request but delays its reply.

To verify your installed model, start Ollama and run the same command with `--live`. The default tag is `qwen3:4b`. Set `OLLAMA_MODEL`, `OLLAMA_URL`, or `OLLAMA_TIMEOUT_SEC` to match your laptop. Live mode requires successful model replies and reports their latency for both questions.
