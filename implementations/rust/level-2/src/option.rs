//! option: a value, or nothing (specs/level-2/option/SPEC.md).
//! Proofs: the `option` section of `proofs/lean/Uncode/Level2.lean`. They are about a model;
//! this code is tested against the same laws, not proved.
//!
//! Rust already has this brick: `std::option::Option`. This module gives the spec's names
//! as thin functions over the standard one and tests the proved laws against what the
//! standard library really does. Rust has no null, so "null is a value" needs no rule here:
//! an option that may hold nothing inside is `Option<Option<T>>`.

/// Wrap a value.
pub fn some<T>(value: T) -> Option<T> {
    Some(value)
}

/// Nothing.
pub fn none<T>() -> Option<T> {
    None
}

pub fn is_some<T>(o: &Option<T>) -> bool {
    o.is_some()
}

pub fn is_none<T>(o: &Option<T>) -> bool {
    o.is_none()
}

/// The value, or the default if there is none.
pub fn unwrap_or<T>(o: Option<T>, default: T) -> T {
    o.unwrap_or(default)
}

/// Change the value if there is one. Nothing stays nothing and `f` is not called.
pub fn map<T, U>(o: Option<T>, f: impl FnOnce(T) -> U) -> Option<U> {
    o.map(f)
}

/// Chain a step that may itself give nothing. Nothing ends the chain.
pub fn flat_map<T, U>(o: Option<T>, f: impl FnOnce(T) -> Option<U>) -> Option<U> {
    o.and_then(f)
}

/// Keep the value only if it passes the test.
pub fn filter<T>(o: Option<T>, predicate: impl FnOnce(&T) -> bool) -> Option<T> {
    o.filter(predicate)
}

/// One answer from either case. Exactly one of the two handlers is called.
pub fn fold<T, R>(o: Option<T>, when_none: impl FnOnce() -> R, when_some: impl FnOnce(T) -> R) -> R {
    match o {
        Some(value) => when_some(value),
        None => when_none(),
    }
}

/// Nothing equals nothing; a value never equals nothing; two values compare as values.
pub fn equals<T: PartialEq>(a: &Option<T>, b: &Option<T>) -> bool {
    a == b
}

/// To a value that may be missing inside: nothing and a wrapped nothing both give nothing.
pub fn to_nullable<T>(o: Option<Option<T>>) -> Option<T> {
    o.flatten()
}

/// From a value that may be missing: missing gives nothing, anything else is wrapped.
pub fn from_nullable<T>(v: Option<T>) -> Option<Option<T>> {
    v.map(Some)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn samples() -> Vec<Option<i64>> {
        vec![Some(5), Some(0), Some(-3), None]
    }

    fn half(x: i64) -> Option<i64> {
        if x % 2 == 0 {
            Some(x / 2)
        } else {
            None
        }
    }

    fn pos(x: i64) -> Option<i64> {
        if x > 0 {
            Some(x)
        } else {
            None
        }
    }

    #[test]
    fn s1_s2_some_is_some_and_none_is_none_never_both() {
        for o in samples() {
            assert_ne!(is_some(&o), is_none(&o));
        }
        assert!(is_some(&some(42)) && is_none(&none::<i64>()));
    }

    #[test]
    fn s3_map_identity_and_two_maps_are_one() {
        for o in samples() {
            assert_eq!(map(o, |x| x), o);
            assert_eq!(map(map(o, |x| x + 1), |x| x * 2), map(o, |x| (x + 1) * 2));
        }
    }

    #[test]
    fn s4_nothing_stays_nothing_and_no_function_is_called() {
        let mut calls = 0;
        let n: Option<i64> = None;
        assert_eq!(map(n, |x| { calls += 1; x }), None);
        assert_eq!(flat_map(n, |x| { calls += 1; Some(x) }), None);
        assert_eq!(filter(n, |_| { calls += 1; true }), None);
        assert_eq!(unwrap_or(n, 7), 7);
        assert_eq!(calls, 0);
    }

    #[test]
    fn s7_the_monad_laws() {
        for o in samples() {
            assert_eq!(flat_map(o, Some), o);
            assert_eq!(flat_map(flat_map(o, half), pos), flat_map(o, |x| flat_map(half(x), pos)));
            assert_eq!(map(o, |x| x + 1), flat_map(o, |x| Some(x + 1)));
        }
        for x in [4, 3, 0] {
            assert_eq!(flat_map(Some(x), half), half(x));
        }
    }

    #[test]
    fn s10_the_filter_laws() {
        for o in samples() {
            assert_eq!(filter(o, |_| true), o);
            assert_eq!(filter(o, |_| false), None);
            assert_eq!(filter(filter(o, |x| *x > -1), |x| *x > -1), filter(o, |x| *x > -1));
            assert_eq!(filter(filter(o, |x| *x > -1), |x| *x < 3), filter(o, |x| *x > -1 && *x < 3));
            if let Some(kept) = filter(o, |x| *x > -1) {
                assert!(o == Some(kept) && kept > -1);
            }
        }
    }

    #[test]
    fn s11_fold_picks_the_case_and_loses_nothing() {
        for o in samples() {
            assert_eq!(fold(o, || None, Some), o);
        }
        assert_eq!(fold(some(42), || 0, |x| x + 1), 43);
        assert_eq!(fold(none::<i64>(), || 0, |x| x + 1), 0);
    }

    #[test]
    fn s9_corrected_a_missing_value_inside_is_still_a_value() {
        let inner_missing: Option<Option<i64>> = Some(None);
        assert!(is_some(&inner_missing));
        // Left identity holds for it: starting from it is just calling the function.
        let f = |v: Option<i64>| Some(v.is_none());
        assert_eq!(flat_map(inner_missing, f), f(None));
    }

    #[test]
    fn the_nullable_round_trip() {
        for v in [Some(1), Some(0), None] {
            assert_eq!(to_nullable(from_nullable(v)), v);
        }
        let all: [Option<Option<i64>>; 3] = [None, Some(None), Some(Some(4))];
        for o in all {
            assert_eq!(from_nullable(to_nullable(o)) == o, o != Some(None));
        }
    }

    #[test]
    fn s14_equals() {
        assert!(equals(&none::<i64>(), &None));
        assert!(equals(&some(5), &Some(5)) && !equals(&some(5), &Some(6)) && !equals(&some(5), &None));
        for a in samples() {
            assert!(equals(&a, &a));
            for b in samples() {
                assert_eq!(equals(&a, &b), equals(&b, &a));
            }
        }
    }
}
