---
name: project-tests
description: Gate and run the smallest agreed test set at the end of a milestone or major feature. The tester uses this skill for every test run.
---

Read [testing rules](../../../rules/testing.md). The main agent delegates execution to the tester.

1. Identify the completed milestone or major feature and the concrete failure the tests must catch. If the boundary has not been reached, stop without running tests.
2. Use the agreed project test command below. Limit it to the relevant behavior where supported. If missing, report the gap and stop.
3. Run once from the repository root. Give the main agent the exact command, outcome and any remaining risk. For a failure include the shortest useful error and wait before rerunning.

## Application test command

Pending the choice of application stack. Record the command here when the runner is agreed. Until then, no test runner is configured.
