---
id: TASK-11
title: Add optional fantasy RPG animations to the MOKA terminal
status: To Do
assignee: []
created_date: '2026-12-23T13:23:15Z'
labels: []
dependencies:
  - TASK-9
references:
  - SPEC.md
priority: low
ordinal: 11000
workflow_history:
  - at: '2026-12-23T13:23:15Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
After the plain CLI and tracing demo, make the agent easier to follow during the defense with a lightweight Rich presentation of MOKA as a coffee alchemist.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 The optional ASCII character reacts to real model calls, tool execution, pending approval, success and errors. It shows checkout success only after place_order succeeds.
- [ ] #2 The plain text CLI still supports the full demo without Rich or animation code.
- [ ] #3 Both interfaces use the same agent. Switching presentation leaves tool selection, order state, confirmation, logging and tracing unchanged.
<!-- AC:END -->
