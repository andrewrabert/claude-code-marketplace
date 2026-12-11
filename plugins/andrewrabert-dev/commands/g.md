---
description: Grill the current plan or idea via the grill agent, answering on the user's behalf
argument-hint: [prompt]
---
Spawn the `grill` agent now. If the prompt below is non-empty, pass it to the agent verbatim as its prompt; otherwise pass the current plan, design, or idea under discussion.

Answer every question the grill agent asks yourself, on the user's behalf, via SendMessage — from this conversation's context, the repository, and your own judgment. Never relay a question to the user. Continue until the agent has nothing left to ask, then report the sharpened result to the user.

Prompt for grill: $ARGUMENTS
