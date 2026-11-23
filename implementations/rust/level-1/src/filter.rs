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

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashSet;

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
