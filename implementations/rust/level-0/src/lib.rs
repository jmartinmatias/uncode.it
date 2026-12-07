//! uncode.it level 0: the 19 axioms in Rust.
//!
//! One module per primitive, no dependencies. Specs: `specs/level-0/<name>/SPEC.md`.
//! Laws proved in Lean: `proofs/lean/Uncode/Level0.lean`; the tests here check the same laws.
//!
//! Rust is typed at compile time, so some spec questions cannot be asked here: `equals(1, 1.0)`
//! and `equals(true, 1)` do not compile, as in Go. For data whose type is only known at run time
//! (JSON-like values), use [`is_type::Value`], on which `equals`, `compare` and `is_type` work.

pub mod and;
pub mod apply;
pub mod clone;
pub mod compare;
pub mod compose;
pub mod constant;
pub mod converge;
pub mod curry;
pub mod equals;
pub mod flip;
pub mod hash;
pub mod identity;
pub mod is_type;
pub mod noop;
pub mod not;
pub mod nothing;
pub mod or;
pub mod pair;
pub mod partial;
pub mod valid_text;
