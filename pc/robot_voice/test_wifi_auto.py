"""Stationary greeter tests. No Wi-Fi changes or live audio."""
from contextlib import contextmanager, redirect_stdout
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch
import unittest

from pc.robot_voice import wifi_auto as auto


class GreeterTest(unittest.TestCase):
    def test_network_restored_even_after_error(self):
        old = (b"Home", b"Home profile")
        arc = (auto.SSID.encode(),auto.SSID.encode())
        with patch.object(auto,'network',side_effect=[old,arc]), \
             patch.object(auto,'wifi',return_value=SimpleNamespace(returncode=0)) as cmd, \
             redirect_stdout(StringIO()), self.assertRaises(ValueError):
            with auto.joined():
                raise ValueError("test")
        self.assertEqual([c.args for c in cmd.call_args_list],
                         [("connect","name="+auto.SSID),("connect","name=Home profile")])

    def test_leave_manual_switch_alone(self):
        with patch.object(auto,'network',side_effect=[(b"home",b"home"),(b"other",b"other")]), \
             patch.object(auto,'wifi',return_value=SimpleNamespace(returncode=0)) as cmd, \
             redirect_stdout(StringIO()):
            with auto.joined():
                pass
        self.assertEqual(cmd.call_count,1)

    def test_no_network_changes_while_already_on_arc(self):
        with patch.object(auto,'network',return_value=(auto.SSID.encode(),b"ARC")), \
             patch.object(auto,'wifi') as cmd:
            with auto.joined():
                pass
        cmd.assert_not_called()

    def test_reconnect_reset_and_cooldown(self):
        calls=[]
        chat=SimpleNamespace(history=[])
        @contextmanager
        def connect():
            yield SimpleNamespace(ended=SimpleNamespace(is_set=lambda:False),
                                  show=None,distance=None,explain=None)
        def monitor(*args,detector,**kwargs):
            calls.append(detector)
            if len(calls)==1:
                chat.history.append("first visitor")
                detector.present=True
                detector.streak=2
                raise ConnectionError("dropped")
            self.assertEqual(chat.history,[])
            self.assertTrue(detector.present)
            self.assertEqual(detector.streak,0)
        with patch.object(auto.autonomy,'watch',side_effect=monitor), \
             patch.object(auto,'wait_or_stop',return_value=False), redirect_stdout(StringIO()):
            auto.serve(chat,lambda:False,ready=lambda:True,connect=connect)
        self.assertEqual(len(calls),2)
        self.assertIs(calls[0],calls[1])
