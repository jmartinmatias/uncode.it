//! converge: one input, two functions, one combined answer (the S combinator).
//! `converge(combine, f, g)(x) = combine(f(x), g(x))`.

/// Gives the input to `f` and `g` (by reference) and combines their answers.
pub fn converge<A, B, C, D>(
    combine: impl Fn(B, C) -> D,
    f: impl Fn(&A) -> B,
    g: impl Fn(&A) -> C,
) -> impl Fn(A) -> D {
    move |a| combine(f(&a), g(&a))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn s1_two_views_of_one_value() {
        let average = converge(
            |s: i32, n: usize| s as f64 / n as f64,
            |xs: &Vec<i32>| xs.iter().sum::<i32>(),
            |xs: &Vec<i32>| xs.len(),
        );
        assert_eq!(average(vec![2, 4, 6]), 4.0);
    }

    #[test]
    fn s2_side_by_side_into_a_pair() {
        let both = converge(|a, b| (a, b), |x: &i32| x + 1, |x: &i32| x * 2);
        assert_eq!(both(5), (6, 10));
    }

    #[test]
    fn s3_s_form_with_identity() {
        let s = converge(|x: i32, y: i32| x + y, |x: &i32| *x, |x: &i32| x * 10);
        assert_eq!(s(3), 33);
    }

    #[test]
    fn s4_each_branch_runs_once() {
        let (fc, gc) = (Cell::new(0), Cell::new(0));
        let c = converge(
            |a: i32, b: i32| a + b,
            |x: &i32| {
                fc.set(fc.get() + 1);
                *x
            },
            |x: &i32| {
                gc.set(gc.get() + 1);
                *x
            },
        );
        c(1);
        assert_eq!((fc.get(), gc.get()), (1, 1));
    }

    #[test]
    fn s5_lazy() {
        let calls = Cell::new(0);
        let _c = converge(
            |a: i32, b: i32| {
                calls.set(calls.get() + 1);
                a + b
            },
            |x: &i32| *x,
            |x: &i32| *x,
        );
        assert_eq!(calls.get(), 0);
    }
}
