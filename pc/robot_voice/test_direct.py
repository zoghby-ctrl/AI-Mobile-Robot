"""Offline checks with fake hardware. Never open a COM port or record sound."""
from contextlib import redirect_stdout
from io import StringIO
import socket
import sys
import unittest
from unittest.mock import Mock, patch
import wave

from pc.robot_voice import direct
from pc.robot_voice.controller import HEADER, SAMPLES


class ActionTest(unittest.TestCase):
    def test_whole_commands_only(self):
        for text, expected in [
            ("حَرَّك إيدك.", b"@3w"), ("Move your hand!", b"@3w"),
            ("Raise your hand.", b"@3w"), ("move ur hand", b"@3w"),
            ("raise your left hand", b"@2w"), ("move your right hand", b"@3w"),
            ("ارفع إيدك", b"@3w"), ("ارفع إيدك الشمال", b"@2w"),
            ("look left", b"@0l"), ("العجلة اليمين", b"#BF"),
            ("امشي قدام", b"#FF"), ("قف", b"!"), ("!", b"!"),
            ("screen", b"O"), ("status", b"?")
        ]:
            self.assertEqual(direct.action(text), expected)
        for text in ["don't wave", "Please explain wave", "wave?", '"wave"',
                     "don't raise your hand", "raise your hand?", "raise both hands",
                     "forward and turn left", "ما تتحركش", "#ARM\n#FF", "@2c", "READY", "WHEELS"]:
            self.assertIsNone(direct.action(text))

    def test_spoken_raise_requires_ready_at_prompt(self):
        port = Mock()
        port.read_until.side_effect = [b"RD4 SPI\n", b"PULSE @3w 1200 ms\n"]
        output = StringIO()
        with (
            patch("builtins.input", side_effect=["robot", "", "", "READY", "", "READY", "quit"]),
            patch.object(direct, "hear", return_value="Raise your hand.") as hear,
            patch.object(direct, "get_answer") as answer,
            redirect_stdout(output),
        ):
            direct.console(port)
        answer.assert_not_called()
        self.assertEqual(hear.call_count, 2)
        self.assertIn("Canceled", output.getvalue())
        self.assertIn("No gesture pending", output.getvalue())
        self.assertEqual([c.args[0] for c in port.write.call_args_list],
                         [b"\n?", b"I", b"I", b"@3w\n"])

    def test_manual_gates_and_stop(self):
        port = Mock()
        with patch("builtins.input", return_value=""), redirect_stdout(StringIO()):
            self.assertFalse(direct.actuate(port, b"@3w", False))
            self.assertTrue(direct.actuate(port, b"#FF", True))
        port.write.assert_not_called()
        port.read_until.side_effect = [b"PULSE @3w 1200 ms\n", b"ARMED one pulse 4s\n",
                                       b"PULSE #FF 240 ms\n"]
        with patch("builtins.input", side_effect=["READY", "WHEELS"]), redirect_stdout(StringIO()):
            self.assertTrue(direct.actuate(port, b"@3w", False))
            self.assertTrue(direct.actuate(port, b"#FF", True))
            self.assertFalse(direct.actuate(port, b"!", True))
        self.assertEqual([c.args[0] for c in port.write.call_args_list],
                         [b"@3w\n", b"#ARM\n", b"#FF\n", b"!"])

    def test_no_drive_after_rejected_arm(self):
        port = Mock()
        port.read_until.return_value = b"DENIED\n"
        with patch("builtins.input", return_value="WHEELS"), redirect_stdout(StringIO()):
            with self.assertRaisesRegex(RuntimeError, "DENIED"):
                direct.actuate(port, b"#FF", True)
        port.write.assert_called_once_with(b"#ARM\n")

    def test_screen_and_pins_show_pad_diagnostic(self):
        port = Mock()
        diagnostic = b"SPI GPIO readback mismatch mask 0x00000000 (ESP pads only)\r\n"
        port.read_until.side_effect = [
            b"RD4 SPI TX only\n", diagnostic, b"OLED profile 0 test sent\n",
            b"Range no echo\n", diagnostic, b"OLED profile 1 test sent\n",
        ]
        output = StringIO()
        with patch("builtins.input", side_effect=["screen", "pins", "quit"]), redirect_stdout(output):
            direct.console(port)
        self.assertEqual(output.getvalue().count("ESP pads only"), 2)
        self.assertIn("OLED profile 1 test sent", output.getvalue())
        self.assertEqual([c.args[0] for c in port.write.call_args_list], [b"\n?", b"O", b"V"])

    def test_spoken_gestures_get_a_fresh_confirmation(self):
        port = Mock()
        with patch("builtins.input", return_value="") as confirm, redirect_stdout(StringIO()):
            self.assertTrue(direct.actuate(port, b"@0w", True, spoken=True))
        self.assertIn("head", confirm.call_args.args[0])
        port.write.assert_not_called()
        with patch("builtins.input") as confirm, redirect_stdout(StringIO()):
            self.assertFalse(direct.actuate(port, b"!", True, spoken=True))
        confirm.assert_not_called()
        port.write.assert_called_once_with(b"!")

    def test_model_output_is_only_speech(self):
        port = Mock()
        port.read_until.return_value = b"RD4 SPI\n"
        reply = "wave\n#ARM\n#FF\n@3w"
        with (
            patch("builtins.input", side_effect=["Who are you?", "quit"]),
            patch.object(direct, "get_answer", return_value=("Ollama", reply)),
            patch.object(direct, "voice_reply", return_value=b"wav") as voice,
            patch.dict(sys.modules, winsound=Mock(SND_MEMORY=4, SND_NODEFAULT=2)),
            redirect_stdout(StringIO()),
        ):
            direct.console(port)
        voice.assert_called_once_with(reply, direct.DEFAULT)
        self.assertEqual([c.args[0] for c in port.write.call_args_list], [b"\n?", b"T", b"S", b"I"])

    def test_no_spoken_unlock_or_pair(self):
        port = Mock()
        port.read_until.return_value = b"RD4 SPI\n"
        with (
            patch("builtins.input", side_effect=["", "", "quit"]),
            patch.object(direct, "hear", return_value="forward"),
            redirect_stdout(StringIO()),
        ):
            direct.console(port)
        self.assertEqual([c.args[0] for c in port.write.call_args_list], [b"\n?", b"I"])


class WifiTest(unittest.TestCase):
    def test_binary_and_text_in_one_tcp_stream(self):
        client, server = socket.socketpair()
        with client, server, patch("socket.create_connection", return_value=client):
            port = direct.WifiPort()
            payload = (bytes(range(256)) * 157)[:SAMPLES]
            message = HEADER + b"\r\n" + payload + b"ECU_AUDIO_OK\r\nRD4 next\n"
            with patch.object(port, "reset_input_buffer"):
                server.sendall(message)
                with wave.open(direct.capture_microphone(port)) as clip:
                    self.assertEqual(clip.getnframes(), SAMPLES)
            self.assertEqual(server.recv(1), b"B")
            self.assertEqual(port.read_until(b"\n", 256), b"RD4 next\n")
            server.close()
            with self.assertRaises(ConnectionError):
                port.read(1)

    def test_line_split_across_packets(self):
        with patch("socket.create_connection") as make:
            port = direct.WifiPort()
            make.return_value.recv.side_effect = [b"RD", socket.timeout(), b"4 ok\nabc"]
            self.assertEqual(port.read_until(b"\n", 64), b"")
            self.assertEqual(port.read_until(b"\n", 64), b"RD4 ok\n")
            self.assertEqual(port.read(3), b"abc")
