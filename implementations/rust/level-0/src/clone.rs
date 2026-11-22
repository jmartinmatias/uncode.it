//! clone: an independent deep copy.
//!
//! Rust's `Clone` on owned data (`Vec`, `String`, `HashMap`, structs of them) copies all the way
//! down, so the copy shares nothing with the original. `Rc` and `Arc` are the exception: cloning
//! one copies the pointer, by design.

pub fn clone<T: Clone>(value: &T) -> T {
    value.clone()
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashMap;

    #[test]
    fn copy_equals_original_and_is_independent() {
        let original = vec![vec![1, 2], vec![3]];
        let mut copy = clone(&original);
        assert_eq!(copy, original);
        copy[0].push(99);
        assert_eq!(original[0], vec![1, 2]);

        let mut m = HashMap::new();
        m.insert("k", vec![1]);
        let mut c = clone(&m);
        c.get_mut("k").unwrap().push(2);
        assert_eq!(m["k"], vec![1]);
    }
}
