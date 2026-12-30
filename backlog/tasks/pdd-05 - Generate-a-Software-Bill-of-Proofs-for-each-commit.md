---
id: PDD-05
title: Generate a Software Bill of Proofs for each commit
status: To Do
assignee: []
created_date: '2026-12-30T19:35:35Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Combine traceability, proof graph and impact data, independent replay, mutation results and existing Java evidence into a versioned release record.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Define verification/sbop.schema.json and a generator that records the commit, input hashes, tool versions, assumptions, evidence links and per-gate outcomes for REQ-001 through REQ-007.
- [ ] #2 Distinguish model proofs, Java source contracts, sampled oracle checks and runtime tests. Explicitly record the outstanding Java-to-Lean equivalence gap.
- [ ] #3 Validate passing and partial fixtures. Reject stale, missing or contradictory evidence for required gates. Preserve FAIL, ERROR and NOT_RUN in the published CI artifact.
<!-- AC:END -->
