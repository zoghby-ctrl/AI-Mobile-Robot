"""Frame sources. All of them are non-blocking-ish and never touch the robot.

- SyntheticSource: generated frames, no hardware, no extra packages (default).
- OpenCVSource:    a local clip or an explicitly selected webcam; OpenCV is
                   imported lazily so the rest of the package works without it.
- CameraUrlSource: placeholder for a future ESP32-CAM adapter. It stores the
                   configured URL but opens no connection.
"""
from __future__ import annotations

import abc
import math
import os
from dataclasses import dataclass
from typing import Optional, Union

from .config import redact_url


@dataclass(frozen=True)
class Frame:
    width: int
    height: int
    pixels: bytes  # 8-bit grayscale, row-major, len == width * height
    captured_at: float  # seconds on the same monotonic clock the caller uses
    index: int


class FrameSource(abc.ABC):
    name = "source"
    unavailable_reason = ""

    def open(self) -> None:
        """Acquire resources. Failures must set `unavailable_reason`, not raise."""

    @abc.abstractmethod
    def is_available(self) -> bool: ...

    @abc.abstractmethod
    def read(self, now: float) -> Optional[Frame]:
        """Return a NEW frame if one is ready, else None."""

    def close(self) -> None:
        """Release resources."""


class SyntheticSource(FrameSource):
    """A dark gradient with one bright square bouncing around.

    scenario:
      ok       frames at `fps` forever
      stale    frames for `freeze_after_s`, then the source stays "open" but
               stops delivering (models a camera that hung)
      recovery  pause for the configured interval, then resume at a later frame
      missing  the source never becomes available (models no camera)
    """

    SCENARIOS = ("ok", "stale", "recovery", "missing")
    MARKER_SIZE = 16
    MARKER_VALUE = 255

    def __init__(self, width: int = 160, height: int = 120, fps: float = 15.0,
                 scenario: str = "ok", freeze_after_s: float = 3.0,
                 freeze_duration_s: float = 2.0) -> None:
        if scenario not in self.SCENARIOS:
            raise ValueError(f"scenario must be one of {self.SCENARIOS}, got {scenario!r}")
        if width < 2 * self.MARKER_SIZE or height < 2 * self.MARKER_SIZE:
            raise ValueError(f"frame must be at least {2 * self.MARKER_SIZE}x{2 * self.MARKER_SIZE}")
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("fps must be > 0")
        if not math.isfinite(freeze_after_s) or freeze_after_s < 0:
            raise ValueError("freeze time must be non-negative and finite")
        if not math.isfinite(freeze_duration_s) or freeze_duration_s <= 0:
            raise ValueError("freeze duration must be positive and finite")
        self.freeze_duration_s = freeze_duration_s
        self.width, self.height, self.fps = width, height, fps
        self.scenario, self.freeze_after_s = scenario, freeze_after_s
        self.name = f"synthetic(scenario={scenario})"
        if scenario == "missing":
            self.unavailable_reason = "synthetic scenario 'missing': no camera"
        self._t0: Optional[float] = None
        self._last_index = -1
        # Background stays below 100 so it never passes the marker threshold.
        gradient = bytes(20 + (x * 60) // width for x in range(width))
        self._background = gradient * height

    def is_available(self) -> bool:
        return self.scenario != "missing"

    def marker_origin(self, index: int) -> tuple[int, int]:
        """Top-left corner of the marker in frame `index` (bounces off edges)."""
        def bounce(step: int, span: int) -> int:
            t = (index * step) % (2 * span)
            return t if t <= span else 2 * span - t
        return (bounce(3, self.width - self.MARKER_SIZE),
                bounce(2, self.height - self.MARKER_SIZE))

    def _render(self, index: int, now: float) -> Frame:
        buf = bytearray(self._background)
        mx, my = self.marker_origin(index)
        row = bytes([self.MARKER_VALUE]) * self.MARKER_SIZE
        for y in range(my, my + self.MARKER_SIZE):
            start = y * self.width + mx
            buf[start:start + self.MARKER_SIZE] = row
        return Frame(self.width, self.height, bytes(buf), now, index)

    def read(self, now: float) -> Optional[Frame]:
        if not self.is_available():
            return None
        if self._t0 is None:
            self._t0 = now
        elapsed = now - self._t0
        if elapsed >= self.freeze_after_s:
            if self.scenario == "stale":
                return None
            if self.scenario == "recovery" and elapsed < self.freeze_after_s + self.freeze_duration_s:
                return None
        index = int(elapsed * self.fps)
        if index == self._last_index:
            return None
        self._last_index = index
        return self._render(index, now)


class OpenCVSource(FrameSource):
    """A video file ('clip') or a webcam index, read through OpenCV (optional)."""

    MAX_WIDTH = 320  # frames are downscaled so the pure-Python detector stays fast

    def __init__(self, target: Union[str, int], kind: str, loop: bool = True) -> None:
        if kind not in ("clip", "webcam"):
            raise ValueError("kind must be 'clip' or 'webcam'")
        self.target, self.kind, self.loop = target, kind, loop
        self.name = f"{kind}({os.path.basename(target) if kind == 'clip' else target})"
        self._cv2 = None
        self._cap = None
        self._index = 0
        self._period = 0.0
        self._last_emit: Optional[float] = None

    def open(self) -> None:
        if self.kind == "clip" and not os.path.isfile(str(self.target)):
            self.unavailable_reason = f"clip not found: {self.target}"
            return
        try:
            import cv2
        except ImportError:
            self.unavailable_reason = ("OpenCV is not installed "
                                       "(pip install -r pc/vision/requirements-opencv.txt)")
            return
        cap = cv2.VideoCapture(self.target)
        if not cap.isOpened():
            cap.release()
            self.unavailable_reason = f"could not open {self.kind} {self.target!r}"
            return
        self._cv2, self._cap = cv2, cap
        fps = cap.get(cv2.CAP_PROP_FPS) if self.kind == "clip" else 0.0
        self._period = 1.0 / fps if fps and fps > 1 else (1.0 / 30 if self.kind == "clip" else 0.0)

    def is_available(self) -> bool:
        return self._cap is not None

    def read(self, now: float) -> Optional[Frame]:
        if self._cap is None:
            return None
        # Pace clips at their own frame rate; a webcam read blocks until a frame is ready.
        if self._period and self._last_emit is not None and now - self._last_emit < self._period:
            return None
        cv2 = self._cv2
        ok, img = self._cap.read()
        if not ok and self.kind == "clip" and self.loop:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, img = self._cap.read()
        if not ok:
            if self.kind == "webcam":
                self.close()
                self.unavailable_reason = "webcam stopped delivering frames"
            return None
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        if w > self.MAX_WIDTH:
            gray = cv2.resize(gray, (self.MAX_WIDTH, max(1, h * self.MAX_WIDTH // w)))
            h, w = gray.shape
        self._last_emit = now
        self._index += 1
        return Frame(w, h, gray.tobytes(), now, self._index)

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None


class CameraUrlSource(FrameSource):
    """Placeholder for a future camera adapter (e.g. an ESP32-CAM stream).

    It only records the configured URL. No connection is opened, so the demo
    needs no hardware and nothing can reach the robot from here.
    """

    def __init__(self, url: Optional[str]) -> None:
        self.url = url
        shown = redact_url(url) if url else "unset"
        self.name = f"url({shown})"
        self.unavailable_reason = (
            "network camera adapter not implemented yet" if url
            else "no camera URL configured (set VISION_CAMERA_URL or --camera-url)")

    def is_available(self) -> bool:
        return False

    def read(self, now: float) -> Optional[Frame]:
        return None
