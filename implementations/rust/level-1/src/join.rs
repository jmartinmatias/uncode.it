//! join: several values into one, the other end of split
//! (specs/level-1/join/SPEC.md; proofs: `join_*` in `proofs/lean/Uncode/Level1.lean`).
//! The joiner gets the values in their order. With `join2` and `join3` the compiler checks the
//! number and the types of the values.

/// A joiner over any number of values of one type.
pub fn join<A, B>(joiner: impl Fn(&[A]) -> B) -> impl Fn(&[A]) -> B {
    move |values| joiner(values)
}

/// Exactly two values, of any two types.
pub fn join2<A, B, C>(joiner: impl Fn(A, B) -> C) -> impl Fn((A, B)) -> C {
    move |(a, b)| joiner(a, b)
}

/// Exactly three values, of any three types.
pub fn join3<A, B, C, D>(joiner: impl Fn(A, B, C) -> D) -> impl Fn((A, B, C)) -> D {
    move |(a, b, c)| joiner(a, b, c)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::split::{split, try_split, Branch, TryBranch};

    #[test]
    fn s1_s3_s4_s7_the_joiner_gets_the_values_in_order() {
        assert_eq!(join(|v: &[i32]| v.iter().sum::<i32>())(&[10, 20]), 30);
        assert_eq!(join(|v: &[i32]| v[0] * 2)(&[5]), 10);
        assert_eq!(join(|_: &[i32]| "default")(&[]), "default");
        assert_eq!(join(|v: &[&str]| v.join("-"))(&["x", "y", "z"]), "x-y-z");
    }

    #[test]
    fn s2_s10_two_and_three_values_of_different_types() {
        assert_eq!(join2(|name: &str, age: u32| format!("{name} is {age}"))(("JL", 40)), "JL is 40");
        assert_eq!(join3(|a: i32, b: f64, c: &str| format!("{a} {b} {c}"))((1, 2.5, "z")), "1 2.5 z");
    }

    #[test]
    fn s6_s8_after_a_split_one_value_per_function_in_function_order() {
        let fns: Vec<Branch<i32, i32>> = vec![Box::new(|x| x * 2), Box::new(|x| x + 1)];
        let results = split(fns)(&5);
        assert_eq!(join(|v: &[i32]| v.len())(&results), 2);
        assert_eq!(join(|v: &[i32]| v[0] + v[1])(&results), 16);
        assert_eq!(join(|v: &[i32]| format!("{},{}", v[0], v[1]))(&results), "10,6");
    }

    #[test]
    fn s13_joining_with_give_the_list_back_is_the_split() {
        let fns: Vec<Branch<i32, i32>> = vec![Box::new(|x| x + 1), Box::new(|x| x * 3), Box::new(|x| x - 2)];
        let results = split(fns)(&5);
        assert_eq!(join(|v: &[i32]| v.to_vec())(&results), results);
    }

    #[test]
    fn after_a_failed_split_the_joiner_is_never_consulted() {
        let fns: Vec<TryBranch<i32, i32, &str>> = vec![Box::new(|x| Ok(*x)), Box::new(|_| Err("boom"))];
        let consulted = std::cell::Cell::new(false);
        let out = try_split(fns)(&1).map(|v| join(|v: &[i32]| { consulted.set(true); v.len() })(&v));
        assert_eq!((out, consulted.get()), (Err("boom"), false));
    }
}
