"""No hardware, network access, microphone or speaker in these tests."""
import unittest
from unittest.mock import patch

from pc.robot_voice import answers, identity, ta_demo


class IdentityTest(unittest.TestCase):
    def test_name_without_inference(self):
        chat = ta_demo.Chat()
        with patch.object(ta_demo, "post_json") as model:
            for phrase in ("Who are you?", "What's your name?", "Hey Ark, introduce yourself!",
                           "WHAT’S YOUR NAME?", "ARC, what are you called?"):
                self.assertEqual(chat.answer(phrase), "I'm ARC, the ECU robot.")
            self.assertIn("آرك", chat.answer("إنت مين؟"))
            self.assertIn("آرك", chat.answer("اسمك إيه؟"))
            self.assertEqual(len(chat.history), 6)
            model.assert_not_called()
        self.assertIn(identity.INTRO, identity.GREETING)
        self.assertEqual(identity.spoken_name(identity.INTRO), "I'm Arc, the E C U robot.")
        self.assertEqual(answers.get_answer("Who are you?", [], None, None, rd4=True)[1], identity.INTRO)

    def test_real_questions_reach_model_with_robot_identity(self):
        chat = ta_demo.Chat()
        chat.answer("Who are you?")
        with patch.object(ta_demo, "post_json", return_value={"message":{"content":"A visitor."}}) as post:
            self.assertEqual(chat.answer("Who are you talking to?"), "A visitor.")
            messages = post.call_args.args[1]["messages"]
            self.assertIn("ARC, the ECU robot", messages[0]["content"])
            self.assertEqual(messages[-2]["content"], identity.INTRO)
        self.assertIsNone(identity.introduction("What AI model are you using?"))
        self.assertIsNone(identity.introduction("What is your name in Python code?"))
