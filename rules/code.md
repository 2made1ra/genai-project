# Code

- Make intent clear through names, small interfaces and straightforward control flow.
- Keep the agent independent of the interface. The CLI reads input and renders results. Graph nodes, tools and persistence must not import the CLI, Rich or animation code.
- Omit inline comments. Use short docstrings only for non-obvious contracts or tool descriptions the LLM needs.
- Fix the cause of a workaround instead of writing a justification for it.
- For recurring errors, redesign the interface or architecture to prevent the mistake where possible.
- Propose deterministic lint rules separately for approval. Keep one-off corrections local.
