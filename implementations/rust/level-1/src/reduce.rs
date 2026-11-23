//! reduce: combine a collection into one value, left to right
//! (specs/level-1/reduce/SPEC.md; proofs: `reduce_*` in `proofs/lean/Uncode/Level1.lean`).

/// With a start value. An empty collection gives the start value back.
pub fn reduce<A, B>(mut step: impl FnMut(B, &A) -> B, start: B) -> impl FnOnce(&[A]) -> B {
    move |items| items.iter().fold(start, &mut step)
}

/// With a start value and the position as the third argument.
pub fn reduce_indexed<A, B>(mut step: impl FnMut(B, &A, usize) -> B, start: B) -> impl FnOnce(&[A]) -> B {
    move |items| items.iter().enumerate().fold(start, |acc, (i, x)| step(acc, x, i))
}

/// Without a start value: the first element is the start. `None` for an empty collection; one
/// element is returned as it is, without calling `step`.
pub fn reduce_no_start<A: Clone>(mut step: impl FnMut(A, &A) -> A) -> impl FnMut(&[A]) -> Option<A> {
    move |items| {
        let (first, rest) = items.split_first()?;
        Some(rest.iter().fold(first.clone(), &mut step))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn with_a_start_value() {
        assert_eq!(reduce(|acc: i32, x: &i32| acc + x, 0)(&[1, 2, 3]), 6);
        assert_eq!(reduce(|acc: i32, x: &i32| acc + x, 7)(&[]), 7);
        assert_eq!(reduce(|acc: String, x: &&str| acc + x, String::new())(&["a", "b", "c"]), "abc");
    }

    #[test]
    fn without_a_start_value() {
        let mut calls = 0;
        {
            let mut sum = reduce_no_start(|a: i32, b: &i32| { calls += 1; a + b });
            assert_eq!((sum(&[]), sum(&[5])), (None, Some(5)));
            assert_eq!(sum(&[1, 2, 3]), Some(6));
        }
        assert_eq!(calls, 2);
    }

    #[test]
    fn in_parts_and_counting_map_and_filter_are_reduces() {
        let (a, b) = (vec![1, 2, 3], vec![4, 5]);
        let whole: Vec<i32> = a.iter().chain(b.iter()).cloned().collect();
        let add = |acc: i32, x: &i32| acc + x;
        assert_eq!(reduce(add, 0)(&whole), reduce(add, reduce(add, 0)(&a))(&b));
        assert_eq!(reduce(|n: usize, _: &i32| n + 1, 0)(&whole), whole.len());
        assert_eq!(reduce(|mut acc: Vec<i32>, x: &i32| { acc.push(x * 2); acc }, vec![])(&a), vec![2, 4, 6]);
        assert_eq!(reduce(|mut acc: Vec<i32>, x: &i32| { if x % 2 == 1 { acc.push(*x) } acc }, vec![])(&whole), vec![1, 3, 5]);
    }

    #[test]
    fn the_index_variant() {
        assert_eq!(reduce_indexed(|mut acc: Vec<usize>, _: &char, i| { acc.push(i); acc }, vec![])(&['a', 'b']), vec![0, 1]);
    }
}
