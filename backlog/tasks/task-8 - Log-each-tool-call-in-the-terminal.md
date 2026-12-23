---
id: TASK-8
title: Log each tool call in the terminal
status: To Do
assignee: []
created_date: '2026-12-20T13:05:26Z'
updated_date: '2026-12-23T13:23:14Z'
field_updated_at:
  content: '2026-12-23T13:23:14.707Z'
labels: []
milestone: m-3
dependencies:
  - TASK-7
references:
  - SPEC.md
ordinal: 8000
workflow_history:
  - at: '2026-12-20T13:05:26Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make tool selection visible during the defense.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Every tool invocation in the demo prints the selected tool name, including repeated calls.
- [ ] #2 Each invocation reports tool and status. A confirmation can transition from pending to approved or declined without counting a second model request.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Try Loguru for concise tool logs in the plain text CLI. Keep detailed execution data in traces. The optional Rich presentation comes after the demo.
<!-- SECTION:NOTES:END -->
