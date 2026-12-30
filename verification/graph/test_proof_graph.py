import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import duckdb
from proof_graph import check_graph, read_reports, render


class GraphTest(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(name="first", kind="theorem", type=["shared"], body=[], model=True),
            dict(name="second", kind="theorem", type=[], body=["shared"], model=True),
            dict(name="shared", kind="definition", type=[], body=["Quot.sound"], model=True),
            dict(name="Quot.sound", kind="axiom", type=[], body=[], model=False),
        ]
        self.roots = {"first", "second"}
        self.reports = read_reports("'first' depends on axioms: [Quot.sound]\n"
                                    "'second' depends on axioms: [Quot.sound]\n")

    def test_shared_indirect_axiom(self):
        axioms = check_graph(self.rows, self.roots, self.reports)
        self.assertEqual(axioms, {"first": ["Quot.sound"], "second": ["Quot.sound"]})
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            render(folder, self.rows, [("REQ-001", "first"), ("REQ-002", "second")], axioms, {})
            with duckdb.connect(str(folder / "proof.duckdb"), read_only=True) as db:
                self.assertEqual(db.execute("SELECT edge_kind FROM edges WHERE dst='shared' "
                                            "ORDER BY 1").fetchall(), [("proof",), ("type",)])
                self.assertEqual(db.execute("SELECT count(*) FROM axioms").fetchone(), (2,))
            svg = ElementTree.parse(folder / "model.svg")
            self.assertIn("REQ-002", "".join(svg.getroot().itertext()))

    def test_missing_root(self):
        with self.assertRaisesRegex(ValueError, "unresolved theorem"):
            check_graph(self.rows, {"missing"}, self.reports)

    def test_dangling_edge(self):
        with self.assertRaisesRegex(ValueError, "unresolved dependency"):
            check_graph(self.rows[:-1], self.roots, self.reports)

    def test_disagreeing_report(self):
        self.reports["second"] = set()
        with self.assertRaisesRegex(ValueError, "axiom mismatch"):
            check_graph(self.rows, self.roots, self.reports)
