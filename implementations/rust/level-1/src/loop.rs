//! loop: repeat a step until a condition holds, or a limit is reached
//! (specs/level-1/loop/SPEC.md; proofs: `iterate_*` in `proofs/lean/Uncode/Level1.lean`).
//!
//! The spec's mapOver, filterBy and reduceInto are this crate's `map`, `filter` and `reduce`.
//! This module is the fourth function, the one that is new: `iterate_until`.

/// How an iteration ended. `done` is false exactly when the limit stopped it.
#[derive(Debug, Clone, PartialEq)]
pub struct Report<S> {
    pub state: S,
    pub done: bool,
    pub steps: usize,
}

/// The limit used when none is given.
pub const DEFAULT_LIMIT: usize = 10_000;

/// Apply `step` until `done` holds or `limit` steps have been taken, and say how it ended.
/// A state that already satisfies `done` comes back as it is. A limit of zero takes no step.
pub fn iterate_until_report<S>(step: impl Fn(S) -> S, done: impl Fn(&S) -> bool, limit: usize) -> impl Fn(S) -> Report<S> {
    move |initial| {
        let (mut state, mut steps) = (initial, 0);
        while steps < limit && !done(&state) {
            state = step(state);
            steps += 1;
        }
        let finished = done(&state);
        Report { state, done: finished, steps }
    }
}

/// The final state only. It cannot tell "finished" from "gave up at the limit": use
/// `iterate_until_report` where that matters.
pub fn iterate_until<S>(step: impl Fn(S) -> S, done: impl Fn(&S) -> bool, limit: usize) -> impl Fn(S) -> S {
    let run = iterate_until_report(step, done, limit);
    move |initial| run(initial).state
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn s8_s13_it_runs_until_the_condition_holds_and_says_so() {
        let r = iterate_until_report(|n: i32| n - 1, |n| *n <= 0, 100)(5);
        assert_eq!(r, Report { state: 0, done: true, steps: 5 });
        assert_eq!(iterate_until(|n: i32| n - 1, |n| *n <= 0, DEFAULT_LIMIT)(5), 0);
    }

    #[test]
    fn s9_s13_the_limit_stops_it_and_the_report_says_it_gave_up() {
        let r = iterate_until_report(|n: i32| n + 1, |_| false, 100)(0);
        assert_eq!(r, Report { state: 100, done: false, steps: 100 });
    }

    #[test]
    fn s14_s15_already_done_and_a_limit_of_zero_take_no_step() {
        let steps = Cell::new(0);
        let count = |n: i32| { steps.set(steps.get() + 1); n + 1 };
        assert_eq!(iterate_until(count, |_| true, 50)(7), 7);
        assert_eq!(iterate_until_report(count, |_| false, 0)(5), Report { state: 5, done: false, steps: 0 });
        assert_eq!(steps.get(), 0);
    }

    #[test]
    fn it_never_steps_past_the_first_state_that_satisfies_the_condition() {
        let seen = std::cell::RefCell::new(Vec::new());
        let r = iterate_until_report(|n: i32| { seen.borrow_mut().push(n); n * 2 }, |n| *n > 20, 100)(1);
        assert_eq!(r, Report { state: 32, done: true, steps: 5 });
        assert!(seen.borrow().iter().all(|n| *n <= 20));
    }

    #[test]
    fn once_finished_a_larger_limit_changes_nothing() {
        let run = |limit| iterate_until_report(|n: u64| n * 3 + 1, |n| *n > 1000, limit)(1);
        assert_eq!(run(10), run(10_000));
        assert!(run(10).done);
    }
}
