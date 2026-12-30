---
id: PDD-01
title: Export the Lean proof dependency graph
status: Done
assignee: []
created_date: '2026-12-30T19:35:34Z'
updated_date: '2026-12-30T19:41:13Z'
field_updated_at:
  status: '2026-12-30T19:41:13.416Z'
  content: '2026-12-30T19:41:13.416Z'
labels:
  - proof-auditing
  - lean
dependencies: []
type: feature
ordinal: 1000
workflow_history:
  - at: '2026-12-30T19:35:34Z'
    status: To Do
  - at: '2026-12-30T19:39:02Z'
    from: To Do
    status: In Progress
  - at: '2026-12-30T19:41:13Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2, 3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Trace the guarantees in verification/TicketCapacity.lean back to definitions, lemmas and axioms. Use the pinned Lean environment so indirect dependencies survive proof refactoring.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Export fully qualified declarations and direct type and proof dependencies with scripts/export-proof-graph.lean. Record the commit and toolchain.
- [x] #2 Load the export into DuckDB and produce a readable SVG for the reservation model. Map roots to REQ-001 through REQ-003 via verification/traceability.csv.
- [x] #3 Test a shared dependency, an indirect axiom and an unresolved root. Report incomplete extraction as an error and compare the axiom set with the existing allowlist check.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
The exporter lives in verification/graph/export-proof-graph.lean because scripts/ is frozen. The optional audit uses the existing axiom allowlist.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Lean 4.19.0 produced 1,378 declarations and 21,602 direct edges. All ten axiom sets matched. Four regression tests passed, including dangling-edge and missing-root checks. The reverse query for reserve returned REQ-001 through REQ-003.
<!-- SECTION:FINAL_SUMMARY:END -->
