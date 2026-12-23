---
name: project-backlog
description: Start or resume a milestone chat when the user asks to continue from Backlog.md or take the next task. Manage milestones, cards, review status and open questions with this repository's local Backlog.md CLI, or start its local board.
---

Use `make tasks` to list cards. For the operations below, pass CLI arguments from the repository root, e.g. `make backlog ARGS='task view TASK-1'`. Quote multiword fields inside the argument string, e.g. `make backlog ARGS='task edit TASK-1 -s "In Progress"'`. Use only trusted shell arguments. After a fresh clone, run `make install` when installation is authorized.

| Need | CLI arguments |
| --- | --- |
| View current guidance | `agent-instructions` |
| Find existing work | `task list --plain`, `milestone list`, `task view <id>` |
| Group agreed work | `milestone add "<name>"` |
| Add a card | `task create "<outcome>" -m <milestone-id> -d "<why>" --ac "<observable result>"` |
| Move a card | `task edit <id> -s "<status>"` |
| Append progress | `task edit <id> --append-notes "<note>"` |
| Track a blocking question | `task ask <id> "<question>"`, `task list --needs-feedback`, `task answer <id> <number> "<answer>"` |

Search before creating. Keep cards and milestones in English. Use the CLI for record changes. Keep the product scope in `SPEC.md`.
Use `To Do` for agreed work, `In Progress` while working, `Review` at handoff and `Done` after the user accepts the result and the criteria are met.
Check the affected card with `task view <id>`. Include board changes in the Git review.

Prefer `make tui` in an interactive terminal to view the board. Use `make tasks` for non-interactive output. Only on explicit request, start the web UI with `make board` and open the loopback URL in Codex `@Browser`. Keep automatic browser opening, auto-commit and remote operations off.

## Resume a milestone

Stay read-only until the user agrees to changes. Never mark a card `Done` automatically.

1. Read the [rule index](../../../rules/index.md), [learning rules](../../../rules/learning.md), other relevant rules and [SPEC.md](../../../SPEC.md).
2. Run `make backlog ARGS='milestone list'`, `make tasks` and `make backlog ARGS='task list --needs-feedback'`.
3. Use `task view <id>` to read the latest notes and Q&A on cards awaiting feedback, current `In Progress` and `Review` cards and their dependencies. If `GUIDE.md` exists, read only the relevant sections.
4. Respect explicit user direction and deferrals. Address unfinished work and actual blockers in dependency order. Before proposing a card from `task list --ready`, use `task view <id>` to read its details, relevant completed predecessors and the latest handoff notes from the previous milestone, even when the handoff card is `Done`. Ask one focused question if the choice is unclear.
5. Briefly report the current milestone, card ID, open point and next step.

## Record progress

Append only new progress in concise English to the existing card. Omit private transcripts. Keep the milestone handoff on that card without creating another file, chat, hook or tool.

In this example, replace `<id>` with the current card ID and the sample note with actual progress.

```sh
make backlog ARGS='task edit "<id>" --append-notes "Covered — session state. Demonstrated — the user traced a repeat order to the previous latte. Open — clearing the order. Next — walk through clear_order."'
```

Use `task ask` for actual blockers and `task answer` with the question number once the user decides.
