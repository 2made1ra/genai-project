---
name: project-tests
description: Gate and run the smallest agreed test set at the end of a milestone or major feature. The tester uses this skill for every test run.
---

Read [testing rules](../../../rules/testing.md). The main agent delegates execution to the tester.

1. Identify the completed milestone or major feature and the concrete failure the tests must catch. If the boundary has not been reached, stop without running tests.
2. Use the agreed project test command below. Limit it to the relevant behavior where supported. If missing, report the gap and stop.
3. Run once from the repository root. Give the main agent the exact command, outcome and any remaining risk. For a failure include the shortest useful error and wait before rerunning.

## Application test command

Run `make test` for the offline application tests. The target uses Python's built-in `unittest` runner in the locked uv environment. Test cases must avoid provider requests and real credentials.

Run a live local smoke check through `make run` separately when the user explicitly authorizes requests to the provider. Report the smoke check outcome separately from the offline tests.
