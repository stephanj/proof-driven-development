---
id: PDD-06
title: Run independent Codex and Claude Code reviews
status: To Do
assignee: []
created_date: '2026-12-30T19:35:36Z'
labels:
  - proof-auditing
  - agents
dependencies:
  - PDD-03
  - PDD-04
type: feature
ordinal: 6000
workflow_history:
  - at: '2026-12-30T19:35:36Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Separate implementation, proof generation, specification review and counterexample search. Use the impact report and mutation fixtures to give reviewers a reproducible scope.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Define agent roles and an opt-in runner with isolated worktrees, bounded retries, time limits and a usage budget. Reviewers cannot change approved inputs or approve their own work.
- [ ] #2 Demonstrate a last-seat defect and a correct control. Save counterexamples with reproduction commands and compare agent findings with deterministic checks.
- [ ] #3 Provide a credential-free fixture run. Mark unavailable live reviews NOT_RUN and route changes to business assumptions to a human reviewer.
<!-- AC:END -->
