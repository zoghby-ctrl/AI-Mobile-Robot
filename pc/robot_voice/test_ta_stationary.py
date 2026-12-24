from contextlib import ExitStack, redirect_stdout
from io import StringIO
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from pc.robot_voice import ta_stationary as demo


class StationaryTest(TestCase):
    def test_only_display_codes_reach_the_uno(self):
        port = Mock()
        show = demo.cues(port)
        for code in (b"HEAD", b"GO BACKWARD", b"L\nARM WHEELS", b""):
            with self.assertRaises(ValueError):
                show(code)
        port.write.assert_not_called()

    def test_motion_text_never_becomes_a_command(self):
        chat = Mock()
        chat.answer.return_value = 'backward'
        port = Mock()
        with patch("builtins.input", side_effect=["usb", "backward", "quit"]), \
             patch.object(demo.autonomy,"_say"), redirect_stdout(StringIO()):
            demo.run(chat, demo.cues(port))
        self.assertEqual([a.args[0] for a in port.write.call_args_list],
                         [b"I", b"T", b"I", b"T", b"I", b"I"])

    def test_esp_is_never_opened(self):
        device=SimpleNamespace(vid=0x10c4,pid=0xea60,serial_number="0001",device="COM9")
        with ExitStack() as stack, patch("serial.tools.list_ports.comports",return_value=[device]), \
             patch("serial.Serial") as serial, patch("pc.robot_voice.local_face.window"), \
             redirect_stdout(StringIO()):
            demo.open_face(stack)
            serial.assert_not_called()
