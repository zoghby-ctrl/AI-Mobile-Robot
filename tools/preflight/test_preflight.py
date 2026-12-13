"""Tests for tools/preflight. Standard library only.

    python -m unittest discover -s tools/preflight -v
"""

import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "preflight.py"

DEMO_MAIN = '''import argparse
parser = argparse.ArgumentParser()
parser.add_argument("--open", action="store_true")
parser.add_argument("--port", type=int, default={port})
'''


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class FakeCheckout:
    """A throwaway copy of the repo layout with this preflight inside it."""

    def __init__(self, port: int, with_assets: bool = True):
        self.dir = Path(tempfile.mkdtemp(prefix="preflight-"))
        self.root = self.dir / "AI-Mobile-Robot"
        demo = self.root / "pc" / "demo"
        demo.mkdir(parents=True)
        (self.root / "pc" / "__init__.py").write_text("")
        (demo / "__init__.py").write_text("")
        (demo / "__main__.py").write_text(DEMO_MAIN.format(port=port))
        if with_assets:
            (demo / "static").mkdir()
            (demo / "static" / "index.html").write_text("<!doctype html><title>rehearsal</title>")
        tools = self.root / "tools" / "preflight"
        tools.mkdir(parents=True)
        shutil.copy(SCRIPT, tools / "preflight.py")
        self.script = tools / "preflight.py"

    def run(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, str(self.script), *args],
            cwd=str(cwd or self.dir),          # deliberately NOT the checkout
            capture_output=True, text=True, timeout=30,
        )

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.port = free_port()
        self.repo = FakeCheckout(self.port)

    def tearDown(self):
        self.repo.close()

    def test_ready_from_another_directory(self):
        result = self.repo.run()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("READY", result.stdout)
        self.assertIn("python -m pc.demo --open", result.stdout)
        self.assertIn(f"port {self.port}", result.stdout)
        self.assertIn("cd ", result.stdout)            # tells them to go to the checkout
        self.assertIn("could still take it", result.stdout)

    def test_ready_from_the_checkout_has_no_cd_step(self):
        result = self.repo.run(cwd=self.repo.root)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("not in the checkout", result.stdout)

    def test_missing_entry_point(self):
        (self.repo.root / "pc" / "demo" / "__main__.py").unlink()
        result = self.repo.run()
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL  Demo entry point not found", result.stdout)
        self.assertIn("git pull", result.stdout)

    def test_missing_file_from_manifest(self):
        manifest = self.repo.root / "tools" / "preflight" / "required_files.txt"
        manifest.write_text("# comment\npc/demo/static/index.html\npc/demo/static/robot.js\n")
        result = self.repo.run()
        self.assertEqual(result.returncode, 1)
        self.assertIn("ok    required file pc/demo/static/index.html", result.stdout)
        self.assertIn("FAIL  Missing required file pc/demo/static/robot.js", result.stdout)
        self.assertIn("git checkout -- pc/demo/static/robot.js", result.stdout)

    def test_empty_asset_folder(self):
        (self.repo.root / "pc" / "demo" / "static" / "index.html").unlink()
        result = self.repo.run()
        self.assertEqual(result.returncode, 1)
        self.assertIn("is empty", result.stdout)

    def test_syntax_error_in_entry(self):
        (self.repo.root / "pc" / "demo" / "__main__.py").write_text("def broken(:\n")
        result = self.repo.run()
        self.assertEqual(result.returncode, 1)
        self.assertIn("syntax error", result.stdout)

    def test_busy_port(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", self.port))
            listener.listen()
            result = self.repo.run()
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn(f"BUSY  Port {self.port}", result.stdout)
        self.assertIn("--port", result.stdout)
        self.assertIn("Alternate start command: python -m pc.demo --open --port", result.stdout)

    def test_alternate_port(self):
        other = free_port()
        result = self.repo.run("--port", str(other))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn(f"python -m pc.demo --open --port {other}", result.stdout)

    def test_bad_port_is_usage_error(self):
        result = self.repo.run("--port", "70000")
        self.assertEqual(result.returncode, 2)

    def test_script_outside_a_checkout(self):
        lonely = self.repo.dir / "lonely"
        lonely.mkdir()
        shutil.copy(SCRIPT, lonely / "preflight.py")
        result = subprocess.run([sys.executable, str(lonely / "preflight.py")],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not find the AI-Mobile-Robot checkout", result.stdout)

    def test_check_does_not_write_into_the_checkout(self):
        before = sorted(p.relative_to(self.repo.root) for p in self.repo.root.rglob("*"))
        self.repo.run()
        after = sorted(p.relative_to(self.repo.root) for p in self.repo.root.rglob("*"))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
