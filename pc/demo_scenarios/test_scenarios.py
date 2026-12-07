import json
import tempfile
import unittest
from pathlib import Path

from pc.demo_scenarios.validate import DEFAULT_FILE, load_scenarios


class RehearsalFixtureTest(unittest.TestCase):
    def test_shared_cases_replay(self):
        cases = load_scenarios()
        self.assertTrue({
            "wave", "smile", "explicit-stop", "negated-motion", "project-question",
            "unknown-question", "chat-timeout-recovery", "link-loss-recovery",
        }.issubset(case["id"] for case in cases))

    def test_invalid_fixtures_name_case_and_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            for key, value, location in (
                ("command_count", True, "expected.command_count"),
                ("command_count", 0, "expected.command_count"),
                ("commands", [{"action": "stop"}], "expected.commands[0]"),
                ("status", {"moving": 0}, "expected.status.moving"),
                ("input", {"trigger": "disconnect"}, "input.trigger"),
            ):
                with self.subTest(key=key, value=value):
                    wave = next(c for c in json.loads(DEFAULT_FILE.read_text(encoding="utf-8"))
                                if c["id"] == "wave")
                    step = wave["steps"][0]
                    if key == "input":
                        step[key] = value
                    else:
                        step["expected"][key] = value
                    path.write_text(json.dumps([wave]), encoding="utf-8")
                    with self.assertRaises(ValueError) as caught:
                        load_scenarios(path)
                    self.assertIn(f"wave.steps[0].{location}", str(caught.exception))
