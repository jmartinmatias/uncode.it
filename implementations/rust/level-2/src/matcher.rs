//! matcher: a list of cases, and the first one that fits decides
//! (specs/level-2/matcher/SPEC.md). Proofs: the `matcher` section of
//! `proofs/lean/Uncode/Level2.lean`, which takes its rules from the level 1 `select` theorems.
//! This code does the same: a matcher is the level 1 `select` with value patterns added.
//!
//! Rust's own `match` is checked by the compiler for missing cases. This brick is for cases
//! that are built at run time, where that check is not available.

use uncode_level1::select::{case, select, Case};

/// A pattern: this very value, or anything that passes a test.
pub enum Pat<'a, T> {
    Value(T),
    Test(Box<dyn Fn(&T) -> bool + 'a>),
}

impl<'a, T: PartialEq> Pat<'a, T> {
    pub fn test(p: impl Fn(&T) -> bool + 'a) -> Self {
        Pat::Test(Box::new(p))
    }

    /// Whether a value fits this pattern.
    pub fn fits(&self, x: &T) -> bool {
        match self {
            Pat::Value(v) => x == v,
            Pat::Test(p) => p(x),
        }
    }
}

/// A list shape: one pattern per position. It fits a list of the same length whose items fit
/// one by one. It is a test like any other, so it goes wherever a pattern goes.
pub fn list_shape<'a, T: PartialEq + 'a>(parts: Vec<Pat<'a, T>>) -> Pat<'a, Vec<T>> {
    Pat::test(move |items: &Vec<T>| items.len() == parts.len() && parts.iter().zip(items).all(|(p, x)| p.fits(x)))
}

/// The cases so far. Building on a matcher gives a new one and consumes the old, so a
/// half-built matcher cannot be changed behind anyone's back.
pub struct Matcher<'a, T, R> {
    cases: Vec<Case<'a, T, R>>,
}

impl<'a, T: PartialEq + 'a, R: 'a> Default for Matcher<'a, T, R> {
    fn default() -> Self {
        Self::new()
    }
}

impl<'a, T: PartialEq + 'a, R: 'a> Matcher<'a, T, R> {
    pub fn new() -> Self {
        Matcher { cases: Vec::new() }
    }

    /// Add a case: if the pattern fits, `give` decides.
    pub fn when(mut self, pat: Pat<'a, T>, give: impl Fn(&T) -> R + 'a) -> Self {
        self.cases.push(case(move |x: &T| pat.fits(x), give));
        self
    }

    /// Finish without a default: `None` when nothing fits.
    pub fn build(self) -> impl Fn(&T) -> Option<R> + 'a {
        select(self.cases)
    }

    /// Finish with a default: there is always an answer.
    pub fn otherwise(self, default: impl Fn(&T) -> R + 'a) -> impl Fn(&T) -> R + 'a {
        let run = select(self.cases);
        move |x| run(x).unwrap_or_else(|| default(x))
    }
}

/// A test that can fail, with what to give when it fits.
pub type FallibleCase<'a, T, R, E> = (Box<dyn Fn(&T) -> Result<bool, E> + 'a>, Box<dyn Fn(&T) -> R + 'a>);

/// Run a matcher whose tests can fail: the cases in order. A test that fails ends the match with
/// its error; it is not a "no". `Ok(None)` when nothing fits.
pub fn match_fallible<T, R, E>(cases: &[FallibleCase<'_, T, R, E>], x: &T) -> Result<Option<R>, E> {
    for (test, give) in cases {
        if test(x)? {
            return Ok(Some(give(x)));
        }
    }
    Ok(None)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_test_that_fails_ends_the_match() {
        fn case<'a>(t: impl Fn(&i32) -> Result<bool, &'static str> + 'a, r: &'static str) -> FallibleCase<'a, i32, &'static str, &'static str> {
            (Box::new(t), Box::new(move |_| r))
        }
        let no = || case(|_| Ok(false), "no");
        let yes = || case(|_| Ok(true), "yes");
        let broken = || case(|_| Err("bad test"), "never");
        // matcher_a_failed_test_ends_the_match
        assert_eq!(match_fallible(&[no(), broken(), yes()], &1), Err("bad test"));
        // matcher_a_failure_after_the_fit_is_not_seen
        assert_eq!(match_fallible(&[no(), yes(), broken()], &1), Ok(Some("yes")));
        // matcher_tests_that_never_fail_are_matchRun
        let plain = Matcher::new().when(Pat::Test(Box::new(|x: &i32| *x < 0)), |_| "neg").when(Pat::Value(7), |_| "seven").build();
        for x in [-2, 0, 7] {
            let cases = [case(|x| Ok(*x < 0), "neg"), case(|x| Ok(*x == 7), "seven")];
            assert_eq!(match_fallible(&cases, &x), Ok(plain(&x)));
        }
    }
    use std::cell::Cell;

    fn sign<'a>() -> Matcher<'a, i64, &'static str> {
        Matcher::new().when(Pat::test(|x| *x > 0), |_| "pos").when(Pat::test(|x| *x < 0), |_| "neg")
    }

    #[test]
    fn holdouts() {
        assert_eq!(Matcher::new().when(Pat::Value(5), |_| "five").otherwise(|_| "other")(&5), "five");
        let m = sign().otherwise(|_| "zero");
        assert_eq!((m(&5), m(&-3), m(&0)), ("pos", "neg", "zero"));
        assert_eq!(sign().build()(&0), None); // no default, and nothing fits
        assert_eq!(Matcher::new().when(Pat::test(|_| true), |x: &i64| x * 2).build()(&5), Some(10));
    }

    // Shapes (added 24 Nov 2026). Proved in Lean on a model: matcher_shape_*.
    #[test]
    fn shapes() {
        let pair = || list_shape(vec![Pat::Value(1i64), Pat::test(|x| *x > 10)]);
        assert!(pair().fits(&vec![1, 11]));
        assert!(!pair().fits(&vec![1, 5]) && !pair().fits(&vec![2, 11]) && !pair().fits(&vec![1]) && !pair().fits(&vec![1, 11, 0]));
        assert!(list_shape::<i64>(vec![]).fits(&vec![]) && !list_shape::<i64>(vec![]).fits(&vec![1]));
        // A shape of values fits exactly that list.
        for candidate in [vec![1, 2, 3], vec![1, 2], vec![1, 2, 4], vec![]] {
            let values = list_shape(vec![Pat::Value(1), Pat::Value(2), Pat::Value(3)]);
            assert_eq!(values.fits(&candidate), candidate == vec![1, 2, 3]);
        }
        // A shape is a test like any other: the first case whose shape fits decides.
        let m = Matcher::new()
            .when(pair(), |_| "pair")
            .when(list_shape(vec![Pat::test(|_| true)]), |_| "single")
            .otherwise(|_| "other");
        assert_eq!((m(&vec![1, 11]), m(&vec![7]), m(&vec![1, 2])), ("pair", "single", "other"));
    }

    // Rules proved in Lean, about a model. These tests hold this code to them.
    #[test]
    fn rules() {
        // The first case that fits decides, whatever comes after it.
        let m = Matcher::new()
            .when(Pat::test(|x: &i64| *x > 10), |_| "big")
            .when(Pat::test(|x| *x > 0), |_| "pos")
            .when(Pat::test(|x| *x > 10), |_| "never")
            .otherwise(|_| "d");
        assert_eq!((m(&50), m(&5), m(&-1)), ("big", "pos", "d"));
        // A value pattern fits that value and no other, and is the test "is it this value?".
        for x in -3..10i64 {
            let by_value = Matcher::new().when(Pat::Value(5), |_| "hit").otherwise(|_| "miss");
            let by_test = Matcher::new().when(Pat::test(|y| *y == 5), |_| "hit").otherwise(|_| "miss");
            assert_eq!(by_value(&x), by_test(&x));
            assert_eq!(Pat::Value(5).fits(&x), x == 5);
            // Later cases change nothing already decided.
            let base = sign().build()(&x);
            let more = sign().when(Pat::test(|_| true), |_| "late").otherwise(|_| "d")(&x);
            assert!(base.is_none() || base == Some(more));
            // A shadowed case never decides.
            let with_dead = Matcher::new().when(Pat::test(|_| true), |_| "all").when(Pat::Value(5), |_| "dead").otherwise(|_| "d");
            assert_eq!(with_dead(&x), "all");
        }
        // Tests stop at the first fit.
        let tests = Cell::new(0);
        let count = |answer: bool| {
            let tests = &tests;
            move |_: &i64| {
                tests.set(tests.get() + 1);
                answer
            }
        };
        let m = Matcher::new().when(Pat::test(count(false)), |_| "a").when(Pat::test(count(true)), |_| "b").when(Pat::test(count(true)), |_| "c").build();
        assert_eq!((m(&1), tests.get()), (Some("b"), 2));
    }
}
