//! identity: x → x, the zero of composition.

/// Returns its input unchanged.
pub fn identity<T>(x: T) -> T {
    x
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn returns_input() {
        assert_eq!(identity(42), 42);
        assert_eq!(identity("hi"), "hi");
        assert_eq!(identity(vec![1, 2]), vec![1, 2]);
    }

    #[test]
    fn identity_of_identity_is_identity() {
        let f: fn(i32) -> i32 = identity;
        assert_eq!(identity(f)(7), 7);
    }
}
