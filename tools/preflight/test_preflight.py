"""Exercise both command names from outside a temporary checkout."""
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from check import REQUIRED


class StartupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "demo checkout"
        self.tools = self.root / "tools/preflight"
        self.tools.mkdir(parents=True)
        for name in ("check.py", "preflight.py"):
            shutil.copy(Path(__file__).with_name(name), self.tools)
        for name in REQUIRED:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"pass")

    def invoke(self, script="check.py", *args):
        return subprocess.run(
            [sys.executable, str(self.tools / script), *args],
            cwd=self.root.parent, capture_output=True, text=True, timeout=15,
        )

    def test_partial_web_directory(self):
        asset = self.root / "pc/demo/web/index.html"
        asset.unlink()
        result = self.invoke()
        self.assertEqual(result.returncode, 1)
        self.assertIn("pc/demo/web/index.html", result.stderr)

    def test_broken_entry(self):
        (self.root / "pc/demo/__main__.py").write_text("def broken(:")
        result = self.invoke()
        self.assertEqual(result.returncode, 1)
        self.assertIn("__main__.py", result.stderr)

    def test_busy_then_alternate_from_outside(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = str(listener.getsockname()[1])
            result = self.invoke("preflight.py", "--port", port)
            self.assertEqual(result.returncode, 1)
            self.assertIn(str(self.root), result.stderr)
            alternate = result.stderr.split("Retry with --port ")[1].split(".")[0]
            self.assertNotEqual(port, alternate)
            command = f"-m pc.demo --open --port {alternate}"
            self.assertIn(command, result.stderr)
            ready = self.invoke("check.py", "--port", alternate)
            self.assertEqual(ready.returncode, 0, ready.stderr)
            self.assertIn(command, ready.stdout)
            self.assertFalse((self.tools / "__pycache__").exists())
            self.assertIn(str(self.root), ready.stdout)
