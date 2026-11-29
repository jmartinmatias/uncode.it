//! transformer: a row of steps that data passes through (specs/level-2/transformer/SPEC.md).
//! Proofs: the `transformer` section of `proofs/lean/Uncode/Level2.lean`. They are about a
//! model, a list of steps over a list of items; this code is that model and is tested against
//! the rules. Work on several items at once (`parallel`) is not modelled and not built here.
//!
//! Batches reuse the `batch` module of this crate, as the proofs reuse the batch theorems.

use crate::batch::batch;
use std::rc::Rc;

type MapFn<T> = Rc<dyn Fn(T) -> T>;
type FilterFn<T> = Rc<dyn Fn(&T) -> bool>;
type TapFn<T> = Rc<dyn Fn(&[T])>;

enum Step<T> {
    Map(MapFn<T>),
    Filter(FilterFn<T>),
    Tap(TapFn<T>),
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

/// Work on the items with at most `concurrency` of them in progress at once, on threads.
///
/// The results come back in the order of the items, whichever finished first. When work fails,
/// no item is started after it, and the error of the earliest item that failed comes out. A
/// concurrency of 0 counts as 1.
pub fn parallel<T: Sync, U: Send, E: Send>(
    items: &[T],
    work: impl Fn(&T) -> Result<U, E> + Sync,
    concurrency: usize,
) -> Result<Vec<U>, E> {
    use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
    use std::sync::Mutex;
    let next = AtomicUsize::new(0);
    let failed = AtomicBool::new(false);
    let slots: Vec<Mutex<Option<Result<U, E>>>> = items.iter().map(|_| Mutex::new(None)).collect();
    std::thread::scope(|scope| {
        for _ in 0..concurrency.max(1).min(items.len()) {
            scope.spawn(|| loop {
                if failed.load(Ordering::SeqCst) {
                    return;
                }
                let i = next.fetch_add(1, Ordering::SeqCst);
                if i >= items.len() {
                    return;
                }
                let out = work(&items[i]);
                if out.is_err() {
                    failed.store(true, Ordering::SeqCst);
                }
                *slots[i].lock().unwrap() = Some(out);
            });
        }
    });
    let mut results = Vec::with_capacity(items.len());
    let mut first_error = None;
    for slot in slots {
        match slot.into_inner().unwrap() {
            Some(Ok(value)) => results.push(value),
            Some(Err(e)) => {
                first_error.get_or_insert(e);
            }
            None => {} // never started, because something had already failed
        }
    }
    match first_error {
        Some(e) => Err(e),
        None => Ok(results),
    }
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

    // Parallel (added 24 Nov 2026). "The results are the plain map, in input order" is proved in
    // Lean on a model of any order of finishing; "never more at once than allowed" is only tested.
    #[test]
    fn parallel_work() {
        use std::sync::atomic::{AtomicUsize, Ordering};
        use std::time::Duration;
        let items: Vec<u64> = vec![5, 1, 4, 2, 3];
        let slow = |x: &u64| -> Result<u64, ()> {
            std::thread::sleep(Duration::from_millis(*x * 2));
            Ok(x * 10)
        };
        assert_eq!(parallel(&items, slow, 3), Ok(vec![50, 10, 40, 20, 30]));
        let many: Vec<u64> = (0..17).collect();
        for limit in [0, 1, 2, 4, 17, 100] {
            assert_eq!(parallel(&many, |x| Ok::<u64, ()>(x * x), limit), Ok(many.iter().map(|x| x * x).collect()));
        }
        for limit in [1usize, 2, 3, 5] {
            let (running, most) = (AtomicUsize::new(0), AtomicUsize::new(0));
            let _ = parallel(&[0u8; 12], |_| -> Result<(), ()> {
                let now = running.fetch_add(1, Ordering::SeqCst) + 1;
                most.fetch_max(now, Ordering::SeqCst);
                std::thread::sleep(Duration::from_millis(4));
                running.fetch_sub(1, Ordering::SeqCst);
                Ok(())
            }, limit);
            assert!((1..=limit).contains(&most.load(Ordering::SeqCst)));
        }
        let started = AtomicUsize::new(0);
        let out = parallel(&(0..8u64).collect::<Vec<_>>(), |x| {
            started.fetch_add(1, Ordering::SeqCst);
            // The failing item fails at once and the others take a while, so whatever the
            // machine's load, nothing after the first two or three can have been started.
            if *x == 1 {
                return Err("boom");
            }
            std::thread::sleep(Duration::from_millis(15));
            Ok(*x)
        }, 2);
        assert_eq!(out, Err("boom"));
        assert!(started.load(Ordering::SeqCst) <= 3);
        assert_eq!(parallel(&Vec::<u8>::new(), |x| Ok::<u8, ()>(*x), 3), Ok(vec![]));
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
