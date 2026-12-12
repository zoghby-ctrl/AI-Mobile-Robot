"""Run from the repo root:  python -m unittest discover -s pc/vision/tests -t .

Standard library only. Uses a fake clock, so no test sleeps or needs a camera.
"""
import ast
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

from pc.vision import config, preview
from pc.vision.marker import detect_marker
from pc.vision.monitor import FrameMonitor, Status, format_report
from pc.vision.sources import CameraUrlSource, Frame, OpenCVSource, SyntheticSource

PKG = pathlib.Path(__file__).resolve().parents[1]


class FakeClock:
    def __init__(self):
        self.t = 100.0  # arbitrary non-zero start

    def __call__(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds


def run(source, seconds, stale_after=1.0, print_every=0.25):
    clock = FakeClock()
    monitor = FrameMonitor(source.name, started_at=clock(), stale_after_s=stale_after)
    lines = []
    reports = preview.run_preview(source, monitor, duration_s=seconds, print_every_s=print_every,
                                  clock=clock, sleep=clock.sleep, emit=lines.append)
    return reports, lines


class SyntheticPreviewTests(unittest.TestCase):
    def test_recovery_first_fresh_frame_replaces_stale_marker(self):
        clock = FakeClock()
        source = SyntheticSource(fps=4, scenario="recovery", freeze_after_s=1)
        monitor = FrameMonitor(source.name, clock(), stale_after_s=1)

        def sample(delay):
            clock.sleep(delay)
            frame = source.read(clock())
            if frame is not None:
                monitor.on_frame(frame, clock(), detect_marker(frame))
            return monitor.report(clock(), source.is_available())

        sample(0)
        before = sample(0.75)
        self.assertEqual(before.status, Status.OK)
        self.assertEqual(sample(1).status, Status.OK)  # exactly the limit
        stale = sample(0.25)
        self.assertEqual(stale.status, Status.STALE)
        self.assertEqual(stale.frame_age_s, 1.25)
        self.assertIsNone(stale.marker)
        after = sample(1)
        self.assertEqual(after.status, Status.OK)
        self.assertEqual(after.frame_age_s, 0)
        self.assertNotEqual(after.marker, before.marker)
        self.assertEqual(after.marker.x, source.marker_origin(12)[0] + 7.5)

    def test_ok_reports_fresh_frames_fps_and_marker(self):
        reports, _ = run(SyntheticSource(fps=15), 3.0)
        last = reports[-1]
        self.assertIs(last.status, Status.OK)
        self.assertLess(last.frame_age_s, 0.2)
        self.assertAlmostEqual(last.fps, 15, delta=2)
        self.assertIsNotNone(last.marker)

    def test_stale_scenario_goes_ok_then_stale_with_fps_decay_and_no_marker(self):
        reports, lines = run(SyntheticSource(scenario="stale", freeze_after_s=1.0), 4.0)
        statuses = [r.status for r in reports]
        self.assertIs(statuses[0], Status.OK)
        self.assertIs(statuses[-1], Status.STALE)
        self.assertNotIn(Status.ABSENT, statuses[2:])  # stale, never "absent"
        stale = [r for r in reports if r.status is Status.STALE]
        self.assertGreater(stale[-1].frame_age_s, stale[0].frame_age_s)  # age keeps growing
        self.assertIsNone(stale[-1].marker)  # no old position is reported
        self.assertLess(stale[-1].fps, 1.0)
        self.assertTrue(any("STALE" in line for line in lines))

    def test_missing_scenario_is_absent_with_reason(self):
        reports, lines = run(SyntheticSource(scenario="missing"), 1.0)
        for r in reports:
            self.assertIs(r.status, Status.ABSENT)
            self.assertIsNone(r.frame_age_s)
            self.assertEqual(r.fps, 0.0)
            self.assertIn("no camera", r.detail)
        self.assertIn("[ABSENT]", lines[0])

    def test_stale_threshold_is_configurable(self):
        reports, _ = run(SyntheticSource(scenario="stale", freeze_after_s=1.0), 2.0, stale_after=5.0)
        self.assertIs(reports[-1].status, Status.OK)  # 1 s old < 5 s limit

    def test_waiting_for_first_frame_is_absent(self):
        monitor = FrameMonitor("x", started_at=0.0)
        r = monitor.report(0.5, available=True)
        self.assertIs(r.status, Status.ABSENT)
        self.assertIn("first frame", r.detail)

    def test_format_report_is_one_line(self):
        reports, _ = run(SyntheticSource(), 0.5)
        self.assertNotIn("\n", format_report(reports[-1]))


class MarkerTests(unittest.TestCase):
    def test_detects_synthetic_marker_position(self):
        src = SyntheticSource()
        for index in (0, 10, 37):
            frame = src._render(index, now=0.0)
            m = detect_marker(frame)
            ox, oy = src.marker_origin(index)
            self.assertAlmostEqual(m.x, ox + 7.5, delta=0.5)
            self.assertAlmostEqual(m.y, oy + 7.5, delta=0.5)
            self.assertEqual(m.area, 256)

    def test_no_marker_in_dark_frame(self):
        frame = Frame(32, 32, bytes([30]) * 1024, 0.0, 0)
        self.assertIsNone(detect_marker(frame))


class AdapterTests(unittest.TestCase):
    def test_url_adapter_is_unavailable_and_hides_credentials(self):
        src = CameraUrlSource("http://admin:hunter2@192.168.4.9/stream?token=abc")
        self.assertFalse(src.is_available())
        self.assertIsNone(src.read(0.0))
        self.assertNotIn("hunter2", src.name)
        self.assertNotIn("abc", src.name)

    def test_url_adapter_without_url_explains_how_to_configure(self):
        self.assertIn("VISION_CAMERA_URL", CameraUrlSource(None).unavailable_reason)

    def test_missing_clip_is_absent_not_a_crash(self):
        src = OpenCVSource("/no/such/clip.avi", "clip")
        src.open()
        self.assertFalse(src.is_available())
        self.assertIn("not found", src.unavailable_reason)

    def test_missing_opencv_is_absent_not_a_crash(self):
        with tempfile.NamedTemporaryFile(suffix=".avi") as f, mock.patch.dict(sys.modules, {"cv2": None}):
            src = OpenCVSource(f.name, "clip")
            src.open()
        self.assertFalse(src.is_available())
        self.assertIn("OpenCV", src.unavailable_reason)

    def test_clip_adapter_reads_a_real_clip_when_opencv_is_installed(self):
        try:
            import cv2
        except ImportError:
            self.skipTest("OpenCV not installed")
        src = SyntheticSource()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "clip.avi")
            writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 15, (160, 120))
            if not writer.isOpened():
                self.skipTest("no MJPG writer in this OpenCV build")
            import numpy as np
            for i in range(20):
                gray = np.frombuffer(src._render(i, 0.0).pixels, np.uint8).reshape(120, 160)
                writer.write(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))
            writer.release()
            reports, _ = run(OpenCVSource(path, "clip"), 1.5)
        self.assertIs(reports[-1].status, Status.OK)
        self.assertGreater(reports[-1].fps, 5)


class ConfigTests(unittest.TestCase):
    def test_env_overrides(self):
        env = {"VISION_CAMERA_URL": "http://cam.local/stream", "VISION_STALE_AFTER_S": "2.5"}
        self.assertEqual(config.camera_url_from_env(env), "http://cam.local/stream")
        self.assertEqual(config.stale_after_from_env(env), 2.5)
        self.assertEqual(config.stale_after_from_env({}), config.DEFAULT_STALE_AFTER_S)

    def test_bad_stale_value_is_rejected(self):
        for bad in ("abc", "0", "-1", "nan", "inf"):
            with self.assertRaises(ValueError):
                config.stale_after_from_env({"VISION_STALE_AFTER_S": bad})


class CliTests(unittest.TestCase):
    def test_cli_recovery(self):
        clock, lines = FakeClock(), []
        preview.main(["--scenario", "recovery", "--freeze-after", "1", "--duration", "4"],
                     clock=clock, sleep=clock.sleep, emit=lines.append)
        self.assertTrue(lines[0].startswith("[OK]"))
        self.assertTrue(any("[STALE]" in line and "marker=n/a" in line for line in lines))
        self.assertTrue(lines[-1].startswith("[OK]"))

    def test_cli_stale_demo_command_from_readme(self):
        clock, lines = FakeClock(), []
        code = preview.main(["--scenario", "stale", "--freeze-after", "1", "--duration", "4"],
                            clock=clock, sleep=clock.sleep, emit=lines.append)
        self.assertEqual(code, 0)
        self.assertTrue(lines[0].startswith("[OK]"))
        self.assertTrue(lines[-1].startswith("[STALE]"))

    def test_clip_source_requires_a_path(self):
        with self.assertRaises(SystemExit):
            preview.main(["--source", "clip", "--duration", "0.1"])


class ScopeGuardTests(unittest.TestCase):
    """Vision must not be able to reach the drive or the network by accident."""

    FORBIDDEN = {"serial", "socket", "requests", "urllib.request", "http", "websocket",
                 "websockets", "asyncio", "paho", "esptool"}

    def test_no_drive_or_network_imports(self):
        found = set()
        for path in PKG.glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    found.update(a.name for a in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    found.add(node.module)
        bad = {m for m in found if m in self.FORBIDDEN or m.split(".")[0] in self.FORBIDDEN}
        self.assertEqual(bad, set())


if __name__ == "__main__":
    unittest.main()
