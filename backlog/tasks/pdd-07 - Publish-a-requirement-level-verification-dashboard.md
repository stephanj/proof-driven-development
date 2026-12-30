---
id: PDD-07
title: Publish a requirement-level verification dashboard
status: In Progress
assignee: []
created_date: '2026-12-30T19:35:36Z'
updated_date: '2026-12-30T20:16:58Z'
field_updated_at:
  status: '2026-12-30T20:13:39.185Z'
  content: '2026-12-30T20:16:58.816Z'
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
  - at: '2026-12-30T20:13:39Z'
    from: To Do
    status: In Progress
  - at: '2026-12-30T20:16:58Z'
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Generate a standalone HTML report from the Software Bill of Proofs so reviewers can inspect the evidence behind each release.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Show all seven requirements, commit, evidence scope, dependencies, assumptions and linked checker logs. Keep test-only rows distinct from formal proofs.
- [x] #2 Render PASS, FAIL, ERROR and NOT_RUN with text and accessible styling. Reject invalid or stale input and escape untrusted evidence text.
- [ ] #3 Publish the report as a CI artifact and test it offline with passing, failing and incomplete records. Ensure the summary agrees with the manifest.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Standalone dashboard renders validated complete or partial SBOP evidence. Offline tests cover passing, failing, unavailable, error, altered and stale bundles. Verified log links at 375px and 1200px in offline Chromium. AC 3 remains open for publication. The staged PDD-02 workflow renders the report before uploading the PDD-05 bundle, pending independent human approval for the frozen .github/ configuration.
<!-- SECTION:NOTES:END -->
