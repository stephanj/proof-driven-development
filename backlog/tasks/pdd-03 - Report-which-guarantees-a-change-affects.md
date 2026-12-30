---
id: PDD-03
title: Report which guarantees a change affects
status: Done
assignee: []
created_date: '2026-12-30T19:35:35Z'
updated_date: '2026-12-30T19:51:06Z'
field_updated_at:
  status: '2026-12-30T19:51:06.634Z'
  content: '2026-12-30T19:51:06.634Z'
labels:
  - proof-auditing
  - impact
dependencies:
  - PDD-01
type: feature
ordinal: 3000
workflow_history:
  - at: '2026-12-30T19:35:35Z'
    status: To Do
  - at: '2026-12-30T19:46:17Z'
    from: To Do
    status: In Progress
  - at: '2026-12-30T19:51:06Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2, 3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Compare base and head proof graphs to identify affected theorems and requirements during review. Keep full verification enabled while validating impact detection.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Traverse reverse dependencies across both graphs for changed or removed declarations. Report dependency paths, requirement IDs and changes to mapped contracts or requirements.
- [x] #2 Provide Python and Java impact reports and compare their results on shared, unrelated, deleted and renamed declaration fixtures.
- [x] #3 Flag missing graphs or toolchain mismatches as requiring full review. Show that changing reserve affects all three mapped requirements without implying a proof of concurrency.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Added versioned graph snapshots and matching Python and Java reports with reverse paths in each revision. All eight impact tests and four graph tests pass. A disposable reserve edit flagged REQ-001 through REQ-003 and excluded concurrency. Full verification remains required.
<!-- SECTION:FINAL_SUMMARY:END -->
