//! equals and deep_equals.
//!
//! Rust values are compared by structure, so equals and deep_equals are the same function here,
//! and they cannot disagree (`deepEq_agrees_with_equals` in proofs/lean). The spec's one
//! departure from the language: NaN equals NaN. Comparing different types (`1` and `1.0`,
//! `true` and `1`) does not compile, as in Go; on run-time [`Value`]s every number is one type,
//! so 1 equals 1.0 and a boolean is never a number, as in the other languages.

use crate::is_type::Value;
use std::collections::{BTreeMap, HashMap};
use std::hash::Hash;

/// Equality as the spec defines it: structural, with NaN equal to NaN.
pub trait Equals {
    fn equals(&self, other: &Self) -> bool;
}

macro_rules! by_eq {
    ($($t:ty),*) => {$(
        impl Equals for $t {
            fn equals(&self, other: &Self) -> bool { self == other }
        }
    )*};
}
by_eq!(
    bool,
    char,
    i8,
    i16,
    i32,
    i64,
    i128,
    isize,
    u8,
    u16,
    u32,
    u64,
    u128,
    usize,
    String,
    str,
    ()
);

impl Equals for f64 {
    fn equals(&self, other: &Self) -> bool {
        (self.is_nan() && other.is_nan()) || self == other
    }
}
impl Equals for f32 {
    fn equals(&self, other: &Self) -> bool {
        (self.is_nan() && other.is_nan()) || self == other
    }
}
impl<T: Equals + ?Sized> Equals for &T {
    fn equals(&self, other: &Self) -> bool {
        (**self).equals(*other)
    }
}
impl<T: Equals> Equals for Option<T> {
    fn equals(&self, other: &Self) -> bool {
        match (self, other) {
            (None, None) => true,
            (Some(a), Some(b)) => a.equals(b),
            _ => false,
        }
    }
}
impl<T: Equals> Equals for Vec<T> {
    fn equals(&self, other: &Self) -> bool {
        self.len() == other.len() && self.iter().zip(other).all(|(a, b)| a.equals(b))
    }
}
impl<T: Equals> Equals for [T] {
    fn equals(&self, other: &Self) -> bool {
        self.len() == other.len() && self.iter().zip(other).all(|(a, b)| a.equals(b))
    }
}
impl<A: Equals, B: Equals> Equals for (A, B) {
    fn equals(&self, other: &Self) -> bool {
        self.0.equals(&other.0) && self.1.equals(&other.1)
    }
}
impl<K: Ord, V: Equals> Equals for BTreeMap<K, V> {
    fn equals(&self, other: &Self) -> bool {
        self.len() == other.len()
            && self
                .iter()
                .all(|(k, v)| other.get(k).is_some_and(|w| v.equals(w)))
    }
}
impl<K: Eq + Hash, V: Equals> Equals for HashMap<K, V> {
    fn equals(&self, other: &Self) -> bool {
        self.len() == other.len()
            && self
                .iter()
                .all(|(k, v)| other.get(k).is_some_and(|w| v.equals(w)))
    }
}
impl Equals for Value {
    fn equals(&self, other: &Self) -> bool {
        match (self, other) {
            (Value::Number(a), Value::Number(b)) => a.equals(b),
            (Value::Str(a), Value::Str(b)) => a == b,
            (Value::Bool(a), Value::Bool(b)) => a == b,
            (Value::Function, Value::Function) => false, // two function values are never known equal
            (Value::Pair(a1, b1), Value::Pair(a2, b2)) => a1.equals(a2) && b1.equals(b2),
            (Value::List(a), Value::List(b)) => a.equals(b),
            (Value::Nothing, Value::Nothing) => true,
            (Value::Object(a), Value::Object(b)) => a.equals(b),
            _ => false,
        }
    }
}

pub fn equals<T: Equals + ?Sized>(a: &T, b: &T) -> bool {
    a.equals(b)
}

/// Same as [`equals`]: Rust equality is already structural.
pub fn deep_equals<T: Equals + ?Sized>(a: &T, b: &T) -> bool {
    a.equals(b)
}

/// `equals_to(v)(x) = equals(v, x)`.
pub fn equals_to<T: Equals>(value: T) -> impl Fn(&T) -> bool {
    move |x| value.equals(x)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn nan_equals_nan_and_negative_zero_equals_zero() {
        assert!(equals(&f64::NAN, &f64::NAN));
        assert!(equals(&0.0f64, &-0.0f64));
        assert!(!equals(&1.0f64, &f64::NAN));
        assert!(equals_to(5)(&5) && !equals_to(5)(&3));
    }

    #[test]
    fn deep_rules_from_lean() {
        let a = vec![vec![f64::NAN], vec![1.0]];
        assert!(deep_equals(&a, &a.clone()));
        let mut m1 = HashMap::new();
        m1.insert("a", 1);
        m1.insert("b", 2);
        let mut m2 = HashMap::new();
        m2.insert("b", 2);
        m2.insert("a", 1);
        assert!(deep_equals(&m1, &m2), "key order does not matter");
        let mut m3 = m1.clone();
        m3.insert("c", 3);
        assert!(
            !deep_equals(&m1, &m3) && !deep_equals(&m3, &m1),
            "an extra key on either side"
        );
        assert!(!deep_equals(&Some(1), &None));
    }

    #[test]
    fn values_one_number_type_and_booleans_apart() {
        assert!(equals(&Value::Number(1.0), &Value::Number(1.0)));
        assert!(!equals(&Value::Bool(true), &Value::Number(1.0)));
        assert!(!equals(
            &Value::List(vec![]),
            &Value::Object(BTreeMap::new())
        ));
        assert!(equals(
            &Value::List(vec![Value::Number(f64::NAN)]),
            &Value::List(vec![Value::Number(f64::NAN)])
        ));
    }

    #[test]
    fn equivalence_relation() {
        let xs = [f64::NAN, -0.0, 0.0, 1.0, f64::INFINITY];
        for a in xs {
            assert!(equals(&a, &a));
            for b in xs {
                assert_eq!(equals(&a, &b), equals(&b, &a));
                for c in xs {
                    if equals(&a, &b) && equals(&b, &c) {
                        assert!(equals(&a, &c));
                    }
                }
            }
        }
    }
}
