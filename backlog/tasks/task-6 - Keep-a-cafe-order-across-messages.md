---
id: TASK-6
title: Keep a cafe order across messages
status: To Do
assignee: []
created_date: '2026-12-20T13:05:26Z'
updated_date: '2026-12-23T13:04:46Z'
field_updated_at:
  content: '2026-12-23T13:04:46.988Z'
labels: []
milestone: m-2
dependencies:
  - TASK-5
references:
  - SPEC.md
ordinal: 6000
workflow_history:
  - at: '2026-12-20T13:05:26Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Use a repeat order to show what the conversation remembers and what the order contains.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 An order followed by another one like it gives get_order two matching drinks.
- [ ] #2 clear_order empties the order for the current session.
- [ ] #3 After adding a latte and restarting the CLI, get_order returns the same active order from SQLite without adding a second latte.
- [ ] #4 A menu or recommendation request creates no order. After a restart the same active conversation and its messages are available before any item is added.
- [ ] #5 The first successful add_to_order creates the linked order. Later additions use the same order, including after a restart.
- [ ] #6 Conversation lookup is scoped to the local user. Each user can have at most one active conversation.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Use one local demo user without account switching or authentication. In SQLite, link conversations to users and store thread_id on the conversation. On restart find the active conversation for that user, restore its thread and load its optional cart without replaying tool calls. Create the linked order only on the first successful addition.
<!-- SECTION:NOTES:END -->
