//! record: a decision record, kept in a level 1 chain. Who did what, under which rule, and when.
//! Only well-formed records get in, and time never goes backwards (specs/level-2/record/SPEC.md).

use std::collections::BTreeMap;
use uncode_level0::hash::hash;
use uncode_level0::is_type::Value;
use uncode_level0::valid_text::{too_deep, MAX_DEPTH};
use uncode_level1::chain::{self, Link};

/// How many lists and objects may lie one inside the other in the detail of a record. A record is
/// sealed as [the seal before it, the record], and the record holds its detail: two levels around
/// it, and level 0 hash takes `MAX_DEPTH` in all (7 Dec 2026).
pub const MAX_DETAIL_DEPTH: usize = MAX_DEPTH - 2;
/// What `make` answers for detail nested deeper than that.
pub const TOO_DEEP: &str = "record: detail nested deeper than 198 lists and objects cannot be recorded";

/// Who did what, under which rule, and when. `detail` is any value hash accepts.
#[derive(Debug, Clone)]
pub struct Record {
    pub who: String,
    pub what: String,
    pub rule: String,
    pub when: String,
    pub detail: Value,
}

/// The first problem found in a log, or ok (`at` is None).
#[derive(Debug, Clone, PartialEq)]
pub struct Check {
    pub ok: bool,
    pub at: Option<usize>,
    pub reason: &'static str,
}

/// What to hand to a third party. `from` and `to` are None for an empty log. `count` is every entry;
/// `records` is how many of them are records (6 Dec 2026: the receipt gave no sign that a log held
/// entries that are not records).
#[derive(Debug, Clone, PartialEq)]
pub struct Receipt {
    pub count: usize,
    pub head: String,
    pub from: Option<String>,
    pub to: Option<String>,
    pub records: usize,
}

/// UTC time as text in one fixed shape, 2026-11-22T10:00:00Z, so that text order is time order.
pub fn is_when(s: &str) -> bool {
    let b = s.as_bytes();
    b.len() == 20
        && b.iter().enumerate().all(|(i, &c)| match i {
            4 | 7 => c == b'-',
            10 => c == b'T',
            13 | 16 => c == b':',
            19 => c == b'Z',
            _ => c.is_ascii_digit(),
        })
}

impl Record {
    pub fn valid(&self) -> bool {
        self.has_shape() && !too_deep(&self.detail, MAX_DETAIL_DEPTH)
    }

    fn has_shape(&self) -> bool {
        !self.who.is_empty() && !self.what.is_empty() && !self.rule.is_empty() && is_when(&self.when)
    }

    /// The record as plain data: the form that is hashed and stored in the chain.
    pub fn value(&self) -> Value {
        let mut m = BTreeMap::new();
        m.insert("who".to_string(), Value::Str(self.who.clone()));
        m.insert("what".to_string(), Value::Str(self.what.clone()));
        m.insert("rule".to_string(), Value::Str(self.rule.clone()));
        m.insert("when".to_string(), Value::Str(self.when.clone()));
        m.insert("detail".to_string(), self.detail.clone());
        Value::Object(m)
    }

    /// Read a chain entry back as a record; None when it is not one.
    pub fn from_value(v: &Value) -> Option<Record> {
        let Value::Object(m) = v else { return None };
        if m.len() != 5 {
            return None;
        }
        let text = |k: &str| match m.get(k) {
            Some(Value::Str(s)) => Some(s.clone()),
            _ => None,
        };
        let r = Record { who: text("who")?, what: text("what")?, rule: text("rule")?, when: text("when")?, detail: m.get("detail")?.clone() };
        r.valid().then_some(r)
    }
}

pub fn make(who: &str, what: &str, rule: &str, when: &str, detail: Value) -> Result<Record, String> {
    let r = Record { who: who.into(), what: what.into(), rule: rule.into(), when: when.into(), detail };
    if !r.has_shape() {
        Err("record: who, what and rule must be text, when must look like 2026-11-22T10:00:00Z".into())
    } else if !r.valid() {
        Err(TOO_DEEP.into())
    } else {
        Ok(r)
    }
}

/// The time of the last record in the log, "" when it has none. A log made only with `add` holds
/// nothing but records; one put together through the chain directly may (29 Nov 2026: this took the
/// last entry only, so a non-record at the end hid every time; the five languages now all take the
/// records). It walks back from the end and stops at the first record, so `add` does not read the
/// whole log (6 Dec 2026: Python and TypeScript did, and building a log there took quadratic time).
fn last_when(log: &[Link]) -> String {
    log.iter().rev().find_map(|l| Record::from_value(&l.entry)).map(|r| r.when).unwrap_or_default()
}

/// A new log with the record on the end. Refused: not a record, or dated before the last one.
pub fn add(log: &[Link], r: &Record) -> Result<Vec<Link>, String> {
    if !r.valid() {
        return Err("record: not a record".into());
    }
    if r.when < last_when(log) {
        return Err("record: time goes backwards".into());
    }
    chain::append(log, r.value())
}

/// The first problem in the log: a broken link, an entry that is not a record, or time going backwards.
pub fn check(log: &[Link]) -> Check {
    let broken = chain::first_broken(log);
    let (mut at, mut last, mut reason) = (0usize, String::new(), "");
    for link in log {
        match Record::from_value(&link.entry) {
            None => reason = "not a record",
            Some(r) if r.when < last => reason = "time goes backwards",
            Some(r) => {
                at += 1;
                last = r.when;
            }
        }
        if !reason.is_empty() {
            break;
        }
    }
    match broken {
        Some(b) if reason.is_empty() || b <= at => Check { ok: false, at: Some(b), reason: "broken link" },
        _ if !reason.is_empty() => Check { ok: false, at: Some(at), reason },
        _ => Check { ok: true, at: None, reason: "" },
    }
}

/// The records whose field has this content (compared as level 0 hash does).
pub fn by(log: &[Link], field: &str, value: &Value) -> Vec<Record> {
    let Ok(want) = hash(value) else { return Vec::new() };
    log.iter()
        .filter(|l| match &l.entry {
            Value::Object(m) => m.get(field).and_then(|v| hash(v).ok()).is_some_and(|h| h == want),
            _ => false,
        })
        .filter_map(|l| Record::from_value(&l.entry))
        .collect()
}

/// Sum the log up: how many entries, how many of them records, from when to when, and the head.
pub fn receipt(log: &[Link]) -> Receipt {
    let first = log.iter().find_map(|l| Record::from_value(&l.entry)).map(|r| r.when);
    let to = first.as_ref().map(|_| last_when(log));
    let records = log.iter().filter(|l| Record::from_value(&l.entry).is_some()).count();
    Receipt { count: log.len(), head: chain::head(log), from: first, to, records }
}

impl Receipt {
    /// The receipt as plain data. "records" is there only when the log holds entries that are not
    /// records, so the receipt of a log of records only hashes as it did before 6 Dec 2026.
    pub fn value(&self) -> Value {
        let opt = |o: &Option<String>| o.clone().map(Value::Str).unwrap_or(Value::Nothing);
        let mut m = BTreeMap::new();
        m.insert("count".to_string(), Value::Number(self.count as f64));
        m.insert("head".to_string(), Value::Str(self.head.clone()));
        m.insert("from".to_string(), opt(&self.from));
        m.insert("to".to_string(), opt(&self.to));
        if self.records != self.count {
            m.insert("records".to_string(), Value::Number(self.records as f64));
        }
        Value::Object(m)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const T0: &str = "2026-11-22T10:00:00Z";
    const T5: &str = "2026-11-22T10:05:00Z";

    fn amount() -> Value {
        Value::Object(BTreeMap::from([("amount".to_string(), Value::Number(12.5))]))
    }
    fn s(x: &str) -> Value {
        Value::Str(x.to_string())
    }
    fn demo() -> (Vec<Link>, Vec<Record>) {
        let rs = vec![
            make("agent:support-1", "refund order 1042", "refunds-under-50", T0, amount()).unwrap(),
            make("person:ana", "approve refund 1042", "four-eyes", T5, Value::Nothing).unwrap(),
            make("agent:support-1", "send refund 1042", "approved-refunds", T5, amount()).unwrap(),
        ];
        let log = rs.iter().fold(chain::empty(), |log, r| add(&log, r).unwrap());
        (log, rs)
    }

    #[test]
    fn shared_vectors() {
        let (log, rs) = demo();
        assert_eq!(hash(&rs[0].value()).unwrap(), "4f8a66b2be788b97984439f4e17f0005c296cd207e19fb93e353914d2edd5193");
        assert_eq!(chain::head(&log), "8daa09edd8120bdd7e668ad95b054e7928b0d8521c0f8d278567f5326a346d34");
        assert_eq!(hash(&receipt(&log).value()).unwrap(), "5af59cef1042e9a9382a9fcf4e1b54a25d1eca12a17c182f3c776c80a8d96a49");
    }

    #[test]
    fn the_log_checks_out_and_the_receipt_sums_it_up() {
        let (log, _) = demo();
        assert_eq!(check(&log), Check { ok: true, at: None, reason: "" });
        assert!(check(&chain::empty()).ok);
        assert_eq!(receipt(&log), Receipt { count: 3, head: chain::head(&log), from: Some(T0.into()), to: Some(T5.into()), records: 3 });
        assert_eq!(receipt(&chain::empty()), Receipt { count: 0, head: chain::genesis(), from: None, to: None, records: 0 });
    }

    #[test]
    fn bad_records_are_refused() {
        let late = format!("{T0}\n");
        for a in [["", "x", "r", T0], ["a", "", "r", T0], ["a", "x", "", T0], ["a", "x", "r", "22/11/2026"],
            ["a", "x", "r", "2026-11-22 10:00:00"], ["a", "x", "r", "2026-11-22T10:00:00+01:00"],
            ["a", "x", "r", "２０２６-11-22T10:00:00Z"], ["a", "x", "r", late.as_str()], ["a", "x", "r", ""]] {
            assert!(make(a[0], a[1], a[2], a[3], Value::Nothing).is_err(), "{a:?} was accepted");
        }
        let (log, rs) = demo();
        let mut half = rs[0].clone();
        half.who.clear();
        assert_eq!(add(&log, &half).unwrap_err(), "record: not a record");
    }

    #[test]
    fn time_cannot_go_backwards_but_the_same_second_is_fine() {
        let (log, _) = demo();
        let early = make("a", "x", "r", "2026-11-22T09:59:59Z", Value::Nothing).unwrap();
        assert_eq!(add(&log, &early).unwrap_err(), "record: time goes backwards");
        let same = add(&log, &make("a", "x", "r", T5, Value::Nothing).unwrap()).unwrap();
        assert!(check(&same).ok && log.len() == 3 && same.len() == 4);
    }

    #[test]
    fn problems_are_found() {
        let (log, _) = demo();
        let eve = make("person:eve", "approve refund 1042", "four-eyes", T5, Value::Nothing).unwrap();
        let mut forged = log.clone();
        forged[1].entry = eve.value();
        assert_eq!(check(&forged), Check { ok: false, at: Some(1), reason: "broken link" });
        let text = chain::append(&log, s("free text")).unwrap();
        assert_eq!(check(&text), Check { ok: false, at: Some(3), reason: "not a record" });
        let Value::Object(mut six) = eve.value() else { unreachable!() };
        six.insert("extra".into(), Value::Number(1.0));
        assert_eq!(check(&chain::append(&log, Value::Object(six)).unwrap()).reason, "not a record");
        let late = make("a", "x", "r", "2026-11-22T09:00:00Z", Value::Nothing).unwrap();
        let slipped = chain::append(&log, late.value()).unwrap();
        assert_eq!(check(&slipped), Check { ok: false, at: Some(3), reason: "time goes backwards" });
    }

    #[test]
    fn who_did_what() {
        let (log, rs) = demo();
        assert_eq!(by(&log, "who", &s("agent:support-1")).len(), 2);
        assert_eq!(by(&log, "who", &s("nobody")).len(), 0);
        assert_eq!(by(&log, "detail", &amount()).len(), 2);
        let four = by(&log, "rule", &s("four-eyes"));
        assert!(four.len() == 1 && four[0].who == rs[1].who);
    }

    #[test]
    fn a_detail_that_cannot_be_hashed_is_refused() {
        let r = make("a", "x", "r", T0, Value::Function).unwrap();
        assert!(add(&chain::empty(), &r).is_err());
    }

    #[test]
    fn a_log_with_entries_that_are_not_records_uses_its_records_only() {
        // found by scripts/record_diff.py (29 Nov 2026): Rust took the first or last entry only
        let (_, rs) = demo();
        let junk = Value::Object(BTreeMap::from([("who".to_string(), s("agent:support-1"))]));
        let mut log = chain::empty();
        for e in [junk.clone(), rs[0].value(), rs[1].value(), s("free text")] {
            log = chain::append(&log, e).unwrap();
        }
        let found = by(&log, "who", &s("agent:support-1"));
        assert!(found.len() == 1 && found[0].what == rs[0].what);
        assert_eq!(receipt(&log), Receipt { count: 4, head: chain::head(&log), from: Some(T0.into()), to: Some(T5.into()), records: 2 });
        assert!(add(&log, &make("a", "x", "r", T0, Value::Nothing).unwrap()).is_err());
        let lone = chain::append(&chain::empty(), junk).unwrap();
        assert_eq!((receipt(&lone).from, receipt(&lone).to), (None, None));
    }

    #[test]
    fn the_receipt_counts_the_records_only_when_some_entries_are_not_records() {
        // 6 Dec 2026: a receipt gave no sign that the log held entries that are not records. As plain
        // data "records" is there only for such a log, so the shared vector stands.
        let (log, _) = demo();
        let has = |r: &Receipt| matches!(r.value(), Value::Object(m) if m.contains_key("records"));
        assert!(receipt(&log).records == 3 && !has(&receipt(&log)) && !has(&receipt(&chain::empty())));
        let mixed = chain::append(&log, s("free text")).unwrap();
        let rc = receipt(&mixed);
        assert!(rc.count == 4 && rc.records == 3 && has(&rc));
        let Value::Object(m) = rc.value() else { unreachable!() };
        assert!(matches!(m.get("records"), Some(Value::Number(n)) if *n == 3.0));
        let lone = receipt(&chain::append(&chain::empty(), s("free text")).unwrap());
        assert!(lone.count == 1 && lone.records == 0 && has(&lone));
    }

    #[test]
    fn the_last_record_is_found_behind_entries_that_are_not_records() {
        let (mut log, _) = demo();
        for e in [s("free text"), Value::Nothing, Value::Number(1.0)] {
            log = chain::append(&log, e).unwrap();
        }
        let early = make("a", "x", "r", T0, Value::Nothing).unwrap();
        assert_eq!(add(&log, &early).unwrap_err(), "record: time goes backwards");
        assert_eq!(add(&log, &make("a", "x", "r", T5, Value::Nothing).unwrap()).unwrap().len(), 7);
    }

    #[test]
    fn building_a_long_log_does_not_take_quadratic_time() {
        // 6 Dec 2026: in Python and TypeScript every add read the whole log to find the time of the
        // last record. Rust already walked back from the end; this keeps it so. The chain copies the
        // log on every append, so the measure is a ratio against the chain: 2,000 adds may take no
        // more than 3 times as long as 2,000 plain appends of the same records.
        let r = make("a", "x", "r", T0, Value::Nothing).unwrap();
        let clock = |step: &dyn Fn(&[Link]) -> Vec<Link>| {
            let (mut log, start) = (chain::empty(), std::time::Instant::now());
            for _ in 0..2000 {
                log = step(&log);
            }
            assert_eq!(log.len(), 2000);
            start.elapsed()
        };
        let plain = clock(&|log| chain::append(log, r.value()).unwrap()).min(clock(&|log| chain::append(log, r.value()).unwrap()));
        let adds = clock(&|log| add(log, &r).unwrap());
        assert!(adds < plain * 3, "2,000 adds took {adds:?}, 2,000 plain appends {plain:?}");
    }

    fn nested(depth: usize, leaf: Value, objects: bool) -> Value {
        (0..depth).fold(leaf, |v, _| if objects { Value::Object([("k".to_string(), v)].into()) } else { Value::List(vec![v]) })
    }

    #[test]
    fn detail_up_to_the_limit_is_recorded_and_checks_out() {
        // 7 Dec 2026
        assert_eq!(MAX_DETAIL_DEPTH, 198);
        for objects in [false, true] {
            for depth in [MAX_DETAIL_DEPTH - 1, MAX_DETAIL_DEPTH] {
                let r = make("a", "x", "r", T5, nested(depth, s("a"), objects)).unwrap();
                let log = add(&demo().0, &r).unwrap();
                assert!(r.valid() && check(&log).ok && by(&log, "detail", &nested(depth, s("a"), objects)).len() == 1);
            }
        }
        // shared vector: the same in Python, TypeScript and Go
        let log = add(&chain::empty(), &make("a", "x", "r", T0, nested(MAX_DETAIL_DEPTH, s("a"), false)).unwrap()).unwrap();
        assert_eq!(chain::head(&log), "ec4769db9ef80c12d7b6f5a9cc9c9b8fe2db5c0dcf5e1a8eb683cf2cf58532d7");
    }

    #[test]
    fn detail_deeper_than_the_limit_is_refused() {
        for depth in [199, 200, 201, 480, 600, 1001] {
            for objects in [false, true] {
                assert_eq!(make("a", "x", "r", T5, nested(depth, s("a"), objects)).unwrap_err(), TOO_DEEP);
                let x = Record { who: "a".into(), what: "x".into(), rule: "r".into(), when: T5.into(), detail: nested(depth, Value::Nothing, objects) };
                let (log, _) = demo();
                assert!(!x.valid() && add(&log, &x).is_err() && chain::append(&log, x.value()).is_err());
                let mut slipped = log.clone();
                slipped.push(Link { entry: x.value(), prev: chain::head(&log), seal: "0".repeat(64) });
                let c = check(&slipped);
                assert!(!c.ok && c.at == Some(3), "{c:?}");
                assert!(receipt(&slipped).records == 3 && by(&slipped, "who", &s("a")).is_empty());
            }
        }
        assert!(TOO_DEEP.contains(&MAX_DETAIL_DEPTH.to_string()));
    }
}
