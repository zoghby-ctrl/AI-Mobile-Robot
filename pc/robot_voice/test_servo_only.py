"""RD5 console tests. No hardware or serial module required."""
from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import Mock, patch

from pc.robot_voice import servo_only as rd


def idle(edges="0,0,0", done=0, up=1000):
    return (f"RD5 USB state=IDLE drive=disabled edges={edges} levels=000 "
            f"done={done} up={up}\r\n").encode()


class ServoOnlyTest(unittest.TestCase):
    def setUp(self):
        self.port = Mock()
        self.log = StringIO()
        keyboard = patch.object(rd.sys, "stdin")
        keyboard.start().isatty.return_value = True
        self.addCleanup(keyboard.stop)

    def writes(self):
        return [call.args[0] for call in self.port.write.call_args_list]

    def run_console(self, commands, *replies):
        self.port.read_until.side_effect = [idle(), idle(up=2000), *replies]
        with patch.object(rd.time, "sleep"), redirect_stdout(self.log), \
                patch("builtins.input", side_effect=commands):
            rd.console(self.port)

    def test_cancel_and_non_commands(self):
        self.run_console(["READY", "forward", "@3w", "PREP HEAD", "GO HEAD ABCDEF12",
                          "head", "", "wave", "ready", "stop", "quit"], idle(), idle())
        self.assertEqual(self.writes(), [b"!", b"?", b"?", b"?", b"!", b"?", b"!", b"!"])

    def test_one_confirmed_gesture(self):
        for name, joint, counters in (("move your head", "HEAD", "60,0,0"),
                                      ("left arm", "LEFT", "0,60,0"),
                                      ("move your hand", "WAVE", "0,0,60")):
            with self.subTest(joint=joint):
                self.port.reset_mock()
                self.run_console([name, "READY", "READY", "quit"], idle(), idle(),
                                 b"TOK", f"EN {joint} 1234ABCD\r\n".encode(),
                                 f"PULSE {joint} 1200\n".encode(),
                                 f"DONE {joint} edges=60 low=1\n".encode(),
                                 idle(counters, 1, 2500))
                self.assertEqual(self.writes(), [b"!", b"?", b"?", b"?", b"?",
                                                 f"PREP {joint}\n".encode(),
                                                 f"GO {joint} 1234ABCD\n".encode(), b"?", b"!"])

    def test_single_line_keyboard_commands(self):
        with patch.object(rd.sys, "stdin") as keyboard, patch.object(rd, "gesture") as gesture:
            keyboard.isatty.return_value = True
            self.run_console(["do not wave READY", "all READY", "head ready", "head READY",
                              "wave READY", "left arm READY", "quit"])
            self.assertEqual([(c.args[1], c.kwargs) for c in gesture.call_args_list],
                             [(name, {"confirmed": True}) for name in ("HEAD", "WAVE", "LEFT")])
            keyboard.isatty.return_value = False
            gesture.reset_mock()
            self.run_console(["head READY", "wave", "READY", "quit"])
            gesture.assert_not_called()

    def test_unlock_session_and_stop(self):
        with patch.object(rd, "gesture") as move:
            self.run_console(["unlock", "READY", "head", "wave", "stop", "wave", "quit"],
                             *[idle(up=2100)]*5)
            self.assertEqual([(c.args[1], c.kwargs["confirmed"]) for c in move.call_args_list],
                             [("HEAD", True), ("WAVE", True), ("WAVE", False)])

    def test_reset_cancels_unlock(self):
        with patch.object(rd, "gesture") as move, self.assertRaises(RuntimeError):
            self.run_console(["unlock", "READY", "wave"], idle(up=9000), idle(up=100))
        move.assert_not_called()

    def test_ai_speech_never_becomes_motion(self):
        from pc.robot_voice import ta_demo
        chat = ta_demo.Chat()
        with patch.object(ta_demo, "listen", return_value="wave"), \
                patch.object(chat, "answer", return_value="head READY") as answer, \
                patch.object(ta_demo, "speak") as speaker, patch.object(rd, "gesture") as move, \
                patch.object(rd.time, "sleep"), redirect_stdout(self.log), \
                patch("builtins.input", side_effect=["unlock", "READY", "mic", "quit"]):
            self.port.read_until.side_effect = [idle(), idle(), idle()]
            rd.console(self.port, chat)
        answer.assert_called_once_with("wave")
        speaker.assert_called_once_with("head READY")
        move.assert_not_called()

    def test_preflight_blocks_motion(self):
        for bad in (idle(up=10), idle("0,1,0"), idle().replace(b"000 done", b"100 done"),
                    idle().replace(b"IDLE", b"FAULT"), b"DENIED unavailable\n"):
            with self.subTest(bad=bad):
                self.port.reset_mock()
                with self.assertRaises(RuntimeError):
                    self.run_console(["head", "READY"], idle(), bad)
                self.assertEqual(self.writes()[-2:], [b"?", b"!"])
                self.assertFalse(any(cmd.startswith(b"PREP") for cmd in self.writes()))

    def test_bad_token_does_not_trigger_retry(self):
        for reply in (b"TOKEN WAVE ABCDEF01\n", b"TOKEN HEAD 1234\n", b"DENIED invalid\n"):
            with self.subTest(reply=reply):
                self.port.reset_mock()
                with self.assertRaises(RuntimeError):
                    self.run_console(["head", "READY"], idle(), idle(), reply)
                self.assertEqual(self.writes()[-2:], [b"PREP HEAD\n", b"!"])

    def test_wrong_joint_counter_or_interrupted_gesture(self):
        for result in (idle("0,60,0", 1, 2500), idle("60,0,1", 1, 2500), InterruptedError()):
            with self.subTest(result=result):
                self.port.reset_mock()
                with self.assertRaises((RuntimeError, InterruptedError)):
                    self.run_console(["head", "READY"], idle(), idle(), b"TOKEN HEAD AB12CD34\n",
                                     b"PULSE HEAD 1200\n", b"DONE HEAD edges=60 low=1\n", result)
                self.assertEqual(self.writes()[-1], b"!")
                self.assertEqual(self.writes().count(b"GO HEAD AB12CD34\n"), 1)
