//! select: the first case that matches decides
//! (specs/level-1/select/SPEC.md; proofs: `select_*` in `proofs/lean/Uncode/Level1.lean`).
//! Tests are looked at one by one, in order; after the first match nothing later is looked at.

/// A test and what to do when it passes.
pub struct Case<'a, A, B> {
    pub when: Box<dyn Fn(&A) -> bool + 'a>,
    pub then: Box<dyn Fn(&A) -> B + 'a>,
}

/// A case from two closures.
pub fn case<'a, A, B>(when: impl Fn(&A) -> bool + 'a, then: impl Fn(&A) -> B + 'a) -> Case<'a, A, B> {
    Case { when: Box::new(when), then: Box::new(then) }
}

/// Without a default: `None` when no case matches.
pub fn select<'a, A: 'a, B: 'a>(cases: Vec<Case<'a, A, B>>) -> impl Fn(&A) -> Option<B> + 'a {
    move |input| cases.iter().find(|c| (c.when)(input)).map(|c| (c.then)(input))
}

/// With a default: there is always a result.
pub fn select_or<'a, A: 'a, B: 'a>(cases: Vec<Case<'a, A, B>>, default: impl Fn(&A) -> B + 'a) -> impl Fn(&A) -> B + 'a {
    move |input| match cases.iter().find(|c| (c.when)(input)) {
        Some(c) => (c.then)(input),
        None => default(input),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    fn size<'a>() -> Vec<Case<'a, i32, &'static str>> {
        vec![case(|x: &i32| *x < 0, |_| "negative"), case(|x: &i32| *x < 10, |_| "small"), case(|x: &i32| *x < 100, |_| "medium")]
    }

    #[test]
    fn s1_the_first_case_that_matches_decides() {
        let f = select(size());
        assert_eq!((f(&-5), f(&5), f(&50)), (Some("negative"), Some("small"), Some("medium")));
    }

    #[test]
    fn no_match_gives_none_or_the_default() {
        assert_eq!(select(size())(&1000), None);
        assert_eq!(select_or(size(), |_| "large")(&1000), "large");
        assert_eq!(select(Vec::<Case<i32, i32>>::new())(&1), None);
        assert_eq!(select_or(Vec::<Case<i32, i32>>::new(), |x| x * 2)(&4), 8);
    }

    #[test]
    fn s11_after_the_first_match_no_later_test_is_looked_at() {
        let calls = RefCell::new(vec![0, 0, 0]);
        let defaulted = RefCell::new(false);
        let c = |i: usize, hit: bool| {
            let calls = &calls;
            case(move |_: &i32| { calls.borrow_mut()[i] += 1; hit }, move |_: &i32| i)
        };
        let got = select_or(vec![c(0, true), c(1, true), c(2, false)], |_| { *defaulted.borrow_mut() = true; 99 })(&1);
        assert_eq!((got, calls.borrow().clone(), *defaulted.borrow()), (0, vec![1, 0, 0], false));
    }

    #[test]
    fn s12_two_lists_of_cases_one_after_the_other() {
        let a = || vec![case(|x: &i32| *x < 0, |_| "negative")];
        let b = || vec![case(|x: &i32| *x > 100, |_| "big")];
        for x in [-5, 500, 7] {
            let mut joined = a();
            joined.extend(b());
            let want = select(a())(&x).unwrap_or_else(|| select_or(b(), |_| "other")(&x));
            assert_eq!(select_or(joined, |_| "other")(&x), want);
        }
    }

    #[test]
    fn a_catch_all_hides_the_default_and_one_case_is_if_then_else() {
        let caught = select_or(vec![case(|x: &i32| *x > 5, |_| "big"), case(|_: &i32| true, |_| "rest")], |_| "default");
        assert_eq!((caught(&9), caught(&1)), ("big", "rest"));
        let f = select_or(vec![case(|x: &i32| x % 2 == 0, |x| x / 2)], |x| x * 3 + 1);
        assert_eq!((f(&8), f(&7)), (4, 22));
    }
}
