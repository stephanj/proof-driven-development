"""Offline regression tests. No provider or credentials required."""
import argparse
import subprocess
import sys
import unittest
from unittest.mock import patch

import run


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.options = argparse.Namespace(live=True, retries=1, timeout=1)
        self.budget = {"remaining": 2}
        self.defect = run.FIXTURES["refuse-last"]
        self.clear = run.FIXTURES["baseline"]

    def review(self):
        return run.review("codex", "test", [], self.options, self.budget)

    def test_compare_every_counterexample_field(self):
        self.assertEqual(run.classify(self.defect, [self.defect]), "AGREE")
        self.assertEqual(run.classify(self.defect, []), "DISAGREE")
        self.assertEqual(run.classify(self.clear, [self.defect]), "DISAGREE")
        wrong = dict(self.defect, actual=2700)
        self.assertEqual(run.classify(wrong, [self.defect]), "DISAGREE")

    def test_no_self_approval(self):
        for reply in [dict(self.clear, approve=True), {"finding": "approve"},
                      dict(self.defect, registered=True), [], None]:
            with self.assertRaises(ValueError):
                run.classify(reply, [])

    @patch("run.shutil.which", return_value="codex")
    @patch("run.invoke", return_value={"finding": "assumption", "reason": "new rule"})
    def test_assumptions_stop_retries(self, invoke, which):
        self.assertEqual(self.review()["status"], "HUMAN_REVIEW")
        invoke.assert_called_once()

    @patch("run.invoke")
    def test_disabled_or_missing(self, invoke):
        self.options.live = False
        self.assertEqual(self.review()["status"], "NOT_RUN")
        self.options.live = True
        with patch("run.shutil.which", return_value=None):
            self.assertEqual(self.review()["status"], "NOT_RUN")
        invoke.assert_not_called()
        self.assertEqual(self.budget["remaining"], 2)

    @patch("run.shutil.which", return_value="codex")
    @patch("run.invoke", side_effect=[ValueError(), {"finding": "clear"}])
    def test_retries_charge_shared_budget(self, invoke, which):
        self.assertEqual(self.review()["status"], "AGREE")
        self.assertEqual(self.review()["status"], "NOT_RUN")
        self.assertEqual(invoke.call_count, 2)

    @patch("run.shutil.which", return_value="codex")
    @patch("run.invoke", return_value={"finding": "approve"})
    def test_invalid_reply_cannot_pass(self, invoke, which):
        self.budget["remaining"] = 8
        self.assertEqual(self.review()["status"], "ERROR")
        self.assertEqual(invoke.call_count, 2)

    def test_real_process_timeout(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            run.invoke([sys.executable, "-c", "import time; time.sleep(10)"], "test", 0.1)

    def test_cli_sees_only_packet_in_empty_directory(self):
        code = ("import os,sys,json; assert not os.listdir(); "
                "assert sys.stdin.read()=='packet'; print(json.dumps({'finding':'clear'}))")
        self.assertEqual(run.invoke([sys.executable, "-c", code], "packet", 5), self.clear)

    def test_disposable_checkout_and_blind_prompt(self):
        commit = run.checked(run.ROOT, "git", "rev-parse", "HEAD")
        with run.checkout(commit, "refuse-last") as work:
            packet = run.packet(work, "WHAT_IF reserve", "claude")
            self.assertIn("capacity - registered > 1", packet)
            self.assertNotIn("refuse-last", packet)
            self.assertNotIn("MISMATCH", packet)
        self.assertFalse(work.exists())


if __name__ == "__main__":
    unittest.main()
