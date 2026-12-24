---
id: TASK-11
title: Add optional fantasy RPG animations to the MOKA terminal
status: Review
assignee:
  - '@codex'
created_date: '2026-12-23T13:23:15Z'
updated_date: '2026-12-24T13:54:48Z'
field_updated_at:
  status: '2026-12-24T13:45:32.349Z'
  assignee: '2026-12-24T13:09:32.930Z'
  content: '2026-12-24T13:54:48.974Z'
labels: []
dependencies:
  - TASK-9
references:
  - SPEC.md
modified_files:
  - Makefile
  - SPEC.md
  - pyproject.toml
  - uv.lock
  - src/moka/cli.py
  - src/moka/terminal/__init__.py
  - src/moka/terminal/activity.py
  - src/moka/terminal/art.py
  - src/moka/terminal/portrait.bin
  - src/moka/terminal/receipts.py
  - src/moka/terminal/screen.py
  - tests/test_menu_cli.py
  - tests/test_terminal.py
  - src/moka/graph.py
  - src/moka/prompts.py
  - GUIDE.md
  - src/moka/config.py
  - src/moka/menu.py
  - src/moka/storage.py
  - src/moka/tools.py
  - src/moka/tracing.py
priority: low
ordinal: 11000
workflow_history:
  - at: '2026-12-23T13:23:15Z'
    status: To Do
  - at: '2026-12-24T13:09:32Z'
    from: To Do
    status: In Progress
  - at: '2026-12-24T13:21:13Z'
    from: In Progress
    status: Review
    checked: {ac: [1, 2, 3]}
  - at: '2026-12-24T13:26:12Z'
    from: Review
    status: In Progress
  - at: '2026-12-24T13:31:41Z'
    from: In Progress
    status: Review
  - at: '2026-12-24T13:36:55Z'
    from: Review
    status: In Progress
  - at: '2026-12-24T13:41:23Z'
    from: In Progress
    status: Review
  - at: '2026-12-24T13:43:04Z'
    from: Review
    status: In Progress
  - at: '2026-12-24T13:45:32Z'
    from: In Progress
    status: Review
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
After the plain CLI and tracing demo, make the agent easier to follow during the defense with a lightweight Rich presentation of MOKA as a coffee alchemist.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 The optional ASCII character reacts to real model calls, tool execution, pending approval, success and errors. It shows checkout success only after place_order succeeds.
- [x] #2 The plain text CLI still supports the full demo without Rich or animation code.
- [x] #3 Both interfaces use the same agent. Switching presentation leaves tool selection, order state, confirmation, logging and tracing unchanged.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Add the two approved animated views via make run-tui and make run-ascii. Keep make run plain. Package the approved frames, use real events and structured results for tool details and the Russian menu, and verify offline including checkout.

Apply user screenshot feedback. Move a small animated ASCII status mascot next to input, condense tool activity, improve TUI spacing, and check wide and small terminals offline.

Keep the ASCII mascot beside input and distinguish actions with richer animated poses and props. After a successful addition, offer more items or checkout in all views. Preserve explicit approval after cart review and verify offline.

Expand Ctrl+T in both animated views. Use actual ordered model and tool callbacks, optional token usage, measured timing, safe structured arguments and results, checkout transitions and per-turn totals. Keep compact mode and the shared agent unchanged. Verify offline.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
User selected option B, a Rich chat with animated coffee alchemist and styled tool events. Preview animations and tool output first using simulated data. Keep CLI, model, tools, dependencies and persistence unchanged until the user approves the design. Open — character style and presentation of tool results.

User prefers pixel art. Refine an original elder alchemist with a new palette and distinctive animated gestures per event. Demonstrate Unicode half-block rendering in a standalone preview before seeking approval for CLI integration. The existing app and dependencies stay unchanged.

Preview revision only. Use the supplied grey wizard and candlelit archive references. Distinguish research (read a parchment and inspect a ring) from showing a menu (present a chalkboard to the guest). Keep other gestures. Open — visual approval before any interface changes.

User approved the grey wizard, archive and distinct menu and research gestures. Next preview tool calls and results for the same simulated order in a full-screen TUI with animated pixel art and a compact terminal transcript with ASCII shading. Open — presentation choice and integration approval. No live calls or application changes.

User approved both interfaces and implementation. Show the complete ASCII menu in the review.

User requested a dedicated src/moka/terminal package for the animated views so agent modules stay easy to navigate. Keep the shared session and plain entry point in cli.py.

Implemented both animated terminal views in src/moka/terminal with shared graph, Loguru events, Langfuse callbacks, SQLite and plain CLI. Verified all 14 offline tests including a single get_menu for repeated full menu requests, filtered replies, and decline then approval of a two-item order. Separate PTY check verified switching views, Cyrillic input and clean exit. No paid calls. Open — user review and approval of GUIDE.md step 20. Self-check questions deferred as agreed.

Revised after screenshot review. ASCII now has a 13x5 animated status mascot by input and a full-width transcript. Both modes show compact tool results, separate priced menu replies, and spaced message groups. Verified 14 offline tests with synthetic model responses. Captured 204x67 layouts, checked 80x24 scrolling, short tool reactions and 22x5 y/n visibility. Restored turns show the recorded confirmation request and refusal text without replaying live events. Open — user review and revised GUIDE.md step 20 approval.

Retained the prompt-side mascot and drew two distinct 21x6 poses per ASCII state. Successful additions now end with one shared next-step question, even on a post-save model failure. Checkout still requires a later customer request, cart review and explicit y/n. Animated views omit interim prose accompanying tool calls. All 14 offline tests passed including 11 pose pairs, fast feedback, single post-add question and checkout. No provider requests. Open — updated user review and GUIDE.md step 20 approval.

Translated SYSTEM_PROMPT into Russian, preserving tool and field names and existing cart and checkout instructions. Static review only. Model behavior after translation remains unverified. Next — user review and approval of GUIDE.md step 20.

Saved the approved Russian system prompt paragraph in GUIDE.md step 20. Terminal view documentation remains open for review.

Implemented expanded Ctrl+T in ASCII and TUI. Model and tool callbacks supply durations, usage when available, ordered decisions and safe structured results. Checkout traces separate the actual interrupt, customer decision and graph placement. Measured graph totals omit user wait time. Restored history omits unobserved timing. All 14 offline tests passed, including unchanged call counts and approval chronology. No paid requests. Open — review the terminal interface and approve the combined GUIDE.md step 21.

Saved approved GUIDE.md step 21 covering terminal modes, callback timing and menu reuse. Self-check questions remain optional. The user requested short function docstrings throughout the application and tests before publication.

Added short English docstrings to the remaining 167 application and test functions, preserving the existing tool descriptions. All 14 offline tests passed at the final review. No live provider calls.
<!-- SECTION:NOTES:END -->
