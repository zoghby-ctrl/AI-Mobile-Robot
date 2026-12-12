"""Fast self-tests for the final-round runner. They never start the full regression."""
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_final_regression as rr  # noqa: E402


class RunnerTests(unittest.TestCase):
    def test_same_keeps_bool_and_int_apart(self):
        self.assertTrue(rr.same({"a": [1, "x"]}, {"a": [1, "x"]}))
        self.assertFalse(rr.same(True, 1))
        self.assertFalse(rr.same({"a": 1}, {"a": 1, "b": 2}))

    def test_command_case_pass_fail_and_missing_text(self):
        ok = rr.command_case("t", "g", "t", [rr.PY, "-c", "print('hello')"], must=["hello"])
        self.assertEqual(ok["verdict"], rr.PASS)
        bad = rr.command_case("t", "g", "t", [rr.PY, "-c", "import sys; print('x'); sys.exit(3)"])
        self.assertEqual(bad["verdict"], rr.FAIL)
        self.assertTrue(bad["repro"])
        self.assertEqual(rr.command_case("t", "g", "t", [rr.PY, "-c", "print('x')"], must=["nope"])["verdict"], rr.FAIL)

    def test_expected_nonzero_exit_is_a_pass(self):
        r = rr.command_case("t", "g", "t", [rr.PY, "-c", "import sys; print('bad'); sys.exit(1)"], expect_code=1, must=["bad"])
        self.assertEqual(r["verdict"], rr.PASS)

    def test_missing_module_is_pending_not_pass(self):
        r = rr.command_case("t", "g", "t", [rr.PY, "-c", "pass"], needs_module="no_such_module_58")
        self.assertEqual(r["verdict"], rr.PENDING)

    def test_not_a_git_checkout_is_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(rr.git_info(Path(tmp))["commit"])

    def test_extracted_files_do_not_inherit_parent_checkout_identity(self):
        with tempfile.TemporaryDirectory(dir=rr.ROOT) as folder:
            self.assertIsNone(rr.git_info(Path(folder))["commit"])

    def test_empty_suite_does_not_pass(self):
        with patch.object(rr, "run_command", return_value=(0, "Ran 0 tests in 0.0s\nOK")):
            verdict = rr.command_case("empty", "test", "test", [rr.PY, "-m", "unittest"])
            self.assertEqual(verdict["verdict"], rr.FAIL)

    def test_protocol_suite_never_installs_packages(self):
        with patch.object(rr.shutil, "which", return_value="node"), \
             patch.object(rr, "run_command", return_value=(0, "PASS")) as execute:
            rr.protocol_cases()
        self.assertGreaterEqual(execute.call_count, 2)
        for call in execute.call_args_list:
            self.assertEqual(call.args[0][0], "node")

    def test_overall_verdict_and_report(self):
        rows = [rr.result("a", "g", "A", rr.PASS), rr.result("b", "g", "B", rr.FAIL, "boom", ["cmd b"], "out", ["repro b"]),
                rr.result("c", "g", "C", rr.PENDING, "later")]
        self.assertEqual(rr.overall(rows), rr.FAIL)
        self.assertEqual(rr.overall(rows[:1] + rows[2:]), rr.PENDING)
        self.assertEqual(rr.overall(rows[:1] + rows[2:], strict=True), rr.FAIL)
        text = rr.render_report({"git": {"commit": "abc", "branch": "x", "dirty": False}, "env": {"python": "3"},
                                 "started": "now", "invocation": "run"}, rows)
        self.assertIn("repro b", text)
        self.assertIn("`abc`", text)
        self.assertIn("later", text)


if __name__ == "__main__":
    unittest.main()
