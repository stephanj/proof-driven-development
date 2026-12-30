---
id: PDD-04
title: Test whether the specification captures ticket behaviour
status: Done
assignee: []
created_date: '2026-12-30T19:35:35Z'
updated_date: '2026-12-30T19:42:28Z'
field_updated_at:
  status: '2026-12-30T19:42:28.381Z'
  content: '2026-12-30T19:42:28.381Z'
labels:
  - proof-auditing
  - mutations
dependencies: []
type: feature
ordinal: 4000
workflow_history:
  - at: '2026-12-30T19:35:35Z'
    status: To Do
  - at: '2026-12-30T19:39:03Z'
    from: To Do
    status: In Progress
  - at: '2026-12-30T19:42:28Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2, 3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Extend the existing controlled experiments with semantic mutations. Separate a textual freeze rejection from evidence that the underlying rule detects a defect.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Add disposable fixtures under verification/mutations/ for admitting one extra seat, refusing the last available seat, and excluding capacity zero. Include an equivalent proof rewrite as a passing control.
- [x] #2 Check independent examples for zero, 2699 of 2700, sold out and the Java int boundary. Record expected and observed outcomes separately for the freeze, Lean, OpenJML and oracle where applicable.
- [x] #3 Keep Python and Java experiment results aligned. Report surviving mutations and distinguish tool errors from detected defects. Leave approved inputs and baselines untouched.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
All 40 expected outcomes matched across five scenarios using Java 27, Lean 4.19.0 and OpenJML 21.0.29. The extra seat, last-seat refusal and zero-capacity exclusion were detected. Both controls passed. Five harness tests passed.
<!-- SECTION:FINAL_SUMMARY:END -->
