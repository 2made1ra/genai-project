---
id: TASK-10
title: Prepare each guide entry for user review
status: Done
assignee: []
created_date: '2026-12-20T13:15:38Z'
updated_date: '2026-12-23T13:28:45Z'
field_updated_at:
  status: '2026-12-23T13:28:45.881Z'
  content: '2026-12-23T13:28:45.881Z'
labels: []
milestone: m-1
dependencies: []
references:
  - rules/guide.md
  - .codex/agents/guide-writer.toml
modified_files:
  - AGENTS.md
  - rules/index.md
  - rules/workflow.md
  - rules/guide.md
  - rules/git.md
  - .codex/agents/guide-writer.toml
  - .agents/skills/project-git/SKILL.md
  - GUIDE.md
ordinal: 10000
workflow_history:
  - at: '2026-12-20T13:15:38Z'
    status: In Progress
  - at: '2026-12-20T13:16:15Z'
    from: In Progress
    status: Review
    checked: {ac: [1, 2]}
  - at: '2026-12-22T11:56:12Z'
    checked: {ac: [3]}
  - at: '2026-12-23T13:28:45Z'
    from: Review
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Build a reproducible guide alongside the project so the reader can follow the work without the chat. GUIDE.md is written directly in Russian.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 The guide-writer role uses GPT-6.3 Astra with medium reasoning effort and drafts each step for discussion.
- [x] #2 The workflow requires user approval of the entry before writing it and separate review of the complete change before a commit.
- [x] #3 The user approves the first entry in GUIDE.md.
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
The named role was unavailable in the current session. A subagent with the matching instructions, model and effort drafted the first entry in Russian. No guide entry has been written.

Covered — the user accepted the choice of the Google and Kaggle BaristaBot lab, repository setup and launching the board with Make as guide topics. Demonstrated — approval of these topics gives no evidence of understanding the agent design. Open — the first draft needs revision after discussing the assignment, six tools, architecture, logging and Langfuse. Next — continue TASK-4, then discuss the revised Russian wording before writing GUIDE.md.

Required for the later Russian guide — compare one persistent thread with history trimming against one thread per order. The persistent thread simplifies startup but carries context between orders. Explain our choice to isolate each order, the cost of saving and recovering thread_id, and how SQLite keeps completed orders independently of conversation history. Discuss the wording with the user before writing.

The user approved the full Agent Loop walkthrough. The guide writer saved it in GUIDE.md with the diagrams, component roles, empty tool_calls example, and while True pseudocode. The setup and thread comparison sections remain pending. Review the combined changes before any commit.

The user approved Step 2 on State. GUIDE.md now includes both diagrams, the latte message sequence, the partial agent_node update, field merge examples and the distinction between thread_id and order records. Next topic for discussion — Persistence.

The user approved Step 3 on Persistence. GUIDE.md now includes four diagrams, SQLite checkpointer setup and graph.invoke, CLI restart behavior, alternatives and their trade-offs. The example is illustrative and has not been run.

Step 4 approved and saved in GUIDE.md. It covers the HITL diagrams, Command creation versus invocation, y/n handling, deterministic placement, refusal, changed carts, and recovery after a CLI restart. Examples are illustrative and untested.

Step 5 on Observability is in GUIDE.md. It covers the approved eight topics, including the Session, Trace and Observation hierarchy, callback setup, the HITL trace split and diagnosis by comparing inputs and outputs. Runtime behavior is pending implementation.

The user approved Step 0. GUIDE.md now opens with the assignment, the Google and Kaggle lab adaptation and the local Backlog.md setup using Make. Steps 1 through 5 are unchanged. Next — review the combined diff before committing.

Updated the approved guide for MOKA. Step 0 identifies the source lab. Step 5 separates the plain CLI demo from the optional fantasy RPG presentation.

The user accepted the milestone and guide. Next — continue the same review and approval process for m-2, TASK-5.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Configured guide-writer with GPT-6.3 Astra and medium effort. The user reviewed and approved steps 0 through 5 in GUIDE.md and the separate approval process for commits. Runtime examples await implementation.
<!-- SECTION:FINAL_SUMMARY:END -->
