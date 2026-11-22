//! pair: the simplest container, as a Rust tuple.

pub fn pair<A, B>(a: A, b: B) -> (A, B) {
    (a, b)
}

pub fn first<A, B>(p: (A, B)) -> A {
    p.0
}

pub fn second<A, B>(p: (A, B)) -> B {
    p.1
}

/// `map_pair(f, g, (a, b)) = (f(a), g(b))`.
pub fn map_pair<A, B, C, D>(f: impl FnOnce(A) -> C, g: impl FnOnce(B) -> D, p: (A, B)) -> (C, D) {
    (f(p.0), g(p.1))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::identity::identity;

    #[test]
    fn laws() {
        assert_eq!(first(pair(1, "a")), 1);
        assert_eq!(second(pair(1, "a")), "a");
        assert_eq!(map_pair(identity, identity, (3, 'x')), (3, 'x'));
        assert_eq!(
            map_pair(|x: i32| x + 1, |s: &str| s.len(), (1, "abc")),
            (2, 3)
        );
        let nested = pair(pair(1, 2), pair(3, 4));
        assert_eq!(second(first(nested)), 2);
    }
}
