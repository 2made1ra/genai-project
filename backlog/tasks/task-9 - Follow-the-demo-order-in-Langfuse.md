---
id: TASK-9
title: Follow the demo order in Langfuse
status: To Do
assignee: []
created_date: '2026-12-20T13:05:27Z'
updated_date: '2026-12-23T12:49:52Z'
field_updated_at:
  content: '2026-12-23T12:49:52.536Z'
labels: []
milestone: m-3
dependencies:
  - TASK-8
references:
  - SPEC.md
ordinal: 9000
workflow_history:
  - at: '2026-12-20T13:05:27Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Show how the agent handled a real conversation. Revisit the optional frontend with the user after the CLI demo.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Langfuse shows the model and tool calls for the demo conversation.
- [ ] #2 The tool sequence in the traces matches the terminal log.
- [ ] #3 Use the conversation thread_id as session_id. Verify one trace per graph.invoke including resumption and observations for model and tool calls, including deterministic place_order.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Cloud is the first choice if the practice notebook confirms the hosting approach and the plan fits the demo. Local Docker is the fallback. Use synthetic demo inputs and keep credentials out of telemetry.

The notebook confirms Cloud. Use Langfuse Cloud Hobby for the demo, with local Docker only as fallback. Revisit the web dashboard separately after the terminal demo. The user is considering a chat view alongside the currently executing code, logs and traces. No dashboard work in this milestone.
<!-- SECTION:NOTES:END -->
