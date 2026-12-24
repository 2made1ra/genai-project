---
id: TASK-9
title: Follow the demo order in Langfuse
status: Review
assignee:
  - '@codex'
created_date: '2026-12-20T13:05:27Z'
updated_date: '2026-12-24T12:18:34Z'
field_updated_at:
  status: '2026-12-24T12:11:09.265Z'
  assignee: '2026-12-24T11:53:37.979Z'
  content: '2026-12-24T12:18:34.289Z'
labels: []
milestone: m-3
dependencies:
  - TASK-8
references:
  - SPEC.md
modified_files:
  - pyproject.toml
  - uv.lock
  - .env.example
  - src/moka/tracing.py
  - src/moka/cli.py
  - src/moka/config.py
  - compose.yaml
  - tests/test_menu_cli.py
  - GUIDE.md
ordinal: 9000
workflow_history:
  - at: '2026-12-20T13:05:27Z'
    status: To Do
  - at: '2026-12-24T11:53:37Z'
    from: To Do
    status: In Progress
  - at: '2026-12-24T12:11:09Z'
    from: In Progress
    status: Review
    checked: {ac: [1, 2, 3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Show how the agent handled a real conversation. Revisit the optional frontend with the user after the CLI demo.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Langfuse shows the model and tool calls for the demo conversation.
- [x] #2 The tool sequence in the traces matches the terminal log.
- [x] #3 Use the conversation thread_id as session_id. Verify one trace per graph.invoke including resumption and observations for model and tool calls, including deterministic place_order.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Approved single block. Add Langfuse Cloud settings and LangChain callback tracing with session_id equal to thread_id for every invoke including resume. Verify model, tool and graph-only checkout observations against Loguru using the synthetic SPEC.md demo and minimal offline make test coverage. Check Cloud only with configured credentials and authorization. Review changes and draft Step 17.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Cloud is the first choice if the practice notebook confirms the hosting approach and the plan fits the demo. Local Docker is the fallback. Use synthetic demo inputs and keep credentials out of telemetry.

The notebook confirms Cloud. Use Langfuse Cloud Hobby for the demo, with local Docker only as fallback. Revisit the web dashboard separately after the terminal demo. The user is considering a chat view alongside the currently executing code, logs and traces. No dashboard work in this milestone.

Resumed after Cloud registration. The user reported adding credentials to the local environment file. Langfuse SDK 5.3.0 is installed. Use a fresh callback per invoke to separate interrupt and resume traces within the same session.

Implemented optional Langfuse Cloud tracing, fresh callback per invoke, scoped session propagation and flush on exit. Native LangGraph place_order node is an observation, not an LLM tool. Fixed the test model name after a warning. Offline make test passed 8 tests in 0.391 s. One scripted demo verified 10 traces including both resumes against Loguru using in-memory export. User authorized one isolated synthetic live order and a Cloud API check for that session.

One authorized make run in a separate temporary working directory and SQLite completed the full synthetic SPEC.md conversation. Two oat lattes totaled 900 cents. After clearing, refusal preserved the espresso and approval completed one 250-cent order. Scoped Langfuse Cloud Observations API v2 verified 75 observations in 10 traces, 14 generations, every session ID equal to the demo thread ID. Eight tool calls and the graph-only place_order node matched Loguru after separating confirmation status changes. Both resumes had zero generations. No dashboard, Docker or second paid run. Next — review the Step 17 draft. Self-check deferred until the end.

Final review isolated inherited environment variables in all offline CLI tests. Final make test passed 8/8 in 0.391 s. The place_order node records a verification attempt, while the success log confirms committed placement. Use a fresh SQLite for synthetic demos because traced model history can include the active conversation.

Saved the approved Step 17 in GUIDE.md, including the checkout diagram and six self-check questions. Proceeding to final required feature verification. Optional CLI design remains deferred.
<!-- SECTION:NOTES:END -->
