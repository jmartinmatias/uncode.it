//! curry: f(a, b) → a → b → result, and uncurry back.

/// Turns a two-argument function into one that takes its arguments one at a time.
pub fn curry<A: Clone + 'static, B, C, F>(f: F) -> impl Fn(A) -> Box<dyn Fn(B) -> C>
where
    F: Fn(A, B) -> C + Clone + 'static,
{
    move |a: A| {
        let f = f.clone();
        Box::new(move |b: B| f(a.clone(), b))
    }
}

/// Turns a function of one tuple into a function of two arguments, and back with [`uncurry`].
pub fn uncurry<A, B, C>(f: impl Fn(A) -> Box<dyn Fn(B) -> C>) -> impl Fn(A, B) -> C {
    move |a, b| f(a)(b)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::flip::flip;

    fn add(a: i32, b: i32) -> i32 {
        a * 10 + b
    }

    #[test]
    fn one_at_a_time() {
        assert_eq!(curry(add)(5)(3), add(5, 3));
    }

    #[test]
    fn curry_then_uncurry_is_the_original() {
        for (a, b) in [(1, 2), (-4, 7), (0, 0)] {
            assert_eq!(uncurry(curry(add))(a, b), add(a, b));
        }
    }

    #[test]
    fn flip_of_curried() {
        let g = uncurry(curry(add));
        assert_eq!(flip(g)(3, 5), add(5, 3));
    }
}
