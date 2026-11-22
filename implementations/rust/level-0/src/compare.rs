//! compare: ordering as -1, 0 or 1 (Rust's own `Ordering` is available through [`Compare`]).
//!
//! NaN goes after every number and equals itself; strings compare by Unicode code point, which is
//! what Rust's `str` order already is (UTF-8 bytes). Specs: specs/level-0/compare/SPEC.md.

use std::cmp::Ordering;

/// Total order as the spec defines it.
pub trait Compare {
    fn compare(&self, other: &Self) -> Ordering;
}

macro_rules! by_ord {
    ($($t:ty),*) => {$(
        impl Compare for $t {
            fn compare(&self, other: &Self) -> Ordering { self.cmp(other) }
        }
    )*};
}
by_ord!(bool, char, i8, i16, i32, i64, i128, isize, u8, u16, u32, u64, u128, usize, String, str);

macro_rules! nan_last {
    ($($t:ty),*) => {$(
        impl Compare for $t {
            fn compare(&self, other: &Self) -> Ordering {
                match (self.is_nan(), other.is_nan()) {
                    (true, true) => Ordering::Equal,
                    (true, false) => Ordering::Greater,
                    (false, true) => Ordering::Less,
                    // -0 and 0 are equal, as equals says; partial_cmp is total once NaN is out.
                    _ => self.partial_cmp(other).unwrap_or(Ordering::Equal),
                }
            }
        }
    )*};
}
nan_last!(f32, f64);

impl<T: Compare + ?Sized> Compare for &T {
    fn compare(&self, other: &Self) -> Ordering {
        (**self).compare(*other)
    }
}

fn to_int(o: Ordering) -> i32 {
    match o {
        Ordering::Less => -1,
        Ordering::Equal => 0,
        Ordering::Greater => 1,
    }
}

/// -1 if a comes before b, 0 if they are equal, 1 if after.
pub fn compare<T: Compare + ?Sized>(a: &T, b: &T) -> i32 {
    to_int(a.compare(b))
}

/// Compare by a derived key: `compare_by(key)(a, b) = compare(key(a), key(b))`.
pub fn compare_by<T, K: Compare>(key: impl Fn(&T) -> K) -> impl Fn(&T, &T) -> i32 {
    move |a, b| to_int(key(a).compare(&key(b)))
}

/// Flip an ordering: `reverse_compare(cmp)(a, b) = cmp(b, a)`.
pub fn reverse_compare<T>(cmp: impl Fn(&T, &T) -> i32) -> impl Fn(&T, &T) -> i32 {
    move |a, b| cmp(b, a)
}

/// Sort a slice with a -1/0/1 comparator.
pub fn sort_by_compare<T>(xs: &mut [T], cmp: impl Fn(&T, &T) -> i32) {
    xs.sort_by(|a, b| cmp(a, b).cmp(&0));
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::equals::Equals;

    #[test]
    fn basics() {
        assert_eq!(compare(&1, &2), -1);
        assert_eq!(compare(&5, &3), 1);
        assert_eq!(compare(&4, &4), 0);
        assert_eq!(compare("apple", "banana"), -1);
    }

    #[test]
    fn nan_goes_last() {
        let nan = f64::NAN;
        assert_eq!(compare(&nan, &1.0), 1);
        assert_eq!(compare(&1.0, &nan), -1);
        assert_eq!(compare(&nan, &f64::INFINITY), 1);
        assert_eq!(compare(&nan, &nan), 0);
        let mut xs = vec![3.0, nan, 1.0, 2.0];
        sort_by_compare(&mut xs, compare);
        assert_eq!(&xs[..3], &[1.0, 2.0, 3.0]);
        assert!(xs[3].is_nan());
    }

    #[test]
    fn strings_by_code_point() {
        assert_eq!(compare("\u{FF61}", "😀"), -1);
        assert_eq!(compare("😀", "\u{FF61}"), 1);
        assert_eq!(compare("a😀", "a😀b"), -1);
        let mut v = vec!["😀", "\u{FF61}", "a"];
        sort_by_compare(&mut v, |a, b| compare(*a, *b));
        assert_eq!(v, vec!["a", "\u{FF61}", "😀"]);
    }

    #[test]
    fn total_order_agreeing_with_equals() {
        let xs = [f64::NAN, -1.5, -0.0, 0.0, 2.0, f64::INFINITY];
        for a in xs {
            assert_eq!(compare(&a, &a), 0);
            for b in xs {
                assert_eq!(compare(&a, &b), -compare(&b, &a));
                assert_eq!(compare(&a, &b) == 0, a.equals(&b));
                for c in xs {
                    if compare(&a, &b) == -1 && compare(&b, &c) == -1 {
                        assert_eq!(compare(&a, &c), -1);
                    }
                }
            }
        }
    }

    #[test]
    fn compare_by_and_reverse() {
        let by_len = compare_by(|s: &&str| s.len());
        assert_eq!(by_len(&"ab", &"abc"), -1);
        let rev = reverse_compare(|a: &i32, b: &i32| compare(a, b));
        assert_eq!(rev(&1, &2), 1);
        let rev2 = reverse_compare(reverse_compare(|a: &i32, b: &i32| compare(a, b)));
        assert_eq!(rev2(&1, &2), -1);
    }
}
