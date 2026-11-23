//! map: apply a function to every element, keeping number and order
//! (specs/level-1/map/SPEC.md; proofs: `map_*` in `proofs/lean/Uncode/Level1.lean`).
//! The function is called exactly once per element, in order, and the input is not changed.

/// The mapped collection. `f` gets a shared reference, so it cannot change the input.
pub fn map<A, B>(mut f: impl FnMut(&A) -> B) -> impl FnMut(&[A]) -> Vec<B> {
    move |items| items.iter().map(&mut f).collect()
}

/// The same, with the position as the second argument.
pub fn map_indexed<A, B>(mut f: impl FnMut(&A, usize) -> B) -> impl FnMut(&[A]) -> Vec<B> {
    move |items| items.iter().enumerate().map(|(i, x)| f(x, i)).collect()
}

/// A function that can fail: the first failure comes out and there are no partial results.
pub fn try_map<A, B, E>(mut f: impl FnMut(&A) -> Result<B, E>) -> impl FnMut(&[A]) -> Result<Vec<B>, E> {
    move |items| items.iter().map(&mut f).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn same_number_same_order_and_the_input_is_untouched() {
        let input = vec![1, 2, 3];
        assert_eq!(map(|x: &i32| x * 2)(&input), vec![2, 4, 6]);
        assert_eq!(input, vec![1, 2, 3]);
        assert_eq!(map(|x: &i32| x * 2)(&[]), Vec::<i32>::new());
    }

    #[test]
    fn s13_the_function_is_called_exactly_once_per_element_in_order() {
        let mut seen = Vec::new();
        let out = {
            let mut shout = map(|x: &&str| { seen.push(*x); x.to_uppercase() });
            shout(&["a", "b", "c"])
        };
        assert_eq!((out, seen), (vec!["A".to_string(), "B".into(), "C".into()], vec!["a", "b", "c"]));
    }

    #[test]
    fn the_identity_changes_nothing_and_two_maps_are_one() {
        let l = vec![3, 1, 2];
        assert_eq!(map(|x: &i32| *x)(&l), l);
        let (f, g) = (|x: &i32| x + 1, |x: &i32| x * 10);
        assert_eq!(map(g)(&map(f)(&l)), map(|x: &i32| g(&f(x)))(&l));
    }

    #[test]
    fn the_index_variant_and_the_failing_variant() {
        assert_eq!(map_indexed(|x: &char, i| (i, *x))(&['a', 'b']), vec![(0, 'a'), (1, 'b')]);
        let half = |x: &i32| if x % 2 == 0 { Ok(x / 2) } else { Err(format!("odd: {x}")) };
        assert_eq!(try_map(half)(&[2, 4]), Ok(vec![1, 2]));
        assert_eq!(try_map(half)(&[2, 3, 4]), Err("odd: 3".to_string()));
    }
}
