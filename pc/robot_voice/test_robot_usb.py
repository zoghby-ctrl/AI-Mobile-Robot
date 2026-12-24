"""Exercise all four directions on a fake serial link only."""
from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import Mock, patch
from pc.robot_voice import servo_only as usb

def idle(n=0):
    return f"RD6 USB state=IDLE drive=locked edges=0,0,0 levels=000 done={n} up=5000\n".encode()

class USBTest(unittest.TestCase):
    def play(self, commands, replies, keyboard=True):
        port = Mock()
        port.read_until.side_effect = [idle(),idle(),*replies]
        with patch.object(usb.time,"sleep"), patch.object(usb.sys,"stdin") as kb, \
                patch("builtins.input",side_effect=commands), redirect_stdout(StringIO()):
            kb.isatty.return_value = keyboard
            usb.console(port)
        return [c.args[0] for c in port.write.call_args_list]

    def test_all_directions(self):
        for command, code in zip(("left","right","forward","backward"),
                                 ("TURNLEFT","TURNRIGHT","FORWARD","BACKWARD")):
            writes=self.play(["wheels","WHEELS",command,"stop",command,"quit"],
                             [idle()]*4+[f"TOKEN {code} 1234ABCD\n".encode(),
                             f"PULSE {code} 240\n".encode(),f"DONE {code} stopped\n".encode(),
                             idle(1),idle(1)])
            self.assertEqual([w for w in writes if w.startswith(b"GO ")],
                             [f"GO {code} 1234ABCD\n".encode()])

    def test_range_does_not_move(self):
        for result in (b"RANGE no valid echo\n", b"RANGE 35.4 cm\n"):
            self.assertEqual(self.play(["distance","quit"],[idle(),result]),
                             [b"!", b"?", b"?", b"?", b"RANGE\n"])

    def test_no_drive_without_confirmation(self):
        for keys in (True, False):
            writes=self.play(["wheels","READY","forward","GO FORWARD 00000000","quit"],[],keys)
            self.assertFalse(any(w.startswith((b"GO",b"PREP")) for w in writes))

    def test_no_mixed_motion(self):
        writes=self.play(["wheels","WHEELS","wave READY","unlock","stop","forward","quit"],[idle()])
        self.assertFalse(any(w.startswith((b"GO",b"PREP")) for w in writes))
