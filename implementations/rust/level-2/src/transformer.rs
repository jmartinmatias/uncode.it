//! transformer: a row of steps that data passes through (specs/level-2/transformer/SPEC.md).
//! Proofs: the `transformer` section of `proofs/lean/Uncode/Level2.lean`. They are about a
//! model, a list of steps over a list of items; this code is that model and is tested against
//! the rules. Work on several items at once (`parallel`) is not modelled and not built here.
//!
//! Batches reuse the `batch` module of this crate, as the proofs reuse the batch theorems.

use crate::batch::batch;
use std::rc::Rc;

enum Step<T> {
    Map(Rc<dyn Fn(T) -> T>),
    Filter(Rc<dyn Fn(&T) -> bool>),
    Tap(Rc<dyn Fn(&[T])>),
}

impl<T> Clone for Step<T> {
    fn clone(&self) -> Self {
        match self {
            Step::Map(f) => Step::Map(Rc::clone(f)),
            Step::Filter(p) => Step::Filter(Rc::clone(p)),
            Step::Tap(t) => Step::Tap(Rc::clone(t)),
        }
    }
}

/// The steps so far. Adding a step gives a new transformer; the one it was added to is unchanged.
pub struct Transformer<T> {
    steps: Vec<Step<T>>,
}

impl<T> Clone for Transformer<T> {
    fn clone(&self) -> Self {
        Transformer { steps: self.steps.clone() }
    }
}

impl<T: Clone + 'static> Default for Transformer<T> {
    fn default() -> Self {
        Self::new()
    }
}

impl<T: Clone + 'static> Transformer<T> {
    pub fn new() -> Self {
        Transformer { steps: Vec::new() }
    }

    fn with(&self, step: Step<T>) -> Self {
        let mut steps = self.steps.clone();
        steps.push(step);
        Transformer { steps }
    }

    /// Change each item.
    pub fn map(&self, f: impl Fn(T) -> T + 'static) -> Self {
        self.with(Step::Map(Rc::new(f)))
    }

    /// Keep the items that pass.
    pub fn filter(&self, keep: impl Fn(&T) -> bool + 'static) -> Self {
        self.with(Step::Filter(Rc::new(keep)))
    }

    /// Look at the items as they are at this place. A tap only gets to read them.
    pub fn tap(&self, look: impl Fn(&[T]) + 'static) -> Self {
        self.with(Step::Tap(Rc::new(look)))
    }

    /// Run the steps in order. The input is not changed.
    pub fn run(&self, input: &[T]) -> Vec<T> {
        let mut items = input.to_vec();
        for step in &self.steps {
            match step {
                Step::Map(f) => items = items.into_iter().map(|x| f(x)).collect(),
                Step::Filter(keep) => items.retain(|x| keep(x)),
                Step::Tap(look) => look(&items),
            }
        }
        items
    }

    /// Run the steps, then combine what is left into one value.
    pub fn reduce<R>(&self, input: &[T], initial: R, combine: impl Fn(R, T) -> R) -> R {
        self.run(input).into_iter().fold(initial, combine)
    }
}

/// Work through the items in batches of `size` and join the results, in order.
pub fn in_batches<T: Clone, U>(items: &[T], size: usize, work: impl Fn(Vec<T>) -> Vec<U>) -> Vec<U> {
    batch(items, size).into_iter().flat_map(work).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    const DATA: [i64; 6] = [5, -2, 8, 0, 3, -7];

    #[test]
    fn scenarios() {
        assert_eq!(Transformer::new().map(|x: i64| x * 2).run(&[1, 2, 3]), vec![2, 4, 6]);
        assert_eq!(Transformer::new().map(|x: i64| x * 2).filter(|x| *x > 4).run(&[1, 2, 3]), vec![6]);
        assert_eq!(Transformer::new().filter(|x: &i64| *x > 0).map(|x| x * 10).reduce(&[-1, 2, 3], 0, |a, x| a + x), 50);
        assert_eq!(Transformer::<i64>::new().run(&[1, 2, 3]), vec![1, 2, 3]);
        let t1 = Transformer::new().map(|x: i64| x + 1); // S8: adding a step leaves t1 as it was
        let t2 = t1.filter(|x| *x > 2);
        assert_eq!((t1.run(&[1, 2, 3]), t2.run(&[1, 2, 3])), (vec![2, 3, 4], vec![3, 4]));
    }

    // Rules proved in Lean, about a model. These tests hold this code to them.
    #[test]
    fn rules() {
        let (f, g) = (|x: i64| x + 1, |x: i64| x * 2);
        let (p, q) = (|x: &i64| *x > 0, |x: &i64| x % 2 == 0);
        let t = Transformer::new;
        let first = t().map(f).filter(p);
        assert_eq!(first.map(g).run(&DATA), t().map(g).run(&first.run(&DATA))); // steps chain
        assert_eq!(t().map(f).map(g).run(&DATA), t().map(move |x| g(f(x))).run(&DATA)); // two maps are one
        assert_eq!(t().filter(p).filter(q).run(&DATA), t().filter(move |x| p(x) && q(x)).run(&DATA));
        assert_eq!(t().map(f).filter(p).run(&DATA), t().filter(move |x| p(&f(*x))).map(f).run(&DATA));
        assert!(t().map(f).filter(p).filter(q).run(&DATA).len() <= DATA.len()); // no step adds items
        assert_eq!(t().map(g).reduce(&DATA, 0, |a, x| a + x), DATA.iter().map(|x| g(*x)).sum::<i64>());
        // A tap changes nothing and sees the items at its place.
        let seen = Rc::new(RefCell::new(Vec::new()));
        let log = Rc::clone(&seen);
        let with_tap = t().map(f).tap(move |items| log.borrow_mut().push(items.to_vec())).filter(p).run(&DATA);
        assert_eq!(with_tap, t().map(f).filter(p).run(&DATA));
        assert_eq!(*seen.borrow(), vec![DATA.iter().map(|x| f(*x)).collect::<Vec<_>>()]);
        // Batches give the same, whatever the size.
        let items: Vec<i64> = (0..23).collect();
        let want: Vec<i64> = items.iter().map(|x| g(*x)).collect();
        for size in 1..30 {
            assert_eq!(in_batches(&items, size, |chunk| chunk.into_iter().map(g).collect()), want);
        }
    }
}
