# MOKA — Master of Kitchen Alchemy

Adapt [BaristaBot from the Google and Kaggle cafe ordering lab](https://www.kaggle.com/code/markishere/day-3-building-an-agent-with-langgraph/notebook) as a local Python application. Use LangChain for model and tool integration and LangGraph for orchestration. Connect to the user's OpenAI-compatible LLM API with token authentication and tool calling.

## Assignment

- The model chooses among at least three tools based on the request.
- Log the selected tool name for every call. Show the demo runs in LangSmith or Langfuse.
- The assignment recommends conversation memory.

## Project decisions

- Run the demo with one local user. In SQLite, each row in `conversations` belongs to a user in `users` and has its own LangGraph `thread_id`. Each user can have at most one active conversation.
- On CLI restart, look up the local user's active conversation and resume its thread from SQLite checkpoints, even before an order exists. Load any linked cart without replaying earlier tool calls.
- Set a timeout for each model request. Retry only transient provider errors, up to a fixed limit. If the model fails before a cart change in the current turn, the CLI reports that it could not produce a reply. If the model fails after a successful cart change in that turn, the CLI confirms the saved change. Preserve the conversation and cart without replaying completed tool calls.
- Keep the original BaristaBot drink selection in a YAML menu. Offer a choice of milk for applicable drinks as the only customization.
- Add all drinks in a single request in one `add_to_order` call and one SQLite transaction. Ask one question for any missing milk choices before changing the cart. A menu inquiry about a milk option leaves the order choice open. A clear request to repeat a previous drink includes its milk choice.
- After a successful `add_to_order`, the graph records that it is waiting for an answer and ends the reply with one question, «Хотите добавить что-нибудь ещё или перейти к оформлению?» Include it with the saved-change reply if the model fails after the add. While the flag is set, the model uses `finish_adding` when the guest declines to add more. The graph routes that call through `confirm_order` and clears the flag at checkout or when the cart is cleared. An explicit request to proceed to checkout uses `confirm_order` directly.
- Show drink prices in the menu and the order total with the cart at checkout before asking for confirmation. Calculate and store monetary amounts in integer USD cents, including in SQLite. Format amounts as dollars for display.
- Record each drink's unit price, including any milk surcharge, when it is added to the cart and keep that price if the menu changes.
- A conversation can have at most one order. Create it on the first successful `add_to_order`. Browsing the menu or asking for a recommendation creates no order.
- When the model requests `confirm_order`, show the current cart and pause for an explicit `y` or `n` in the CLI. A refusal keeps the cart and conversation active.
- Only the graph can call `place_order`. Route there directly after `y` if the order and cart contents still match what the user approved. Any change requires fresh confirmation.
- Successful checkout marks the conversation as completed. Keep its history without resuming it or offering an archive viewer. The next conversation gets a fresh `thread_id`.
- Retain completed orders and their items in the SQLite tables `orders` and `order_items`, independently of conversation checkpoints.

## Terminal interface

- Deliver the full demo in a plain text CLI first, including checkout, logs and tracing.
- Present MOKA as a friendly barista who uses formal address and masculine self-reference in Russian. Discuss drinks, their history, origins, and preparation, and redirect unrelated questions to the menu. Reuse a current `get_menu` result when it answers the question.
- Use Russian for customer conversations, menu and cart displays, checkout prompts, and all other customer-facing CLI messages and errors. Use predefined Russian display names for menu categories, drinks and milk choices and keep explicit `y` or `n` for checkout confirmation.
- Keep developer-facing diagnostics, tool argument keys, and canonical serialized drink and milk identifiers in English.
- Start the CLI with `make run` and run offline tests with `make test`. Both use the local `uv` environment and lockfile.
- Keep terminal input, formatting and animation in the interface layer. The graph, tools and persistence must work independently of terminal code.
- Use `make run-tui` for the full-screen Rich interface and `make run-ascii` for a compact transcript with ASCII animations. The optional `terminal` extra provides Rich. Both commands fall back to the plain CLI when stdin or stdout is redirected.
- Use the same conversation and checkout flow in all views. Drive the alchemist's reactions with model and tool events, display the Russian menu and cart from structured data, and show checkout success after `place_order` succeeds.
- In the animated views, Ctrl+T expands each turn into ordered model and tool activity with measured durations, available token counts, structured menu and cart results, and checkout transitions. Show a call and duration summary before MOKA's reply. Use recorded facts for restored history and keep diagnostic fields limited to these details.

## Observability

- Try Loguru for terminal logs with `tool` and `status` on every invocation, including repeats.
- Group traces by setting Langfuse `session_id` to the conversation's `thread_id`. Aim for one trace per `graph.invoke()`, including a separate trace for resumption. Track model and tool calls, including graph-controlled checkout.
- Use Langfuse Cloud on the free Hobby plan for demo traces. Use synthetic conversations and keep credentials out of traces.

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
