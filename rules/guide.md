# Reproduction guide

Keep one chronological `GUIDE.md` at the repository root for a student repeating the project without this chat. Write the guide directly in Russian, including headings and diagram labels. Keep English technical terms, tool names, identifiers, paths and commands intact. Keep requirements in `SPEC.md` and planning in Backlog.md.

## At the end of each step

1. The coordinator gives [guide-writer](../.codex/agents/guide-writer.toml) the reviewed changes, the task, the reasons agreed with the user and any actual verification results. Include only topics already discussed with the user. Leave unresolved concepts on the card for a later entry.
2. The writer returns the Russian draft without editing files. Keep any accompanying agent report in English. The coordinator discusses the proposed content and any diagram with the user in Russian. Revise until the user explicitly approves the entry.
3. The writer creates `GUIDE.md` on first approval, then adds or updates only the approved step. If review changes the substance, agree on the revision before writing it.
4. Review the full diff with the user under the [Git rules](git.md). Approval of an entry alone never authorizes a commit or push.

## What a reader needs

- Give the step a numbered, outcome-based heading. Explain what changed, why it matters and the main trade-off.
- Show how to repeat it from the previous step. Link relevant files and include the necessary actions, commands or a small example.
- Describe what the reader should observe. Distinguish expected behavior from verified results. Omit secrets, private data and internal chat history.
- Use a small Mermaid diagram where it clarifies control flow, data or state. Label proposed behavior clearly.

At project completion, have the writer turn the agreed entries into a continuous walkthrough in the same file. Review the prerequisites, sequence, diagrams and final demo with the user before applying the revision.
