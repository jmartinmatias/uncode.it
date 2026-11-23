//! merge: combine two records, or two lists
//! (specs/level-1/merge/SPEC.md; proofs: `merge_*` in `proofs/lean/Uncode/Level1.lean`).
//!
//! Records: right wins on a shared key, nested records are merged, anything else under a shared
//! key is replaced by the right value. Lists: the first followed by the second. `Nothing` is
//! skipped. The result is a new value: it shares nothing with the inputs.

use uncode_level0::is_type::{is_type, Value};

/// Merge two values. Only records and lists can be merged; a record with a list, or a plain
/// value, is refused.
pub fn merge(a: &Value, b: &Value) -> Result<Value, String> {
    match (a, b) {
        (Value::Nothing, Value::Nothing) => Ok(Value::Nothing),
        (Value::Nothing, other) | (other, Value::Nothing) => match other {
            Value::Object(_) | Value::List(_) => Ok(other.clone()),
            _ => Err(format!("cannot merge a {}: merge takes records or lists", is_type(other))),
        },
        (Value::Object(x), Value::Object(y)) => {
            let mut out = x.clone();
            for (key, right) in y {
                let merged = match (out.get(key), right) {
                    (Some(Value::Object(_)), Value::Object(_)) => merge(&out[key], right)?,
                    _ => right.clone(),
                };
                out.insert(key.clone(), merged);
            }
            Ok(Value::Object(out))
        }
        (Value::List(x), Value::List(y)) => Ok(Value::List(x.iter().chain(y.iter()).cloned().collect())),
        _ => Err(format!("cannot merge a {} with a {}: merge takes two records or two lists", is_type(a), is_type(b))),
    }
}

/// Merge several values, left to right: merge(merge(a, b), c). The grouping matters for deep
/// merges, so it is fixed here.
pub fn merge_all(values: &[Value]) -> Result<Value, String> {
    values.iter().try_fold(Value::Nothing, |acc, v| merge(&acc, v))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeMap;
    use uncode_level0::equals::equals;

    /// Value has no `==` of its own (level 0's `equals` is the one equality), so the tests use it.
    fn same(got: Result<Value, String>, want: &Value) -> bool {
        matches!(got, Ok(v) if equals(&v, want))
    }

    fn n(x: f64) -> Value { Value::Number(x) }
    fn rec(fields: &[(&str, Value)]) -> Value {
        Value::Object(fields.iter().map(|(k, v)| (k.to_string(), v.clone())).collect::<BTreeMap<_, _>>())
    }
    fn list(xs: &[f64]) -> Value { Value::List(xs.iter().map(|x| n(*x)).collect()) }

    #[test]
    fn s1_s2_right_wins_and_keys_from_both_are_kept() {
        assert!(same(merge(&rec(&[("a", n(1.0))]), &rec(&[("b", n(2.0))])), &rec(&[("a", n(1.0)), ("b", n(2.0))])));
        assert!(same(merge(&rec(&[("a", n(1.0))]), &rec(&[("a", n(2.0))])), &rec(&[("a", n(2.0))])));
    }

    #[test]
    fn s3_s12_nested_records_are_merged_not_overwritten() {
        let a = rec(&[("a", rec(&[("b", rec(&[("c", n(1.0))])), ("x", n(1.0))]))]);
        let b = rec(&[("a", rec(&[("b", rec(&[("d", n(2.0))])), ("x", n(9.0))]))]);
        let want = rec(&[("a", rec(&[("b", rec(&[("c", n(1.0)), ("d", n(2.0))])), ("x", n(9.0))]))]);
        assert!(same(merge(&a, &b), &want));
    }

    #[test]
    fn s4_s9_lists_join_and_a_list_inside_a_record_is_replaced() {
        assert!(same(merge(&list(&[1.0, 2.0]), &list(&[3.0, 4.0])), &list(&[1.0, 2.0, 3.0, 4.0])));
        assert!(same(merge(&rec(&[("items", list(&[1.0, 2.0]))]), &rec(&[("items", list(&[3.0]))])), &rec(&[("items", list(&[3.0]))])));
    }

    #[test]
    fn s5_s6_s7_several_left_to_right_and_nothing_is_skipped() {
        let three = [rec(&[("a", n(1.0))]), Value::Nothing, rec(&[("a", n(3.0)), ("c", n(3.0))])];
        assert!(same(merge_all(&three), &rec(&[("a", n(3.0)), ("c", n(3.0))])));
        assert!(same(merge(&Value::Nothing, &list(&[1.0])), &list(&[1.0])));
        assert!(same(merge_all(&[]), &Value::Nothing));
    }

    #[test]
    fn s10_s15_a_record_with_a_list_and_plain_values_are_refused() {
        assert!(merge(&rec(&[("a", n(1.0))]), &list(&[1.0])).is_err());
        assert!(merge(&n(1.0), &n(2.0)).is_err());
        assert!(merge(&Value::Str("a".into()), &Value::Nothing).is_err());
    }

    #[test]
    fn s14_the_grouping_matters_for_deep_merges() {
        let (a, b, c) = (rec(&[("k", rec(&[("x", n(1.0))]))]), rec(&[("k", n(5.0))]), rec(&[("k", rec(&[("y", n(2.0))]))]));
        let left = merge(&merge(&a, &b).unwrap(), &c).unwrap();
        let right = merge(&a, &merge(&b, &c).unwrap()).unwrap();
        assert!(equals(&left, &rec(&[("k", rec(&[("y", n(2.0))]))])));
        assert!(equals(&right, &rec(&[("k", rec(&[("x", n(1.0)), ("y", n(2.0))]))])));
        assert!(same(merge_all(&[a, b, c]), &left));
    }

    #[test]
    fn s16_itself_empty_and_no_shared_keys() {
        let (a, b) = (rec(&[("a", n(1.0))]), rec(&[("b", n(2.0))]));
        assert!(same(merge(&a, &b), &merge(&b, &a).unwrap()));
        assert!(same(merge(&a, &a), &a.clone()));
        assert!(same(merge(&a, &rec(&[])), &a.clone()));
        assert!(same(merge(&rec(&[]), &a), &a));
    }
}
