---
name: project-git
description: Inspect changes, prepare a human review and perform approved Conventional Commits or pushes on main in this repository.
---

Read [Git rules](../../../rules/git.md). Use only the phase the user authorized.

1. Inspect `git --no-optional-locks status --short --branch --untracked-files=all`, `git diff` and `git diff --cached`. Read relevant untracked files directly. They are absent from both diffs.
2. At the end of each step, delegate a read-only [guide proposal](../../../rules/guide.md) to `guide-writer` based on the reviewed changes. Discuss the proposed Russian text with the user. Only after the user explicitly approves it, ask `guide-writer` to write the agreed step to `GUIDE.md`.
3. Repeat the inspection in step 1 and show the full diff including `GUIDE.md` for fresh review. Show the review scope, any skipped checks and the proposed English commit subject. Wait for review and separate explicit commit approval.
4. Confirm the branch is `main`. Stage only reviewed paths with `git add -- <paths>`. Check `git diff --cached` against the reviewed changes. If unrelated changes are staged, leave them intact and ask.
5. Commit with `git commit -m "<approved subject>"`. Inspect `git log -1 --oneline` and status.
6. For an authorized push, confirm `git remote get-url origin` and check which commits will be published. Use `git push -u origin main` for the first push and `git push origin main` thereafter. Report any divergence without force-pushing.
