# Reproduction guide

Keep one chronological `GUIDE.md` at the repository root for a student repeating the project without this chat. Write the guide directly in Russian, including headings and diagram labels. Keep English technical terms, tool names, identifiers, paths and commands intact. Keep requirements in `SPEC.md` and planning in Backlog.md.

## At the end of each step

Follow this workflow for each completed teaching step before starting the next topic. This includes notebook walkthroughs and concepts covered without code changes, even within the same card. Advance only after saving the approved entry or if the user explicitly defers it. Silence grants neither approval nor deferral.

1. The coordinator gives [guide-writer](../.codex/agents/guide-writer.toml) the reviewed material, the task, the reasons agreed with the user and any actual verification results. Use the user's teach-back answers to identify which concepts needed extra explanation and share the explanation or example that helped. Include only topics already discussed with the user. Leave unresolved concepts on the card for a later entry.
2. The writer returns the Russian draft without editing files. Keep any accompanying agent report in English. The coordinator discusses the proposed content and any diagram with the user in Russian. Revise until the user explicitly approves the entry.
3. The writer creates `GUIDE.md` on first approval, then adds or updates only the approved step. If review changes the substance, agree on the revision before writing it.
4. Record the saved step or explicit deferral and the next discussion point on the existing card.
5. Review the full diff with the user under the [Git rules](git.md). Approval of an entry alone never authorizes a commit or push.

## What a reader needs

- Give the step a numbered, outcome-based heading. Explain what changed, why it matters and the main trade-off.
- Show how to repeat it from the previous step. Link relevant files and include the necessary actions, commands or a small example.
- Give concepts that needed extra explanation during teach-back more space, even after the user has demonstrated understanding. Walk through a concrete example that makes the distinction clear or shows why the reasoning works. Write for the reader and leave out personal assessments.
- For notebook walkthroughs, include the relevant snippets, trace a worked example and explain where MOKA differs from the original and why.
- Describe what the reader should observe. Distinguish expected behavior from verified results. Omit secrets, private data and internal chat history.
- Use a small Mermaid diagram where it clarifies control flow, data or state. Label proposed behavior clearly.
- End each corresponding section with the [comprehension questions](learning.md#check-understanding) for optional self-check at project completion.

At project completion, have the writer turn the agreed entries into a continuous walkthrough in the same file. Review the prerequisites, sequence, diagrams and final demo with the user before applying the revision.
