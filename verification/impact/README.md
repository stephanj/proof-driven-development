# Which guarantees need review?

Run the [graph exporter](../graph/README.md) in both checkouts. Save the base
snapshot before switching branches. Use the same exporter version and pinned Lean
toolchain for each revision. With an older checkout that has no snapshot, request
full review or regenerate both snapshots with the current exporter in disposable
worktrees. Only compare successful exports.

```bash
# In the base checkout
python3 verification/graph/proof_graph.py
cp reports/proof-graph/impact.tsv /tmp/pdd-base.tsv

# In the head checkout
python3 verification/graph/proof_graph.py
head_graph=reports/proof-graph/impact.tsv
python3 verification/impact/impact.py /tmp/pdd-base.tsv "$head_graph"
java verification/impact/ProofImpact.java /tmp/pdd-base.tsv "$head_graph"
```

For a quick experiment on one checkout, give the same graph twice and name
a declaration to explore. Run the parity tests after generating the graph.

```bash
graph=reports/proof-graph/impact.tsv
python3 verification/impact/impact.py "$graph" "$graph" reserve
java verification/impact/ProofImpact.java "$graph" "$graph" reserve
python3 verification/impact/test_impact.py -v
```

The report shows one shortest path per affected theorem per changed declaration
on each side. Arrows run from a dependency to its users. For example:

```text
WHAT_IF reserve
  base REQ-002 reserve -> accepts_when_available
  base REQ-001,REQ-002,REQ-003 reserve -> registeredAfter -> registered_after_attempts
```

The first theorem checks the last available seat. The second covers repeated
sequential attempts. Neither proves thread safety (REQ-004). A dash marks a
theorem without a direct traceability entry. A rename appears as removal and
addition, preserving paths that exist only in the old revision. The two
traversals never combine edges from different revisions.

## Reading the evidence

- `REQUIREMENT` indicates a changed specification row or traceability entry.
  Edits to shared specification text trigger review of all requirements.
- `CONTRACT` identifies requirements with changed JML evidence. The traceability
  CSV names contract labels without clause locations, so a change to any
  normalized JML annotation conservatively flags every JML-backed requirement.
- `CHANGED` includes changed dependency lists and Lean structural hashes of local
  declaration types and bodies. These are review hints. Hash collisions are
  possible, and equivalent rewrites can affect many proof terms. The library
  is assumed fixed by the toolchain. Only declarations reachable from the
  exported roots are available.
- `WHAT_IF` explores an explicitly named, unchanged declaration. Check the
  revision IDs and clean/dirty markers before relying on any result.
- Exit 2 and `FULL REVIEW REQUIRED` indicate missing, corrupt, incomplete or
  incompatible snapshots or an unknown requested declaration. The SHA-256
  footer detects accidental corruption. It does not authenticate the producer.
  Treat any failed command or disagreement between readers as requiring full review.

Both readers use the same tab-separated snapshot from the graph exporter.
The Java reader needs only the JDK. The Python reader uses the standard library.
The report only prioritizes review. Always run the full verification suite.
