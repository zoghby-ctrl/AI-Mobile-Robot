"""Deterministic offline checks for the Egyptian Arabic Q&A module (issue #47).

Run from the repository root:

    python -m unittest discover -s pc/agent -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chat  # noqa: E402
from chat import MAX_REPLY_CHARS, reply  # noqa: E402
from qa_harness import STUB_PATHS, fake_backend_for, load_examples, ollama_stub  # noqa: E402

EXAMPLES = load_examples()
QUESTIONS = EXAMPLES["questions"]
FAILURES = EXAMPLES["failure_modes"]
ORDINARY = EXAMPLES["ordinary_replies"]
RESULT_KEYS = {"backend", "text", "latency_ms"}
STUB_PAYLOAD_KEYS = {"model", "stream", "messages"}


class OfflineQaTest(unittest.TestCase):
    def assert_shape(self, result):
        self.assertEqual(set(result), RESULT_KEYS, "reply() must keep its three-field shape")
        self.assertIsInstance(result["latency_ms"], float)
        self.assertGreaterEqual(result["latency_ms"], 0)
        self.assertTrue(0 < len(result["text"]) <= MAX_REPLY_CHARS)

    def assert_fallback(self, result, caption):
        self.assert_shape(result)
        self.assertEqual(result["backend"], "fallback")
        self.assertEqual(result["text"], caption)

    def test_fixture_has_every_required_scenario(self):
        ids = {question["id"] for question in QUESTIONS}
        self.assertTrue({"simulator-demonstrates", "fallback-meaning", "release-features"} <= ids)
        self.assertEqual({q["kind"] for q in QUESTIONS}, {"known", "unknown"})
        behaviors = {(mode["via"], mode["behavior"]) for mode in FAILURES}
        self.assertTrue({("fake", "empty"), ("stub", "empty"), ("fake", "timeout"), ("stub", "slow")} <= behaviors)

    def test_offline_captions_are_exact_and_bounded(self):
        for question in QUESTIONS:
            with self.subTest(question=question["id"]):
                caption = chat.offline_fallback(question["question"], question["context"])
                self.assertEqual(caption, question["offline_caption"])
                self.assertTrue(0 < len(caption) <= MAX_REPLY_CHARS)

    def test_new_answers_reuse_the_fact_card_that_the_model_prompt_sees(self):
        for key in ("simulator_demonstrates", "fallback_caption_meaning", "release_features"):
            with self.subTest(fact=key):
                self.assertIn(chat.PROJECT_FACTS[key], chat.SYSTEM_PROMPT)

    def test_matching_ignores_accents_and_spelling_variants(self):
        simulator = chat.PROJECT_FACTS["simulator_demonstrates"]
        for variant in ("المُحاكي بيوضّح إيه", "المحاكى بيوضح ايه", "SIMULATOR بيوضح"):
            with self.subTest(variant=variant):
                self.assertEqual(chat.offline_fallback(variant), simulator)

    def test_unmeasured_questions_can_mention_known_topics(self):
        for prompt in ("المحاكي بيستهلك كام وات؟", "سعر النسخة كام؟", "What is the timeout in seconds?"):
            with self.subTest(prompt=prompt):
                self.assertEqual(chat.offline_fallback(prompt), chat.PROJECT_FACTS["unknown_or_unmeasured"])

    def test_existing_demo_prompt_still_gets_the_hardware_answer(self):
        caption = chat.offline_fallback("اللي شايفينه محاكاة؟")
        self.assertIn(chat.PROJECT_FACTS["hardware_status"], caption)

    def test_known_answer_from_backend_is_text_only(self):
        result = reply(QUESTIONS[0]["question"], fake_backend=fake_backend_for("text", ORDINARY["fake_text"]))
        self.assert_shape(result)
        self.assertEqual((result["backend"], result["text"]), ("fake", ORDINARY["fake_text"]))

    def test_long_backend_answer_is_capped(self):
        result = reply("إيه المشروع؟", fake_backend=fake_backend_for("text", "ده رد تجريبي. " * 100))
        self.assert_shape(result)
        self.assertEqual(len(result["text"]), MAX_REPLY_CHARS)
        self.assertTrue(result["text"].endswith("..."))

    def test_every_failure_returns_the_expected_short_caption(self):
        with ollama_stub(ORDINARY["stub_text"]) as (url, state):
            for question in QUESTIONS:
                for mode in FAILURES:
                    with self.subTest(question=question["id"], failure=mode["id"]):
                        if mode["via"] == "fake":
                            result = reply(
                                question["question"], question["context"],
                                fake_backend=fake_backend_for(mode["behavior"]),
                            )
                        else:
                            result = reply(
                                question["question"], question["context"],
                                ollama_url=url + STUB_PATHS[mode["behavior"]], timeout_sec=0.25,
                            )
                            if mode["behavior"] == "slow":
                                self.assertTrue(state.slow_request_received.wait(1), "request never reached the stub")
                                self.assertGreaterEqual(result["latency_ms"], 200)
                        self.assert_fallback(result, question["offline_caption"])

    def test_stub_answer_is_text_only_and_sends_no_commands(self):
        with ollama_stub(ORDINARY["stub_text"]) as (url, state):
            result = reply(QUESTIONS[1]["question"], ollama_url=url + "/api/chat")
        self.assert_shape(result)
        self.assertEqual((result["backend"], result["text"]), ("ollama", ORDINARY["stub_text"]))
        self.assertEqual(len(state.payloads), 1)
        self.assertEqual(set(state.payloads[0]), STUB_PAYLOAD_KEYS)
        self.assertFalse({"tools", "functions", "command", "action"} & set(state.payloads[0]))
        for fact in chat.PROJECT_FACTS.values():
            self.assertIn(fact, state.payloads[0]["messages"][0]["content"])


if __name__ == "__main__":
    unittest.main()
