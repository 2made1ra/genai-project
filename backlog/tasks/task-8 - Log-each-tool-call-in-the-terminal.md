---
id: TASK-8
title: Log each tool call in the terminal
status: Review
assignee:
  - '@codex'
created_date: '2026-12-20T13:05:26Z'
updated_date: '2026-12-24T11:54:06Z'
field_updated_at:
  status: '2026-12-24T11:50:49.921Z'
  assignee: '2026-12-24T11:47:41.853Z'
  content: '2026-12-24T11:54:06.112Z'
labels: []
milestone: m-3
dependencies:
  - TASK-7
references:
  - SPEC.md
modified_files:
  - pyproject.toml
  - uv.lock
  - src/moka/cli.py
  - src/moka/graph.py
  - tests/test_menu_cli.py
  - GUIDE.md
ordinal: 8000
workflow_history:
  - at: '2026-12-20T13:05:26Z'
    status: To Do
  - at: '2026-12-24T11:47:41Z'
    from: To Do
    status: In Progress
  - at: '2026-12-24T11:50:49Z'
    from: In Progress
    status: Review
    checked: {ac: [1, 2]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make tool selection visible during the defense.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Every tool invocation in the demo prints the selected tool name, including repeated calls.
- [x] #2 Each invocation reports tool and status. A confirmation can transition from pending to approved or declined without counting a second model request.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Add Loguru for concise CLI tool and status records. Log completed tool executions including repeats and errors, confirmation transitions without replay on resume, and graph-only placement. Keep terminal output independent of graph logic and omit all payloads. Verify through the minimal offline make test suite and propose a Step 16 guide draft.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Try Loguru for concise tool logs in the plain text CLI. Keep detailed execution data in traces. The optional Rich presentation comes after the demo.

Implemented Loguru 0.8.0 with scoped CLI stderr lines for each executed tool and graph-controlled checkout. Repeated calls are logged, restored history is not replayed, and confirmation transitions are distinct from model calls. Review addressed default handler duplication at TRACE. All seven offline tests passed, including final LOGURU_LEVEL=TRACE make test in 0.315 s. Real LangGraph and temporary SQLite, scripted model. No live provider or Docker run. Next — review Step 16 before saving and agree on TASK-9 Langfuse. Questions remain in the guide for optional later review.

Saved the user-approved Step 16 in GUIDE.md with the Loguru example and five deferred self-check questions. User agreed to proceed with TASK-9 Langfuse in this chat.
<!-- SECTION:NOTES:END -->
