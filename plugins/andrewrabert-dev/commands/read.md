---
description: Invoke the read agent with an outcome-only prompt
argument-hint: [prompt]
---

Invoke the read agent with a prompt.

- State only the outcome: what the answer must tell me, as a short goal
  sentence and a few bullets of what the report must contain.
- Do not tell the agent how to do the work: no steps, no approach, no
  implementation techniques, no style or formatting rules.
- Do not describe the codebase; the agent can read it.
- Do not mention anything the agent cannot access.
  Restate what matters from it as outcomes.
- Add nothing I did not ask for: no recommendations, no next steps, no
  answers to questions I did not ask. State a prohibition only when I give one.
- Output only the prompt, in a code block.
