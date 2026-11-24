//! uncode.it level 2 in Rust, started. One module per primitive; each may use levels 0 and 1.
//! Specs: `specs/level-2/<name>/SPEC.md`. Proofs: `proofs/lean/Uncode/Level2.lean`.

pub mod batch;
pub mod circuit_breaker;
pub mod emitter;
pub mod fetcher;
pub mod iterator;
pub mod lens;
pub mod list;
pub mod matcher;
pub mod option;
pub mod pool;
pub mod record;
pub mod result;
pub mod scheduler;
pub mod stream;
pub mod transformer;
pub mod validator;
