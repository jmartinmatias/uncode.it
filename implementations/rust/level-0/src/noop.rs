//! noop: accepts anything, returns nothing, does nothing.

/// The zero of side effects.
pub fn noop<T>(_value: T) {}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn returns_unit_for_any_input() {
        assert_eq!(noop(1), ());
        assert_eq!(noop("x"), ());
        assert_eq!(noop(vec![1]), ());
    }
}
