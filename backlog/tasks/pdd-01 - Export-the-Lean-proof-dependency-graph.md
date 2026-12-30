---
id: PDD-01
title: Export the Lean proof dependency graph
status: To Do
assignee: []
created_date: '2026-12-30T19:35:34Z'
labels:
  - proof-auditing
  - lean
dependencies: []
type: feature
ordinal: 1000
workflow_history:
  - at: '2026-12-30T19:35:34Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Trace the guarantees in verification/TicketCapacity.lean back to definitions, lemmas and axioms. Use the pinned Lean environment so indirect dependencies survive proof refactoring.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Export fully qualified declarations and direct type and proof dependencies with scripts/export-proof-graph.lean. Record the commit and toolchain.
- [ ] #2 Load the export into DuckDB and produce a readable SVG for the reservation model. Map roots to REQ-001 through REQ-003 via verification/traceability.csv.
- [ ] #3 Test a shared dependency, an indirect axiom and an unresolved root. Report incomplete extraction as an error and compare the axiom set with the existing allowlist check.
<!-- AC:END -->
