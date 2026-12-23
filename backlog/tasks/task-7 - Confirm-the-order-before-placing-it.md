---
id: TASK-7
title: Confirm the order before placing it
status: To Do
assignee: []
created_date: '2026-12-20T13:05:26Z'
updated_date: '2026-12-23T13:04:43Z'
field_updated_at:
  content: '2026-12-23T13:04:43.104Z'
labels: []
milestone: m-2
dependencies:
  - TASK-6
references:
  - SPEC.md
ordinal: 7000
workflow_history:
  - at: '2026-12-20T13:05:26Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give the customer a chance to review the simulated order before checkout.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 confirm_order presents the current drinks for approval.
- [ ] #2 place_order only completes an order the customer has confirmed.
- [ ] #3 A completed order and its items remain in orders and order_items after restart and are excluded from the active cart.
- [ ] #4 Successful checkout closes the conversation and retains its history. On restart the CLI does not resume completed conversations or offer archive browsing.
- [ ] #5 The CLI accepts only y or n at confirmation. On n the same conversation continues with the cart intact.
- [ ] #6 On y the graph calls place_order directly without a model decision. A changed cart requires fresh approval. The model cannot call place_order directly.
- [ ] #7 After successful checkout, the next conversation has a new thread_id and starts with an empty cart.
- [ ] #8 If the CLI restarts while awaiting confirmation, it shows the saved cart and y/n prompt for the same thread before accepting a new message. The answer resumes the pending confirmation without requesting confirm_order again or duplicating the order.
<!-- AC:END -->
