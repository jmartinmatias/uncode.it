//! filter: keep the elements that pass a test, in order
//! (specs/level-1/filter/SPEC.md; proofs: `filter_*` in `proofs/lean/Uncode/Level1.lean`).
//! The predicate is called exactly once per element, in order, and the input is not changed.

pub fn filter<A: Clone>(mut keep: impl FnMut(&A) -> bool) -> impl FnMut(&[A]) -> Vec<A> {
    move |items| items.iter().filter(|x| keep(x)).cloned().collect()
}

/// The same, with the position as the second argument.
pub fn filter_indexed<A: Clone>(mut keep: impl FnMut(&A, usize) -> bool) -> impl FnMut(&[A]) -> Vec<A> {
    move |items| items.iter().enumerate().filter(|(i, x)| keep(x, *i)).map(|(_, x)| x.clone()).collect()
}

/// Filter with a test that carries notes from call to call. Gives what was kept, the notes at the
/// end, and every element the test was called on, in the order of the calls.
pub fn filter_noting<A: Clone, N>(test: impl Fn(N, &A) -> (bool, N), notes: N, items: &[A]) -> (Vec<A>, N, Vec<A>) {
    let (mut kept, mut calls, mut notes) = (Vec::new(), Vec::new(), notes);
    for a in items {
        let (keep, next) = test(notes, a);
        notes = next;
        calls.push(a.clone());
        if keep {
            kept.push(a.clone());
        }
    }
    (kept, notes, calls)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashSet;

    #[test]
    fn a_test_that_remembers_is_called_once_per_element() {
        let first_time = |mut seen: Vec<i32>, a: &i32| {
            let fresh = !seen.contains(a);
            seen.push(*a);
            (fresh, seen)
        };
        for code in 0..3u32.pow(5) {
            let xs: Vec<i32> = (0..5).map(|i| (code / 3u32.pow(i) % 3) as i32).collect();
            let (kept, _, calls) = filter_noting(first_time, vec![], &xs);
            assert_eq!(calls, xs); // filter_calls_the_test_once_per_element
            assert!(kept.iter().enumerate().all(|(i, x)| !kept[..i].contains(x))); // filter_first_time_keeps_no_repeats
            let (plain, _, _) = filter_noting(|n: (), a: &i32| (*a > 0, n), (), &xs);
            assert_eq!(plain, filter(|x: &i32| *x > 0)(&xs)); // filter_noting_nothing_is_filter
        }
    }

    #[test]
    fn everything_kept_passes_everything_that_passes_is_kept_in_order() {
        let input = vec![5, -1, 3, 0, 8];
        let out = filter(|x: &i32| *x > 0)(&input);
        assert_eq!(out, vec![5, 3, 8]);
        assert_eq!(input, vec![5, -1, 3, 0, 8]);
    }

    #[test]
    fn s13_the_predicate_is_called_exactly_once_per_element() {
        let mut seen = HashSet::new();
        let mut calls = 0;
        let out = {
            let mut first_of_each = filter(|x: &i32| { calls += 1; seen.insert(*x) });
            first_of_each(&[1, 2, 1, 3, 2])
        };
        assert_eq!((out, calls), (vec![1, 2, 3], 5));
    }

    #[test]
    fn twice_is_once_and_two_filters_are_one() {
        let l = vec![1, 2, 3, 4, 5, 6];
        let (p, q) = (|x: &i32| x % 2 == 0, |x: &i32| *x > 2);
        assert_eq!(filter(p)(&filter(p)(&l)), filter(p)(&l));
        assert_eq!(filter(q)(&filter(p)(&l)), filter(|x: &i32| p(x) && q(x))(&l));
        assert_eq!(filter(|_: &i32| true)(&l), l);
        assert!(filter(|_: &i32| false)(&l).is_empty());
    }

    #[test]
    fn the_index_variant() {
        assert_eq!(filter_indexed(|_: &char, i| i % 2 == 0)(&['a', 'b', 'c']), vec!['a', 'c']);
    }
}
