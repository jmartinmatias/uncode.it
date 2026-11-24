//! stream: a sequence with no end, read a piece at a time (specs/level-2/stream/SPEC.md).
//! Proofs: the `stream` section of `proofs/lean/Uncode/Level2.lean`. They are about a model
//! (a function from a position to the element there); this code is lazy and is tested against
//! the rules.
//!
//! A `Stream` is a value. Reading from it does not use it up: every read starts again from the
//! first element, so taking three elements twice gives the same three twice.

use std::rc::Rc;

/// A lazy sequence. Cloning it is cheap and gives the same stream.
pub struct Stream<T>(Rc<dyn Fn() -> Box<dyn Iterator<Item = T>>>);

impl<T> Clone for Stream<T> {
    fn clone(&self) -> Self {
        Stream(Rc::clone(&self.0))
    }
}

/// `initial`, `next(initial)`, ... computing each element only when it is asked for.
struct Steps<T> {
    last: Option<T>,
    initial: Option<T>,
    next: Rc<dyn Fn(&T) -> T>,
}

impl<T: Clone> Iterator for Steps<T> {
    type Item = T;
    fn next(&mut self) -> Option<T> {
        let value = match self.initial.take() {
            Some(first) => first,
            None => (self.next)(self.last.as_ref()?),
        };
        self.last = Some(value.clone());
        Some(value)
    }
}

impl<T: Clone + 'static> Stream<T> {
    /// `stream(initial, next)`: initial, next(initial), next(next(initial)), ...
    pub fn iterate(initial: T, next: impl Fn(&T) -> T + 'static) -> Self {
        let next: Rc<dyn Fn(&T) -> T> = Rc::new(next);
        Stream(Rc::new(move || {
            Box::new(Steps { last: None, initial: Some(initial.clone()), next: Rc::clone(&next) })
        }))
    }

    /// The same value for ever.
    pub fn repeat(value: T) -> Self {
        Stream(Rc::new(move || Box::new(std::iter::repeat(value.clone()))))
    }

    /// A stream of the items of a list; it ends when they do.
    pub fn from_vec(items: Vec<T>) -> Self {
        Stream(Rc::new(move || Box::new(items.clone().into_iter())))
    }

    /// The first `n` elements, or all of them when the stream ends sooner.
    pub fn take(&self, n: usize) -> Vec<T> {
        (self.0)().take(n).collect()
    }

    /// Apply `f` to each element, lazily.
    pub fn map<U: 'static>(&self, f: impl Fn(T) -> U + 'static) -> Stream<U> {
        let (source, f) = (self.clone(), Rc::new(f));
        Stream(Rc::new(move || {
            let f = Rc::clone(&f);
            Box::new((source.0)().map(move |x| f(x)))
        }))
    }

    /// Only the elements that pass the test. On a stream with no end and no match this never ends.
    pub fn filter(&self, keep: impl Fn(&T) -> bool + 'static) -> Stream<T> {
        let (source, keep) = (self.clone(), Rc::new(keep));
        Stream(Rc::new(move || {
            let keep = Rc::clone(&keep);
            Box::new((source.0)().filter(move |x| keep(x)))
        }))
    }

    /// Leave out the first `k`.
    pub fn skip(&self, k: usize) -> Stream<T> {
        let source = self.clone();
        Stream(Rc::new(move || Box::new((source.0)().skip(k))))
    }

    /// Pair the elements position by position. Ends when either stream does.
    pub fn zip<U: Clone + 'static>(&self, other: &Stream<U>) -> Stream<(T, U)> {
        let (a, b) = (self.clone(), other.clone());
        Stream(Rc::new(move || Box::new((a.0)().zip((b.0)()))))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    fn nat() -> Stream<u64> {
        Stream::iterate(0, |x| x + 1)
    }

    #[test]
    fn spec_examples() {
        let s = Stream::iterate(1, |x| x + 1);
        assert_eq!(s.take(5), vec![1, 2, 3, 4, 5]);
        assert_eq!(s.map(|x| x * 2).take(3), vec![2, 4, 6]);
        assert_eq!(s.filter(|x| x % 2 == 0).take(3), vec![2, 4, 6]);
        assert_eq!(Stream::repeat(42).take(3), vec![42, 42, 42]);
    }

    // Rules proved in Lean, about a model. These tests hold this code to them.
    #[test]
    fn take_gives_exactly_n_and_more_only_adds() {
        for n in 0..=30usize {
            let got = nat().take(n);
            assert_eq!(got, (0..n as u64).collect::<Vec<_>>());
            assert_eq!(nat().take(n + 7)[..n], got[..]);
        }
    }

    #[test]
    fn a_stream_is_a_value() {
        let s = nat();
        assert_eq!(s.take(3), s.take(3));
        let mapped = s.map(|x| x * 10).take(2);
        assert_eq!((mapped, s.take(2)), (vec![0, 10], vec![0, 1]));
        let left = Stream::from_vec(vec![1, 2, 3]);
        assert_eq!(left.zip(&Stream::from_vec(vec![10])).take(9), vec![(1, 10)]);
        assert_eq!(left.take(9), vec![1, 2, 3]);
    }

    #[test]
    fn lazy_take_calls_next_n_minus_1_times() {
        for n in 1..=10usize {
            let calls = Rc::new(Cell::new(0));
            let seen = Rc::clone(&calls);
            let s = Stream::iterate(0usize, move |x| {
                seen.set(seen.get() + 1);
                assert!(*x < n - 1, "looked too far");
                x + 1
            });
            s.take(n);
            assert_eq!(calls.get(), n - 1);
        }
    }

    #[test]
    fn map_skip_repeat_filter_zip() {
        let f = |x: u64| x * 3;
        assert_eq!(nat().map(f).take(9), nat().take(9).into_iter().map(f).collect::<Vec<_>>());
        assert_eq!(nat().map(f).map(|x| x + 1).take(9), nat().map(|x| x * 3 + 1).take(9));
        for k in 0..=6usize {
            for n in 0..=6usize {
                assert_eq!(nat().skip(k).take(n), nat().take(k + n)[k..].to_vec());
                assert_eq!(nat().skip(k).skip(n).take(4), nat().skip(k + n).take(4));
            }
        }
        assert_eq!(Stream::repeat(7).take(4), Stream::iterate(7, |x| *x).take(4));
        assert_eq!(nat().filter(|x| x % 2 == 0).take(6), vec![0, 2, 4, 6, 8, 10]);
        assert_eq!(nat().filter(|_| true).take(5), nat().take(5));
        assert_eq!(nat().zip(&nat().map(|x| x * x)).take(3), vec![(0, 0), (1, 1), (2, 4)]);
    }
}
