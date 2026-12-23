---
id: TASK-4
title: Agree on the agent use case and tools
status: Done
assignee: []
created_date: '2026-12-19T13:41:06Z'
updated_date: '2026-12-23T13:28:46Z'
field_updated_at:
  status: '2026-12-23T13:28:46.012Z'
  content: '2026-12-23T13:28:46.012Z'
labels: []
milestone: m-1
dependencies: []
references:
  - SPEC.md
modified_files:
  - SPEC.md
  - rules/workflow.md
  - AGENTS.md
  - rules/index.md
  - rules/learning.md
  - .agents/skills/project-backlog/SKILL.md
ordinal: 4000
workflow_history:
  - at: '2026-12-19T13:41:06Z'
    status: To Do
  - at: '2026-12-20T13:04:49Z'
    from: To Do
    status: In Progress
  - at: '2026-12-20T13:05:49Z'
    from: In Progress
    status: Review
    checked: {ac: [1, 2]}
  - at: '2026-12-23T13:28:46Z'
    from: Review
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Discuss the university project with the user after repository review. Keep the agreement in SPEC.md.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 The user approves a use case, at least three tools and sample requests showing tool choice.
- [x] #2 Agree on logging, tracing and whether to include conversation memory.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Record the agreed MOKA scope, outline the review steps and prepare the milestones for review.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
The user approved BaristaBot with six tools, session memory, a tool-calling provider, per-call logging and Langfuse. Review each step together before starting the next. The CLI and tracing plan is in TASK-5 through TASK-9.

Covered — the agent track requires request-based selection among at least three tools, logging the selected tool and showing runs in LangSmith or Langfuse. Memory is recommended. Demonstrated — no teach-back yet. Open — tool selection, the six tool contracts, architecture, memory, state, logging and tracing. Next — discuss which tool to use to check whether a latte is already in the current order and why. Continue with oral explanations and code review only.

Covered — tool calling for a question about an existing latte. Demonstrated — the user chose an order lookup, explained how the model requests a tool, Python reads stored data and the model uses the returned result to answer. Open — message format and the difference between conversation history, current order and persistence. Next — decide whether the same order should survive a CLI restart. SQLite is a candidate, no storage decision yet.

Covered — SQLite and active order recovery after CLI restart are agreed. Demonstrated — the user identified tool name and arguments and distinguished order data from chat history. Open — tool call ID versus thread ID, checkpoint storage versus order records. Next — explain LangChain and LangGraph from first principles with small examples. Check how to match a result to its call before choosing a storage design.

Demonstrated — the user explained why two calls to add_to_order need distinct IDs to match results to calls with the same function name. Next — compare restoring a conversation by thread_id with retrieving an order by order_id. Clarify whether completed orders need independent lookup before choosing the SQLite layout.

Agreed — retain completed orders and line items in SQLite separately from conversation checkpoints. Open — how the CLI selects the same thread on restart. Next — discuss a fixed thread ID for one local conversation and how it differs from an order ID.

Demonstrated — the user explained that a fixed default thread resumes one conversation while separate orders persist in SQLite. Open — whether to continue the same conversation after checkout. Next — distinguish user identity, conversation identity and order identity using a second visit to the cafe.

Demonstrated — the user identified history growth as a trade-off of a permanent thread and the need for order records across visits. Open — choosing a thread lifetime. Next — distinguish trimming conversation context from looking up completed orders in SQLite. Document both alternatives and the rationale once agreed.

Agreed — use one thread per order. Resume the active order and its thread after restart. Use a fresh thread for the next order. Next — discuss the six tools through one cafe scenario, especially requesting confirmation versus placing an order.

Covered — confirm_order and place_order. Demonstrated — the user explained why an edited cart needs fresh approval and how limiting the LLM to interpreting requests, selecting tools and explaining results reduces uncertainty. Open — how to capture explicit approval and enforce it in Python. Next — review the checkout flow for a request that combines agreement with an edit.

Covered — LangChain components, LangGraph nodes and edges, and the agent loop. Demonstrated — the user traced a single drink request from model selection through tool execution and back to the model, and explained that the next message starts another run. Open — distinguish routing from state updates, clarify who chooses the tool, explain order continuity at END and reuse a menu result within one run. Next — trace a new conditional order and a follow-up in the same thread before covering State in depth.

Covered — routing and the Agent Loop. Demonstrated — the user traced three tool calls across four model responses and explained that an empty tool_calls list exits the loop without another model or tool call. Next — follow messages through State and distinguish dialogue history from the active cart in SQLite.

Covered — State and partial updates. Demonstrated — the user traced the four messages for get_menu, identified the order database as the source for cart contents and predicted message counts and an unchanged order_id. Open — distinguish field updates from thread selection, explain default replacement and the scope of State across runs. Next — compare two partial updates in one thread and explain why each field changes or stays unchanged.

Demonstrated — the user explained that thread_id selects saved state and plays no part in merging fields. They predicted append with add_messages, replacement for a supplied list without a custom reducer, and preservation of omitted order_id. Next — trace persistence across a CLI restart and distinguish a saved conversation from a saved cart.

Covered — Persistence. Demonstrated — the user distinguished snapshots from the checkpointer, explained multiple snapshots per thread and traced a normal restart from an active order. Open — they assumed losing checkpoints also loses access to both IDs and cart contents despite intact order tables. Next — trace independent cart and conversation lookups after losing history.

Demonstrated — the user explained that after an InMemorySaver restart the active order can still be read, extended and cleared through SQLite, while a recommendation kept only in the lost conversation cannot be recovered. Open — when to create the active order. Next — agree on startup behavior and review the Persistence guide entry before proceeding.

Agreed — one local demo user, user-owned conversations, at most one active conversation per user, and an order only on the first successful addition. Demonstrated — the user explained why a recommendation can precede a cart and why thread_id belongs to the conversation. Open — clarify access to completed conversations versus resuming the active one. Next — review the Persistence guide with the revised lookup and the earlier thread alternatives.

Agreed — resume only the unfinished conversation. Retain completed conversations and their history. Archive browsing is deferred. Next — review the Persistence guide draft before writing it.

Covered — human approval and interrupt handling. Demonstrated — the user identified the limits of prompting, traced the pause and correctly predicted a duplicate addition when a node restarts. Open — how control returns to the CLI, how resume supplies a decision, and how an active conversation differs from a pending interrupt. Next — compare two CLI restarts after END and during checkout.

Demonstrated — the user distinguished END from a pending interrupt, explained control returning to the CLI, identified graph.get_state for detecting an outstanding question and traced a rejection through Command to confirmed=False. Next — agree on the confirmation UI and routing to place_order before drafting the HITL guide entry.

Agreed — use explicit y or n, deterministic routing to place_order for the approved cart, and keep the cart and conversation on refusal. Open — the user wants to revisit how Command carries an answer to interrupt. Next — trace a refusal and review the HITL guide draft before writing it.

Demonstrated — the user explained that resumption requires calling graph.invoke with the Command and configuration for the interrupted run. Clarified that config identifies the thread and the resume value becomes the result of interrupt. The user approved the HITL guide with the Command walkthrough. Next — discuss tool logging and Langfuse tracing.

Covered — Observability. Demonstrated — the user counted traces across a HITL pause and restart, separated Langfuse from persistence, and located the first visible mismatch in the final model response. Open — distinguish logs, traces and observations, identify who dispatches callbacks and verify the model input before attributing a fault. Next — trace one run with two tools and diagnose an incorrect answer. Langfuse versus LangSmith preference is still open.

Agreed — keep Langfuse because it was covered in class. Demonstrated — the user grouped three model calls and two tool calls into five observations within one trace and session, explained how tracing links operations and identified framework callback dispatch. Open — explain where the first mismatch occurs when the model input differs from the tool result. Next — isolate the faulty step in a new example, then agree on logging and Langfuse hosting before drafting Step 5.

Demonstrated — the user compared latte at the tool input with cappuccino at its output, isolated the first observable mismatch and identified the Python tool as the starting point for investigation. Next — agree on CLI logging, trace grouping and Langfuse hosting before the Step 5 draft.

Agreed — tool names and statuses in the terminal, detailed traces grouped by conversation, and a separate trace on resume. Try Loguru and Rich. Open — confirm whether practice 4 used Langfuse Cloud before setup. Docker is a fallback. Next — discuss Step 5 before writing GUIDE.md.

Confirmed — practice 4 uses cloud.langfuse.com and allows Cloud or Docker. Choose Langfuse Cloud Hobby for the demo, with Docker as fallback. Run the Python app and SQLite locally with a Rich terminal interface and an OpenAI-compatible API. Next — review the Step 5 draft before writing it.

Demonstrated — the user explained that a conversation groups one or more traces, a traced graph invocation maps to one trace in our design, and model generations and tool calls are individual observations. Clarified the terms Observation and Observability. Step 5 content approved. Next — review the milestone documentation together before any commit.

Agreed — MOKA stands for Master of Kitchen Alchemy. BaristaBot is the source lab. The repository is now 2made1ra/moka. Build the complete plain CLI and tracing demo first. Keep terminal code separate from the graph, tools and persistence. Rich and ASCII animations are optional follow-up work. Next — review the combined changes before starting m-2 with TASK-5.

Covered — the user accepted m-1, Agent scope. Demonstrated — the user traced tool calls, state updates, restart and approval flows and diagnosed a tool result mismatch. Open — the provider endpoint, model and actual tool calling still need verification. Next — in a new chat start m-2, MOKA CLI, with TASK-5. Walk through the original BaristaBot graph together, agree on the model and approach, then implement get_menu in the plain CLI.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
The user approved the MOKA scope and demo in SPEC.md. Review confirmed five model-selectable tools, graph-controlled checkout, SQLite memory, tool logs and Langfuse tracing in the plan. Implementation and runtime verification follow in m-2 and m-3.
<!-- SECTION:FINAL_SUMMARY:END -->
