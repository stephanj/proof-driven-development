---
id: PDD-02
title: Replay Lean proofs in a clean CI job
status: In Progress
assignee: []
created_date: '2026-12-30T19:35:34Z'
updated_date: '2026-12-30T19:41:14Z'
field_updated_at:
  status: '2026-12-30T19:39:03.061Z'
  content: '2026-12-30T19:41:14.438Z'
labels:
  - proof-auditing
  - ci
dependencies: []
type: feature
ordinal: 2000
workflow_history:
  - at: '2026-12-30T19:35:34Z'
    status: To Do
  - at: '2026-12-30T19:39:03Z'
    from: To Do
    status: In Progress
  - at: '2026-12-30T19:41:14Z'
    checked: {ac: [2, 3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Independently replay the pinned reservation proofs without reusing build outputs from the submission. Assess secondary kernel compatibility with Lean 4.19.0.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Add .github/workflows/independent-formal.yml with isolated inputs, pinned tools, logs and commit identifiers. Preserve existing required checks.
- [x] #2 Check the approved theorem statements and axiom set. Exercise a valid proof, a mismatched statement and an unapproved axiom in disposable copies.
- [x] #3 Distinguish same-kernel replay from a second implementation. Document compatibility and report unavailable checkers as NOT_RUN and infrastructure failures as ERROR. Never claim a pass for either.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Local clean replay uses the pinned lean4checker with Lean 4.19.0. Both negative controls reject as expected. A separate kernel implementation remains NOT_RUN. The CI job is staged in verification/replay/independent-formal.yml pending human approval of the frozen .github/ change. See verification/replay/README.md for activation.
<!-- SECTION:NOTES:END -->
