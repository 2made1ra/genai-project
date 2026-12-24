---
id: TASK-6
title: Keep a cafe order across messages
status: Review
assignee:
  - '@codex'
created_date: '2026-12-20T13:05:26Z'
updated_date: '2026-12-24T12:37:26Z'
field_updated_at:
  status: '2026-12-24T12:35:57.761Z'
  assignee: '2026-12-24T11:31:11.513Z'
  content: '2026-12-24T12:37:26.183Z'
labels: []
milestone: m-2
dependencies:
  - TASK-5
references:
  - SPEC.md
modified_files:
  - .gitignore
  - .dockerignore
  - pyproject.toml
  - uv.lock
  - src/moka/storage.py
  - src/moka/cli.py
  - src/moka/graph.py
  - src/moka/tools.py
  - src/moka/prompts.py
  - tests/test_menu_cli.py
  - GUIDE.md
  - src/moka/menu.py
  - config/menu.yaml
  - SPEC.md
ordinal: 6000
workflow_history:
  - at: '2026-12-20T13:05:26Z'
    status: To Do
  - at: '2026-12-24T11:31:11Z'
    from: To Do
    status: In Progress
  - at: '2026-12-24T11:34:47Z'
    from: In Progress
    status: Review
    checked: {ac: [1, 2, 3, 4, 5, 6, 7, 8]}
  - at: '2026-12-24T12:31:23Z'
    from: Review
    status: In Progress
  - at: '2026-12-24T12:35:57Z'
    from: In Progress
    status: Review
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Use a repeat order to show what the conversation remembers and what the order contains.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 An order followed by another one like it gives get_order two matching drinks.
- [x] #2 clear_order empties the order for the current session.
- [x] #3 After adding a latte and restarting the CLI, get_order returns the same active order from SQLite without adding a second latte.
- [x] #4 A menu or recommendation request creates no order. After a restart the same active conversation and its messages are available before any item is added.
- [x] #5 The first successful add_to_order creates the linked order. Later additions use the same order, including after a restart.
- [x] #6 Conversation lookup is scoped to the local user. Each user can have at most one active conversation.
- [x] #7 The cart reflects the chosen milk and calculates the total from drink prices and quantities, including repeated drinks.
- [x] #8 Each item retains its unit price in cents, including any milk surcharge, from the time it was added even if menu prices change.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Approved single block. Use sqlite3 for users, conversations and orders in moka.db, and LangGraph SqliteSaver for checkpoint history keyed by the active thread. Resolve local user and thread outside tool arguments. Add add_to_order, get_order and clear_order. Validate drinks, count and milk before creating an order, retain exact unit prices, and restore history without replaying tools. Verify restart, isolation, totals and clearing with minimal offline make test cases. Review and propose the next GUIDE.md section before saving.

Use one add_to_order call with a list of drinks and one SQLite transaction. Ask once for unspecified milk on applicable drinks before changing the cart. A menu inquiry alone is not a choice. Use masculine first-person Russian. Verify multi-item and invalid additions offline, retaining checkout approval.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Use one local demo user without account switching or authentication. In SQLite, link conversations to users and store thread_id on the conversation. On restart find the active conversation for that user, restore its thread and load its optional cart without replaying tool calls. Create the linked order only on the first successful addition.

Implemented local sqlite3 Store and SqliteSaver in moka.db, session recovery via thread_id and three cart tools with trusted ToolRuntime. Simplified to one cart change per turn. Static review passed. make test passed all four offline tests in 0.081 s. Temporary DB across three CLI runs, scripted LLM: recommendation without order, restored 450-cent oat latte, repeat to 900 cents, clear retaining order ID. Separate tests cover active user isolation, invalid input and 450/550-cent frozen prices. Open — no live model interpretation check or Docker persistence verification. Next — review Step 14 draft and agree on TASK-7. Self-check deferred to project end.

Saved — user-approved Step 14, including diagram, worked example and five self-check questions. User accepted the implementation for progression to TASK-7. No live checks or commit requested.

Covered — live session review. The prompt explicitly asks which drink to add first. The tool takes one line and the graph disables tools after one mutation. Langfuse showed separate successful additions on different turns, and SQLite confirmed the final amounts. MOKA has no grammatical gender instruction. Next — agree on contextual milk selection for a single multi-item addition and masculine Russian self-reference.

User decision — ask for missing milk, even after a menu inquiry about a particular milk. Keep explicit milk choices, including an unambiguous repeat. One clarification can cover all unresolved drinks.

Implemented one list-valued add_to_order with full validation before one SQLite transaction. Removed implicit Whole milk and set masculine Russian self-reference. Static review found no blocker. UV_OFFLINE=1 make test passed 11/11, including an unchanged cart for invalid later lines. One authorized isolated Polza.ai smoke showed one milk clarification after browsing, one successful batch addition, masculine wording and a 1350-cent cart with two rows. Checkout covered offline only. Open — model infers user choices and wording. Next — review Step 19. Self-check remains deferred.

Saved the user-approved Step 19 in GUIDE.md with the multi-drink example and two self-check questions. Self-check remains deferred. Next — review the changes before any commit.
<!-- SECTION:NOTES:END -->
