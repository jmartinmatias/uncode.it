//! uncode.it level 1 in Rust: every proved brick, and signature. One module per primitive; each may use level 0.
//! Specs: `specs/level-1/<name>/SPEC.md`. Proofs: `proofs/lean/Uncode/Level1.lean`.

pub mod chain;
pub mod debounce;
pub mod defer;
pub mod fallback;
pub mod filter;
pub mod guard;
pub mod if_then;
pub mod join;
pub mod r#loop;
pub mod map;
pub mod memo;
pub mod merge;
pub mod pipe;
pub mod race;
pub mod reduce;
pub mod retry;
pub mod select;
mod sha512;
pub mod signature;
pub mod split;
pub mod tap;
pub mod throttle;
pub mod timeout;
pub mod try_catch;
