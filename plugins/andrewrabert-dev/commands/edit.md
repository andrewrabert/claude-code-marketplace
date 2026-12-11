---
description: Invoke the edit agent with an outcome-only prompt
argument-hint: [prompt]
---

Invoke the edit agent with a prompt.

- State only the outcome: what must be true when the work is done, as a short
  goal sentence and a few bullets of observable results.
- Do not tell the agent how to do the work: no steps, no approach, no
  implementation techniques, no style or formatting rules.
- Do not describe the codebase; the agent can read it.
- Do not mention anything the agent cannot access.
  Restate what matters from it as outcomes.
- Add nothing I did not ask for: no tests, no docs or README updates, no
  "keep behavior unchanged" clauses. State a prohibition only when I give one.
- Output only the prompt, in a code block.
