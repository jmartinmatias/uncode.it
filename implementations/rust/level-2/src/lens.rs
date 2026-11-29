//! lens: read and replace one part of a value, without touching the rest
//! (specs/level-2/lens/SPEC.md). Proofs: the `lens` section of
//! `proofs/lean/Uncode/Level2.lean`. They are about a model, a pair of functions; this code is
//! that pair and is tested against the rules.
//!
//! `set` takes the whole by reference and gives a new one, so the original cannot be changed
//! through a lens; the compiler checks that.

use std::rc::Rc;

type Getter<S, A> = Rc<dyn Fn(&S) -> A>;
type Setter<S, A> = Rc<dyn Fn(&S, A) -> S>;

/// A getter and a setter for a part `A` of a whole `S`.
pub struct Lens<S, A> {
    get: Getter<S, A>,
    set: Setter<S, A>,
}

impl<S, A> Clone for Lens<S, A> {
    fn clone(&self) -> Self {
        Lens { get: Rc::clone(&self.get), set: Rc::clone(&self.set) }
    }
}

impl<S: 'static, A: 'static> Lens<S, A> {
    pub fn new(get: impl Fn(&S) -> A + 'static, set: impl Fn(&S, A) -> S + 'static) -> Self {
        Lens { get: Rc::new(get), set: Rc::new(set) }
    }

    /// Read the part.
    pub fn get(&self, whole: &S) -> A {
        (self.get)(whole)
    }

    /// A new whole with the part replaced.
    pub fn set(&self, whole: &S, part: A) -> S {
        (self.set)(whole, part)
    }

    /// A new whole with the part changed by `f`.
    pub fn modify(&self, whole: &S, f: impl Fn(A) -> A) -> S {
        self.set(whole, f(self.get(whole)))
    }

    /// First this lens, then `inner` inside what this one sees.
    pub fn compose<B: 'static>(&self, inner: &Lens<A, B>) -> Lens<S, B> {
        let (o1, i1, o2, i2) = (self.clone(), inner.clone(), self.clone(), inner.clone());
        Lens::new(move |s| i1.get(&o1.get(s)), move |s, b| o2.set(s, i2.set(&o2.get(s), b)))
    }
}

/// One position of a list. Outside the list `get` gives nothing and `set` changes nothing.
pub fn at<T: Clone + 'static>(i: usize) -> Lens<Vec<T>, Option<T>> {
    Lens::new(
        move |v: &Vec<T>| v.get(i).cloned(),
        move |v: &Vec<T>, x: Option<T>| {
            let mut out = v.clone();
            if let (Some(slot), Some(x)) = (out.get_mut(i), x) {
                *slot = x;
            }
            out
        },
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Debug, Clone, PartialEq)]
    struct Point {
        x: i64,
        y: i64,
    }
    #[derive(Debug, Clone, PartialEq)]
    struct Shape {
        name: String,
        at: Point,
    }

    fn x() -> Lens<Point, i64> {
        Lens::new(|p: &Point| p.x, |p: &Point, v| Point { x: v, y: p.y })
    }
    fn place() -> Lens<Shape, Point> {
        Lens::new(|s: &Shape| s.at.clone(), |s: &Shape, p| Shape { name: s.name.clone(), at: p })
    }
    fn shape() -> Shape {
        Shape { name: "n".into(), at: Point { x: 1, y: 2 } }
    }

    // Rules proved in Lean, about a model. These tests hold this code to them.
    #[test]
    fn the_three_laws_and_modify() {
        let deep = place().compose(&x());
        let w = shape();
        assert_eq!(deep.get(&deep.set(&w, 9)), 9); // read back what was set
        assert_eq!(deep.set(&w, deep.get(&w)), w); // setting what is there changes nothing
        assert_eq!(deep.set(&deep.set(&w, 7), 9), deep.set(&w, 9)); // the second set wins
        assert_eq!(deep.get(&deep.modify(&w, |v| v + 1)), deep.get(&w) + 1);
        assert_eq!(deep.modify(&w, |v| v), w);
        assert_eq!(deep.modify(&deep.modify(&w, |v| v + 1), |v| v * 10), deep.modify(&w, |v| (v + 1) * 10));
        let after = deep.set(&w, 99);
        assert!(after.name == "n" && after.at.y == 2 && w.at.x == 1); // the others, and the original
    }

    #[test]
    fn a_position_inside_and_outside_the_list() {
        let list = vec![10, 20, 30];
        for i in 0..3 {
            let out = at(i).set(&list, Some(99));
            assert_eq!((at(i).get(&out), out.len()), (Some(99), 3));
            assert!((0..3).all(|j| j == i || out[j] == list[j]));
        }
        for i in [3, 5] {
            let out = at(i).set(&list, Some(9));
            assert_eq!((out, at::<i32>(i).get(&list)), (list.clone(), None)); // nothing changes, nothing reads back
        }
    }

    #[test]
    fn the_custom_lens_of_the_scenarios_breaks_a_law() {
        // Read the number of items, write a separate count: what is set does not read back.
        let l: Lens<(usize, usize), usize> = Lens::new(|s: &(usize, usize)| s.0, |s: &(usize, usize), v| (s.0, v));
        assert_eq!(l.get(&l.set(&(3, 0), 10)), 3);
    }
}
