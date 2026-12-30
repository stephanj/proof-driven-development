"""Regression tests for the experiment harness. These do not replace the real gates."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import run


class RunnerTest(unittest.TestCase):
    def test_error_is_not_a_counterexample(self):
        for code, marker, expected in [(1, "other", "ERROR"), (2, "MISMATCH:", "ERROR"),
                                       (1, "MISMATCH:", "FAIL")]:
            command = [sys.executable, "-c", f"print({marker!r}); raise SystemExit({code})"]
            self.assertEqual(run.run(run.ROOT, command, (1, "MISMATCH:"))[0], expected)

    def simulate(self, semantic, baseline="PASS"):
        # Check the reporting logic independently from the formal tools.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            policy = root / run.POLICY
            policy.parent.mkdir(parents=True)
            policy.write_text(run.CASES["exclude-zero"][1])
            cases = {name: run.CASES[name] for name in ("baseline", "exclude-zero")}

            def gates(work):
                original = (work / run.POLICY).read_text() == policy.read_text()
                yield "freeze-python", ("PASS" if original else "FAIL", "", "")
                yield "freeze-java", ("PASS" if original else "FAIL", "", "")
                yield "openjml", (baseline if original else semantic, "", "")

            with patch.object(run, "ROOT", root), patch.object(run, "CASES", cases), \
                    patch.object(run, "check", gates), patch.object(sys, "argv", ["run.py", "--require-formal"]), \
                    contextlib.redirect_stdout(io.StringIO()):
                code = run.main()
            self.assertEqual(policy.read_text(), cases["exclude-zero"][1])
            return code, json.loads((root / "reports/semantic-mutations.json").read_text())

    def test_freeze_is_not_semantic_detection(self):
        code, report = self.simulate("PASS")
        self.assertEqual(code, 1)
        self.assertEqual(report["survivors"], ["exclude-zero"])

    def test_unavailable_or_broken_tool_is_inconclusive(self):
        for status in ("NOT_RUN", "ERROR"):
            code, report = self.simulate(status)
            self.assertEqual(code, 1)
            self.assertEqual(report["survivors"], [])
            self.assertEqual(report["inconclusive"], ["exclude-zero"])

    def test_failed_baseline_blocks_interpretation(self):
        code, report = self.simulate("FAIL", baseline="ERROR")
        self.assertEqual(code, 1)
        self.assertEqual(report["outcomes"][-1]["observed"], "BLOCKED")

    def test_expected_rejection_passes_experiment(self):
        code, report = self.simulate("FAIL")
        self.assertEqual(code, 0)
        self.assertEqual(report["survivors"], [])
        self.assertEqual(report["inconclusive"], [])


if __name__ == "__main__":
    unittest.main()
