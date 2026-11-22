//! or: disjunction, short-circuit, and predicate combiners.

/// Direct disjunction.
pub fn or(a: bool, b: bool) -> bool {
    a || b
}

/// Short-circuit: `b` is only called when `a` is false.
pub fn or_lazy(a: bool, b: impl FnOnce() -> bool) -> bool {
    a || b()
}

/// `or_fn(p, q)(x) = p(x) || q(x)`.
pub fn or_fn<A>(p: impl Fn(&A) -> bool, q: impl Fn(&A) -> bool) -> impl Fn(&A) -> bool {
    move |a| p(a) || q(a)
}

/// True if any predicate holds; stops at the first true; empty is false.
pub fn or_all<A>(preds: Vec<Box<dyn Fn(&A) -> bool>>) -> impl Fn(&A) -> bool {
    move |a| preds.iter().any(|p| p(a))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn truth_table_and_short_circuit() {
        assert!(or(false, true));
        assert!(!or(false, false));
        assert!(or_lazy(true, || panic!("must not run")));
    }

    #[test]
    fn predicates() {
        let neg = |x: &i32| *x < 0;
        let big = |x: &i32| *x > 100;
        let either = or_fn(neg, big);
        assert!(either(&-1) && either(&200) && !either(&5));
        assert!(!or_all::<i32>(vec![])(&5));
    }
}
