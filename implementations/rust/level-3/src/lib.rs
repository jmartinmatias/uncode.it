//! uncode.it level 3 in Rust, started. One module per primitive; each may use the levels below.
//! Specs: `specs/level-3/<name>/SPEC.md`. Proofs: `proofs/lean/Uncode/Level3.lean`.

pub mod cache;
pub mod gate;
pub mod api_client;
pub mod middleware;
pub mod monitor;
pub mod pipeline;
pub mod router;
pub mod queue;
pub mod store;
pub mod state_machine;
pub mod worker;
