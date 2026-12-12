import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dashboard_server import fetch_live, validate_status

VALID = {
    "simulated": True, "heartbeat_ok": True, "moving": True,
    "linear_mps": 0.2, "angular_rps": 0.0,
    "last_action": "move", "last_seq": 1, "emotion": "idle",
}

class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self, size):
        return self.payload

class NonFiniteStatusTests(unittest.TestCase):
    def test_rejects_nonfinite_speeds(self):
        for field in ("linear_mps", "angular_rps"):
            for value in (float("nan"), float("inf"), -float("inf")):
                with self.subTest(field=field, value=value):
                    status = {**VALID, field: value}
                    self.assertEqual(validate_status(status), f"invalid value for field: {field}")
                    with patch("dashboard_server.urlrequest.urlopen", return_value=FakeResponse(json.dumps(status).encode())):
                        result = fetch_live("http://127.0.0.1:8765")
                    self.assertEqual(result["state"], "invalid")
                    self.assertIsNone(result["status"])
                    self.assertTrue(math_is_json_parseable(result))

    def test_booleans_still_rejected(self):
        for field in ("linear_mps", "angular_rps"):
            self.assertEqual(validate_status({**VALID, field: True}), f"invalid value for field: {field}")
            self.assertEqual(validate_status({**VALID, field: False}), f"invalid value for field: {field}")

    def test_finite_speeds_accepted(self):
        self.assertIsNone(validate_status(VALID))
        self.assertIsNone(validate_status({**VALID, "last_action": "turn", "linear_mps": 0, "angular_rps": -0.5}))

def math_is_json_parseable(result):
    json.loads(json.dumps(result, allow_nan=False))
    return True

if __name__ == "__main__":
    unittest.main()
