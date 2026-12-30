---
id: PDD-04
title: Test whether the specification captures ticket behaviour
status: To Do
assignee: []
created_date: '2026-12-30T19:35:35Z'
labels:
  - proof-auditing
  - mutations
dependencies: []
type: feature
ordinal: 4000
workflow_history:
  - at: '2026-12-30T19:35:35Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Extend the existing controlled experiments with semantic mutations. Separate a textual freeze rejection from evidence that the underlying rule detects a defect.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Add disposable fixtures under verification/mutations/ for admitting one extra seat, refusing the last available seat, and excluding capacity zero. Include an equivalent proof rewrite as a passing control.
- [ ] #2 Check independent examples for zero, 2699 of 2700, sold out and the Java int boundary. Record expected and observed outcomes separately for the freeze, Lean, OpenJML and oracle where applicable.
- [ ] #3 Keep Python and Java experiment results aligned. Report surviving mutations and distinguish tool errors from detected defects. Leave approved inputs and baselines untouched.
<!-- AC:END -->
