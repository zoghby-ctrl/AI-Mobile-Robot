"""Command-line laptop preview: status line (+ optional ASCII / window).

    python -m pc.vision                       # synthetic frames, 10 s
    python -m pc.vision --scenario stale      # camera "hangs" after 3 s
    python -m pc.vision --scenario missing    # no camera at all

This program only reads frames and prints. It sends nothing to the robot.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from typing import Callable, List, Optional

from . import config
from .marker import detect_marker
from .monitor import FrameMonitor, Report, Status, format_report
from .sources import (CameraUrlSource, Frame, FrameSource, OpenCVSource,
                      SyntheticSource)

_RAMP = " .:-=+*#%@"


def ascii_thumbnail(frame: Frame, cols: int = 40) -> str:
    rows = max(1, round(cols * frame.height / frame.width / 2))  # chars are ~2x taller
    lines = []
    for r in range(rows):
        y = min(frame.height - 1, int((r + 0.5) * frame.height / rows))
        line = []
        for c in range(cols):
            x = min(frame.width - 1, int((c + 0.5) * frame.width / cols))
            v = frame.pixels[y * frame.width + x]
            line.append(_RAMP[v * (len(_RAMP) - 1) // 255])
        lines.append("".join(line))
    return "\n".join(lines)


def run_preview(source: FrameSource, monitor: FrameMonitor, *,
                duration_s: float, print_every_s: float,
                clock: Callable[[], float], sleep: Callable[[float], None],
                emit: Callable[[str], None], ascii_preview: bool = False,
                display: Optional[Callable[[Optional[Frame], Report], bool]] = None,
                poll_s: float = 0.01) -> List[Report]:
    """Poll `source`, update `monitor`, emit a report every `print_every_s`.

    duration_s == 0 means run until interrupted. Returns every report emitted.
    """
    reports: List[Report] = []
    source.open()
    start = clock()
    next_print = start
    latest: Optional[Frame] = None
    try:
        while True:
            now = clock()
            if duration_s and now - start >= duration_s:
                break
            if source.is_available():
                frame = source.read(now)
                if frame is not None:
                    latest = frame
                    monitor.on_frame(frame, now, detect_marker(frame))
            if now >= next_print:
                report = monitor.report(now, source.is_available(), source.unavailable_reason)
                reports.append(report)
                emit(format_report(report))
                if ascii_preview and report.status is Status.OK and latest is not None:
                    emit(ascii_thumbnail(latest))
                if display is not None and not display(latest, report):
                    break
                next_print += print_every_s
            sleep(poll_s)
    finally:
        source.close()
    return reports


def _has_display() -> bool:
    # Qt aborts the whole process (uncatchable) when there is no display on Linux.
    if sys.platform.startswith("linux"):
        return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    return True


def _make_window_display(emit: Callable[[str], None]) -> Callable[[Optional[Frame], Report], bool]:
    """Optional OpenCV window. Press q to quit. Needs OpenCV (GUI build) + a display."""
    import cv2
    import numpy as np

    broken = False

    def display(frame: Optional[Frame], report: Report) -> bool:
        nonlocal broken
        if broken:
            return True
        try:
            return _draw(frame, report)
        except cv2.error:
            broken = True  # e.g. opencv-python-headless has no imshow
            emit("window disabled: this OpenCV build cannot open windows (status lines continue)")
            return True

    def _draw(frame: Optional[Frame], report: Report) -> bool:
        if frame is None:
            img = np.zeros((120, 160, 3), np.uint8)
        else:
            gray = np.frombuffer(frame.pixels, np.uint8).reshape(frame.height, frame.width)
            img = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            if report.status is not Status.OK:
                img = (img * 0.35).astype(np.uint8)  # dim: this frame is not fresh
        if report.marker is not None:
            cv2.circle(img, (int(report.marker.x), int(report.marker.y)), 12, (0, 255, 0), 1)
        color = {Status.OK: (0, 255, 0), Status.STALE: (0, 165, 255), Status.ABSENT: (0, 0, 255)}[report.status]
        age = "n/a" if report.frame_age_s is None else f"{report.frame_age_s:.2f}s"
        cv2.putText(img, f"{report.status.value} age={age} fps={report.fps:.1f}",
                    (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
        cv2.imshow("vision preview (q to quit)", img)
        return (cv2.waitKey(1) & 0xFF) != ord("q")

    return display


def _parse_size(text: str) -> tuple[int, int]:
    try:
        w, h = text.lower().split("x")
        return int(w), int(h)
    except ValueError:
        raise argparse.ArgumentTypeError(f"size must look like 160x120, got {text!r}") from None


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m pc.vision",
                                description="Camera preview (no hardware needed).")
    p.add_argument("--source", choices=("synthetic", "clip", "webcam", "url"), default="synthetic",
                   help="frame source; clip/webcam/url must be chosen explicitly")
    p.add_argument("--scenario", choices=SyntheticSource.SCENARIOS, default="ok",
                   help="synthetic only: ok, stale, recovery (freeze then resume) or missing")
    p.add_argument("--freeze-after", type=float, default=3.0, metavar="SEC")
    p.add_argument("--size", type=_parse_size, default=(160, 120), metavar="WxH")
    p.add_argument("--fps", type=float, default=15.0, help="synthetic frame rate")
    p.add_argument("--clip", metavar="PATH", help="video file for --source clip")
    p.add_argument("--webcam-index", type=int, default=0)
    p.add_argument("--camera-url", default=None,
                   help=f"future adapter endpoint (default: ${config.ENV_CAMERA_URL})")
    p.add_argument("--stale-after", type=float, default=None, metavar="SEC",
                   help=f"frame age limit (default: ${config.ENV_STALE_AFTER} or "
                        f"{config.DEFAULT_STALE_AFTER_S})")
    p.add_argument("--duration", type=float, default=10.0, metavar="SEC",
                   help="seconds to run; 0 = until Ctrl-C")
    p.add_argument("--print-every", type=float, default=0.5, metavar="SEC")
    p.add_argument("--ascii", action="store_true", help="also print a small ASCII preview")
    p.add_argument("--window", action="store_true", help="also open an OpenCV window")
    return p


def build_source(args: argparse.Namespace) -> FrameSource:
    if args.source == "synthetic":
        w, h = args.size
        # Leave at least one reporting interval after crossing the stale threshold.
        return SyntheticSource(w, h, args.fps, args.scenario, args.freeze_after,
                               args.stale_after + 2 * args.print_every)
    if args.source == "clip":
        if not args.clip:
            raise SystemExit("--source clip needs --clip PATH")
        return OpenCVSource(args.clip, "clip")
    if args.source == "webcam":
        return OpenCVSource(args.webcam_index, "webcam")
    return CameraUrlSource(args.camera_url or config.camera_url_from_env())


def main(argv: Optional[List[str]] = None, *,
         clock: Callable[[], float] = time.monotonic,
         sleep: Callable[[float], None] = time.sleep,
         emit: Callable[[str], None] = print) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.stale_after is None:
            args.stale_after = config.stale_after_from_env()
        stale_after = args.stale_after
        if not all(map(math.isfinite, (stale_after, args.print_every, args.duration))):
            parser.error("timing values must be finite")
        if stale_after <= 0 or args.print_every <= 0 or args.duration < 0:
            parser.error("--stale-after and --print-every must be > 0, --duration >= 0")
        source = build_source(args)
    except ValueError as exc:
        parser.error(str(exc))
    monitor = FrameMonitor(source.name, started_at=clock(), stale_after_s=stale_after)
    display = None
    if args.window:
        if not _has_display():
            emit("window disabled: no display found (status lines continue)")
        else:
            try:
                display = _make_window_display(emit)
            except ImportError:
                emit("window disabled: OpenCV/numpy not installed (see README)")
    try:
        run_preview(source, monitor, duration_s=args.duration, print_every_s=args.print_every,
                    clock=clock, sleep=sleep, emit=emit, ascii_preview=args.ascii, display=display)
    except KeyboardInterrupt:
        emit("stopped")
    finally:
        if display is not None:
            try:
                import cv2
                cv2.destroyAllWindows()
            except Exception:  # headless builds: nothing to close
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
