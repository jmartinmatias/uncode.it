//! uncode.it level 5 in Rust, started. The toolbox and the kept-machine keep a log in a JSON
//! file, which this workspace cannot read (no dependencies, and the standard library has no
//! JSON). What is here are the models their rules are proved on, built from the levels below.
//! Specs: `specs/level-5/<name>/SPEC.md`. Proofs: `proofs/lean/Uncode/Level5.lean`.

pub mod agent;
pub mod cli_tool;
pub mod kept_machine;
pub mod toolbox;
pub mod web_service;
