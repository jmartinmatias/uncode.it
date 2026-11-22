//! compose: (f, g) → x → g(f(x)), left to right as the spec says.

/// Left to right: applies `f` first, then `g`.
pub fn compose<A, B, C>(f: impl Fn(A) -> B, g: impl Fn(B) -> C) -> impl Fn(A) -> C {
    move |a| g(f(a))
}

/// Right to left (mathematical order): applies `g` first, then `f`.
pub fn compose_right<A, B, C>(f: impl Fn(B) -> C, g: impl Fn(A) -> B) -> impl Fn(A) -> C {
    move |a| f(g(a))
}

/// N-ary left to right over functions of one type; empty gives identity.
pub fn compose_all<T>(fns: Vec<Box<dyn Fn(T) -> T>>) -> impl Fn(T) -> T {
    move |x| fns.iter().fold(x, |acc, f| f(acc))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::identity::identity;

    #[test]
    fn left_to_right() {
        assert_eq!(compose(|x: i32| x + 1, |x: i32| x * 2)(5), 12);
        assert_eq!(compose_right(|x: i32| x + 1, |x: i32| x * 2)(5), 11);
    }

    #[test]
    fn type_transformation() {
        assert_eq!(compose(|n: i32| n.to_string(), |s: String| s.len())(42), 2);
    }

    #[test]
    fn identity_laws_and_associativity() {
        let f = |x: i32| x * 3 - 1;
        let g = |x: i32| x + 7;
        let h = |x: i32| x / 2;
        for x in [-5, 0, 1, 42] {
            assert_eq!(compose(identity, f)(x), f(x));
            assert_eq!(compose(f, identity)(x), f(x));
            assert_eq!(compose(compose(f, g), h)(x), compose(f, compose(g, h))(x));
        }
    }

    #[test]
    fn compose_all_cases() {
        let three = compose_all(vec![
            Box::new(|x: i32| x + 1) as Box<dyn Fn(i32) -> i32>,
            Box::new(|x| x * 2),
            Box::new(|x| x - 3),
        ]);
        assert_eq!(three(5), 9);
        assert_eq!(compose_all::<i32>(vec![])(42), 42);
    }
}
