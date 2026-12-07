"""Validate the shared fixtures by replaying them on the built-in laptop preview."""

import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pc.demo.__main__ import MAX_TEXT_LENGTH
from pc.demo.interaction import Chat
from pc.demo.robot import PreviewRobot
from pc.demo.session import DemoSession


DEFAULT_FILE = Path(__file__).with_name("scenarios.json")
WALL_SECONDS = 1800000000
ENVELOPE_FIELDS = {"version", "seq", "expires_ms", "timestamp_ms"}


class RecordingPreview(PreviewRobot):
    def __init__(self):
        self.seconds = 0.0
        self.commands = []
        super().__init__(monotonic=lambda: self.seconds, wall_seconds=lambda: WALL_SECONDS)

    def command(self, message):
        self.commands.append({k: v for k, v in message.items() if k not in ENVELOPE_FIELDS})
        return super().command(message)


def fields(value, required, path, optional=()):
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected an object")
    for key in sorted(set(required) - value.keys()):
        raise ValueError(f"{path}.{key}: missing field")
    for key in sorted(value.keys() - set(required) - set(optional)):
        raise ValueError(f"{path}.{key}: unexpected field")


def compare(expected, actual, path):
    """Compare JSON values with field-level errors. Booleans are distinct from numbers."""
    if isinstance(actual, dict):
        fields(expected, actual, path)
        for key, value in actual.items():
            compare(expected[key], value, f"{path}.{key}")
    elif isinstance(actual, list):
        if not isinstance(expected, list) or len(expected) != len(actual):
            raise ValueError(f"{path}: expected a list with {len(actual)} entries")
        for i, value in enumerate(actual):
            compare(expected[i], value, f"{path}[{i}]")
    elif expected != actual or (type(expected) is bool) != (type(actual) is bool):
        raise ValueError(f"{path}: fixture has {expected!r}, preview returned {actual!r}")


def perform(data, path, session, robot):
    if isinstance(data, dict) and "text" in data:
        fields(data, {"text"}, path, optional={"simulate_timeout"})
        text = data["text"]
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= MAX_TEXT_LENGTH:
            raise ValueError(f"{path}.text: expected 1 to {MAX_TEXT_LENGTH} characters")
        timeout = data.get("simulate_timeout", False)
        if type(timeout) is not bool:
            raise ValueError(f"{path}.simulate_timeout: expected a boolean")
        return session.ask(text.strip(), simulate_timeout=timeout)

    fields(data, {"trigger"}, path)
    trigger = data["trigger"]
    if trigger == "link-loss":
        return session.demonstrate_link_loss()
    if trigger == "watchdog-elapsed":
        if not session.status()["heartbeat_paused"]:
            raise ValueError(f"{path}.trigger: watchdog-elapsed requires a paused heartbeat")
        robot.seconds += 1.1
        robot.tick()
        return {}
    if trigger == "reconnect":
        return session.reconnect()
    raise ValueError(f"{path}.trigger: unknown demo trigger {trigger!r}")


def replay(case):
    robot = RecordingPreview()
    robot.heartbeat()
    session = DemoSession(robot, Chat())
    for i, step in enumerate(case["steps"]):
        path = f"{case['id']}.steps[{i}]"
        fields(step, {"input", "expected"}, path)
        expected = step["expected"]
        fields(expected, {"response", "commands", "command_count", "status"}, f"{path}.expected")
        robot.commands.clear()
        # Use the same fixed wall time for the command envelope and its receiver.
        with patch("pc.demo.session.time", SimpleNamespace(time_ns=lambda: WALL_SECONDS * 10**9)):
            receipt = perform(step["input"], f"{path}.input", session, robot)
        response = {k: v for k, v in receipt.items() if k not in {"latency_ms", "trace"}}
        compare(expected["response"], response, f"{path}.expected.response")
        if type(expected["command_count"]) is not int:
            raise ValueError(f"{path}.expected.command_count: expected an integer")
        compare(expected["command_count"], len(robot.commands), f"{path}.expected.command_count")
        compare(expected["commands"], robot.commands, f"{path}.expected.commands")

        status = session.status()
        wanted = expected["status"]
        fields(wanted, (), f"{path}.expected.status", optional=status)
        if not wanted:
            raise ValueError(f"{path}.expected.status: choose at least one status field")
        for key, value in wanted.items():
            compare(value, status[key], f"{path}.expected.status.{key}")


def load_scenarios(path=DEFAULT_FILE):
    cases = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError("scenarios: expected a nonempty array")
    seen = set()
    for i, case in enumerate(cases):
        case_id = case.get("id") if isinstance(case, dict) else None
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError(f"scenarios[{i}].id: expected a nonempty string")
        fields(case, {"id", "steps"}, case_id)
        if case_id in seen:
            raise ValueError(f"{case_id}.id: duplicate case ID")
        seen.add(case_id)
        if not isinstance(case["steps"], list) or not case["steps"]:
            raise ValueError(f"{case_id}.steps: expected a nonempty array")
        replay(case)
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, default=DEFAULT_FILE)
    args = parser.parse_args()
    try:
        scenarios = load_scenarios(args.file)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
    for scenario in scenarios:
        print(f"PASS {scenario['id']}")
    print(f"Verified {len(scenarios)} scenarios.")
