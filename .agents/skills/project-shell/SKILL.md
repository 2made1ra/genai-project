---
name: project-shell
description: Run recurring repository inspections and approved local commands from the project root. Route Git, Backlog.md and tests to their dedicated skills.
---

Work from the directory containing `AGENTS.md`. If it is ambiguous, check `pwd` and `ls -A` first.

| Need | Command |
| --- | --- |
| Find relevant rules | `rg -n -i 'topic' rules/` |
| List project files, including local agent definitions | `rg --files --hidden -g '!.git' -g '!node_modules'` |
| Read a specific range | `sed -n '1,80p' path/to/file` |
| Locate a symbol | `rg -n -F 'symbol' path/to/source` |

Use `$project-git` for Git, `$project-backlog` for the board and `$project-tests` for every test run.
Run `make` for available targets. Use the [Makefile](../../../Makefile) for recurring project commands. If a new workflow will recur, propose a skill or an update before repeating it.
Keep output focused on the requested files and omit secrets. On failure report the relevant error and any changes already made.
