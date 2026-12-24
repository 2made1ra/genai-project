# Project instructions

Read the [rule index](rules/index.md) and the rules relevant to the task.
Keep the product agreement in [SPEC.md](SPEC.md) and the work plan in Backlog.md.

- Reply to the user in concise Russian with English technical terms. Write delegation prompts, agent reports and identifiers in English. Use English for repository content by default. Use Russian for customer-facing strings and localization values. Write `GUIDE.md` directly in Russian with English technical terms.
- Stay within the approved task. Agree on extra work before acting. Keep unanswered questions in the final chat message until resolved. Respect explicit deferrals.
- Agents write the code. Follow the [learning rules](rules/learning.md) for small reviews, verbal explanations and progress notes on the current card.
- Use one chat per milestone by default. When asked to continue from Backlog.md or take the next task, use [project-backlog](.agents/skills/project-backlog/SKILL.md) to resume from the current card before proposing new work.
- Work on `main`. Wait for review and approval before each Conventional Commit. Push only when authorized.
- Run tests only via `$project-tests` at the end of a milestone or major feature.

## Delegation

The coordinator owns scope, user questions, the board and Git. Delegate code to [implementer](.codex/agents/implementer.toml), testing to [tester](.codex/agents/tester.toml) and file or specification checks to [spec-reviewer](.codex/agents/spec-reviewer.toml).
At the end of each step, delegate its [guide entry](rules/guide.md) to [guide-writer](.codex/agents/guide-writer.toml). Discuss it with the user before writing it and include the approved entry in the commit review.
If a named role is unavailable, give the subagent the matching TOML instructions and any specified model and reasoning effort explicitly.

## Project tools

Use [project-shell](.agents/skills/project-shell/SKILL.md), [project-git](.agents/skills/project-git/SKILL.md), [project-backlog](.agents/skills/project-backlog/SKILL.md) and [project-tests](.agents/skills/project-tests/SKILL.md) for recurring operations. Read the matching `SKILL.md` directly if it is missing from the skill picker.

Use the [Makefile](Makefile) for recurring project commands. Run `make` for help and `make install` after a fresh clone.
Prefer `make tui` for the interactive terminal board. Use `make tasks` for plain text. Start the web UI with `make board` only on request.
Run the `backlog …` examples below as `make backlog ARGS='…'` to use the project installation.

Use only Codex `@Browser` for links, previews, interactions and screenshots. Disable automatic opening. If unavailable, report the URL and pending check.
Do not use Context7 in this project. When you need documentation, open the official documentation directly in Codex `@Browser`.
For OpenDesign use Local Codex throughout. Report unavailability and wait for an explicit request before changing modes.

<!-- BACKLOG.MD GUIDELINES START -->
<!-- backlog.md-instructions-version: 2.0.0 -->
<h2>Backlog.md</h2>
<p>This project uses Backlog.md for tasks (plans, acceptance criteria, Q&amp;A), drafts, milestones, docs and project decisions.</p>
<ul>
<li><code>backlog agent-instructions</code> — Start here for Backlog work.</li>
<li><code>backlog &lt;command&gt; --help</code> — Commands and options (record changes via CLI only).</li>
</ul>
<!-- BACKLOG.MD GUIDELINES END -->
