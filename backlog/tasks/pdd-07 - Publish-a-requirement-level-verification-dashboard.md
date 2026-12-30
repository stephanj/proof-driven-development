---
id: PDD-07
title: Publish a requirement-level verification dashboard
status: To Do
assignee: []
created_date: '2026-12-30T19:35:36Z'
labels:
  - proof-auditing
  - reporting
dependencies:
  - PDD-05
type: feature
ordinal: 7000
workflow_history:
  - at: '2026-12-30T19:35:36Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Generate a standalone HTML report from the Software Bill of Proofs so reviewers can inspect the evidence behind each release.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Show all seven requirements, commit, evidence scope, dependencies, assumptions and linked checker logs. Keep test-only rows distinct from formal proofs.
- [ ] #2 Render PASS, FAIL, ERROR and NOT_RUN with text and accessible styling. Reject invalid or stale input and escape untrusted evidence text.
- [ ] #3 Publish the report as a CI artifact and test it offline with passing, failing and incomplete records. Ensure the summary agrees with the manifest.
<!-- AC:END -->
