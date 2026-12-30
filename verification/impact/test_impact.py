"""Cross-check both CLIs, including status codes, path direction and missing inputs."""
import hashlib
import json
import shutil
from unittest.mock import patch
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HEADER = "PDD1\tlean4:v4.19.0\tLean 4.19.0\tfixture\tclean\n"
BASE = """node\treserve\tdefinition\t1
node\tbridge\tdefinition\t1\treserve
node\ta\ttheorem\t1\tbridge
node\tb\ttheorem\t1\treserve
node\textra\tdefinition\t1
requirement\tREQ-001\t1\ta
requirement\tREQ-002\t1\tb
requirement\tREQ-004\t1
contract\tREQ-002\t1
"""


def snapshot(path, rows, header=HEADER):
    data = (header + rows).encode()
    path.write_bytes(data + b"sha256\t" + hashlib.sha256(data).hexdigest().encode() + b"\n")


sys.path.insert(0, str(ROOT / "verification/graph"))
import impact_snapshot


class ImpactTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        subprocess.run(["javac", "-Xlint:all", "-Werror", "-d", temp.name,
                        HERE / "ProofImpact.java"], check=True)

    def setUp(self):
        self.base, self.head = self.folder / "before", self.folder / "after"
        snapshot(self.base, BASE)
        snapshot(self.head, BASE)

    def compare(self, *requested, status=0):
        commands = ([sys.executable, HERE / "impact.py"], ["java", "-cp", self.folder, "ProofImpact"])
        results = []
        for cmd in commands:
            proc = subprocess.run([*cmd, self.base, self.head, *requested],
                                  capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, status, proc.stderr)
            results.append(proc.stdout)
        self.assertEqual(*results)
        if status:
            self.assertEqual(results[0], b"FULL REVIEW REQUIRED\n")
        return results[0].decode()

    def test_body_change_with_same_dependencies(self):
        snapshot(self.head, BASE.replace("reserve\tdefinition\t1", "reserve\tdefinition\t2"))
        report = self.compare()
        self.assertIn("CHANGED reserve\n", report)
        for side in ("base", "head"):
            self.assertIn(f"{side} REQ-001 reserve -> bridge -> a", report)
            self.assertIn(f"{side} REQ-002 reserve -> b", report)
        self.assertNotIn("REQ-004", report)

    def test_unrelated(self):
        snapshot(self.head, BASE.replace("extra\tdefinition\t1", "extra\tdefinition\t2"))
        report = self.compare()
        self.assertIn("CHANGED extra", report)
        self.assertNotIn("REQ-", report)

    def test_removed(self):
        snapshot(self.head, BASE.replace("node\tbridge\tdefinition\t1\treserve\n", "")
                 .replace("\tbridge\n", "\treserve\n"))
        report = self.compare()
        self.assertIn("REMOVED bridge\n  base REQ-001 bridge -> a", report)
        self.assertNotIn("head REQ-001 bridge", report)

    def test_rename(self):
        snapshot(self.head, BASE.replace("bridge", "renamed"))
        report = self.compare()
        self.assertIn("REMOVED bridge\n  base REQ-001 bridge -> a", report)
        self.assertIn("ADDED renamed\n  head REQ-001 renamed -> a", report)

    def test_contract_and_requirement(self):
        snapshot(self.head, BASE.replace("REQ-004\t1", "REQ-004\t2")
                 .replace("contract\tREQ-002\t1", "contract\tREQ-002\t2"))
        self.assertIn("REQUIREMENT REQ-004\nCONTRACT REQ-002\n", self.compare())

    def test_missing_corrupt_dangling_or_incompatible(self):
        self.head.unlink()
        self.compare(status=2)
        self.head.write_bytes(self.base.read_bytes()[:-10])
        self.compare(status=2)
        snapshot(self.head, BASE.replace("node\treserve\tdefinition\t1\n", ""))
        self.compare(status=2)
        snapshot(self.head, BASE, HEADER.replace("4.19", "4.20"))
        self.compare(status=2)

    def test_real_spec_and_jml_edits(self):
        # Alter copies only. Reuse the production normalization and snapshot writer.
        copy = self.folder / "checkout"
        files = ["docs/SPEC.md", "scripts/check-freeze.py", "verification/traceability.csv"]
        files.extend(p.relative_to(ROOT) for p in (ROOT / "src/main/java").rglob("*.java"))
        for path in files:
            (copy / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, copy / path)
        spec = copy / "docs/SPEC.md"
        policy = copy / "src/main/java/be/devoxx/pdd/domain/TicketPolicy.java"
        policy.write_text(policy.read_text().replace("requires 0 <=", "requires 0 <"))
        spec.write_text(spec.read_text().replace("exactly 1.", "exactly 2."))
        graph = ROOT / "reports/proof-graph"
        self.base, self.head = graph / "impact.tsv", copy / "impact.tsv"
        with patch.multiple(impact_snapshot, ROOT=copy, SPEC=spec,
                            FREEZE=copy / "scripts/check-freeze.py", JAVA=copy / "src/main/java"):
            impact_snapshot.write_snapshot(copy, json.loads((graph / "declarations.json").read_text()),
                                           copy / "verification/traceability.csv",
                                           json.loads((graph / "metadata.json").read_text()))
        lines = self.compare().splitlines()
        self.assertEqual(lines[2:-1], ["REQUIREMENT REQ-002", "CONTRACT REQ-001",
                                      "CONTRACT REQ-002", "CONTRACT REQ-003", "CONTRACT REQ-007"])

    def test_real_model(self):
        self.base = self.head = ROOT / "reports/proof-graph/impact.tsv"
        report = self.compare("reserve")
        self.assertIn("WHAT_IF reserve", report)
        for name in ("REQ-001", "REQ-002", "REQ-003"):
            self.assertIn(name, report)
        self.assertIn("reserve -> registeredAfter -> registered_after_attempts", report)
        self.assertNotIn("REQ-004", report)
        self.assertNotIn("CHANGED", report)
        self.compare("missing", status=2)


if __name__ == "__main__":
    unittest.main()
