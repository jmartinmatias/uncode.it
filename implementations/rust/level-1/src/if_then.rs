//! if-then: one test, two ways to go
//! (specs/level-1/if-then/SPEC.md; proofs: `ifThen_*` in `proofs/lean/Uncode/Level1.lean`).
//! The test runs once, and only the chosen branch runs.

/// With an else: there is always a result.
pub fn if_then<A, B>(test: impl Fn(&A) -> bool, then: impl Fn(&A) -> B, otherwise: impl Fn(&A) -> B) -> impl Fn(&A) -> B {
    move |input| if test(input) { then(input) } else { otherwise(input) }
}

/// Without an else: `None` when the test fails.
pub fn if_then_only<A, B>(test: impl Fn(&A) -> bool, then: impl Fn(&A) -> B) -> impl Fn(&A) -> Option<B> {
    move |input| if test(input) { Some(then(input)) } else { None }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn the_test_chooses_the_branch() {
        let f = if_then(|x: &i32| *x > 0, |x| x * 2, |x| x - 1);
        assert_eq!((f(&5), f(&-5)), (10, -6));
    }

    #[test]
    fn without_an_else_a_failing_test_gives_none() {
        let f = if_then_only(|x: &i32| *x > 0, |x| x * 2);
        assert_eq!((f(&5), f(&-5)), (Some(10), None));
        assert_eq!(f(&-5).unwrap_or(-6), if_then(|x: &i32| *x > 0, |x| x * 2, |_| -6)(&-5));
    }

    #[test]
    fn s13_the_test_runs_once_and_only_the_chosen_branch_runs() {
        let (tests, thens, elses) = (Cell::new(0), Cell::new(0), Cell::new(0));
        let f = if_then(
            |x: &i32| { tests.set(tests.get() + 1); *x > 0 },
            |_| { thens.set(thens.get() + 1); "pos" },
            |_| { elses.set(elses.get() + 1); "neg" },
        );
        assert_eq!((f(&5), f(&-5)), ("pos", "neg"));
        assert_eq!((tests.get(), thens.get(), elses.get()), (2, 1, 1));
    }

    #[test]
    fn s14_turning_the_test_round_swaps_the_branches_and_same_branches_ignore_the_test() {
        let p = |x: &i32| *x > 0;
        for x in [5, -5] {
            assert_eq!(if_then(|y: &i32| !p(y), |x| x * 2, |x| x - 1)(&x), if_then(p, |x| x - 1, |x| x * 2)(&x));
            assert_eq!(if_then(p, |x| x * 2, |x| x * 2)(&x), x * 2);
            assert_eq!(if_then(p, if_then(p, |x| x + 1, |x| x + 2), |x| x + 3)(&x), if_then(p, |x| x + 1, |x| x + 3)(&x));
        }
    }
}
