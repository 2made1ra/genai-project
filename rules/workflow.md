# Workflow

1. Check the current Backlog.md card and relevant requirements in `SPEC.md`. Before expanding scope, explain the reason and ask the user.
2. Keep unanswered decisions visible in the final chat message even if an interactive prompt was used. A timeout is never consent. Continue only independent work while a decision is pending. Keep explicitly deferred topics on the board for the agreed phase.
3. Before each implementation step, explain its goal and agree on the approach with the user. Assign one clear outcome and file scope to the relevant role. Avoid concurrent edits to the same files. Return decisions to the user through the coordinator.
4. Move a reviewable change to `Review`. Walk the user through the diff using one concrete example. Point to the entry point, explain the key decision and its trade-off, and highlight what the user should be able to explain at the defense.
5. Record progress on the current card. Follow the [guide workflow](guide.md) to discuss and record the reviewed material and [comprehension questions](learning.md) before any commit.
6. Wait for the user's approval before starting the next implementation step. Record the accepted result on the card. Follow the [Git rules](git.md) before publishing.

Keep one short specification. Track implementation work in tasks. Propose a reusable skill before repeating a new procedure.
