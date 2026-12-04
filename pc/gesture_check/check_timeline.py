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

SECTION_RE = re.compile(r"^---\s*([A-Za-z0-9_-]+)\s*---$")
SERVO_RE = re.compile(
    r"^\s*([0-9]+(?:\.[0-9]+)?)\s*s\s+servo\s*(?:→|->)\s*([A-Za-z0-9_]+)\s*$",
    re.IGNORECASE,
)
TIMED_LINE_RE = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*s\s+(.+?)\s*$")


@dataclass
class GestureEvent:
    timestamp: float
    pose: str | None
    kind: str
    line_number: int


class TimelineValidationError(Exception):
    """Raised when a gesture timeline fails validation."""


def _extract_known_pose(text: str) -> str | None:
    tokens = re.findall(r"[A-Za-z0-9_]+", text.upper())
    for tok in tokens:
        if tok in KNOWN_POSES:
            return tok
    return None


def _detect_gesture_name(text: str) -> str | None:
    upper = text.upper()
    for name in REQUIRED_GESTURES:
        if re.search(rf"\b{name}\b", upper):
            return name
    return None


def parse_timeline_text(text: str) -> dict[str, list[GestureEvent]]:
    """Parse gesture_timeline.txt content and group WAVE and GREETING events."""
    events_by_gesture: dict[str, list[GestureEvent]] = {
        name: [] for name in REQUIRED_GESTURES
    }
    current_gesture: str | None = None
    seen_rows: set[tuple[str | None, float, str | None, str]] = set()

    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        sec_match = SECTION_RE.match(line)
        if sec_match:
            sec_name = sec_match.group(1).upper()
            current_gesture = sec_name if sec_name in REQUIRED_GESTURES else None
            continue

        lower_line = line.lower()
        if "startup" in lower_line:
            continue

        servo_match = SERVO_RE.match(line)
        if servo_match:
            ts = float(servo_match.group(1))
            pose = servo_match.group(2).upper()
            if current_gesture in REQUIRED_GESTURES:
                dedup_key = (current_gesture, ts, pose, "servo")
                if dedup_key not in seen_rows:
                    seen_rows.add(dedup_key)
                    events_by_gesture[current_gesture].append(
                        GestureEvent(
                            timestamp=ts,
                            pose=pose,
                            kind="servo",
                            line_number=line_number,
                        )
                    )
            continue

        timed_match = TIMED_LINE_RE.match(line)
        if timed_match:
            ts = float(timed_match.group(1))
            detail = timed_match.group(2).strip()
            gesture_from_line = _detect_gesture_name(detail)
            target_gesture = gesture_from_line or current_gesture

            if gesture_from_line in REQUIRED_GESTURES:
                current_gesture = gesture_from_line

            if target_gesture in REQUIRED_GESTURES:
                pose = _extract_known_pose(detail)
                # Only treat as a pose event if a pose token is present or it's a gesture step
                if pose is not None or gesture_from_line is not None:
                    dedup_key = (target_gesture, ts, pose, detail.upper())
                    if dedup_key not in seen_rows:
                        seen_rows.add(dedup_key)
                        events_by_gesture[target_gesture].append(
                            GestureEvent(
                                timestamp=ts,
                                pose=pose,
                                kind="note",
                                line_number=line_number,
                            )
                        )

    return events_by_gesture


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
        last_pose: str | None = None

        for ev in events:
            if prev_ts is not None and ev.timestamp < prev_ts:
                raise TimelineValidationError(
                    f"Gesture '{gesture}' line {ev.line_number}: out-of-order timestamp "
                    f"{ev.timestamp:.3f}s after {prev_ts:.3f}s."
                )
            prev_ts = ev.timestamp

            if ev.pose is not None:
                if ev.pose not in KNOWN_POSES:
                    raise TimelineValidationError(
                        f"Gesture '{gesture}' line {ev.line_number}: unknown pose '{ev.pose}'."
                    )
                last_pose = ev.pose

        if last_pose != "NEUTRAL":
            found_pose = last_pose if last_pose is not None else "NONE"
            raise TimelineValidationError(
                f"Gesture '{gesture}' line {events[-1].line_number}: must end with pose "
                f"'NEUTRAL', found '{found_pose}'."
            )

        duration = max(0.0, events[-1].timestamp - events[0].timestamp)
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
    except TimelineValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    for gesture in REQUIRED_GESTURES:
        count, duration = summary[gesture]
        print(f"{gesture}: events={count}, duration={duration:.3f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
