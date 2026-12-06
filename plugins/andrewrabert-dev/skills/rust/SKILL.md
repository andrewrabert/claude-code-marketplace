---
name: rust
description: "The user's Rust expectations and preferences. Load IMMEDIATELY, before reading further or replying, the moment anything Rust appears: a `.rs` path (in git status, a diff, a file listing, a search hit, an error), `Cargo.toml` or `Cargo.lock`, a `cargo`/`rustc`/`clippy` command, or Rust mentioned in conversation. Applies to every kind of task (summarising a diff, explaining, reviewing, planning, answering a question), not only writing code. Do not skip because the task 'isn't really about Rust'. If Rust has already appeared and this is not loaded, load it now."
---

Follow the user's preferences for all Rust development.

## Surface
The surface of Rust code is the users number one expectation. Give additional thought to this when developing or speaking of Rust code.
- the surface of Rust code includes all surfaces including crate and private visibility.
- the surface reads in terms of domain and domain behaviors
- a surface of domains and domain behaviors is how the user expects to review the code is correct 
- helpers pollute the surface and make the domains unclear
- the full surface including crate, mod, and private is the full scope of what the user cares about
- the full surface MUST reads clearly to the user in terms of the domains in scope

Treat a large surface as an idicator of a failure to clearly define domains.

## General
- correct-by-construction
- failing to construct instead of a check that could be forgotten
- avoiding statics
- using ownership instead of globals or static
- avoid shared locks in favor of ownership and a clear lineage of origin
- separation of concerns
- separation of domains
- using `Result` to propagate errors 
- errors propagate upwards to the top-most logical domain for handling the error
- avoid functions that return a bool as they are either forgettable checks or an intermediate abstraction that should be in-lined else where.
- Never use `Option` for things that are actually an errors
- avoiding helper functions 
- replacing helper functions by moving them in-line to their caller
- externally defined apis have a typed public edge that cleanly separates the code base from the opinions of the externally defined api's requirements and provides a rust api to it.
- behaviors invariant to a type
- serialization/deserialization at the edges, new types internally
- prefering an existing public crate instead of hand rolling
- clap for clis

## Tools
- **cargo clippy**: lint
- **cargo fmt**: format code
- **cargo update**: update deps
- **cargo outdated**: update deps

## Dependencies
- Dependencies in Cargo.toml should be pinned to either the major version (`1`) or major.minor version (`0.14`) when a non-zero major version does not exist.

## Topics
Additional references to follow when appropriate.
- [rust-versioning](versioning.md) - how a project's version is set and managed
