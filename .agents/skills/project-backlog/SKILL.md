---
name: project-backlog
description: Manage milestones, cards, review status and open questions with this repository's local Backlog.md CLI, or start its local board.
---

Use `make tasks` to list cards. For the operations below, pass CLI arguments from the repository root, e.g. `make backlog ARGS='task view TASK-1'`. Quote multiword fields inside the argument string, e.g. `make backlog ARGS='task edit TASK-1 -s "In Progress"'`. Use only trusted shell arguments. After a fresh clone, run `make install` when installation is authorized.

| Need | CLI arguments |
| --- | --- |
| View current guidance | `agent-instructions` |
| Find existing work | `task list --plain`, `milestone list`, `task view <id>` |
| Group agreed work | `milestone add "<name>"` |
| Add a card | `task create "<outcome>" -m <milestone-id> -d "<why>" --ac "<observable result>"` |
| Move a card | `task edit <id> -s "<status>"` |
| Track a blocking question | `task ask <id> "<question>"`, `task list --needs-feedback`, `task answer <id> <number> "<answer>"` |

Search before creating. Keep cards and milestones in English. Use the CLI for record changes. Keep the product scope in `SPEC.md`.
Use `To Do` for agreed work, `In Progress` while working, `Review` at handoff and `Done` after the user accepts the result and the criteria are met.
Check the affected card with `task view <id>`. Include board changes in the Git review.

Prefer `make tui` in an interactive terminal to view the board. Use `make tasks` for non-interactive output. Only on explicit request, start the web UI with `make board` and open the loopback URL in Codex `@Browser`. Keep automatic browser opening, auto-commit and remote operations off.
