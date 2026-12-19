# Code

- Make intent clear through names, small interfaces and straightforward control flow.
- Omit inline comments. Use short docstrings only for non-obvious contracts or tool descriptions the LLM needs.
- Fix the cause of a workaround instead of writing a justification for it.
- For recurring errors, redesign the interface or architecture to prevent the mistake where possible.
- Propose deterministic lint rules separately for approval. Keep one-off corrections local.
