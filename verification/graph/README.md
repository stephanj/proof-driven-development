# Inspect the reservation proof graph

Run from the root of a Git checkout with the pinned Lean toolchain, Graphviz
(`dot`) and Python 3 in a virtual environment.

```sh
python3 -m pip install -r verification/graph/requirements.txt
python3 -m unittest discover -s verification/graph
python3 verification/graph/proof_graph.py
```

This optional audit lives here because the lab freezes all of `scripts/`.
It does not change the required gates. The driver compiles the model into a
temporary directory, checks its axiom reports with the existing
[allowlist](../../scripts/check-axioms.py), then imports the fresh module in
[the Lean exporter](export-proof-graph.lean). It traverses checked declarations
from the [traceability map](../traceability.csv) and additional theorems with
`#print axioms` reports. Missing roots, dangling edges, tool failures or
disagreement with any theorem's reported axioms cause a nonzero exit.
Use the outputs only after a successful run. A failed run can leave an older
report in place.

The exporter also writes [an impact snapshot](../impact/README.md) at
`reports/proof-graph/impact.tsv`. It clears the old snapshot before rebuilding.
The snapshot includes fingerprints of local Lean terms, requirements, mappings
and JML annotations so the impact readers can compare two revisions.

## Read the results

Under `reports/proof-graph/`, open `model.svg` for direct dependencies between
the model's top-level names. Arrows point from each declaration to declarations
it uses. Blue nodes carry requirement IDs. Generated helpers and library
declarations are omitted from this view. For all references use
`declarations.json` or `proof.duckdb`. The latter contains `declarations`,
`edges` (type, proof, value or constructor), `roots` (requirement to theorem),
`axioms` (transitive per theorem) and `metadata`. The same provenance appears
in `metadata.json`, including Git HEAD, local changes to the measured inputs,
their SHA-256 digests and the Lean version.

For example, find the requirements with proofs that transitively use `reserve`
in a DuckDB session connected to `reports/proof-graph/proof.duckdb`:

```sql
WITH RECURSIVE affected(name) AS (
  SELECT 'reserve'
  UNION
  SELECT e.src FROM edges e JOIN affected a ON e.dst = a.name
)
SELECT DISTINCT requirement
FROM roots JOIN affected ON theorem = name
ORDER BY requirement;
```

Expect REQ-001 through REQ-003. The graph describes the checked Lean model.
It cannot establish that Java implements the model or that concurrent
reservations are serialized.
