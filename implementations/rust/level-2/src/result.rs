//! result: success or failure, as a value (specs/level-2/result/SPEC.md).
//! Proofs: the `result` section of `proofs/lean/Uncode/Level2.lean`.
//!
//! Rust already has this brick: `std::result::Result`. This module does not wrap it in a
//! second type. It gives the spec's names for the operations, as thin functions over the
//! standard one, adds the two the standard library spells differently (`fold`, `all`), and
//! tests the proved laws against what the standard library really does.

/// Wrap a success.
pub fn ok<T, E>(value: T) -> Result<T, E> {
    Ok(value)
}

/// Wrap a failure.
pub fn err<T, E>(error: E) -> Result<T, E> {
    Err(error)
}

pub fn is_ok<T, E>(r: &Result<T, E>) -> bool {
    r.is_ok()
}

pub fn is_err<T, E>(r: &Result<T, E>) -> bool {
    r.is_err()
}

/// The value of a success, or the default for a failure.
pub fn unwrap_or<T, E>(r: Result<T, E>, default: T) -> T {
    r.unwrap_or(default)
}

/// Change the value of a success. A failure passes through and `f` is not called.
pub fn map<T, U, E>(r: Result<T, E>, f: impl FnOnce(T) -> U) -> Result<U, E> {
    r.map(f)
}

/// Change the error of a failure. A success passes through and `f` is not called.
pub fn map_err<T, E, F>(r: Result<T, E>, f: impl FnOnce(E) -> F) -> Result<T, F> {
    r.map_err(f)
}

/// Chain a step that can itself fail. The first failure ends the chain.
pub fn flat_map<T, U, E>(r: Result<T, E>, f: impl FnOnce(T) -> Result<U, E>) -> Result<U, E> {
    r.and_then(f)
}

/// The spec's other name for `flat_map`.
pub fn and_then<T, U, E>(r: Result<T, E>, f: impl FnOnce(T) -> Result<U, E>) -> Result<U, E> {
    r.and_then(f)
}

/// Recover from a failure with a step that can itself fail. A success passes through.
pub fn or_else<T, E, F>(r: Result<T, E>, f: impl FnOnce(E) -> Result<T, F>) -> Result<T, F> {
    r.or_else(f)
}

/// The spec's other name for `or_else`.
pub fn flat_map_err<T, E, F>(r: Result<T, E>, f: impl FnOnce(E) -> Result<T, F>) -> Result<T, F> {
    r.or_else(f)
}

/// One answer from either case. Exactly one of the two handlers is called.
pub fn fold<T, E, R>(r: Result<T, E>, when_err: impl FnOnce(E) -> R, when_ok: impl FnOnce(T) -> R) -> R {
    match r {
        Ok(value) => when_ok(value),
        Err(error) => when_err(error),
    }
}

/// Run a step that may panic and give its outcome as a result: the value, or the panic's message.
pub fn try_catch<T>(f: impl FnOnce() -> T + std::panic::UnwindSafe) -> Result<T, String> {
    std::panic::catch_unwind(f).map_err(|p| {
        p.downcast_ref::<&str>().map(|s| s.to_string()).or_else(|| p.downcast_ref::<String>().cloned()).unwrap_or_else(|| "panic".to_string())
    })
}

/// Every value, in order, if all are successes; otherwise the first failure. Nothing after
/// the first failure is looked at.
pub fn all<T, E>(results: impl IntoIterator<Item = Result<T, E>>) -> Result<Vec<T>, E> {
    results.into_iter().collect()
}

/// A success equals a success with an equal value, a failure a failure with an equal error.
pub fn equals<T: PartialEq, E: PartialEq>(a: &Result<T, E>, b: &Result<T, E>) -> bool {
    a == b
}

#[cfg(test)]
mod tests {
    use super::*;

    type R = Result<i64, String>;

    fn samples() -> Vec<R> {
        vec![Ok(5), Ok(0), Ok(-3), Err("boom".to_string()), Err(String::new())]
    }

    fn half(x: i64) -> R {
        if x % 2 == 0 {
            Ok(x / 2)
        } else {
            Err("odd".to_string())
        }
    }

    fn pos(x: i64) -> R {
        if x > 0 {
            Ok(x)
        } else {
            Err("not positive".to_string())
        }
    }

    #[test]
    fn s1_s2_ok_is_ok_and_err_is_err_never_both() {
        for r in samples() {
            assert_ne!(is_ok(&r), is_err(&r));
        }
        assert!(is_ok(&ok::<_, String>(42)) && is_err(&err::<i64, _>("fail")));
    }

    #[test]
    fn s3_map_identity_and_two_maps_are_one() {
        for r in samples() {
            assert_eq!(map(r.clone(), |x| x), r);
            assert_eq!(map(map(r.clone(), |x| x + 1), |x| x * 2), map(r, |x| (x + 1) * 2));
        }
    }

    #[test]
    fn s4_an_error_passes_through_and_nothing_after_it_is_called() {
        let mut calls = 0;
        let e: R = Err("boom".to_string());
        assert_eq!(map(e.clone(), |x| { calls += 1; x }), e);
        assert_eq!(flat_map(e.clone(), |x| { calls += 1; Ok::<i64, String>(x) }), e);
        assert_eq!(unwrap_or(e, 7), 7);
        assert_eq!(calls, 0);
    }

    #[test]
    fn s5_s6_map_err_mirrors_map() {
        for r in samples() {
            assert_eq!(map_err(r.clone(), |e| e), r);
            assert_eq!(map_err(map_err(r.clone(), |e| e + "!"), |e| e.len()), map_err(r.clone(), |e| (e + "!").len()));
            assert_eq!(map(map_err(r.clone(), |e| e + "!"), |x| x + 1), map_err(map(r, |x| x + 1), |e| e + "!"));
        }
        assert_eq!(map_err(ok::<i64, String>(5), |e| e.len()), Ok(5));
    }

    #[test]
    fn s7_the_monad_laws() {
        for r in samples() {
            assert_eq!(flat_map(r.clone(), Ok), r);
            assert_eq!(flat_map(flat_map(r.clone(), half), pos), flat_map(r.clone(), |x| flat_map(half(x), pos)));
            assert_eq!(map(r.clone(), |x| x + 1), flat_map(r, |x| Ok(x + 1)));
        }
        for x in [4, 3, 0] {
            assert_eq!(flat_map(Ok(x), half), half(x));
            assert_eq!(and_then(Ok(x), half), half(x));
        }
    }

    #[test]
    fn or_else_recovers_and_follows_the_same_laws() {
        for r in samples() {
            assert_eq!(or_else(r.clone(), Err::<i64, String>), r);
            let f = |e: String| if e.is_empty() { Ok(0) } else { Err(e.len()) };
            let g = |n: usize| if n > 3 { Ok(1) } else { Err(n) };
            assert_eq!(or_else(or_else(r.clone(), f), g), or_else(r, |e| or_else(f(e), g)));
        }
        assert_eq!(flat_map_err(err::<i64, _>("x"), |_| ok::<_, String>(9)), Ok(9));
        assert_eq!(or_else(ok::<_, String>(5), |_| ok::<_, String>(0)), Ok(5));
    }

    #[test]
    fn s10_fold_picks_the_case_and_loses_nothing() {
        for r in samples() {
            assert_eq!(fold(r.clone(), Err, Ok), r);
        }
        assert_eq!(fold(ok::<_, String>(42), |_| 0, |x| x + 1), 43);
        assert_eq!(fold(err::<i64, _>("fail"), |_| -1, |x| x + 1), -1);
    }

    #[test]
    fn s11_try_catch_turns_a_panic_into_an_error() {
        assert_eq!(try_catch(|| 1 + 1), Ok(2));
        let quiet = std::panic::take_hook();
        std::panic::set_hook(Box::new(|_| {}));
        let caught = try_catch(|| -> i64 { panic!("bad input") });
        std::panic::set_hook(quiet);
        assert_eq!(caught, Err("bad input".to_string()));
    }

    #[test]
    fn all_is_every_value_in_order_or_the_first_error_and_stops_there() {
        for vs in [vec![], vec![1], vec![1, 2, 3]] {
            assert_eq!(all(vs.iter().map(|v| ok::<i64, String>(*v))), Ok(vs));
        }
        let mut looked_at = 0;
        let rs: Vec<R> = vec![Ok(1), Err("a".to_string()), Ok(3), Err("b".to_string())];
        let out = all(rs.into_iter().inspect(|_| looked_at += 1));
        assert_eq!(out, Err("a".to_string()));
        assert_eq!(looked_at, 2);
    }

    #[test]
    fn equals_never_mixes_the_two_cases() {
        assert!(equals(&ok::<_, i64>(5), &Ok(5)));
        assert!(!equals(&ok::<_, i64>(5), &Ok(6)));
        assert!(!equals(&ok::<i64, i64>(5), &Err(5)));
    }
}
