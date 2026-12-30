---
id: PDD-02
title: Replay Lean proofs in a clean CI job
status: To Do
assignee: []
created_date: '2026-12-30T19:35:34Z'
labels:
  - proof-auditing
  - ci
dependencies: []
type: feature
ordinal: 2000
workflow_history:
  - at: '2026-12-30T19:35:34Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Independently replay the pinned reservation proofs without reusing build outputs from the submission. Assess secondary kernel compatibility with Lean 4.19.0.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Add .github/workflows/independent-formal.yml with isolated inputs, pinned tools, logs and commit identifiers. Preserve existing required checks.
- [ ] #2 Check the approved theorem statements and axiom set. Exercise a valid proof, a mismatched statement and an unapproved axiom in disposable copies.
- [ ] #3 Distinguish same-kernel replay from a second implementation. Document compatibility and report unavailable checkers as NOT_RUN and infrastructure failures as ERROR. Never claim a pass for either.
<!-- AC:END -->
