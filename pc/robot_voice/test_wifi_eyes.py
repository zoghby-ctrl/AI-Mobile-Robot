"""Exercise the ARC Wi-Fi client on loopback with no hardware or live microphone."""
from contextlib import contextmanager, redirect_stdout
from io import StringIO
import socketserver
from threading import Thread
from types import SimpleNamespace
from unittest.mock import patch
import unittest

from pc.robot_voice import autonomy, wifi_eyes as wifi


@contextmanager
def fake_arc(identity=b"ARC EYES 1"):
    received = []
    readings = iter([b"RANGE no-rise", b"RANGE 300", b"RANGE 360", b"RANGE 380"])
    class Relay(socketserver.StreamRequestHandler):
        def handle(self):
            for packet in self.rfile:
                cmd = packet.strip()
                received.append(cmd)
                if cmd == b"ARC?":
                    reply = identity
                elif cmd == b"RANGE":
                    reply = next(readings)
                elif cmd == b"PING":
                    reply = b"OK"
                elif cmd in (b"FACE I", b"FACE L", b"FACE T", b"FACE S"):
                    reply = cmd
                else:
                    return
                self.wfile.write(reply[:2])
                self.wfile.write(reply[2:] + b"\r\n")
    with socketserver.TCPServer(("127.0.0.1", 0), Relay) as server:
        thread = Thread(target=server.serve_forever, args=(.02,), daemon=True)
        thread.start()
        try:
            yield server.server_address, received
        finally:
            server.shutdown()
            thread.join(timeout=1)


class WirelessEyesTest(unittest.TestCase):
    def test_pair_only_in_private_terminal(self):
        with patch.object(wifi.sys.stdin, "isatty", return_value=False), \
                patch("serial.Serial") as port, self.assertRaises(RuntimeError):
            wifi.pair()
        port.assert_not_called()

    def test_pair_matches_only_the_esp_and_ignores_startup_noise(self):
        esp = SimpleNamespace(device="COM9", vid=0x10C4, pid=0xEA60, serial_number="0001")
        uno = SimpleNamespace(device="COM8", vid=0x2341, pid=0x0043, serial_number="Uno")
        output = StringIO()
        with redirect_stdout(output), patch.object(output, "isatty", return_value=True), \
                patch.object(wifi.sys.stdin, "isatty", return_value=True), \
                patch("serial.tools.list_ports.comports", return_value=[uno,esp]), \
                patch("serial.Serial") as serial, patch.object(wifi.time, "sleep"):
            port = serial.return_value
            port.readline.side_effect = [b"boot message\n",
                b"Private Wi-Fi ARC-Eyes-00ABCD | password ABCDEFGHJKLMNPQRSTUV | 192.168.4.1\r\n"]
            wifi.run("pair")
            self.assertEqual(port.port, "COM9")
            port.write.assert_called_once_with(b"P")
            self.assertIn("ARC-Eyes-00ABCD", output.getvalue())
            self.assertNotIn("boot message", output.getvalue())

    def test_wont_use_other_firmware(self):
        with fake_arc(b"RD6 USB") as (address, seen), self.assertRaises(ConnectionError):
            with wifi.connect(address):
                self.fail("Missing relay identity check")
        self.assertEqual(seen, [b"ARC?"])

    def test_eye_only(self):
        with fake_arc() as (address, seen), wifi.connect(address) as link:
            for state, _ in wifi.DEMO:
                link.show(state)
            with self.assertRaises(ValueError):
                link.show(b"S\nGO FORWARD")
        self.assertEqual(seen, [b"ARC?", b"FACE I", b"FACE L", b"FACE T", b"FACE S", b"FACE I", b"FACE I"])

    def test_sonar_greeting_and_chat(self):
        replies = iter(["move forward", "bye"])
        def hear(cancel, show):
            show(b"L")
            show(b"T")
            return next(replies)
        chat = SimpleNamespace(audio=True, history=[], answer=lambda _: "HEAD")
        with fake_arc() as (address, seen), wifi.connect(address) as link, \
                patch("pc.robot_voice.ta_demo.listen", side_effect=hear), \
                patch("pc.robot_voice.ta_demo.speak", side_effect=lambda _,show: show(b"S")), \
                patch.object(autonomy.time,"sleep"), redirect_stdout(StringIO()):
            def done():
                return len(seen) > 7 and seen[-1] == b"FACE I"
            autonomy.watch(chat, link.show, done, link.distance, link.explain, interactive=False,
                           talk=True, use_face=True, test_greeting=False)
        self.assertEqual(seen[:6], [b"ARC?", b"FACE I"] + [b"RANGE"]*4)
        self.assertEqual(seen[6:12], [b"FACE S", b"FACE L", b"FACE T", b"FACE S", b"FACE L", b"FACE T"])
        self.assertTrue(all(packet == b"FACE I" for packet in seen[12:]))
