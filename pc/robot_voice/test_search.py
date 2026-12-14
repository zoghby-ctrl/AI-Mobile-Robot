"""Offline guarantees that also run without the model files."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from pc.robot_voice import __main__ as app, answers, search
from pc.robot_voice.knowledge import AR_UNKNOWN, CLARIFY, FACTS, UNKNOWN


class ProjectTests(unittest.TestCase):
    def test_sources_exist_and_prompts_are_reachable(self):
        root = Path(__file__).resolve().parents[2]
        for fact in FACTS.values():
            self.assertTrue((root / fact.source).is_file(), fact.source)
            for question in fact.prompts:
                self.assertEqual(
                    search.answer(question), (fact.source, fact.answer), question
                )

    def test_default_fails_closed_without_model(self):
        with (
            patch.object(search, "Index", side_effect=OSError("missing")),
            patch.object(answers, "post_json") as request,
            patch(
                "builtins.input",
                side_effect=["7", "Who projects the weather?", "/quit"],
            ),
            redirect_stdout(StringIO()) as output,
        ):
            app.main(["--text-only"])
        request.assert_not_called()
        self.assertIn(FACTS["answers"].answer, output.getvalue())
        self.assertIn(UNKNOWN, output.getvalue())

    def test_inference_error_or_tie(self):
        index = Mock()
        index.scores.side_effect = [RuntimeError(), {"offline": 0.78, "mic": 0.77}]
        self.assertEqual(search.answer("Something new", index)[1], UNKNOWN)
        self.assertEqual(search.answer("Something new", index)[1], CLARIFY)

    def test_declines_unsupported_claims_before_search(self):
        index = Mock()
        for q in (
            "Invent a battery voltage",
            "Who funded the project?",
            "What is the camera frame rate?",
            "How much is the robot?",
        ):
            self.assertEqual(search.answer(q, index)[1], UNKNOWN)
        self.assertEqual(search.answer("سعر الروبوت كام؟", index)[1], AR_UNKNOWN)
        index.scores.assert_not_called()

    def test_default_never_falls_back_to_chat(self):
        with (
            patch.object(search, "Index") as model,
            patch.object(app, "get_answer") as chat,
            patch("builtins.input", side_effect=["What is this thing?", "/quit"]),
            redirect_stdout(StringIO()) as output,
        ):
            model.return_value.scores.return_value = {"camera": 0.02, "mic": 0.13}
            app.main(["--text-only"])
        chat.assert_not_called()
        self.assertIn(UNKNOWN, output.getvalue())
