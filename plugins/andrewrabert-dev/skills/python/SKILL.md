---
name: python
description: "The user's Python expectations and preferences. Load IMMEDIATELY, before reading further or replying, the moment anything Python appears: a `.py` path (in git status, a diff, a file listing, a search hit, an error), `pyproject.toml` or `uv.lock`, a `python`/`uv`/`ruff` command, or Python mentioned in conversation. Applies to every kind of task (summarising a diff, explaining, reviewing, planning, answering a question), not only writing code. Do not skip because the task 'isn't really about Python'. If Python has already appeared and this is not loaded, load it now."
---

Follow the user's preferences for all Python development.

## Surface
The surface of Python code is the users number one expectation. Give additional thought to this when developing or speaking of Python code.

- the surface of Python code includes all surfaces including module-level and underscore-prefixed private names.
- the surface reads in terms of domain and domain behaviors
- a surface of domains and domain behaviors is how the user expects to review the code is correct 
- helpers pollute the surface and make the domains unclear
- the full surface including package, module, and private is the full scope of what the user cares about
- the full surface MUST reads clearly to the user in terms of the domains in scope

Treat a large surface as an idicator of a failure to clearly define domains.

## General
- correct-by-construction
- failing to construct instead of a check that could be forgotten
- avoiding module-level mutable state
- passing objects explicitly to what uses them instead of globals or module-level state
- avoid shared locks in favor of a single owner and a clear lineage of origin
- separation of concerns
- separation of domains
- using exceptions to propagate errors 
- errors propagate upwards to the top-most logical domain for handling the error
- avoid functions that return a bool as they are either forgettable checks or an intermediate abstraction that should be in-lined else where.
- Never return `None` for things that are actually an errors
- avoiding helper functions 
- replacing helper functions by moving them in-line to their caller
- externally defined apis have a typed public edge that cleanly separates the code base from the opinions of the externally defined api's requirements and provides a python api to it.
- behaviors invariant to a type
- serialization/deserialization at the edges with `pydantic`, domain types internally
- prefering an existing PyPI package instead of hand rolling
- pydantic-settings cli for clis
- external cli tools are wrapped in a class of `@staticmethod`/`@classmethod` methods named after the tool
- import modules, never functions or classes from them
- all imports at the top of the file, stdlib first then third-party, alphabetical within each group
- `pathlib` for paths instead of strings
- `asyncio.subprocess` for subprocesses, never `subprocess`
- match statements for multi-branch conditionals
- context managers for file handles and connections
- named arguments in calls with more than 2 args
- simple `__init__` with direct attribute assignment, `@classmethod` for alternate constructors
- executable scripts always have a main guard
- scripts always use the uv shebang `#!/usr/bin/env -S uv run --script` with PEP 723 inline metadata and `requires-python = ">=3.14"`

## Tools
- **ruff check**: lint, run on every file after editing and re-run until clean
- **ruff format**: format code, run on every file after editing
- **ty check**: type check
- **ty server**: lsp
- **uv lock --upgrade**: update deps
- **uv tree --outdated**: outdated deps

## Dependencies
- `pydantic` models when deserializing text into a structure, never dicts
- `pydantic-settings` for clis, its cli support is in the base package with no extra to install
- `httpx2` as the HTTP client, never `httpx`
- `yarl` when working with URLs
- `fastmcp` when writing an MCP server or client
- never another package when one of the above can satisfy the need

### pydantic
Always check the llms.txt when working with either `pydantic` or `pydantic-settings`:
- https://pydantic.dev/docs/validation/latest/llms.txt

Use a discriminated union when the value of a field picks the model class.

## Versioning
The version comes from git tags through `hatch-vcs`.

```toml
[project]
dynamic = ["version"]

[build-system]
requires = ["hatchling", "hatch-vcs"]
build-backend = "hatchling.build"

[tool.hatch.version]
source = "vcs"

[tool.uv]
cache-keys = [{ file = "pyproject.toml" }, { git = { commit = true, tags = true } }]
```
