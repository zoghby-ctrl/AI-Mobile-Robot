"""Turns frame arrivals into a status report: availability, frame age, FPS.

Status meanings (see README "Stale-frame behavior"):
  OK      a frame arrived within `stale_after_s`
  STALE   the source is available but the newest frame is older than the limit
  ABSENT  the source is unavailable, or no frame has arrived yet
"""
from __future__ import annotations

import enum
from collections import deque
from dataclasses import dataclass
from typing import Deque, Optional

from .marker import Marker
from .sources import Frame


class Status(str, enum.Enum):
    OK = "OK"
    STALE = "STALE"
    ABSENT = "ABSENT"


@dataclass(frozen=True)
class Report:
    status: Status
    source: str
    frame_age_s: Optional[float]  # None when no frame has been received
    fps: float
    frames_total: int
    marker: Optional[Marker]  # only set while status is OK
    detail: str


class FrameMonitor:
    """All times are seconds on one monotonic clock (frame.captured_at too)."""

    WARMUP_S = 0.5

    def __init__(self, source_name: str, started_at: float,
                 stale_after_s: float = 1.0, fps_window_s: float = 2.0) -> None:
        if stale_after_s <= 0 or fps_window_s <= 0:
            raise ValueError("stale_after_s and fps_window_s must be > 0")
        self.source_name = source_name
        self.stale_after_s = stale_after_s
        self.fps_window_s = fps_window_s
        self._started_at = started_at
        self._arrivals: Deque[float] = deque()
        self._last_frame: Optional[Frame] = None
        self._last_marker: Optional[Marker] = None
        self._total = 0

    def on_frame(self, frame: Frame, now: float, marker: Optional[Marker]) -> None:
        self._arrivals.append(now)
        self._last_frame = frame
        self._last_marker = marker
        self._total += 1

    def _fps(self, now: float) -> float:
        while self._arrivals and self._arrivals[0] <= now - self.fps_window_s:
            self._arrivals.popleft()
        # Frames in the window / window length: falls smoothly to 0 when frames
        # stop, instead of freezing at the last good value. During the first
        # half second the divisor is floored, so FPS reads low while warming up
        # rather than spiking.
        elapsed = max(min(self.fps_window_s, now - self._started_at), self.WARMUP_S)
        return len(self._arrivals) / elapsed

    def report(self, now: float, available: bool, reason: str = "") -> Report:
        if not available:
            return Report(Status.ABSENT, self.source_name, None, 0.0, self._total,
                          None, f"source unavailable: {reason}" if reason else "source unavailable")
        if self._last_frame is None:
            return Report(Status.ABSENT, self.source_name, None, 0.0, 0,
                          None, "waiting for first frame")
        age = max(0.0, now - self._last_frame.captured_at)
        fps = self._fps(now)
        if age > self.stale_after_s:
            return Report(Status.STALE, self.source_name, age, fps, self._total, None,
                          f"no new frame for {age:.2f}s (limit {self.stale_after_s:.2f}s)")
        return Report(Status.OK, self.source_name, age, fps, self._total,
                      self._last_marker, "")


def format_report(r: Report) -> str:
    age = "n/a" if r.frame_age_s is None else f"{r.frame_age_s:.3f}s"
    if r.marker is None:
        marker = "n/a"
    else:
        marker = f"({r.marker.x:.1f},{r.marker.y:.1f}) area={r.marker.area}"
    line = (f"{'[' + r.status.value + ']':<8} src={r.source} age={age} "
            f"fps={r.fps:.1f} frames={r.frames_total} marker={marker}")
    return f"{line} | {r.detail}" if r.detail else line
