//! not: negation, and the predicate inverter.

/// `not(b) = !b`.
pub fn not(b: bool) -> bool {
    !b
}

/// `not_fn(p)(x) = !p(x)`.
pub fn not_fn<A>(p: impl Fn(&A) -> bool) -> impl Fn(&A) -> bool {
    move |a| !p(a)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn negates_and_double_negation() {
        assert!(not(false));
        assert!(!not(true));
        for b in [true, false] {
            assert_eq!(not(not(b)), b);
        }
        let even = |x: &i32| x % 2 == 0;
        let odd = not_fn(even);
        let even_again = not_fn(not_fn(even));
        for x in -3..4 {
            assert_eq!(odd(&x), !even(&x));
            assert_eq!(even_again(&x), even(&x));
        }
    }
}
