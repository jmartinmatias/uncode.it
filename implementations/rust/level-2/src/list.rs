//! list: a list that is never changed, only built on (specs/level-2/list/SPEC.md).
//! Proofs: the `list` section of `proofs/lean/Uncode/Level2.lean`. They are about a model,
//! Lean's own list; this code is a linked list that shares its tails and is tested against the
//! rules.
//!
//! `cons` puts an element in front without copying: the new list points at the old one. Nothing
//! can write into a list once built, which the compiler checks.

use std::rc::Rc;

#[derive(Debug)]
struct Node<T> {
    head: T,
    tail: List<T>,
}

/// Empty, or a first element in front of a list. Cloning is cheap and shares everything.
#[derive(Debug)]
pub struct List<T>(Option<Rc<Node<T>>>);

impl<T> Clone for List<T> {
    fn clone(&self) -> Self {
        List(self.0.clone())
    }
}

/// `head` or `tail` of an empty list.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Empty;

// Dropped in a loop, so that a very long list does not run out of stack when it goes away.
impl<T> Drop for List<T> {
    fn drop(&mut self) {
        let mut next = self.0.take();
        while let Some(node) = next {
            match Rc::try_unwrap(node) {
                Ok(mut owned) => next = owned.tail.0.take(),
                Err(_) => break, // someone else still holds the rest
            }
        }
    }
}

impl<T: Clone> List<T> {
    pub fn nil() -> Self {
        List(None)
    }

    /// `head` in front of `tail`. Constant time; `tail` is shared, not copied.
    pub fn cons(head: T, tail: &List<T>) -> Self {
        List(Some(Rc::new(Node { head, tail: tail.clone() })))
    }

    pub fn from_vec(items: Vec<T>) -> Self {
        items.into_iter().rev().fold(List::nil(), |tail, x| List::cons(x, &tail))
    }

    pub fn to_vec(&self) -> Vec<T> {
        self.iter().cloned().collect()
    }

    pub fn is_empty(&self) -> bool {
        self.0.is_none()
    }

    pub fn head(&self) -> Result<T, Empty> {
        self.0.as_ref().map(|n| n.head.clone()).ok_or(Empty)
    }

    /// Everything after the first element. Constant time, shared.
    pub fn tail(&self) -> Result<List<T>, Empty> {
        self.0.as_ref().map(|n| n.tail.clone()).ok_or(Empty)
    }

    pub fn iter(&self) -> impl Iterator<Item = &T> {
        let mut node = self.0.as_deref();
        std::iter::from_fn(move || {
            let n = node?;
            node = n.tail.0.as_deref();
            Some(&n.head)
        })
    }

    pub fn length(&self) -> usize {
        self.iter().count()
    }

    /// The elements of `self`, then those of `other`. `other` is shared, not copied.
    pub fn append(&self, other: &List<T>) -> List<T> {
        self.to_vec().into_iter().rev().fold(other.clone(), |tail, x| List::cons(x, &tail))
    }

    pub fn reverse(&self) -> List<T> {
        self.iter().fold(List::nil(), |acc, x| List::cons(x.clone(), &acc))
    }

    pub fn map<U: Clone>(&self, f: impl Fn(&T) -> U) -> List<U> {
        List::from_vec(self.iter().map(f).collect())
    }

    pub fn filter(&self, keep: impl Fn(&T) -> bool) -> List<T> {
        List::from_vec(self.iter().filter(|x| keep(x)).cloned().collect())
    }

    /// Combine from the left.
    pub fn fold<R>(&self, initial: R, step: impl Fn(R, &T) -> R) -> R {
        self.iter().fold(initial, step)
    }

    /// Equal, given a way to compare two elements.
    pub fn equals_by(&self, other: &List<T>, eq: impl Fn(&T, &T) -> bool) -> bool {
        let (mut a, mut b) = (self.iter(), other.iter());
        loop {
            match (a.next(), b.next()) {
                (None, None) => return true,
                (Some(x), Some(y)) if eq(x, y) => {}
                _ => return false,
            }
        }
    }

    /// Whether `self` is, in memory, the end of `longer`: no copy was made.
    pub fn shares_memory_with_the_end_of(&self, longer: &List<T>) -> bool {
        let mut node = longer.clone();
        loop {
            match (&node.0, &self.0) {
                (Some(a), Some(b)) if Rc::ptr_eq(a, b) => return true,
                (None, None) => return true,
                (None, _) => return false,
                _ => {}
            }
            let next = node.tail().unwrap_or_else(|_| List::nil());
            node = next;
        }
    }
}

impl<T: Clone + PartialEq> PartialEq for List<T> {
    fn eq(&self, other: &Self) -> bool {
        self.equals_by(other, |a, b| a == b)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn seq(n: usize, from: i64) -> List<i64> {
        List::from_vec((0..n as i64).map(|i| from + i).collect())
    }

    #[test]
    fn spec_examples_and_holdouts() {
        let l = List::cons(1, &List::cons(2, &List::nil()));
        assert_eq!(l.to_vec(), vec![1, 2]);
        assert_eq!((l.head(), l.tail().unwrap().to_vec()), (Ok(1), vec![2]));
        let empty: List<i64> = List::nil();
        assert!(empty.is_empty() && empty.head() == Err(Empty) && empty.tail().is_err());
        assert_eq!(seq(4, 1).filter(|x| *x > 2).to_vec(), vec![3, 4]);
        assert_eq!(seq(3, 1).fold(0, |acc, x| acc + x), 6);
        // Holdout 10: sharing. The tail of a cons, and the second half of an append, are not copied.
        let tail = seq(3, 0);
        assert!(tail.shares_memory_with_the_end_of(&List::cons(9, &tail)));
        assert!(tail.shares_memory_with_the_end_of(&seq(2, 7).append(&tail)));
        // A long list goes away without running out of stack.
        drop(seq(200_000, 0));
    }

    // Rules proved in Lean, about a model. These tests hold this code to them.
    #[test]
    fn rules() {
        let say = |acc: String, x: &i64| format!("{acc}{x},");
        for a in 0..=5usize {
            let x = seq(a, 0);
            let c = List::cons(99, &x);
            assert!(c.head() == Ok(99) && c.tail().unwrap() == x && c.length() == a + 1);
            assert_eq!(x.is_empty(), x.length() == 0);
            if a > 0 {
                assert!(List::cons(x.head().unwrap(), &x.tail().unwrap()) == x); // head then tail
            }
            assert!(x.map(|v| v + 1).map(|v| v * 3) == x.map(|v| (v + 1) * 3) && x.map(|v| *v) == x);
            assert!(x.map(|v| v + 1).length() == a && x.filter(|v| v % 2 == 0).length() <= a);
            assert!(x.append(&List::nil()) == x && List::nil().append(&x) == x);
            assert!(x.reverse().reverse() == x && x.reverse().length() == a);
            assert_eq!(x.fold(0, |n, _| n + 1), a); // length is a fold
            for b in 0..=5usize {
                let y = seq(b, 10);
                assert_eq!(x.append(&y).to_vec(), [x.to_vec(), y.to_vec()].concat()); // keeps both
                assert_eq!(x.append(&y).length(), a + b);
                assert!(x.append(&y).reverse() == y.reverse().append(&x.reverse()));
                assert_eq!(x.append(&y).fold(String::new(), say), y.fold(x.fold(String::new(), say), say));
                assert_eq!(x == y, x.to_vec() == y.to_vec()); // equals is sameness
                for c in 0..=3usize {
                    let z = seq(c, 20);
                    assert!(x.append(&y).append(&z) == x.append(&y.append(&z)));
                }
            }
        }
        let nan = List::from_vec(vec![f64::NAN]);
        assert!(!nan.equals_by(&nan, |a, b| a == b)); // a list equals itself only if its elements do
        assert!(nan.equals_by(&nan, |a, b| a == b || (a.is_nan() && b.is_nan())));
    }
}
