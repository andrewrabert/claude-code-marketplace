---
description: Update all Rust dependencies to latest, then build and fix
---

Update every Rust dependency to its latest version: raise the requirements in
each `Cargo.toml`, pinned per the `andrewrabert-dev:rust` skill, and let cargo
update `Cargo.lock`. Use `just` recipes to check and update; call `cargo
outdated` / `cargo update` directly only where no recipe exists. Then build and
fix whatever broke.
