"""Replay synthetic echoes, transcripts and USB replies without hardware."""
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from pc.robot_voice import autonomy, navigation, servo_only as usb
from pc.robot_voice.test_robot_usb import idle


class GreetingTest(unittest.TestCase):
    def test_new_visitor_still_there_after_cooldown(self):
        p = autonomy.Presence()
        values = [40] * 3 + [135] * 3 + [30] * 17
        self.assertEqual([i for i, cm in enumerate(values) if p.update(cm, i)], [2, 17])

    def test_early_visitor_who_leaves_is_not_greeted_late(self):
        p = autonomy.Presence()
        values = [40] * 3 + [135] * 3 + [30] * 7 + [None] * 10
        self.assertEqual([i for i, cm in enumerate(values) if p.update(cm, i)], [2])

    def test_missing_echo_reports_one_diagnostic_and_recovers(self):
        port, face = Mock(), Mock()
        face.closed.return_value = False
        port.sonar35 = True
        port.read_until.side_effect = [
            idle().replace(b"\n", b" sonar=14/35\n"),
            b"SONAR G14=010 G35=no-rise\n",
        ]
        chat = SimpleNamespace(history=[], audio=False)
        keyboard = Mock()
        keyboard.kbhit.side_effect = [False] * 33 + [True]
        keyboard.getwch.return_value = "\x1b"
        with patch.dict("sys.modules", {"msvcrt":keyboard}), patch.object(autonomy.time, "sleep"), \
                patch.object(autonomy, "face_link", return_value=face), \
                patch.object(autonomy, "measure", side_effect=[None]*30 + [45]*3), \
                patch.object(autonomy, "_talk", return_value=True) as talk, redirect_stdout(StringIO()) as out:
            autonomy.run(port, chat, use_face=True, talk=True, require_uno=True)
        self.assertEqual([w.args[0] for w in port.write.call_args_list], [b"!", b"?", b"SONAR\n", b"!"])
        self.assertIn("No pulse reached G35", out.getvalue())
        self.assertIn("Automatic greeting at 45.0 cm", out.getvalue())
        talk.assert_called_once()

    def test_manual_test_greets_once_then_keeps_waiting_without_echo(self):
        chat, port = SimpleNamespace(history=[], audio=True), Mock()
        with patch.object(autonomy.time, "sleep"), redirect_stdout(StringIO()), \
                patch.object(autonomy, "measure", return_value=None) as sonar, \
                patch.object(autonomy, "_talk", return_value=True) as talk, \
                patch.object(autonomy, "_say") as say:
            autonomy.run(port, chat, talk=True, test_greeting=True, canceled=lambda: sonar.call_count >= 25)
        self.assertEqual(sonar.call_count, 25)
        say.assert_called_once()
        talk.assert_called_once()
        self.assertTrue(all(w.args[0] == b"!" for w in port.write.call_args_list))

    def test_eye_cues_follow_capture_and_synthesis(self):
        from pc.robot_voice import ta_demo as ta
        events = []
        def capture(canceled, on_open):
            events.append("stream open")
            on_open()
            return b"sample"
        def transcribe(*args, **kwargs):
            events.append("transcribe")
            return [SimpleNamespace(text="hello")], None
        sound = Mock()
        sound.PlaySound.side_effect = lambda *args: events.append("play")
        sound.SND_MEMORY = sound.SND_NODEFAULT = 0
        with patch("pc.robot_voice.direct.laptop_clip", side_effect=capture), \
                patch("pc.robot_voice.direct.recognizer", return_value=SimpleNamespace(transcribe=transcribe)), \
                patch("pc.robot_voice.speech.synthesize_wav", side_effect=lambda t: events.append("synthesize") or b"wav"), \
                patch.dict("sys.modules", {"winsound":sound}):
            self.assertEqual(ta.listen(show=events.append), "hello")
            ta.speak("welcome", show=events.append)
        self.assertEqual(events, ["stream open", b"L", b"T", "transcribe", "synthesize", b"S", "play"])

    def test_open_space_rearms_but_short_dropout_does_not(self):
        p = autonomy.Presence()
        values = [(0, 20), (1, 30), (2, 40), (3, None), (4, None),
                  (18, 30), (19, 30), (20, 30), (21, None), (26, None),
                  (27, 50), (28, 60), (29, 50)]
        self.assertEqual([t for t, cm in values if p.update(cm, t)], [2, 29])

    def test_hysteresis_and_cooldown(self):
        p = autonomy.Presence()
        values = [70, 55, None, 80, 80, 80, 50, None, None, None, 70, 70, 70,
                  120, 120, 120, 70, 70, 70, 121, 130, 120, 40, 40, 40]
        triggers = [i for i, cm in enumerate(values) if p.update(cm, i)]
        self.assertEqual(triggers, [5, 24])

    def test_auto_talk_cannot_issue_commands(self):
        chat = SimpleNamespace(history=["operator"], audio=True, answer=Mock(return_value="GO STEP"))
        port, face = Mock(), Mock()
        face.closed.return_value = False
        values = iter([45, 60, 55])
        def read(_):
            if next(values) == 55:
                chat.finished = True
            return 45
        chat.finished = False
        questions = iter(("forward", "stop."))
        def heard(cancel, show):
            show(b"L")
            show(b"T")
            return next(questions)
        with patch.object(autonomy, "measure", side_effect=read), \
                patch.object(autonomy, "face_link", return_value=face), \
                patch.object(autonomy.time, "sleep"), patch.object(usb, "gesture") as command, \
                patch("pc.robot_voice.ta_demo.listen", side_effect=heard), \
                patch("pc.robot_voice.ta_demo.speak", side_effect=lambda text,show: show(b"S")) as speaker, \
                redirect_stdout(StringIO()):
            # End on the next outer-loop check after both transcripts were consumed.
            finished = lambda: chat.finished and speaker.call_count == 2 and face.write.call_args.args == (b"I",)
            autonomy.run(port, chat, use_face=True, talk=True, canceled=finished)
        command.assert_not_called()
        chat.answer.assert_called_once_with("forward")
        self.assertEqual(chat.history, ["operator"])
        self.assertEqual([w.args[0] for w in port.write.call_args_list], [b"!", b"!"])
        codes = [w.args[0] for w in face.write.call_args_list]
        self.assertEqual(codes[:5], [b"I", b"S", b"L", b"T", b"S"])
        self.assertEqual(codes[-1], b"I")

    def test_no_echo_no_greeting(self):
        port, chat = Mock(), Mock()
        with patch.object(autonomy, "measure", return_value=None) as sonar, \
                patch.object(autonomy.time, "sleep"), redirect_stdout(StringIO()), \
                patch("pc.robot_voice.ta_demo.speak") as speaker:
            autonomy.run(port, chat, canceled=lambda: sonar.call_count >= 20)
        self.assertEqual(sonar.call_count, 20)
        speaker.assert_not_called()
        self.assertTrue(all(w.args[0] == b"!" for w in port.write.call_args_list))

    def test_mic_stops_after_silence(self):
        chat = Mock()
        with patch("pc.robot_voice.ta_demo.listen", return_value="") as listen, redirect_stdout(StringIO()):
            autonomy._talk(chat, Mock(), lambda: False)
        self.assertEqual(listen.call_count, 3)
        chat.answer.assert_not_called()


class PlanningTest(unittest.TestCase):
    def test_rejects_unsafe_readings(self):
        for cm in ([], [None]*3, [100, 103, 0], [55, 55, 55], [111,124,111],
                   [99, 100, 101], [405]*3, [float("nan")]*3):
            self.assertIsNone(navigation.Planner().next_action(cm)[0])
        p = navigation.Planner()
        self.assertEqual([p.next_action([90]*3)[0] for _ in range(3)], ["PIVOT", "PIVOT", None])
        self.assertEqual([p.next_action([112]*3)[0] for _ in range(4)], ["STEP"]*3+[None])

    def run_trial(self, readings, *, preview=False, token="ROAM", refuse=False, key=False):
        port = Mock()
        port.rd6 = True
        port.sonar35 = True
        port._usb_boot = "12345678"
        clock = [0.]
        def sleep(n):
            clock[0] += n
        def counters(_):
            return (0, 0, 0, sum(c.args[0].startswith(b"GO ") for c in port.write.call_args_list), 100)
        def response(_, prefix, *args):
            action = port.write.call_args.args[0].decode().split()[1]
            if refuse:
                raise RuntimeError("DENIED")
            return {"TOKEN ":f"TOKEN {action} ABCD1234", "PULSE ":f"PULSE {action} 100",
                    "DONE ":f"DONE {action} stopped"}[prefix]
        with patch.object(navigation.sys, "stdin") as keyboard, patch("builtins.input", return_value=token), \
                patch.object(navigation, "key_pressed", return_value=key), \
                patch.object(navigation.time, "monotonic", side_effect=lambda:clock[0]), \
                patch.object(navigation.time, "sleep", side_effect=sleep), \
                patch.object(navigation, "measure", side_effect=readings), \
                patch.object(usb, "read_reply", side_effect=response), \
                patch.object(usb, "status", side_effect=counters), redirect_stdout(StringIO()):
            keyboard.isatty.return_value = True
            if refuse:
                with self.assertRaises(RuntimeError):
                    navigation.run(port, preview=preview)
            else:
                navigation.run(port, preview=preview)
        packets = [c.args[0] for c in port.write.call_args_list]
        self.assertEqual(packets[-1], b"!")
        return [w for w in packets if w != b"!"]

    def test_preview_and_stops_never_arm(self):
        self.assertEqual(self.run_trial([150]*15,preview=True), [])
        self.assertEqual(self.run_trial([],token="READY"), [])
        self.assertEqual(self.run_trial([40]), [])
        self.assertEqual(self.run_trial([160,None]), [])
        self.assertEqual(self.run_trial([],key=True), [])
        self.assertEqual(self.run_trial([110]*3,refuse=True), [b"PREP STEP\n"])

    def test_limited_trial_and_abort_on_dropout(self):
        frames = self.run_trial([120]*3+[70]*3+[160]*9)
        self.assertEqual(len(frames), 10)
        self.assertEqual(frames[3], b"GO PIVOT ABCD1234\n")
        self.assertEqual(len(self.run_trial([130]*3+[None])), 2)

    def test_boot_change_when_uptime_looks_normal(self):
        port = Mock()
        port.read_until.side_effect = [idle().rstrip()+b" boot=1234ABCD\n",
                                       idle().rstrip()+b" boot=DEADBEEF\n"]
        usb.status(port)
        with self.assertRaises(RuntimeError):
            usb.status(port)
