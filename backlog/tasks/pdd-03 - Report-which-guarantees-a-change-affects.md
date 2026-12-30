---
id: PDD-03
title: Report which guarantees a change affects
status: To Do
assignee: []
created_date: '2026-12-30T19:35:35Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Compare base and head proof graphs to identify affected theorems and requirements during review. Keep full verification enabled while validating impact detection.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Traverse reverse dependencies across both graphs for changed or removed declarations. Report dependency paths, requirement IDs and changes to mapped contracts or requirements.
- [ ] #2 Provide Python and Java impact reports and compare their results on shared, unrelated, deleted and renamed declaration fixtures.
- [ ] #3 Flag missing graphs or toolchain mismatches as requiring full review. Show that changing reserve affects all three mapped requirements without implying a proof of concurrency.
<!-- AC:END -->
