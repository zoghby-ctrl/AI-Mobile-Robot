#!/usr/bin/env python3
"""Unit tests for pc/gesture_check/check_timeline.py."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

import check_timeline  # noqa: E402


FIXTURES = CURRENT_DIR / "fixtures"
VALID_SAMPLE = (FIXTURES / "valid.txt").read_text(encoding="utf-8")


class TestCheckTimeline(unittest.TestCase):
    def test_valid_timeline_passes_and_prints_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            sample_path = Path(tmpdir) / "gesture_timeline.txt"
            sample_path.write_text(VALID_SAMPLE, encoding="utf-8")

            stdout_buf = io.StringIO()
            with redirect_stdout(stdout_buf):
                rc = check_timeline.main([str(sample_path)])

            self.assertEqual(rc, 0)
            output = stdout_buf.getvalue()
            self.assertIn("WAVE: events=4, duration=1.000s", output)
            self.assertIn("GREETING: events=3, duration=0.800s", output)

    def test_out_of_order_timestamp_fails(self) -> None:
        bad_text = VALID_SAMPLE.replace("0.500s  WAVE → LOW", "0.100s  WAVE → LOW")
        with tempfile.TemporaryDirectory() as tmpdir:
            sample_path = Path(tmpdir) / "gesture_timeline.txt"
            sample_path.write_text(bad_text, encoding="utf-8")

            stderr_buf = io.StringIO()
            with redirect_stderr(stderr_buf):
                rc = check_timeline.main([str(sample_path)])

            self.assertNotEqual(rc, 0)
            self.assertIn("out-of-order timestamp", stderr_buf.getvalue())

    def test_unknown_pose_fails(self) -> None:
        bad_text = (FIXTURES / "invalid.txt").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmpdir:
            sample_path = Path(tmpdir) / "gesture_timeline.txt"
            sample_path.write_text(bad_text, encoding="utf-8")

            stderr_buf = io.StringIO()
            with redirect_stderr(stderr_buf):
                rc = check_timeline.main([str(sample_path)])

            self.assertNotEqual(rc, 0)
            self.assertIn("unknown pose", stderr_buf.getvalue())

    def test_missing_neutral_termination_fails(self) -> None:
        bad_text = VALID_SAMPLE.replace("0.800s  GREETING → NEUTRAL", "0.800s  GREETING → MID")
        with tempfile.TemporaryDirectory() as tmpdir:
            sample_path = Path(tmpdir) / "gesture_timeline.txt"
            sample_path.write_text(bad_text, encoding="utf-8")

            stderr_buf = io.StringIO()
            with redirect_stderr(stderr_buf):
                rc = check_timeline.main([str(sample_path)])

            self.assertNotEqual(rc, 0)
            self.assertIn("NEUTRAL", stderr_buf.getvalue())

    def test_missing_required_gesture_fails(self) -> None:
        # A GREETING heading and duplicate servo rows cannot supply a labeled event.
        only_wave = "\n".join(line for line in VALID_SAMPLE.splitlines() if "s  GREETING" not in line)
        with tempfile.TemporaryDirectory() as tmpdir:
            sample_path = Path(tmpdir) / "gesture_timeline.txt"
            sample_path.write_text(only_wave, encoding="utf-8")

            stderr_buf = io.StringIO()
            with redirect_stderr(stderr_buf):
                rc = check_timeline.main([str(sample_path)])

            self.assertNotEqual(rc, 0)
            self.assertIn("GREETING", stderr_buf.getvalue())

    def test_malformed_labeled_row_is_reported(self) -> None:
        malformed = VALID_SAMPLE.replace("0.200s  WAVE", "bad-time  WAVE")
        with self.assertRaisesRegex(check_timeline.TimelineValidationError, "Line 4"):
            check_timeline.parse_timeline_text(malformed)


if __name__ == "__main__":
    unittest.main()
