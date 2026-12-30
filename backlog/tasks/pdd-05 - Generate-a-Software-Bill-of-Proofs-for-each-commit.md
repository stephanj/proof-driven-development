---
id: PDD-05
title: Generate a Software Bill of Proofs for each commit
status: In Progress
assignee: []
created_date: '2026-12-30T19:35:35Z'
updated_date: '2026-12-30T20:06:30Z'
field_updated_at:
  status: '2026-12-30T20:02:02.316Z'
  content: '2026-12-30T20:06:30.237Z'
labels:
  - proof-auditing
  - evidence
dependencies:
  - PDD-02
  - PDD-03
  - PDD-04
type: feature
ordinal: 5000
workflow_history:
  - at: '2026-12-30T19:35:35Z'
    status: To Do
  - at: '2026-12-30T20:02:02Z'
    from: To Do
    status: In Progress
  - at: '2026-12-30T20:06:30Z'
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Combine traceability, proof graph and impact data, independent replay, mutation results and existing Java evidence into a versioned release record.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Define verification/sbop.schema.json and a generator that records the commit, input hashes, tool versions, assumptions, evidence links and per-gate outcomes for REQ-001 through REQ-007.
- [x] #2 Distinguish model proofs, Java source contracts, sampled oracle checks and runtime tests. Explicitly record the outstanding Java-to-Lean equivalence gap.
- [ ] #3 Validate passing and partial fixtures. Reject stale, missing or contradictory evidence for required gates. Preserve FAIL, ERROR and NOT_RUN in the published CI artifact.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Implemented the v1 schema, generator and offline validator for all seven requirements. Passing and partial fixtures cover stale, missing and contradictory evidence. The upload step is staged with PDD-02 in verification/replay/independent-formal.yml. AC 3 remains open until an independent human approves activation under the frozen .github/ policy and the CI artifact is verified.
<!-- SECTION:NOTES:END -->
