//! iterator: walk through a collection one element at a time (specs/level-2/iterator/SPEC.md).
//! Proofs: the `iterator` section of `proofs/lean/Uncode/Level2.lean`. They are about a model,
//! a list and a position in it; this code is that model and is tested against the rules.
//!
//! Rust has its own `Iterator` for lazy chains. What the spec adds is `has_next` without
//! reading, and `reset`; `rest` hands the unread part to Rust's own map, filter, take and skip.

/// A list and how far it has been read.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Iter<T> {
    all: Vec<T>,
    pos: usize,
}

/// `next` was called on an exhausted iterator.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Exhausted;

impl<T: Clone> Iter<T> {
    pub fn new(items: Vec<T>) -> Self {
        Iter { all: items, pos: 0 }
    }

    /// A string, character by character.
    pub fn chars(text: &str) -> Iter<char> {
        Iter::new(text.chars().collect())
    }

    /// Whether anything is left. Reads nothing.
    pub fn has_next(&self) -> bool {
        self.pos < self.all.len()
    }

    /// The next element, or `Exhausted`.
    #[allow(clippy::should_implement_trait)]
    pub fn next(&mut self) -> Result<T, Exhausted> {
        let item = self.all.get(self.pos).cloned().ok_or(Exhausted)?;
        self.pos += 1;
        Ok(item)
    }

    /// Back to the start, in the middle or after the end.
    pub fn reset(&mut self) {
        self.pos = 0;
    }

    /// What is left to read, without reading it.
    pub fn rest(&self) -> &[T] {
        &self.all[self.pos.min(self.all.len())..]
    }

    /// Read everything that is left.
    pub fn to_list(&mut self) -> Vec<T> {
        let out = self.rest().to_vec();
        self.pos = self.all.len();
        out
    }

    /// Read everything that is left and combine it.
    pub fn fold<R>(&mut self, initial: R, step: impl FnMut(R, T) -> R) -> R {
        self.to_list().into_iter().fold(initial, step)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn holdouts() {
        let mut empty: Iter<i32> = Iter::new(vec![]);
        assert!(!empty.has_next() && empty.next() == Err(Exhausted));
        let mut one = Iter::new(vec![7]);
        assert_eq!((one.has_next(), one.next(), one.has_next(), one.next()), (true, Ok(7), false, Err(Exhausted)));
        assert_eq!(Iter::<char>::chars("a😀b").to_list(), vec!['a', '😀', 'b']);
        let mut it = Iter::new(vec![1, 2, 3, 4]);
        assert_eq!(it.fold(0, |a, x| a + x), 10);
    }

    // Rules proved in Lean, about a model. These tests hold this code to them.
    #[test]
    fn rules() {
        for n in 0..9usize {
            let all: Vec<usize> = (0..n).collect();
            let mut it = Iter::new(all.clone());
            assert_eq!(it.rest(), &all[..]); // iterator_starts_with_everything
            let mut seen = Vec::new();
            while it.has_next() {
                let before = it.rest().to_vec();
                let x = it.next().unwrap(); // hasNext agrees with next
                assert_eq!(before, [vec![x], it.rest().to_vec()].concat()); // next gives the first left
                seen.push(x);
                if seen.len() == n / 2 {
                    let mut again = it.clone();
                    again.reset();
                    again.reset(); // twice is once
                    assert_eq!(again.rest(), &all[..]); // reset in the middle
                }
            }
            assert_eq!(seen, all);
            assert_eq!(it.next(), Err(Exhausted)); // exhausted gives nothing
            it.reset();
            assert_eq!(it.to_list(), all); // reset after the end
            assert!(!it.has_next()); // drained is exhausted
            for k in 0..=n + 1 {
                let (take, drop): (Vec<_>, Vec<_>) = (all.iter().take(k).cloned().collect(), all.iter().skip(k).cloned().collect());
                assert!(take.len() <= k && all.starts_with(&take));
                assert_eq!([take, drop].concat(), all); // take and drop split
            }
        }
        let doubled_then_kept: Vec<i32> = [1, 2, 3].iter().map(|x| x * 2).filter(|x| *x > 2).collect();
        let kept_then_doubled: Vec<i32> = [1, 2, 3].iter().filter(|x| **x > 2).map(|x| x * 2).collect();
        let corrected: Vec<i32> = [1, 2, 3].iter().filter(|x| **x * 2 > 2).map(|x| x * 2).collect();
        assert_ne!(doubled_then_kept, kept_then_doubled); // law 1 as first written is false
        assert_eq!(doubled_then_kept, corrected); // iterator_filter_after_map
    }
}
