//! gate: an action runs only when its rule allows it. A rule may demand an approval from someone
//! other than the requester. Every request, approval, denial and completion is a level 2 record
//! (specs/level-3/gate/SPEC.md).

use std::collections::BTreeMap;
use uncode_level0::is_type::Value;
use uncode_level1::chain::Link;
use uncode_level1::signature;
use uncode_level2::record::{self, Check, Record};

/// Whether an action needs an approval and who may give it.
/// An empty `approvers` list means anyone other than the requester.
#[derive(Debug, Clone, Default)]
pub struct Rule {
    pub approval: bool,
    pub approvers: Vec<String>,
    /// who -> public key; when not empty, every approval or denial must be signed by a listed approver.
    pub keys: BTreeMap<String, String>,
    /// How many different people must approve; 0 and 1 both mean one.
    pub needs: usize,
}

impl Rule {
    fn count(&self) -> usize {
        self.needs.max(1)
    }
}

/// What an approver signs: the decision ("approval" or "denial"), the request it answers, who they are, and when.
pub fn approval_message(kind: &str, id: &str, who: &str, when: &str) -> Value {
    Value::List(["uncode-gate", kind, id, who, when].iter().map(|x| Value::Str(x.to_string())).collect())
}

pub type Rules = BTreeMap<String, Rule>;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status {
    Allowed,
    Waiting,
    Denied,
    Started,
    Done,
    Failed,
    Unknown,
}

struct Req {
    who: String,
    rule: String,
    status: Status,
    approved: Vec<String>,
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
        let usable: std::collections::BTreeSet<&String> = rule.approvers.iter().filter(|a| **a != r.who).collect();
        if rule.approval && !rule.approvers.is_empty() && rule.count() > usable.len() {
            return "rule asks for more approvers than it lists";
        }
        state.insert(seal.to_string(), Req { who: r.who.clone(), rule: r.rule.clone(), status, approved: Vec::new() });
        return "";
    }
    if !matches!(kind, "approval" | "denial" | "start" | "done" | "failure") {
        return "not a gate record";
    }
    let Some(Value::Str(id)) = d.get("ref") else { return "no such request" };
    let Some(q) = state.get_mut(id) else { return "no such request" };
    if matches!(kind, "start" | "done" | "failure") {
        let (ready, next) = match kind {
            "start" => (q.status == Status::Allowed, Status::Started),
            "done" => (matches!(q.status, Status::Allowed | Status::Started), Status::Done),
            _ => (q.status == Status::Started, Status::Failed),
        };
        if !ready {
            return if kind == "failure" { "not started" } else { "not allowed" };
        }
        if r.who != q.who {
            return "wrong actor";
        }
        q.status = next;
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
    if !rule.keys.is_empty() {
        let Some(key) = rule.keys.get(&r.who) else { return "no key for approver" };
        let sig = if let Some(Value::Str(s)) = d.get("sig") { s.as_str() } else { "" };
        if !signature::verify(&approval_message(kind, id, &r.who, &r.when), sig, key) {
            return "bad signature";
        }
    }
    if kind == "denial" {
        q.status = Status::Denied;
        return "";
    }
    if q.approved.contains(&r.who) {
        return "already approved by this person";
    }
    q.approved.push(r.who.clone());
    if q.approved.len() >= rule.count() {
        q.status = Status::Allowed;
    }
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

fn answer(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str, kind: &str, what: &str, sig: Option<&str>) -> Result<Vec<Link>, String> {
    let state = state_of(rules, log)?;
    let q = state.get(id).ok_or("gate: no such request")?;
    let mut d = detail(kind, "ref", Value::Str(id.to_string()));
    if let (Value::Object(m), Some(sig)) = (&mut d, sig) {
        m.insert("sig".to_string(), Value::Str(sig.to_string()));
    }
    put(rules, log, record::make(who, what, &q.rule, when, d)?)
}

pub fn approve(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "approval", "approve", None)
}

/// A denial is final.
pub fn deny(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "denial", "deny", None)
}

/// For a rule that lists keys: sig is the approver's signature of approval_message("approval", id, who, when).
pub fn approve_signed(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str, sig: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "approval", "approve", Some(sig))
}

pub fn deny_signed(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str, sig: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "denial", "deny", Some(sig))
}

fn own(rules: &Rules, log: &[Link], id: &str, when: &str, kind: &str, what: &str, extra: Option<(&str, Value)>) -> Result<Vec<Link>, String> {
    let state = state_of(rules, log)?;
    let q = state.get(id).ok_or("gate: no such request")?;
    let mut d = detail(kind, "ref", Value::Str(id.to_string()));
    if let (Value::Object(m), Some((key, value))) = (&mut d, extra) {
        m.insert(key.to_string(), value);
    }
    put(rules, log, record::make(&q.who, what, &q.rule, when, d)?)
}

/// Record that the requester is about to act on the outside world. Refused unless the request is
/// allowed, and refused a second time: an action starts at most once.
pub fn start(rules: &Rules, log: &[Link], id: &str, when: &str) -> Result<Vec<Link>, String> {
    own(rules, log, id, when, "start", "start", None)
}

/// Record that the requester carried the action out. Refused unless the request is allowed or started.
pub fn done(rules: &Rules, log: &[Link], id: &str, when: &str) -> Result<Vec<Link>, String> {
    own(rules, log, id, when, "done", "done", None)
}

/// As `done`, with what came back from the action.
pub fn done_with(rules: &Rules, log: &[Link], id: &str, when: &str, result: Value) -> Result<Vec<Link>, String> {
    own(rules, log, id, when, "done", "done", Some(("result", result)))
}

/// Record that a started action did not complete, or that its outcome is unknown. Final.
pub fn fail(rules: &Rules, log: &[Link], id: &str, when: &str, reason: &str) -> Result<Vec<Link>, String> {
    own(rules, log, id, when, "failure", "fail", Some(("reason", Value::Str(reason.to_string()))))
}

/// Who has approved the request so far, in order.
pub fn approvals(rules: &Rules, log: &[Link], id: &str) -> Result<Vec<String>, String> {
    Ok(state_of(rules, log)?.get(id).map(|q| q.approved.clone()).unwrap_or_default())
}

impl Status {
    pub fn name(self) -> &'static str {
        match self {
            Status::Allowed => "allowed",
            Status::Waiting => "waiting",
            Status::Denied => "denied",
            Status::Started => "started",
            Status::Done => "done",
            Status::Failed => "failed",
            Status::Unknown => "unknown",
        }
    }
}

/// One request with where it stands and who has approved it.
#[derive(Debug, Clone)]
pub struct RequestInfo {
    pub id: String,
    pub who: String,
    pub what: String,
    pub rule: String,
    pub when: String,
    pub data: Value,
    pub status: Status,
    pub approvals: Vec<String>,
}

impl RequestInfo {
    /// The request as plain data.
    pub fn value(&self) -> Value {
        let s = |x: &str| Value::Str(x.to_string());
        Value::Object(BTreeMap::from([
            ("id".to_string(), s(&self.id)),
            ("who".to_string(), s(&self.who)),
            ("what".to_string(), s(&self.what)),
            ("rule".to_string(), s(&self.rule)),
            ("when".to_string(), s(&self.when)),
            ("data".to_string(), self.data.clone()),
            ("status".to_string(), s(self.status.name())),
            ("approvals".to_string(), Value::List(self.approvals.iter().map(|a| s(a)).collect())),
        ]))
    }
}

/// Every request in the log, oldest first.
pub fn requests(rules: &Rules, log: &[Link]) -> Result<Vec<RequestInfo>, String> {
    let state = state_of(rules, log)?;
    let mut out = Vec::new();
    for link in log {
        let Some(r) = Record::from_value(&link.entry) else { continue };
        let Value::Object(d) = &r.detail else { continue };
        if !matches!(d.get("kind"), Some(Value::Str(k)) if k == "request") {
            continue;
        }
        if let Some(q) = state.get(&link.seal) {
            out.push(RequestInfo { id: link.seal.clone(), who: r.who.clone(), what: r.what.clone(), rule: r.rule.clone(), when: r.when.clone(),
                data: d.get("data").cloned().unwrap_or(Value::Nothing), status: q.status, approvals: q.approved.clone() });
        }
    }
    Ok(out)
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
            (OVER.to_string(), Rule { approval: true, approvers: vec!["person:ana".into(), "person:ben".into()], ..Rule::default() }),
            ("refunds-under-50".to_string(), Rule::default()),
            ("delete-account".to_string(), Rule { approval: true, ..Rule::default() }),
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
        strict.insert(OVER.into(), Rule { approval: true, approvers: vec!["person:ben".into()], ..Rule::default() });
        assert_eq!(audit(&strict, &a[5]), found(3, "not an approver"));
    }

    // Signed approvals. The key pair is the public test key of RFC 8032, test 1, not a secret.
    #[test]
    fn signed_approvals() {
        const SK: &str = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60";
        const PK: &str = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a";
        const T5: &str = "2026-11-22T10:05:00Z";
        let rule = |approvers: &[&str], key: &str| Rule {
            approval: true,
            approvers: approvers.iter().map(|x| x.to_string()).collect(),
            keys: BTreeMap::from([("person:ana".to_string(), key.to_string())]),
            needs: 1,
        };
        let signed = Rules::from([("wire-transfer".to_string(), rule(&["person:ana", "person:ben"], PK))]);
        let w1 = request(&signed, &[], "agent:pay-1", "wire 9000 to ACME", "wire-transfer", "2026-11-22T10:00:00Z", amount(9000.0)).unwrap();
        let wire = chain::head(&w1);
        let yes = signature::sign(&approval_message("approval", &wire, "person:ana", T5), SK).unwrap();
        let no = signature::sign(&approval_message("denial", &wire, "person:ana", T5), SK).unwrap();
        let w2 = approve_signed(&signed, &w1, "person:ana", &wire, T5, &yes).unwrap();
        let w3 = done(&signed, &w2, &wire, "2026-11-22T10:05:01Z").unwrap();
        assert_eq!(wire, "6f21277d2e49547860a93afb92c53e1643a8c980620893855db4f2e28381a059");
        assert_eq!(yes, "a6836100ff1a95f867dda3c40023fb2415d1d7926c1201444394b23d51fe55b6a9259d6a77af7a227536110ff4243891089a3eeb1f60e0c0bf0647d5be2e130c");
        assert_eq!(no, "5cc91a699c5a08cd6b4e1d65a367ad5034ac9e76915b1db6862eb975c2b605be895845344e368a006187f2a9273baf346126adaec893ee75bd77986c712c8807");
        assert_eq!(chain::head(&w3), "cc8baa5187f197c76e4027343830fb1250d3c7c5c203d9c7f24a539bc6dc7e38");
        assert!(status(&signed, &w2, &wire) == Ok(Status::Allowed) && audit(&signed, &w3).ok);
        assert_eq!(why(approve(&signed, &w1, "person:ana", &wire, T5)), "gate: bad signature");
        assert_eq!(why(approve_signed(&signed, &w1, "person:ana", &wire, T5, &no)), "gate: bad signature");
        assert_eq!(why(deny_signed(&signed, &w1, "person:ana", &wire, T5, &no)), "accepted");
        assert_eq!(why(approve_signed(&signed, &w1, "person:ana", &wire, "2026-11-22T10:05:01Z", &yes)), "gate: bad signature");
        assert_eq!(why(approve_signed(&signed, &w1, "person:ben", &wire, T5, &yes)), "gate: no key for approver");
        let other = request(&signed, &w3, "agent:pay-1", "wire 9000 to ACME", "wire-transfer", "2026-11-22T11:00:00Z", amount(9000.0)).unwrap();
        assert_eq!(why(approve_signed(&signed, &other, "person:ana", &chain::head(&other), "2026-11-22T11:05:00Z", &yes)), "gate: bad signature");
        let swapped = Rules::from([("wire-transfer".to_string(), rule(&["person:ana"], "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c"))]);
        assert_eq!(audit(&swapped, &w3), found(1, "bad signature"));
        let unsigned = slip(&w1, "person:ana", "approve", "wire-transfer", T5, detail("approval", "ref", Value::Str(wire.clone())));
        assert_eq!(audit(&signed, &unsigned), found(1, "bad signature"));
    }

    #[test]
    fn effects() {
        let fx = Rules::from([
            ("send-email".to_string(), Rule::default()),
            ("wire".to_string(), Rule { approval: true, approvers: vec!["person:ana".into()], ..Rule::default() }),
        ]);
        let to = Value::Object(BTreeMap::from([("to".to_string(), Value::Str("c7".into()))]));
        let result = Value::Object(BTreeMap::from([("sent".to_string(), Value::Bool(true)), ("id".to_string(), Value::Str("m-1".into()))]));
        let e1 = request(&fx, &[], "agent:mail-1", "email customer 7", "send-email", "2026-11-22T10:00:00Z", to).unwrap();
        let mail = chain::head(&e1);
        let e2 = start(&fx, &e1, &mail, "2026-11-22T10:00:01Z").unwrap();
        let e3 = done_with(&fx, &e2, &mail, "2026-11-22T10:00:02Z", result).unwrap();
        let f3 = fail(&fx, &e2, &mail, "2026-11-22T10:00:05Z", "timed out: outcome unknown").unwrap();
        assert_eq!(mail, "84c77e46d73d3e4c19589d381b0cbff6ba90b90fb5185093cd8305841cbbd54b");
        assert_eq!(chain::head(&e3), "4322ac71ed0cea19a113611a1c326d600fc8b9be3c2fc014e7a1a888c65f0bab");
        assert_eq!(chain::head(&f3), "3c8716298cca775530210772a78ee1feb32c5a2416c9341c51afcb1349b8d4a7");
        for (log, want) in [(&e1, Status::Allowed), (&e2, Status::Started), (&e3, Status::Done), (&f3, Status::Failed)] {
            assert_eq!(status(&fx, log, &mail), Ok(want));
            assert!(audit(&fx, log).ok);
        }
        for log in [&e2, &e3, &f3] {
            assert_eq!(why(start(&fx, log, &mail, "2026-11-22T10:00:06Z")), "gate: not allowed");
        }
        assert_eq!(why(done(&fx, &f3, &mail, "2026-11-22T10:00:06Z")), "gate: not allowed");
        assert_eq!(why(fail(&fx, &f3, &mail, "2026-11-22T10:00:06Z", "again")), "gate: not started");
        assert_eq!(why(fail(&fx, &e1, &mail, "2026-11-22T10:00:01Z", "x")), "gate: not started");
        let w = request(&fx, &[], "agent:pay-1", "wire 1", "wire", "2026-11-22T10:00:00Z", Value::Nothing).unwrap();
        assert_eq!(why(start(&fx, &w, &chain::head(&w), "2026-11-22T10:00:01Z")), "gate: not allowed");
        let again = slip(&e3, "agent:mail-1", "start", "send-email", "2026-11-22T10:00:03Z", detail("start", "ref", Value::Str(mail.clone())));
        assert_eq!(audit(&fx, &again), found(3, "not allowed"));
    }

    #[test]
    fn listing_requests() {
        let rq = Rules::from([
            ("wire-over-10000".to_string(), Rule { approval: true, approvers: vec!["person:ana".into(), "person:ben".into(), "person:cho".into()], needs: 2, ..Rule::default() }),
            ("lookups".to_string(), Rule::default()),
        ]);
        let q1 = request(&rq, &[], "agent:pay-1", "wire 25000 to ACME", "wire-over-10000", "2026-11-22T10:00:00Z", amount(25000.0)).unwrap();
        let q2 = approve(&rq, &q1, "person:ana", &chain::head(&q1), "2026-11-22T10:05:00Z").unwrap();
        let q3 = request(&rq, &q2, "agent:pay-1", "look up INV-7", "lookups", "2026-11-22T10:05:30Z", Value::Nothing).unwrap();
        let q4 = start(&rq, &q3, &chain::head(&q3), "2026-11-22T10:05:31Z").unwrap();
        let rs = requests(&rq, &q4).unwrap();
        assert_eq!(rs.len(), 2);
        assert!(rs[0].status == Status::Waiting && rs[0].approvals == vec!["person:ana"] && rs[1].status == Status::Started && rs[1].id == chain::head(&q3));
        let plain = Value::List(rs.iter().map(|q| q.value()).collect());
        assert_eq!(uncode_level0::hash::hash(&plain).unwrap(), "c44ac42a2b9483329bfa8a789b3c05fb14e5bc059d057317316e980b2cd14294");
        assert!(requests(&rq, &[]).unwrap().is_empty());
    }

    #[test]
    fn two_approvers() {
        let rule = |list: &[&str], needs: usize| Rule { approval: true, approvers: list.iter().map(|x| x.to_string()).collect(), needs, ..Rule::default() };
        let two = Rules::from([("wire-over-10000".to_string(), rule(&["person:ana", "person:ben", "person:cho"], 2))]);
        let x1 = request(&two, &[], "agent:pay-1", "wire 25000 to ACME", "wire-over-10000", "2026-11-22T10:00:00Z", amount(25000.0)).unwrap();
        let id = chain::head(&x1);
        let x2 = approve(&two, &x1, "person:ana", &id, "2026-11-22T10:05:00Z").unwrap();
        let x3 = approve(&two, &x2, "person:ben", &id, "2026-11-22T10:06:00Z").unwrap();
        let x4 = done(&two, &x3, &id, "2026-11-22T10:06:01Z").unwrap();
        assert_eq!(id, "364223e09513d6fdb68c5c23dfcff1db35308b5eac3960a3c9edad01985bac3d");
        assert_eq!(chain::head(&x4), "b1c5ea8b3ec321a90c946c468ff7d2197a20c053a6166fc86454b4f926b03f1a");
        assert_eq!(status(&two, &x2, &id), Ok(Status::Waiting));
        assert_eq!(approvals(&two, &x2, &id).unwrap(), vec!["person:ana"]);
        assert_eq!(status(&two, &x3, &id), Ok(Status::Allowed));
        assert_eq!(approvals(&two, &x3, &id).unwrap(), vec!["person:ana", "person:ben"]);
        assert!(audit(&two, &x4).ok);
        assert_eq!(why(done(&two, &x2, &id, "2026-11-22T10:06:00Z")), "gate: not allowed");
        assert_eq!(why(approve(&two, &x2, "person:ana", &id, "2026-11-22T10:06:00Z")), "gate: already approved by this person");
        assert_eq!(why(approve(&two, &x3, "person:cho", &id, "2026-11-22T10:07:00Z")), "gate: already decided");
        let denied = deny(&two, &x2, "person:cho", &id, "2026-11-22T10:06:00Z").unwrap();
        assert_eq!(status(&two, &denied, &id), Ok(Status::Denied));
        assert_eq!(why(approve(&two, &denied, "person:ben", &id, "2026-11-22T10:07:00Z")), "gate: already decided");
        let impossible = Rules::from([("x".to_string(), rule(&["person:ana", "agent:pay-1"], 2))]);
        assert_eq!(why(request(&impossible, &[], "agent:pay-1", "w", "x", "2026-11-22T10:00:00Z", Value::Nothing)), "gate: rule asks for more approvers than it lists");
        let three = Rules::from([("wire-over-10000".to_string(), rule(&["person:ana", "person:ben", "person:cho"], 3))]);
        assert_eq!(audit(&three, &x4), found(3, "not allowed"));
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
