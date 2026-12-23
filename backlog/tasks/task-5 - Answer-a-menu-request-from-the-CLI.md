---
id: TASK-5
title: Answer a menu request from the CLI
status: In Progress
assignee:
  - '@codex'
created_date: '2026-12-20T13:05:26Z'
updated_date: '2026-12-23T22:21:48Z'
field_updated_at:
  status: '2026-12-23T15:19:41.982Z'
  assignee: '2026-12-23T15:19:41.982Z'
  content: '2026-12-23T22:21:48.623Z'
labels: []
milestone: m-2
dependencies:
  - TASK-4
references:
  - SPEC.md
modified_files:
  - GUIDE.md
  - rules/guide.md
  - rules/learning.md
  - AGENTS.md
  - SPEC.md
ordinal: 5000
workflow_history:
  - at: '2026-12-20T13:05:26Z'
    status: To Do
  - at: '2026-12-23T15:19:41Z'
    from: To Do
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Walk through the original cafe graph together. Agree on the provider and model before wiring the first tool. If the provider cannot call tools, revisit supported Codex sign-in options with the user.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A menu request goes from the CLI through the model to get_menu and back to the customer.
- [ ] #2 The user can locate the tool request, the Python function and its result during review.
- [ ] #3 The CLI can display the menu without Rich, and the agent can handle the request without importing terminal code.
- [ ] #4 Model requests time out and retry transient failures a limited number of times. On failure the CLI reports the issue, preserves the conversation and cart and does not replay completed tools.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Review BaristaBot, connect Polza.ai Luna to an independent LangGraph menu loop and plain CLI, and handle model outages without replaying tool calls. Verify the menu round trip and explain it in review.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Build the plain text CLI first. Keep terminal input and output outside the graph, tools and persistence. Use the chosen OpenAI-compatible provider. Agree on the model and verify tool calling at implementation time.

Agreed — use GPT-6 Luna (openai/gpt-6-luna) through the OpenAI-compatible Polza.ai API at https://polza.ai/api/v1. The provider lists tools and tool_choice. Open — verify an actual get_menu call and the final model response during integration. Next — walk through the original BaristaBot OrderState and agree on the MOKA menu graph before implementation.

Covered — BaristaBot OrderState and the proposed messages-only state for menu requests. Demonstrated — the user identified the schema role, predicted message replacement by ID and four resulting messages, explained replacement of a supplied order list and identified SQLite as the cart store. Open — distinguish TypedDict from a dataclass, explain why the two fields use different update rules and distinguish finished, END and conversation completion. Next — trace two menu requests before moving to get_menu.

Covered — graph runs per turn and the cost of model calls. Demonstrated — the user explained that TypedDict describes a dict at runtime and traced three ordinary turns to three invocations, three ENDs and one conversation. They identified replacement of order and the need for a reducer when only new items are returned. Open — clarify the resulting cart and the exact merge rule. Next — resolve the cart example before get_menu.

Covered — cart updates and model calls in the menu loop. Demonstrated — the user predicted Espresso alone after replacement and concatenation to keep Latte, counted one compilation and ten graph runs, and attributed provider costs to model tokens. Open — they counted only the model calls requesting tools, omitting the calls that use tool results to answer. Next — trace a direct reply and a tool-assisted reply before introducing @tool.

Demonstrated — the user correctly traced one model call for a direct reply, two for menu lookup and three for sequential menu lookup and addition followed by a final reply. Review preference — use green, yellow and red markers alongside written feedback. Next — discuss what @tool exposes about get_menu and what remains in Python.

Covered — @tool and the get_menu schema. Demonstrated — the user explained how a vague docstring can affect tool selection, identified input arguments and described keeping a stable contract when switching to SQLite. Open — distinguish tool creation from graph wiring, the default tool name from the docstring and input types from the return annotation. Next — trace a tool that is defined but not yet connected, then discuss bind_tools and ToolNode.

Demonstrated — the user explained why @tool alone leaves the model unaware of the tool, identified the name, docstring and input signature as schema sources, and explained why the return type is absent. Open — separate model binding from ToolNode execution. Next — trace get_menu in graph_with_menu and predict what happens if the two tool lists differ.

Saved — GUIDE.md Part II, Steps 6 and 7 cover the original OrderState, per-turn execution, @tool and the get_menu schema. The user approved the structure and level of detail and requested both entries. The guide and learning rules now require a guide review at each completed teaching step, including conceptual walkthroughs. Open — four questions on bind_tools, ToolNode and checkout control. Next — review the answers before proposing Step 8. Implementation and runtime verification remain pending.

Covered — bind_tools, ToolNode and checkout authorization. Demonstrated — the user located missing tool descriptions at model selection and a missing implementation at tool execution. Open — explain why graph_with_menu uses the same list for both roles and why omitting place_order from model binding alone cannot enforce confirmation. Next — reason through separate tool lists and a changed cart before drafting Step 8.

Demonstrated — the user explained how sharing a list aligns model binding with tool execution and why the application must enforce checkout rules even if the model cannot request place_order. Open — identify the order and cart comparison required after approval and the action on a mismatch. Next — trace a changed drink modifier in the graph-controlled checkout path before drafting Step 8.

Demonstrated — the user recognized that order_id alone is insufficient and a mismatch must stop placement. Open — they assigned the comparison to the LLM and used the last user message as the approved cart. Next — trace how graph code compares the cart shown before the pause with current SQLite data and requests fresh approval on changes before drafting Step 8.

Demonstrated — the user described Python nodes comparing a saved cart with a fresh SQLite read and explained why approved unchanged checkout can complete while the model provider is offline. Open — clarify when the cart snapshot is saved and what a mismatch cancels. Provider outage handling and possible fallback were raised for discussion only. Next — confirm the fresh approval flow before drafting Step 8.

Demonstrated — the user saved the original cart before display and required a new snapshot and confirmation for a changed total. Agreed — add timeouts, bounded retries on the model call only and graceful degradation. Automatic fallback deferred.

Saved — the user approved Step 8 in GUIDE.md covering bind_tools, ToolNode and graph-controlled checkout. Keep the regular review pace. Next — Step 9, chatbot_with_tools, followed by Step 10, graph assembly and routing, before agreeing on the CLI implementation.

Covered — chatbot_with_tools. Demonstrated — the user explained the local greeting, system instructions, routing and tool execution roles, and six messages after merging a new sixth message. Open — distinguish the temporary model input, the single-message update returned by Python and the state after reduction. Next — trace a tool result with and without add_messages before drafting Step 9.

Demonstrated — the user traced the temporary system prompt plus three messages, preserved order and finished, and predicted only the prompt and tool result without a reducer. Open — distinguish the model request in AIMessage from the later ToolMessage and retain both in the next input with add_messages. Next — trace both messages in a fresh example before drafting Step 9.

Demonstrated — the user listed all six message types in order for a menu lookup followed by a latte addition and explained why the temporary system prompt stays out of State. Clarified that AIMessage carries tool requests and ToolMessage carries results. Next — review the Step 9 guide draft before graph assembly and routing.

Saved — the user approved Step 9 with three diagrams and the comparison of message history with and without add_messages. Next — trace the graph_with_menu nodes, fixed and conditional edges and the CLI boundary in Step 10 before implementation.

Covered — Step 10 graph assembly and routing. Demonstrated — the user explained callable registration, fixed and conditional edges, human vs CLI input and one run with four agent calls, three tool node calls and four routing decisions. Open — distinguish early END after a tool from closing the conversation and identify the last returned message. Next — trace what the CLI displays with a direct tools-to-END edge before drafting Step 10.

Demonstrated — the user distinguished raw tool output on tools-to-END from a model response after tools-to-agent and explained the second model call. Clarified that the quantity question asks for three drinks in the cart. Next — review the Step 10 guide draft before agreeing on the first working CLI slice.

Handoff — m-2, TASK-5 remains In Progress. The user approved Step 10, now saved in GUIDE.md with the BaristaBot and MOKA comparison. The theory walkthrough is complete. Start the next chat at Step 11: agree on the Python project layout, dependencies, test command and local Polza.ai configuration for openai/gpt-6-luna before implementation. No application code or runtime checks yet. Proposed next steps: 12 — implement the independent get_menu graph, plain CLI and bounded model error handling. 13 — verify real tool calling and review the full request and result. Continue the same GUIDE.md after each reviewed step at the regular pace. Automatic fallback remains deferred.
<!-- SECTION:NOTES:END -->
