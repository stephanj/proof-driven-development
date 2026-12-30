---
id: PDD-08
title: Document and reproduce the proof auditing lab
status: To Do
assignee: []
created_date: '2026-12-30T19:35:36Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Extend the existing Devoxx lab so a developer can follow a requirement from its approved specification to the evidence for one commit.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Update README.md, docs/LAB.md, diagrams, relevant ADRs and docs/DOTNET.md. Explain the trust boundary, verifier compatibility and which parts of the .NET version are proposed.
- [ ] #2 Document clean-checkout commands for the baseline, a semantic mutation, dependency impact, replay, agent review, manifest and dashboard. Include a path without AI credentials.
- [ ] #3 Run the walkthrough and check links. Record tool versions, measured outcomes and unavailable steps. Demonstrate why a passing model proof alone cannot establish Java or HTTP correctness.
<!-- AC:END -->
