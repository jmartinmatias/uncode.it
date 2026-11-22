//! partial: fix the first argument of a function.

/// `partial(f, a)(b) = f(a, b)`.
pub fn partial<A: Clone, B, C>(f: impl Fn(A, B) -> C, a: A) -> impl Fn(B) -> C {
    move |b| f(a.clone(), b)
}

/// Fix both arguments: the result is a thunk.
pub fn partial_all<A, B, C>(f: impl FnOnce(A, B) -> C, a: A, b: B) -> impl FnOnce() -> C {
    move || f(a, b)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::curry::curry;

    fn add(a: i32, b: i32) -> i32 {
        a + b
    }

    #[test]
    fn fixes_first() {
        assert_eq!(partial(add, 5)(3), 8);
        assert_eq!(partial_all(add, 5, 3)(), 8);
    }

    #[test]
    fn partial_agrees_with_curry() {
        for (a, b) in [(1, 2), (9, -9)] {
            assert_eq!(partial(add, a)(b), curry(add)(a)(b));
        }
    }
}
