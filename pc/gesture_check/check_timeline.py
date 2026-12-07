#!/usr/bin/env python3
"""Offline validator for exported gesture_timeline.txt files."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REQUIRED_GESTURES = ("WAVE", "GREETING")
KNOWN_POSES = {"NEUTRAL", "LOW", "MID", "HIGH", "UP"}

# The exporter writes labeled events first and a second, unlabeled servo log last.
EVENT_RE = re.compile(r"([0-9]+(?:\.[0-9]+)?)s\s+(WAVE|GREETING)\s+(?:→|->)\s+(\w+)")
AUX_ROW_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?s\s+(?:NONE|servo)\s+(?:→|->)\s+\w+")


@dataclass
class GestureEvent:
    timestamp: float
    pose: str
    line_number: int


class TimelineValidationError(Exception):
    """Raised when a gesture timeline fails validation."""


def parse_timeline_text(text: str) -> dict[str, list[GestureEvent]]:
    events = {gesture: [] for gesture in REQUIRED_GESTURES}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#") or line in ("--- WAVE ---", "--- GREETING ---"):
            continue
        if AUX_ROW_RE.fullmatch(line):
            continue
        match = EVENT_RE.fullmatch(line)
        if not match:
            raise TimelineValidationError(f"Line {number}: malformed timeline row: {line}")
        timestamp, gesture, pose = match.groups()
        events[gesture].append(GestureEvent(float(timestamp), pose, number))
    return events


def validate_events_by_gesture(
    events_by_gesture: dict[str, list[GestureEvent]],
) -> dict[str, tuple[int, float]]:
    """Validate WAVE and GREETING independently and return {gesture: (count, duration)}."""
    summary: dict[str, tuple[int, float]] = {}

    for gesture in REQUIRED_GESTURES:
        events = events_by_gesture.get(gesture, [])
        if not events:
            raise TimelineValidationError(
                f"Missing required gesture '{gesture}': no timestamped events found."
            )

        prev_ts: float | None = None

        for ev in events:
            if prev_ts is not None and ev.timestamp < prev_ts:
                raise TimelineValidationError(
                    f"Gesture '{gesture}' line {ev.line_number}: out-of-order timestamp "
                    f"{ev.timestamp:.3f}s after {prev_ts:.3f}s."
                )
            prev_ts = ev.timestamp

            if ev.pose not in KNOWN_POSES:
                raise TimelineValidationError(
                    f"Gesture '{gesture}' line {ev.line_number}: unknown pose '{ev.pose}'."
                )

        found_pose = events[-1].pose
        if found_pose != "NEUTRAL":
            raise TimelineValidationError(
                f"Gesture '{gesture}' line {events[-1].line_number}: must end with pose "
                f"'NEUTRAL', found '{found_pose}'."
            )

        duration = events[-1].timestamp - events[0].timestamp
        summary[gesture] = (len(events), duration)

    return summary


def validate_timeline_file(path: Path) -> dict[str, tuple[int, float]]:
    """Read and validate a timeline file from disk."""
    if not path.exists():
        raise TimelineValidationError(f"Timeline file not found: {path}")
    if not path.is_file():
        raise TimelineValidationError(f"Target path is not a file: {path}")

    content = path.read_text(encoding="utf-8")
    grouped = parse_timeline_text(content)
    return validate_events_by_gesture(grouped)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check exported gesture_timeline.txt files offline."
    )
    parser.add_argument(
        "timeline_file",
        type=Path,
        help="Path to gesture_timeline.txt",
    )
    args = parser.parse_args(argv)

    try:
        summary = validate_timeline_file(args.timeline_file)
    except (TimelineValidationError, OSError, UnicodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    for gesture in REQUIRED_GESTURES:
        count, duration = summary[gesture]
        print(f"{gesture}: events={count}, duration={duration:.3f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
