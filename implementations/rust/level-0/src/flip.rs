//! flip: f(a, b) → f(b, a).

/// Swaps the two arguments of `f`.
pub fn flip<A, B, C>(f: impl Fn(A, B) -> C) -> impl Fn(B, A) -> C {
    move |b, a| f(a, b)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn swaps_and_double_flip_restores() {
        let sub = |a: i32, b: i32| a - b;
        assert_eq!(flip(sub)(1, 10), 9);
        for (a, b) in [(1, 2), (5, -3), (0, 0)] {
            assert_eq!(flip(flip(sub))(a, b), sub(a, b));
        }
    }
}
