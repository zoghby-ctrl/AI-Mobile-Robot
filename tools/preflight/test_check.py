import socket
import tempfile
import unittest
from pathlib import Path

from check import REQUIRED, check


class PreflightTests(unittest.TestCase):
    def test_temporary_checkout_and_port_released(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for filename in REQUIRED:
                path = root / filename
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"data")
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                listener.listen()
                port = listener.getsockname()[1]
                self.assertIn("--port", check(root, port))
            self.assertIsNone(check(root, port))
            self.assertIsNone(check(root, port))
            path.unlink()
            self.assertIn(filename, check(root, port))

    def test_invalid_port(self):
        for port in (0, -1, 65536):
            self.assertIn("--port", check(Path.cwd(), port))
