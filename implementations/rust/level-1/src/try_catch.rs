//! try-catch: when the work fails, hand the error and the original input to a handler
//! (specs/level-1/try-catch/SPEC.md). Proofs: `tryCatch_*` in `proofs/lean/Uncode/Level1.lean`.
//!
//! A result passes through and the handler is not run. On failure the handler runs once and
//! what it gives is what comes out.

/// The handler always recovers: the wrapped function cannot fail.
pub fn try_catch<A, B, E>(f: impl Fn(&A) -> Result<B, E>, handler: impl Fn(E, &A) -> B) -> impl Fn(&A) -> B {
    move |input| match f(input) {
        Ok(value) => value,
        Err(error) => handler(error, input),
    }
}

/// The handler may fail too: its failure is what comes out, not the original one.
pub fn try_catch_err<A, B, E, E2>(f: impl Fn(&A) -> Result<B, E>, handler: impl Fn(E, &A) -> Result<B, E2>) -> impl Fn(&A) -> Result<B, E2> {
    move |input| match f(input) {
        Ok(value) => Ok(value),
        Err(error) => handler(error, input),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    fn parse(x: &&str) -> Result<i32, String> {
        x.parse::<i32>().map_err(|_| format!("not a number: {x}"))
    }

    #[test]
    fn s1_s2_a_result_passes_through_and_an_error_goes_to_the_handler() {
        let safe = try_catch(parse, |_e, _x| -1);
        assert_eq!((safe(&"42"), safe(&"x")), (42, -1));
    }

    #[test]
    fn s3_s4_the_handler_gets_the_error_and_the_original_input() {
        let explain = try_catch(|x: &&str| parse(x).map(|n| n.to_string()), |e, x| format!("{e} (input was {x})"));
        assert_eq!(explain(&"abc"), "not a number: abc (input was abc)");
    }

    #[test]
    fn s5_a_handler_that_fails_is_what_comes_out() {
        let f = try_catch_err(parse, |_e, _x| Err::<i32, &str>("handler failed"));
        assert_eq!((f(&"1"), f(&"x")), (Ok(1), Err("handler failed")));
    }

    #[test]
    fn s11_a_zero_result_is_not_an_error() {
        let handled = Cell::new(false);
        let f = try_catch(|_: &i32| Ok::<i32, String>(0), |_e, _x| { handled.set(true); 9 });
        assert_eq!(f(&1), 0);
        assert!(!handled.get());
    }

    #[test]
    fn s12_the_handler_runs_once_on_failure_and_never_on_success() {
        let handled = Cell::new(0);
        let f = try_catch(|x: &i32| if *x < 0 { Err("neg") } else { Ok(*x) }, |_e, _x| { handled.set(handled.get() + 1); -1 });
        assert_eq!((f(&-5), handled.get()), (-1, 1));
        assert_eq!((f(&5), handled.get()), (5, 1));
    }

    #[test]
    fn s13_a_handler_that_passes_the_error_on_changes_nothing() {
        let f = try_catch_err(parse, |e, _x| Err::<i32, String>(e));
        assert_eq!((f(&"7"), f(&"x")), (parse(&"7"), parse(&"x")));
    }
}
