//! uncode.it level 4 in Rust, started. Level 4 is where bricks meet files, clocks and other
//! machines. This workspace takes no dependencies and the standard library has no JSON, so the
//! keeper itself is not written here: what is here are the models its rules are proved on.
//! Specs: `specs/level-4/<name>/SPEC.md`. Proofs: `proofs/lean/Uncode/Level4.lean`.

pub mod api_gateway;
pub mod auth_system;
pub mod bug_detector;
pub mod data_pipeline;
pub mod event_bus;
pub mod keeper;
pub mod notification_system;
pub mod task_engine;
