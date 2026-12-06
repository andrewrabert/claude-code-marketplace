# Rust versioning

| `Cargo.toml` version | reported version |
|----------------------|------------------|
| `0.1.0` | `0.1.0` |
| `0.1.0-dev` | `0.1.0-dev+1a2b3c4` |
| `0.1.0-dev`, dirty tree | `0.1.0-dev+1a2b3c4-dirty` |
| `0.1.0-dev`, no git repo | `0.1.0-dev` |

Main is `-dev`. The release commit removes `-dev`; the next commit bumps the
version and adds it back.

## Cargo.toml

Workspace root:

```toml
[workspace.package]
version = "0.1.0-dev"

[workspace.dependencies]
vergen-gix = { version = "10", features = ["emit_and_set"] }
```

Every member:

```toml
[package]
version.workspace = true
```

The core library crate, the one every binary depends on:

```toml
[build-dependencies]
vergen-gix = { workspace = true }
```

A single-crate project puts `version` and the `vergen-gix` build dependency
directly in its `Cargo.toml`.

## build.rs

In the core library crate only.

```rust
use vergen_gix::{Emitter, Gix};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let gix = Gix::builder().sha(true).dirty(true).build();
    Emitter::default().add_instructions(&gix)?.emit_and_set()?;
    println!("cargo::rustc-env=VERSION_SUFFIX={}", version_suffix());
    Ok(())
}

fn version_suffix() -> String {
    match git_suffix() {
        Some(suffix) if !env!("CARGO_PKG_VERSION_PRE").is_empty() => suffix,
        _ => String::new(),
    }
}

fn git_suffix() -> Option<String> {
    let hash = std::env::var("VERGEN_GIT_SHA").ok()?;
    let dirty = match std::env::var("VERGEN_GIT_DIRTY").as_deref() {
        Ok("true") => "-dirty",
        _ => "",
    };
    Some(format!("+{hash}{dirty}"))
}
```

## lib.rs

In the same crate as `build.rs`.

```rust
pub const APP_NAME: &str = env!("CARGO_CRATE_NAME");
pub const APP_VERSION: &str = concat!(env!("CARGO_PKG_VERSION"), env!("VERSION_SUFFIX"));
```

## Call sites

Always use `APP_NAME` and `APP_VERSION` for the application name and version.

When using clap: `#[command(name = app::APP_NAME, version = app::APP_VERSION)]`
