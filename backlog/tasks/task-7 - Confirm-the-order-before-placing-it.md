---
id: TASK-7
title: Confirm the order before placing it
status: Review
assignee:
  - '@codex'
created_date: '2026-12-20T13:05:26Z'
updated_date: '2026-12-24T13:58:45Z'
field_updated_at:
  status: '2026-12-24T11:40:54.152Z'
  assignee: '2026-12-24T11:37:36.217Z'
  content: '2026-12-24T13:58:45.501Z'
labels: []
milestone: m-2
dependencies:
  - TASK-6
references:
  - SPEC.md
modified_files:
  - src/moka/graph.py
  - src/moka/tools.py
  - src/moka/prompts.py
  - src/moka/cli.py
  - src/moka/storage.py
  - tests/test_menu_cli.py
  - GUIDE.md
ordinal: 7000
workflow_history:
  - at: '2026-12-20T13:05:26Z'
    status: To Do
  - at: '2026-12-24T11:37:36Z'
    from: To Do
    status: In Progress
  - at: '2026-12-24T11:40:54Z'
    from: In Progress
    status: Review
    checked: {ac: [1, 2, 3, 4, 5, 6, 7, 8, 9]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give the customer a chance to review the simulated order before checkout.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 confirm_order presents the current drinks for approval.
- [x] #2 place_order only completes an order the customer has confirmed.
- [x] #3 A completed order and its items remain in orders and order_items after restart and are excluded from the active cart.
- [x] #4 Successful checkout closes the conversation and retains its history. On restart the CLI does not resume completed conversations or offer archive browsing.
- [x] #5 The CLI accepts only y or n at confirmation. On n the same conversation continues with the cart intact.
- [x] #6 On y the graph calls place_order directly without a model decision. A changed cart requires fresh approval. The model cannot call place_order directly.
- [x] #7 After successful checkout, the next conversation has a new thread_id and starts with an empty cart.
- [x] #8 If the CLI restarts while awaiting confirmation, it shows the saved cart and y/n prompt for the same thread before accepting a new message. The answer resumes the pending confirmation without requesting confirm_order again or duplicating the order.
- [x] #9 The checkout prompt shows the total alongside the items. A change in the total requires fresh confirmation.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Approved single block. Route model requests for confirm_order through a checkpointed nonempty snapshot and a dedicated LangGraph interrupt. CLI renders localized cart and total, resumes with y/n on the same thread including after restart. On refusal keep the cart. On approval compare all order data and complete the order and conversation atomically in SQLite under graph control. Request fresh confirmation after changes. Switch to a new thread after completion. Verify offline with minimal make test cases and prepare the guide draft.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Implemented checkpointed confirm_order, interrupt-specific CLI resume, graph-only placement and atomic SQLite snapshot verification. Review identified and resolved an outdated prompt risk across two CLI instances. Final make test passed all six offline cases in 0.275 s with a mocked model and temporary SQLite. Checked restart, invalid input, decline, hidden place_order, full reapproval on milk or total changes, stale prompt ID, retained rows/history and fresh thread. No live provider or Docker checks for this step. Next — review and approve Step 15 before saving. Self-check deferred. Next milestone m-3 starts with TASK-8 tool logs. No commit or push approved.

Saved — user-approved GUIDE.md Step 15 covers the checkout flow, interrupt IDs, snapshot checks and deferred self-checks. User requested continuing to m-3 TASK-8 with Loguru in this chat.

Covered — post-add declines can end the turn without checkout. User chose a context-specific finish_adding tool with graph-managed state and model interpretation. Keep explicit y/n and avoid a separate classification request. Next — review routing and offline regression.

Review — finish_adding is a model-facing alias for confirm_order. The graph owns awaiting_more_items and preserves explicit y/n. All 15 offline tests passed, including restart and decline. Open — live model interpretation unverified. Next — user review and GUIDE.md Step 22 approval.
<!-- SECTION:NOTES:END -->
