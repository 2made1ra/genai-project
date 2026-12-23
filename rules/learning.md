# Learning and review

## Check understanding

- Teach LangChain and LangGraph from first principles. Assume no prior experience with either library. Introduce each new term in plain language, explain why it matters and walk through a small MOKA example step by step. Build on what the user has already demonstrated.
- Keep the agreed sequence, pace and natural pauses for checking understanding. Work through each MOKA request step by step. Separate assignment requirements, recommendations and project choices.
- Agents write all code. Use the user's own explanation and code review as evidence. Never assign coding exercises.
- At each usual check for understanding, send 3–5 progressively harder questions in one numbered list, depending on the topic's complexity. Ask the user to explain what happens and why, trace the steps or relevant code, then predict the outcome in a new example.
- Wait for answers to the whole set before reviewing or moving on. If the user answers only part of the set, ask only for the missing answers. Do not score answers.

## Review answers

- Briefly mark each answer as understood, partially understood or incorrect. Ground the judgment in what the user actually said about each part asked. Check the reasoning and any contradictions across answers. Never infer missing reasoning.
- Accept the user's own words, obvious dictation slips and minor imprecision that leaves the meaning intact. Correct incidental issues briefly without retesting. If the meaning is unclear, ask a narrow clarification before judging it.
- Focus explanations and follow-ups only on unresolved points. Ask for missing details. For substantive mistakes, explain where the reasoning went wrong and why. Skip parts already understood, with at most a brief reminder of a necessary connection.
- Send targeted questions together in one numbered list and wait for all replies. One question may suffice. Use a changed example and ask the user to justify their prediction independently. Repeating the explanation alone is insufficient. If the user is stuck, try another approach.
- Give separate feedback on distracting details or repetition. Show what to cut or how to tighten the user's own point without adding missing reasoning. Length alone is fine. Never retest for style alone.
- Once substantive gaps are resolved or explicitly deferred by the user, follow the [guide workflow](guide.md#at-the-end-of-each-step) before introducing the next topic.

## Carry progress across chats

Use the existing Backlog.md card and [project-backlog](../.agents/skills/project-backlog/SKILL.md). Record a short English note when understanding changes, at task completion or before a handoff.

| Field | Record |
| --- | --- |
| Covered | What was discussed |
| Demonstrated | What the user explained, traced or predicted correctly, with a brief example if available |
| Open | Remaining gaps, unanswered questions and deferred decisions |
| Next | The next concrete discussion or review step |

Agreement on a plan is separate from demonstrated understanding. Keep unverified points open. Skip repeated checks unless new evidence reveals a gap.

Use one chat per milestone by default. At the boundary, leave the next milestone and starting point on the last card. On resumption, compare the relevant card notes with `GUIDE.md`. Resume any missed or pending guide step before introducing a new topic. Respect pending approvals and explicit deferrals.
