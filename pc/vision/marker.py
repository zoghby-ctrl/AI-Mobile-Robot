"""One simple marker detection: the centroid of the bright pixels.

Assumes a single bright blob on a darker background (the synthetic source
draws exactly that). It is a demo detector, not a tracker.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .sources import Frame


@dataclass(frozen=True)
class Marker:
    x: float  # centroid, pixels from the left
    y: float  # centroid, pixels from the top
    area: int  # number of bright pixels


def detect_marker(frame: Frame, threshold: int = 200, min_area: int = 16) -> Optional[Marker]:
    w, h, px = frame.width, frame.height, frame.pixels
    count = sum_x = sum_y = 0
    for y in range(h):
        row = px[y * w:(y + 1) * w]
        if max(row) < threshold:
            continue  # fast skip: no bright pixel in this row
        for x, value in enumerate(row):
            if value >= threshold:
                count += 1
                sum_x += x
                sum_y += y
    if count < min_area:
        return None
    return Marker(x=sum_x / count, y=sum_y / count, area=count)
