---
id: PDD-06
title: Run independent Codex and Claude Code reviews
status: Done
assignee: []
created_date: '2026-12-30T19:35:36Z'
updated_date: '2026-12-30T19:57:36Z'
field_updated_at:
  status: '2026-12-30T19:57:36.845Z'
  content: '2026-12-30T19:57:36.845Z'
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
  - at: '2026-12-30T19:54:49Z'
    from: To Do
    status: In Progress
  - at: '2026-12-30T19:57:36Z'
    from: In Progress
    status: Done
    checked: {ac: [1, 2, 3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Separate implementation, proof generation, specification review and counterexample search. Use the impact report and mutation fixtures to give reviewers a reproducible scope.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Define agent roles and an opt-in runner with isolated worktrees, bounded retries, time limits and a usage budget. Reviewers cannot change approved inputs or approve their own work.
- [x] #2 Demonstrate a last-seat defect and a correct control. Save counterexamples with reproduction commands and compare agent findings with deterministic checks.
- [x] #3 Provide a credential-free fixture run. Mark unavailable live reviews NOT_RUN and route changes to business assumptions to a human reviewer.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Implemented optional isolated Codex and Claude Code review packets with bounded calls, timeouts, retries and human-only decisions. The offline control and last-seat mutation agreed with executable checks. Nine tests and 36 controlled verification outcomes passed. Live providers NOT_RUN. Local CLI stand-ins exercised the opt-in path.
<!-- SECTION:FINAL_SUMMARY:END -->
