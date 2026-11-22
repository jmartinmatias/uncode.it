//! chain: a log you can only add to. Each link stores its entry, the seal of the link before it,
//! and its own seal: the level 0 hash of those two. Change any past entry and its seal no longer
//! matches (specs/level-1/chain/SPEC.md).

use uncode_level0::hash::hash;
use uncode_level0::is_type::Value;

/// One entry with the seal before it and its own seal.
#[derive(Debug, Clone)]
pub struct Link {
    pub entry: Value,
    pub prev: String,
    pub seal: String,
}

/// The `prev` of the first link: 64 zeros.
pub fn genesis() -> String {
    "0".repeat(64)
}

/// The hash of the previous seal and the entry. A function has no hash, so it cannot be logged.
pub fn seal_of(prev: &str, entry: &Value) -> Result<String, String> {
    hash(&Value::List(vec![Value::Str(prev.to_string()), entry.clone()]))
}

pub fn empty() -> Vec<Link> {
    Vec::new()
}

/// The seal of the last link, or genesis for the empty chain. Keep it somewhere else:
/// it is the only thing that shows a chain was cut short.
pub fn head(chain: &[Link]) -> String {
    chain.last().map(|l| l.seal.clone()).unwrap_or_else(genesis)
}

/// A new chain with one more link. The chain passed in is not changed.
pub fn append(chain: &[Link], entry: Value) -> Result<Vec<Link>, String> {
    let prev = head(chain);
    let seal = seal_of(&prev, &entry)?;
    let mut out = chain.to_vec();
    out.push(Link { entry, prev, seal });
    Ok(out)
}

pub fn build(entries: &[Value]) -> Result<Vec<Link>, String> {
    entries.iter().try_fold(empty(), |chain, e| append(&chain, e.clone()))
}

pub fn entries(chain: &[Link]) -> Vec<Value> {
    chain.iter().map(|l| l.entry.clone()).collect()
}

/// The position of the first link that does not check out, or None when every link does.
pub fn first_broken(chain: &[Link]) -> Option<usize> {
    let mut prev = genesis();
    for (i, l) in chain.iter().enumerate() {
        match seal_of(&l.prev, &l.entry) {
            Ok(seal) if l.prev == prev && l.seal == seal => prev = seal,
            _ => return Some(i),
        }
    }
    None
}

pub fn verify(chain: &[Link]) -> bool {
    first_broken(chain).is_none()
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeMap;

    fn s(x: &str) -> Value {
        Value::Str(x.to_string())
    }
    fn n(x: f64) -> Value {
        Value::Number(x)
    }
    fn obj(pairs: &[(&str, Value)]) -> Value {
        Value::Object(pairs.iter().map(|(k, v)| (k.to_string(), v.clone())).collect::<BTreeMap<_, _>>())
    }
    fn lists() -> Vec<Vec<Value>> {
        vec![
            vec![],
            vec![n(1.0)],
            vec![n(3.0), n(1.0), n(2.0)],
            vec![n(f64::NAN), n(1.0)],
            vec![Value::List(vec![n(1.0), n(2.0)]), Value::List(vec![])],
            vec![s("a"), s("\u{1F600}")],
            vec![n(0.0), n(-0.0)],
            vec![obj(&[("who", s("agent")), ("did", s("refund"))]), Value::Nothing, Value::Bool(true)],
        ]
    }
    fn tamper(chain: &[Link], i: usize, entry: Value) -> Vec<Link> {
        let mut out = chain.to_vec();
        out[i].entry = entry;
        out
    }

    #[test]
    fn empty_chain() {
        assert!(verify(&empty()) && head(&empty()) == genesis() && genesis().len() == 64);
    }

    #[test]
    fn shared_vectors() {
        assert_eq!(head(&build(&[s("a")]).unwrap()), "3352a73659d1372837b988390ded252fb31954a696aba8c549089d9886c49300");
        assert_eq!(head(&build(&[n(1.0), s("a"), Value::Nothing]).unwrap()), "483eb17c65f7d8c4f77c73c1cc9cde32b670a0cb49be980182b8ad8922c8fdc2");
        let record = [
            obj(&[("who", s("agent")), ("did", s("refund")), ("amount", n(12.5))]),
            obj(&[("who", s("ana")), ("did", s("approve"))]),
        ];
        assert_eq!(head(&build(&record).unwrap()), "dce5a30d7df8649e2012f0c7fe5d6d6e392980bf80caecde2dee9ca26b19d599");
    }

    #[test]
    fn built_chains_verify_and_entries_come_back() {
        for xs in lists() {
            let c = build(&xs).unwrap();
            assert!(verify(&c));
            assert_eq!(entries(&c).len(), xs.len());
            assert_eq!(head(&build(&entries(&c)).unwrap()), head(&c));
        }
    }

    #[test]
    fn append_does_not_change_the_chain_it_was_given() {
        let a = build(&[n(1.0), n(2.0)]).unwrap();
        let b = append(&a, n(3.0)).unwrap();
        assert!(a.len() == 2 && b.len() == 3 && verify(&a) && verify(&b));
    }

    #[test]
    fn tampering_is_detected_and_where() {
        for xs in lists() {
            let c = build(&xs).unwrap();
            for i in 0..c.len() {
                assert_eq!(first_broken(&tamper(&c, i, s("changed"))), Some(i));
            }
        }
    }

    #[test]
    fn removed_or_swapped_links_are_detected() {
        let c = build(&[s("a"), s("b"), s("c")]).unwrap();
        assert_eq!(first_broken(&[c[0].clone(), c[2].clone()]), Some(1));
        assert_eq!(first_broken(&[c[1].clone(), c[0].clone(), c[2].clone()]), Some(0));
        assert!(!verify(&c[1..]));
    }

    #[test]
    fn a_cut_tail_verifies_and_only_the_head_shows_it() {
        let c = build(&[s("a"), s("b"), s("c")]).unwrap();
        assert!(verify(&c[..2]) && head(&c[..2]) != head(&c));
    }

    #[test]
    fn a_forged_seal_breaks_the_next_link() {
        let c = build(&[s("a"), s("b")]).unwrap();
        let forged = Link { entry: s("A"), prev: genesis(), seal: seal_of(&genesis(), &s("A")).unwrap() };
        assert_eq!(first_broken(&[forged, c[1].clone()]), Some(1));
    }

    #[test]
    fn order_matters() {
        let heads: std::collections::BTreeSet<String> = [
            vec![s("a"), s("b")], vec![s("b"), s("a")], vec![s("a")], vec![s("a"), s("b"), s("b")], vec![],
        ].iter().map(|xs| head(&build(xs).unwrap())).collect();
        assert_eq!(heads.len(), 5);
    }

    #[test]
    fn a_function_cannot_be_logged() {
        assert!(append(&empty(), Value::Function).is_err());
    }
}
