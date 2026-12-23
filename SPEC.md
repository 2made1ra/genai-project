# MOKA — Master of Kitchen Alchemy

Adapt [BaristaBot from the Google and Kaggle cafe ordering lab](https://www.kaggle.com/code/markishere/day-3-building-an-agent-with-langgraph/notebook) as a local Python application. Use LangChain for model and tool integration and LangGraph for orchestration. Connect to the user's OpenAI-compatible LLM API with token authentication and tool calling.

## Assignment

- The model chooses among at least three tools based on the request.
- Log the selected tool name for every call. Show the demo runs in LangSmith or Langfuse.
- The assignment recommends conversation memory.

## Project decisions

- Run the demo with one local user. In SQLite, each row in `conversations` belongs to a user in `users` and has its own LangGraph `thread_id`. Each user can have at most one active conversation.
- On CLI restart, look up the local user's active conversation and resume its thread from SQLite checkpoints, even before an order exists. Load any linked cart without replaying earlier tool calls.
- Set a timeout for each model request. Retry only transient provider errors, up to a fixed limit. On failure, notify the user clearly and preserve the conversation and cart without replaying completed tool calls.
- A conversation can have at most one order. Create it on the first successful `add_to_order`. Browsing the menu or asking for a recommendation creates no order.
- When the model requests `confirm_order`, show the current cart and pause for an explicit `y` or `n` in the CLI. A refusal keeps the cart and conversation active.
- Only the graph can call `place_order`. Route there directly after `y` if the order and cart contents still match what the user approved. Any change requires fresh confirmation.
- Successful checkout marks the conversation as completed. Keep its history without resuming it or offering an archive viewer. The next conversation gets a fresh `thread_id`.
- Retain completed orders and their items in the SQLite tables `orders` and `order_items`, independently of conversation checkpoints.

## Terminal interface

- Deliver the full demo in a plain text CLI first, including checkout, logs and tracing.
- Keep terminal input, formatting and animation in the interface layer. The graph, tools and persistence must work independently of terminal code.
- After the demo, optionally add a fantasy RPG interface with Rich and ASCII animations. Reflect real execution events and keep the plain CLI available.

## Observability

- Try Loguru for terminal logs with `tool` and `status` on every invocation, including repeats.
- Group traces by setting Langfuse `session_id` to the conversation's `thread_id`. Aim for one trace per `graph.invoke()`, including a separate trace for resumption. Track model and tool calls, including graph-controlled checkout.
- Use Langfuse Cloud on the free Hobby plan for demo traces. Keep local Docker deployment as a fallback. Use synthetic conversations and keep credentials out of traces.

## Demo

| Customer input | Expected action |
| --- | --- |
| What drinks do you have? | `get_menu` |
| Add a latte with oat milk. | `add_to_order` |
| Add another one just like it. | `add_to_order` using the previous drink |
| What is in my order? | `get_order` |
| Clear my order. | `clear_order` |
| Add an espresso. | `add_to_order` |
| I am ready to check out. | `confirm_order` |
| `n` | Keep the cart and continue the conversation |
| I am ready to check out. | `confirm_order` shows the cart again |
| `y` | The graph calls `place_order` for the approved cart |
