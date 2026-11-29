//! and: conjunction, short-circuit, and predicate combiners.

/// Direct conjunction.
pub fn and(a: bool, b: bool) -> bool {
    a && b
}

/// Short-circuit: `b` is only called when `a` is true.
pub fn and_lazy(a: bool, b: impl FnOnce() -> bool) -> bool {
    a && b()
}

/// `and_fn(p, q)(x) = p(x) && q(x)`.
pub fn and_fn<A>(p: impl Fn(&A) -> bool, q: impl Fn(&A) -> bool) -> impl Fn(&A) -> bool {
    move |a| p(a) && q(a)
}

/// A predicate on `A`, boxed so that a list can hold different ones.
pub type Pred<A> = Box<dyn Fn(&A) -> bool>;

/// True only if every predicate holds; stops at the first false; empty is true.
pub fn and_all<A>(preds: Vec<Pred<A>>) -> impl Fn(&A) -> bool {
    move |a| preds.iter().all(|p| p(a))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::not::not_fn;
    use crate::or::or_all;

    #[test]
    fn truth_table_and_short_circuit() {
        assert!(and(true, true));
        assert!(!and(true, false));
        assert!(!and_lazy(false, || panic!("must not run")));
    }

    #[test]
    fn predicates() {
        let pos = |x: &i32| *x > 0;
        let even = |x: &i32| x % 2 == 0;
        let both = and_fn(pos, even);
        assert!(both(&2) && !both(&3) && !both(&-2));
        assert!(and_all::<i32>(vec![])(&5));
    }

    #[test]
    fn de_morgan() {
        let ps = || -> Vec<Pred<i32>> {
            vec![Box::new(|x: &i32| *x > 0), Box::new(|x: &i32| x % 2 == 0)]
        };
        let not_all = not_fn(and_all(ps()));
        let any_not = or_all(
            ps().into_iter()
                .map(|p| Box::new(move |x: &i32| !p(x)) as Box<dyn Fn(&i32) -> bool>)
                .collect(),
        );
        for x in -3..4 {
            assert_eq!(not_all(&x), any_not(&x));
        }
    }
}
