---
id: TASK-2
title: Configure the local Backlog.md board
status: Done
assignee: []
created_date: '2026-12-19T13:41:06Z'
updated_date: '2026-12-19T13:44:36Z'
field_updated_at:
  status: '2026-12-19T13:44:36.069Z'
  content: '2026-12-19T13:44:36.069Z'
labels: []
milestone: m-0
dependencies: []
references:
  - backlog/config.yml
  - Makefile
ordinal: 2000
workflow_history:
  - at: '2026-12-19T13:41:06Z'
    status: In Progress
  - at: '2026-12-19T13:42:34Z'
    from: In Progress
    status: Review
    checked: {ac: [1, 2]}
  - at: '2026-12-19T13:44:36Z'
    from: Review
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Track milestones in the repository so work can resume from the board.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Backlog.md is a pinned project dependency and the board shows To Do, In Progress, Review and Done.
- [x] #2 Auto-open, auto-commit and remote operations are off.
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Verified the four columns in the local UI and listed tasks through Make. The board uses the pinned project installation with automatic Git operations off.
<!-- SECTION:FINAL_SUMMARY:END -->
