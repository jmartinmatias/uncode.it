//! constant: x → (anything → x), the K combinator.

/// Returns a function that ignores its argument and always returns a clone of `value`.
pub fn constant<T: Clone, A>(value: T) -> impl Fn(A) -> T {
    move |_| value.clone()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ignores_input() {
        let five = constant::<i32, &str>(5);
        assert_eq!(five("a"), 5);
        assert_eq!(five("b"), 5);
    }

    #[test]
    fn works_with_any_type() {
        let c = constant::<Vec<i32>, ()>(vec![1, 2]);
        assert_eq!(c(()), vec![1, 2]);
    }
}
