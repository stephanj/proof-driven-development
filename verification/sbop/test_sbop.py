"""Offline fixtures for bundle integrity and evidence scope."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import ValidationError

import generate as g


class BundleFixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.context = dict(commit=g.git("rev-parse", "HEAD"), run="b" * 32,
                            inputs={"demo": "a" * 64},
                            tools={name: "fixture" for name in g.read(g.SCHEMA)["properties"]["tools"]["required"]})
        g.write(self.folder / "context.json", self.context)
        stub = patch.object(g, "inputs", return_value=self.context["inputs"])
        stub.start()
        self.addCleanup(stub.stop)

    def fixture(self, **results):
        # Simulate the external tools. Exercise real receipts, hashing and validation.
        gates = {}
        for name, command in g.COMMANDS.items():
            dest = self.folder / name
            dest.mkdir()
            code, log = results.get(name, (0, "test checker"))
            output = dest / "output.log"
            output.write_text(log)
            g.write(dest / "receipt.json", dict(command=command, commit=self.context["commit"],
                    run=self.context["run"], exit=code, files={"output.log": g.sha(output)}))
            gates[name] = g.record(name, dest, self.context, gates)
        data = g.manifest(self.context, gates)
        g.write(self.folder / "sbop.json", data)
        return data


class BundleTest(BundleFixture):
    @patch.object(g, "check_pass")
    def test_passing_scope(self, checker):
        data = self.fixture()
        self.assertEqual(g.validate(self.folder), "PASS")
        self.assertEqual(data["secondary_kernel"], "NOT_RUN")
        rows = data["requirements"]
        self.assertEqual(len(rows), 7)
        self.assertTrue(rows["REQ-001"]["sampled_oracle"])
        self.assertEqual(rows["REQ-004"]["model_theorems"], [])
        self.assertEqual(rows["REQ-006"]["gates"], ["maven"])
        self.assertEqual(rows["REQ-007"]["source_contracts"], ["constructor"])
        self.assertFalse(rows["REQ-007"]["sampled_oracle"])

    @patch.object(g, "check_pass")
    def test_partial(self, checker):
        data = self.fixture(contracts=(6, "verification failure"), replay=(2, "missing checker"),
                            pit=(1, "Operation not permitted"))
        self.assertEqual(g.validate(self.folder), "ERROR")
        self.assertEqual([data["gates"][k]["status"] for k in ("contracts", "replay", "pit")],
                         ["FAIL", "NOT_RUN", "ERROR"])

    @patch.object(g, "check_pass")
    def test_changed_log(self, checker):
        self.fixture()
        (self.folder / "oracle/output.log").write_text("different")
        with self.assertRaisesRegex(ValueError, "changed oracle"):
            g.validate(self.folder)

    @patch.object(g, "check_pass")
    def test_stale_run(self, checker):
        self.fixture()
        receipt = self.folder / "replay/receipt.json"
        g.write(receipt, dict(g.read(receipt), run="c" * 32))
        with self.assertRaisesRegex(ValueError, "stale replay"):
            g.validate(self.folder)

    @patch.object(g, "check_pass")
    def test_stale_commit(self, checker):
        data = self.fixture()
        g.write(self.folder / "sbop.json", dict(data, commit="0" * 40))
        with self.assertRaisesRegex(ValueError, "stale SBOP"):
            g.validate(self.folder)

    @patch.object(g, "check_pass")
    def test_missing_gate(self, checker):
        data = self.fixture()
        del data["gates"]["model"]
        g.write(self.folder / "sbop.json", data)
        with self.assertRaises(ValidationError):
            g.validate(self.folder)

    @patch.object(g, "check_pass")
    def test_cannot_promote_failed_replay(self, checker):
        data = self.fixture(replay=(1, "rejected"))
        self.assertEqual(g.validate(self.folder), "FAIL")
        data["gates"]["replay"]["status"] = data["status"] = "PASS"
        g.write(self.folder / "sbop.json", data)
        with self.assertRaisesRegex(ValueError, "contradicts"):
            g.validate(self.folder)

    def test_zero_exit_with_missing_evidence(self):
        data = self.fixture()
        for name in ("graph", "impact", "replay", "model", "oracle", "mutations", "experiments",
                     "maven", "pit"):
            self.assertEqual(data["gates"][name]["status"], "ERROR", name)

    def test_missing_or_contradictory_mutants(self):
        data = dict(survivors=[], inconclusive=[], outcomes=[])
        with self.assertRaisesRegex(ValueError, "missing outcomes"):
            g.matrix("mutations", data, {})
        data["outcomes"].append(dict(experiment="refuse-last", gate="oracle",
                                     observed="PASS", expected="PASS"))
        with self.assertRaisesRegex(ValueError, "contradictory"):
            g.matrix("mutations", data, {})


if __name__ == "__main__":
    unittest.main()
