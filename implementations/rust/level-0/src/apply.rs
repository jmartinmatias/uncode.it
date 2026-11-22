//! apply: (f, x) → f(x), application made explicit.

/// Calls `f` with `x`.
pub fn apply<A, B>(f: impl FnOnce(A) -> B, x: A) -> B {
    f(x)
}

/// Value first, then the function: `apply_to(x)(f) = f(x)`.
pub fn apply_to<A, B, F: FnOnce(A) -> B>(x: A) -> impl FnOnce(F) -> B {
    move |f| f(x)
}

/// A thunk: nothing runs until it is called.
pub fn apply_later<A, B>(f: impl FnOnce(A) -> B, x: A) -> impl FnOnce() -> B {
    move || f(x)
}

/// Spread application over a two-element array: `apply_all(f, [a, b]) = f(a, b)`.
pub fn apply_all<A, B>(f: impl FnOnce(A, A) -> B, args: [A; 2]) -> B {
    let [a, b] = args;
    f(a, b)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::constant::constant;
    use crate::identity::identity;
    use std::cell::Cell;

    #[test]
    fn laws() {
        assert_eq!(apply(|x: i32| x + 1, 5), 6);
        assert_eq!(apply(identity, 9), 9);
        assert_eq!(apply(constant::<&str, i32>("y"), 3), "y");
        assert_eq!(
            apply_to::<i32, i32, _>(4)(|x| x * 2),
            apply(|x: i32| x * 2, 4)
        );
        assert_eq!(apply_all(|a: i32, b: i32| a - b, [10, 3]), 7);
    }

    #[test]
    fn apply_later_is_lazy() {
        let ran = Cell::new(false);
        let t = apply_later(
            |x: i32| {
                ran.set(true);
                x
            },
            1,
        );
        assert!(!ran.get());
        assert_eq!(t(), 1);
        assert!(ran.get());
    }
}
