---
id: PDD-08
title: Document and reproduce the proof auditing lab
status: Done
assignee: []
created_date: '2026-12-30T19:35:36Z'
updated_date: '2026-12-30T20:35:23Z'
field_updated_at:
  status: '2026-12-30T20:35:23.220Z'
  content: '2026-12-30T20:35:23.220Z'
labels:
  - proof-auditing
  - docs
dependencies:
  - PDD-06
  - PDD-07
type: docs
ordinal: 8000
workflow_history:
  - at: '2026-12-30T19:35:36Z'
    status: To Do
  - at: '2026-12-30T20:28:59Z'
    from: To Do
    status: In Progress
  - at: '2026-12-30T20:35:23Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2, 3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Extend the existing Devoxx lab so a developer can follow a requirement from its approved specification to the evidence for one commit.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Update README.md, docs/LAB.md, diagrams, relevant ADRs and docs/DOTNET.md. Explain the trust boundary, verifier compatibility and which parts of the .NET version are proposed.
- [x] #2 Document clean-checkout commands for the baseline, a semantic mutation, dependency impact, replay, agent review, manifest and dashboard. Include a path without AI credentials.
- [x] #3 Run the walkthrough and check links. Record tool versions, measured outcomes and unavailable steps. Demonstrate why a passing model proof alone cannot establish Java or HTTP correctness.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Documented and exercised the credential-free walkthrough at 4b9689e. See docs/evidence/proof-audit.md for tool versions, the two distinct Java and HTTP counterexamples, 40 mutation outcomes, 36 controlled outcomes, 43 audit tests and the partial SBOP. Checked local links, anchors, diagrams and offline dashboard navigation. CI publication remains tracked by PDD-02, PDD-05 and PDD-07.
<!-- SECTION:FINAL_SUMMARY:END -->
