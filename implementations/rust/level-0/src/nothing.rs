//! nothing: absence as a value, which in Rust is `Option::None`.

pub fn nothing<T>() -> Option<T> {
    None
}

pub fn is_nothing<T>(v: &Option<T>) -> bool {
    v.is_none()
}

pub fn with_default<T>(v: Option<T>, fallback: T) -> T {
    v.unwrap_or(fallback)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn laws() {
        assert!(is_nothing(&nothing::<i32>()));
        assert!(!is_nothing(&Some(0)));
        assert!(!is_nothing(&Some("")));
        assert!(!is_nothing(&Some(false)));
        assert_eq!(with_default(nothing(), 42), 42);
        assert_eq!(with_default(Some(5), 42), 5);
        assert_eq!(nothing::<i32>(), nothing::<i32>());
    }
}
