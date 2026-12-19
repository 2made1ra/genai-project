---
name: project-git
description: Inspect changes, prepare a human review and perform approved Conventional Commits or pushes on main in this repository.
---

Read [Git rules](../../../rules/git.md). Use only the phase the user authorized.

1. Inspect `git --no-optional-locks status --short --branch --untracked-files=all`, `git diff` and `git diff --cached`. Read relevant untracked files directly. They are absent from both diffs.
2. Show the review scope, any skipped checks and the proposed English commit subject. Wait for review and explicit commit approval.
3. Confirm the branch is `main`. Stage only reviewed paths with `git add -- <paths>`. Check `git diff --cached` against the reviewed changes. If unrelated changes are staged, leave them intact and ask.
4. Commit with `git commit -m "<approved subject>"`. Inspect `git log -1 --oneline` and status.
5. For an authorized push, confirm `git remote get-url origin` and check which commits will be published. Use `git push -u origin main` for the first push and `git push origin main` thereafter. Report any divergence without force-pushing.
