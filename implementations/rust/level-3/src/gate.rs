//! gate: an action runs only when its rule allows it. A rule may demand an approval from someone
//! other than the requester. Every request, approval, denial and completion is a level 2 record
//! (specs/level-3/gate/SPEC.md).

use std::collections::BTreeMap;
use uncode_level0::is_type::Value;
use uncode_level1::chain::Link;
use uncode_level2::record::{self, Check, Record};

/// Whether an action needs an approval and who may give it.
/// An empty `approvers` list means anyone other than the requester.
#[derive(Debug, Clone, Default)]
pub struct Rule {
    pub approval: bool,
    pub approvers: Vec<String>,
}

pub type Rules = BTreeMap<String, Rule>;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status {
    Allowed,
    Waiting,
    Denied,
    Done,
    Unknown,
}

struct Req {
    who: String,
    rule: String,
    status: Status,
}

type State = BTreeMap<String, Req>;

fn detail(kind: &str, key: &str, value: Value) -> Value {
    Value::Object(BTreeMap::from([("kind".to_string(), Value::Str(kind.to_string())), (key.to_string(), value)]))
}

/// Apply one record to the state. Returns the reason it is refused, or "" when accepted.
fn step(rules: &Rules, state: &mut State, r: &Record, seal: &str) -> &'static str {
    let empty = BTreeMap::new();
    let d = if let Value::Object(m) = &r.detail { m } else { &empty };
    let kind = if let Some(Value::Str(k)) = d.get("kind") { k.as_str() } else { "" };
    if kind == "request" {
        let Some(rule) = rules.get(&r.rule) else { return "unknown rule" };
        let status = if rule.approval { Status::Waiting } else { Status::Allowed };
        state.insert(seal.to_string(), Req { who: r.who.clone(), rule: r.rule.clone(), status });
        return "";
    }
    if !matches!(kind, "approval" | "denial" | "done") {
        return "not a gate record";
    }
    let Some(Value::Str(id)) = d.get("ref") else { return "no such request" };
    let Some(q) = state.get_mut(id) else { return "no such request" };
    if kind == "done" {
        if q.status != Status::Allowed {
            return "not allowed";
        }
        if r.who != q.who {
            return "wrong actor";
        }
        q.status = Status::Done;
        return "";
    }
    let rule = rules.get(&q.rule).cloned().unwrap_or_default();
    if !rule.approval {
        return "no approval needed";
    }
    if q.status != Status::Waiting {
        return "already decided";
    }
    if r.who == q.who {
        return "self approval";
    }
    if !rule.approvers.is_empty() && !rule.approvers.contains(&r.who) {
        return "not an approver";
    }
    q.status = if kind == "approval" { Status::Allowed } else { Status::Denied };
    ""
}

fn replay(rules: &Rules, log: &[Link]) -> (State, usize, &'static str) {
    let mut state = State::new();
    for (at, link) in log.iter().enumerate() {
        let Some(r) = Record::from_value(&link.entry) else { return (state, at, "not a record") };
        let reason = step(rules, &mut state, &r, &link.seal);
        if !reason.is_empty() {
            return (state, at, reason);
        }
    }
    (state, log.len(), "")
}

/// Replay the whole log against the rules: the first entry that should not be there.
pub fn audit(rules: &Rules, log: &[Link]) -> Check {
    let c = record::check(log);
    if !c.ok {
        return c;
    }
    match replay(rules, log) {
        (_, _, "") => Check { ok: true, at: None, reason: "" },
        (_, at, reason) => Check { ok: false, at: Some(at), reason },
    }
}

fn state_of(rules: &Rules, log: &[Link]) -> Result<State, String> {
    if !audit(rules, log).ok {
        return Err("gate: the log does not check out".into());
    }
    Ok(replay(rules, log).0)
}

fn put(rules: &Rules, log: &[Link], r: Record) -> Result<Vec<Link>, String> {
    let mut state = state_of(rules, log)?;
    let reason = step(rules, &mut state, &r, "");
    if !reason.is_empty() {
        return Err(format!("gate: {reason}"));
    }
    record::add(log, &r)
}

/// Ask to do something under a rule. The id of the request is the head of the log returned.
pub fn request(rules: &Rules, log: &[Link], who: &str, what: &str, rule: &str, when: &str, data: Value) -> Result<Vec<Link>, String> {
    put(rules, log, record::make(who, what, rule, when, detail("request", "data", data))?)
}

fn answer(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str, kind: &str, what: &str) -> Result<Vec<Link>, String> {
    let state = state_of(rules, log)?;
    let q = state.get(id).ok_or("gate: no such request")?;
    put(rules, log, record::make(who, what, &q.rule, when, detail(kind, "ref", Value::Str(id.to_string())))?)
}

pub fn approve(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "approval", "approve")
}

/// A denial is final.
pub fn deny(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "denial", "deny")
}

/// Record that the requester carried the action out. Refused unless the request is allowed.
pub fn done(rules: &Rules, log: &[Link], id: &str, when: &str) -> Result<Vec<Link>, String> {
    let state = state_of(rules, log)?;
    let q = state.get(id).ok_or("gate: no such request")?;
    put(rules, log, record::make(&q.who, "done", &q.rule, when, detail("done", "ref", Value::Str(id.to_string())))?)
}

pub fn status(rules: &Rules, log: &[Link], id: &str) -> Result<Status, String> {
    Ok(state_of(rules, log)?.get(id).map(|q| q.status).unwrap_or(Status::Unknown))
}

#[cfg(test)]
mod tests {
    use super::*;
    use uncode_level1::chain;

    const BOT: &str = "agent:support-1";
    const T2: &str = "2026-11-22T10:02:00Z";
    const T6: &str = "2026-11-22T10:06:00Z";
    const OVER: &str = "refunds-over-50";

    fn rules() -> Rules {
        Rules::from([
            (OVER.to_string(), Rule { approval: true, approvers: vec!["person:ana".into(), "person:ben".into()] }),
            ("refunds-under-50".to_string(), Rule::default()),
            ("delete-account".to_string(), Rule { approval: true, approvers: vec![] }),
        ])
    }
    fn amount(x: f64) -> Value {
        Value::Object(BTreeMap::from([("amount".to_string(), Value::Number(x))]))
    }
    /// The five steps: logs after each, then the two request ids.
    fn story() -> (Vec<Vec<Link>>, String, String) {
        let r = rules();
        let a1 = request(&r, &[], BOT, "refund order 1042", "refunds-under-50", "2026-11-22T10:00:00Z", amount(12.5)).unwrap();
        let small = chain::head(&a1);
        let a2 = done(&r, &a1, &small, "2026-11-22T10:00:01Z").unwrap();
        let a3 = request(&r, &a2, BOT, "refund order 1043", OVER, "2026-11-22T10:01:00Z", amount(80.0)).unwrap();
        let big = chain::head(&a3);
        let a4 = approve(&r, &a3, "person:ana", &big, "2026-11-22T10:05:00Z").unwrap();
        let a5 = done(&r, &a4, &big, "2026-11-22T10:05:01Z").unwrap();
        (vec![vec![], a1, a2, a3, a4, a5], small, big)
    }
    fn why(x: Result<Vec<Link>, String>) -> String {
        x.err().unwrap_or_else(|| "accepted".into())
    }
    fn slip(log: &[Link], who: &str, what: &str, rule: &str, when: &str, d: Value) -> Vec<Link> {
        record::add(log, &record::make(who, what, rule, when, d).unwrap()).unwrap()
    }
    fn found(at: usize, reason: &'static str) -> Check {
        Check { ok: false, at: Some(at), reason }
    }

    #[test]
    fn shared_vectors() {
        let (a, _, big) = story();
        assert_eq!(chain::head(&a[5]), "4e139733498607a455f33d558511f1a1ba323b8a644c81357a4c01a017d3864f");
        assert_eq!(big, "38e7b62611f954362340a647867974ff795a649109b0a707194483be7ac10898");
    }

    #[test]
    fn statuses_and_audit() {
        let (a, small, big) = story();
        let r = rules();
        assert!(audit(&r, &a[5]).ok && audit(&r, &[]).ok);
        assert_eq!(status(&r, &a[1], &small), Ok(Status::Allowed));
        assert_eq!(status(&r, &a[2], &small), Ok(Status::Done));
        assert_eq!(status(&r, &a[3], &big), Ok(Status::Waiting));
        assert_eq!(status(&r, &a[4], &big), Ok(Status::Allowed));
        assert_eq!(status(&r, &a[5], &big), Ok(Status::Done));
        assert_eq!(status(&r, &a[3], "nope"), Ok(Status::Unknown));
    }

    #[test]
    fn refusals() {
        let (a, small, big) = story();
        let r = rules();
        let denied = deny(&r, &a[3], "person:ben", &big, T2).unwrap();
        let del = request(&r, &[], BOT, "delete account 7", "delete-account", "2026-11-22T10:00:00Z", Value::Nothing).unwrap();
        let del_id = chain::head(&del);
        assert_eq!(why(done(&r, &a[3], &big, T2)), "gate: not allowed");
        assert_eq!(why(approve(&r, &a[3], BOT, &big, T2)), "gate: self approval");
        assert_eq!(why(approve(&r, &a[3], "person:eve", &big, T2)), "gate: not an approver");
        assert_eq!(why(approve(&r, &del, BOT, &del_id, T2)), "gate: self approval");
        assert_eq!(why(approve(&r, &del, "person:eve", &del_id, T2)), "accepted");
        assert_eq!(status(&r, &denied, &big), Ok(Status::Denied));
        assert_eq!(why(done(&r, &denied, &big, T6)), "gate: not allowed");
        assert_eq!(why(approve(&r, &denied, "person:ana", &big, T6)), "gate: already decided");
        assert_eq!(why(done(&r, &a[5], &big, T6)), "gate: not allowed");
        assert_eq!(why(done(&r, &a[2], &small, T6)), "gate: not allowed");
        assert_eq!(why(approve(&r, &a[4], "person:ben", &big, T6)), "gate: already decided");
        assert_eq!(why(request(&r, &[], BOT, "x", "made-up-rule", T2, Value::Nothing)), "gate: unknown rule");
        assert_eq!(why(approve(&r, &a[3], "person:ana", &format!("{small}x"), T2)), "gate: no such request");
        assert_eq!(why(approve(&r, &a[1], "person:ana", &small, "2026-11-22T10:00:01Z")), "gate: no approval needed");
        assert_eq!(why(approve(&r, &a[3], "person:ana", &big, "2026-11-22T09:00:00Z")), "record: time goes backwards");
    }

    #[test]
    fn audit_finds_what_went_around_the_gate() {
        let (a, _, big) = story();
        let r = rules();
        let id = || Value::Str(big.clone());
        assert_eq!(audit(&r, &slip(&a[3], BOT, "done", OVER, T2, detail("done", "ref", id()))), found(3, "not allowed"));
        assert_eq!(audit(&r, &slip(&a[3], BOT, "approve", OVER, T2, detail("approval", "ref", id()))), found(3, "self approval"));
        assert_eq!(audit(&r, &slip(&a[4], "person:eve", "done", OVER, T6, detail("done", "ref", id()))), found(4, "wrong actor"));
        assert_eq!(audit(&r, &slip(&a[5], BOT, "note", "none", T6, Value::Nothing)), found(5, "not a gate record"));
        assert_eq!(audit(&r, &slip(&a[5], BOT, "done", OVER, T6, detail("done", "ref", Value::Number(7.0)))), found(5, "no such request"));
        let mut forged = a[5].clone();
        let mut ben = Record::from_value(&forged[3].entry).unwrap();
        ben.who = "person:ben".into();
        forged[3].entry = ben.value();
        assert_eq!(audit(&r, &forged), found(3, "broken link"));
        let mut strict = rules();
        strict.insert(OVER.into(), Rule { approval: true, approvers: vec!["person:ben".into()] });
        assert_eq!(audit(&strict, &a[5]), found(3, "not an approver"));
    }

    #[test]
    fn bad_log_and_purity() {
        let (a, _, big) = story();
        let r = rules();
        let bad = chain::append(&a[5], Value::Str("free text".into())).unwrap();
        assert_eq!(why(request(&r, &bad, BOT, "x", "refunds-under-50", "2026-11-22T10:07:00Z", Value::Nothing)), "gate: the log does not check out");
        assert!(status(&r, &bad, &big).is_err());
        let before = chain::head(&a[3]);
        approve(&r, &a[3], "person:ana", &big, "2026-11-22T10:05:00Z").unwrap();
        assert!(a[3].len() == 3 && chain::head(&a[3]) == before && status(&r, &a[3], &big) == Ok(Status::Waiting));
    }
}
