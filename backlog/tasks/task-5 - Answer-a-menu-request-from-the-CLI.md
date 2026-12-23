---
id: TASK-5
title: Answer a menu request from the CLI
status: To Do
assignee: []
created_date: '2026-12-20T13:05:26Z'
updated_date: '2026-12-23T13:23:14Z'
field_updated_at:
  content: '2026-12-23T13:23:14.577Z'
labels: []
milestone: m-2
dependencies:
  - TASK-4
references:
  - SPEC.md
ordinal: 5000
workflow_history:
  - at: '2026-12-20T13:05:26Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Walk through the original cafe graph together. Agree on the provider and model before wiring the first tool. If the provider cannot call tools, revisit supported Codex sign-in options with the user.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A menu request goes from the CLI through the model to get_menu and back to the customer.
- [ ] #2 The user can locate the tool request, the Python function and its result during review.
- [ ] #3 The CLI can display the menu without Rich, and the agent can handle the request without importing terminal code.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Build the plain text CLI first. Keep terminal input and output outside the graph, tools and persistence. Use the chosen OpenAI-compatible provider. Agree on the model and verify tool calling at implementation time.
<!-- SECTION:NOTES:END -->
