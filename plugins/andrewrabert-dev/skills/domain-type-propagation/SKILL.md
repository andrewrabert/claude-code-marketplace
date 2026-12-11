---
name: domain-type-propagation
description: >
  Carry a domain type explicitly through every hop between edges, converting
  only at the edges. Use when introducing or propagating a domain type,
  replacing bools/primitives/parallel shapes with one, or reviewing whether a
  value's meaning survives the path from where it originates to the external
  call that consumes it.
---

# Domain type propagation

## Terms

- **Edge** — a call into code you don't own, or a value arriving from it. Your
  own wrapper around it is not the edge.
- **Domain type** — the one type that says what a concept is in your terms:
  only valid states, used everywhere the concept appears.
- **Hop** — any function, field or message in your code a value passes through
  between edges.

## Principle

Convert only at edges; every hop carries the domain type as an explicit
parameter.

- Inbound: a value from an edge becomes the domain type where it enters.
- Outbound: the domain type becomes the edge's vocabulary only in the
  external call's arguments.
- A name, bool, primitive, or look-alike shape breaks the chain — meaning
  carried by a name can be invoked without the value.
- Retyping a chain changes signatures, not behavior.

## Check

From each external call, trace every path back to its origins. Every hop takes
the domain type; the only conversions sit at the two edges.
