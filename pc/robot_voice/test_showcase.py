"""No ports needed. Check the two device roles and the manual motion gate."""
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch

from pc.robot_voice import showcase


class ShowcaseTest(unittest.TestCase):
    def play(self, robot, face, *lines):
        with patch("builtins.input", side_effect=lines), redirect_stdout(StringIO()):
            showcase.console(robot, face)

    def writes(self, port):
        return [call.args[0] for call in port.write.call_args_list]

    def test_display_only(self):
        face = Mock()
        self.play(None, face, "screen", "eyes", "wave", "READY", "stop", "quit")
        self.assertEqual(self.writes(face), [b"A", b"O", b"A", b"I"])

    def test_no_wheels_raw_packets_or_quick_moves(self):
        robot = Mock()
        self.play(robot, None, "forward", "WHEELS", "@3w", "#ARM", "quick right", "quit")
        robot.write.assert_not_called()

    def test_one_gesture_at_a_time(self):
        robot, face = Mock(), Mock()
        ready = b"RD4 SPI TX only | servo=ready drive=locked | reset=1\r\n"
        robot.read_until.side_effect = [ready, b"PULSE @3w 1200 ms\n", b"Range no echo\n",
                                        b"DONE pulses off\n", ready]
        self.play(robot, face, "raise your hand", "READY", "head", "", "quit")
        self.assertEqual(self.writes(robot), [b"?", b"@3w\n", b"!", b"?", b"!"])
        self.assertEqual(self.writes(face), [b"A", b"S", b"I", b"I"])

    def test_servo_fault_stops(self):
        robot = Mock()
        robot.read_until.return_value = b"RD4 SPI | servo=fault drive=locked\n"
        with self.assertRaises(RuntimeError):
            self.play(robot, None, "wave", "READY", "quit")
        self.assertEqual(self.writes(robot), [b"?", b"!"])

    def test_duplicate_board_is_ambiguous(self):
        board = SimpleNamespace(device="COM1", vid=0x2341, pid=0x43)
        with self.assertRaises(RuntimeError):
            showcase.find_device([board, board], 0x2341, 0x43)

    def test_rd5_bypasses_uno_and_stops_on_exit(self):
        ports = Mock()
        ports.comports.return_value = [
            SimpleNamespace(device="COM8", vid=0x2341, pid=0x0043),
            SimpleNamespace(device="COM9", vid=0x10C4, pid=0xEA60),
        ]
        serial = MagicMock()
        port = serial.Serial.return_value
        port.read_until.return_value = b"RD5 USB state=IDLE drive=disabled\n"
        with patch.dict("sys.modules", {"serial": serial,
                                        "serial.tools": SimpleNamespace(list_ports=ports)}), \
                patch.object(showcase.time, "sleep"), redirect_stdout(StringIO()), \
                patch.object(showcase.servo_only, "console") as console:
            showcase.main()
        serial.Serial.assert_called_once()
        self.assertEqual(port.port, "COM9")
        console.assert_called_once_with(port)
        self.assertEqual(self.writes(port), [b"?", b"!"])
