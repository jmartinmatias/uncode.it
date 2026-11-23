//! guard: check a value against several conditions and report every one that fails
//! (specs/level-1/guard/SPEC.md; proofs: `guard_*` in `proofs/lean/Uncode/Level1.lean`).
//! Every condition is looked at, once, in order. A check that panics has not passed.

use std::panic::{catch_unwind, AssertUnwindSafe};

/// A test and the message reported when it fails.
pub struct Condition<'a, A: ?Sized> {
    pub check: Box<dyn Fn(&A) -> bool + 'a>,
    pub message: String,
}

/// A condition from a closure and a message.
pub fn condition<'a, A: ?Sized>(check: impl Fn(&A) -> bool + 'a, message: &str) -> Condition<'a, A> {
    Condition { check: Box::new(check), message: message.to_string() }
}

/// The messages of every failing condition, in order. Empty when the value passes.
pub fn guard_errors<A: ?Sized>(conditions: &[Condition<A>], input: &A) -> Vec<String> {
    let mut errors = Vec::new();
    for c in conditions {
        match catch_unwind(AssertUnwindSafe(|| (c.check)(input))) {
            Ok(true) => {}
            Ok(false) => errors.push(c.message.clone()),
            Err(_) => errors.push(format!("{} (check failed: it panicked)", c.message)),
        }
    }
    errors
}

/// `Ok(input)` when every condition passes, otherwise every failing condition's message.
pub fn guard<'a, A: ?Sized>(conditions: &[Condition<A>], input: &'a A) -> Result<&'a A, Vec<String>> {
    let errors = guard_errors(conditions, input);
    if errors.is_empty() { Ok(input) } else { Err(errors) }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    fn rules<'a>() -> Vec<Condition<'a, i32>> {
        vec![condition(|x: &i32| *x > 0, "positive"), condition(|x: &i32| x % 2 == 0, "even"), condition(|x: &i32| *x < 100, "under 100")]
    }

    #[test]
    fn it_passes_exactly_when_every_condition_passes_and_gives_the_value_back() {
        assert_eq!(guard(&rules(), &4), Ok(&4));
        assert_eq!(guard(&Vec::<Condition<i32>>::new(), &-7), Ok(&-7));
    }

    #[test]
    fn every_failing_condition_is_reported_in_order() {
        assert_eq!(guard(&rules(), &-3), Err(vec!["positive".to_string(), "even".to_string()]));
        assert_eq!(guard(&rules(), &101), Err(vec!["even".to_string(), "under 100".to_string()]));
    }

    #[test]
    fn s12_every_condition_is_looked_at_once() {
        let calls = RefCell::new(vec![0, 0, 0]);
        let c = |i: usize, pass: bool| { let calls = &calls; condition(move |_: &i32| { calls.borrow_mut()[i] += 1; pass }, "c") };
        let conds = vec![c(0, false), c(1, false), c(2, true)];
        assert_eq!(guard_errors(&conds, &1).len(), 2);
        assert_eq!(*calls.borrow(), vec![1, 1, 1]);
    }

    #[test]
    fn s11_a_check_that_panics_has_not_passed() {
        let conds: Vec<Condition<Vec<i32>>> = vec![condition(|v: &Vec<i32>| v[0] > 0, "first is positive"), condition(|v: &Vec<i32>| !v.is_empty(), "not empty")];
        let previous = std::panic::take_hook();
        std::panic::set_hook(Box::new(|_| {}));
        let errors = guard_errors(&conds, &vec![]);
        std::panic::set_hook(previous);
        assert_eq!(errors, vec!["first is positive (check failed: it panicked)".to_string(), "not empty".to_string()]);
        assert!(guard_errors(&conds, &vec![1]).is_empty());
    }

    #[test]
    fn s14_two_guards_are_one_guard_with_all_the_conditions() {
        let a = || vec![condition(|x: &i32| *x > 0, "positive")];
        let b = || vec![condition(|x: &i32| x % 2 == 0, "even")];
        for x in [4, 3, -3] {
            let mut both = a();
            both.extend(b());
            let mut want = guard_errors(&a(), &x);
            want.extend(guard_errors(&b(), &x));
            assert_eq!(guard_errors(&both, &x), want);
        }
    }
}
