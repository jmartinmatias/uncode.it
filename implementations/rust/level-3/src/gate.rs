//! gate: an action runs only when its rule allows it. A rule may demand an approval from someone
//! other than the requester. Every request, approval, denial and completion is a level 2 record
//! (specs/level-3/gate/SPEC.md).

use std::collections::BTreeMap;
use uncode_level0::hash::hash;
use uncode_level0::is_type::Value;
use uncode_level1::chain::{self, Link};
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
    /// True when someone other than the requester must record a passing check first.
    pub check: bool,
    /// Who may check; empty means anyone else.
    pub checkers: Vec<String>,
    /// who -> public key (13 Dec 2026). When not empty: only the people listed may ask under the
    /// rule, every request is signed by its asker for its place in the log (the seal of the record
    /// before it), and whoever holds the asker's key may not approve, deny or check that request
    /// under any name the rule lists a key for. Empty is the same as none.
    pub askers: BTreeMap<String, String>,
    /// True (24 Dec 2026): every request under the rule carries the stamp of the rule, and is
    /// refused when that is not the stamp of the rule it is judged by. A request that carries a
    /// stamp is held to it under any rule.
    pub stamped: bool,
    /// The name of the one log the rule is for (25 Dec 2026); only with `stamped`. It is part of
    /// the stamp, so a request asked in one log is refused under rules that name another. Rules
    /// that name two logs are refused together. None: the rule names no log.
    pub log: Option<String>,
}

/// What a checker signs: the request, who they are, when, whether it passed, and what they saw.
pub fn check_message(id: &str, who: &str, when: &str, passed: bool, evidence: &Value) -> Value {
    let s = |x: &str| Value::Str(x.to_string());
    Value::List(vec![s("uncode-gate"), s("check"), s(id), s(who), s(when), Value::Bool(passed), evidence.clone()])
}

/// What an asker signs: the place in the log the request is asked at (`after`: the seal of the
/// record before it, or the chain's genesis value for the first record), who they are, what they
/// ask, under which rule, when, and the data of the request. A signature made for one place is
/// good at no other, so a signed request copied to another place is refused. The first place of
/// every log is the same (64 zeros): what tells two logs apart is `log` in the rule.
pub fn request_message(after: &str, who: &str, what: &str, rule: &str, when: &str, data: &Value) -> Value {
    let s = |x: &str| Value::Str(x.to_string());
    Value::List(vec![s("uncode-gate"), s("request"), s(after), s(who), s(what), s(rule), s(when), data.clone()])
}

/// The same for a request that carries the stamp of its rule: the asker signs the stamp too.
#[allow(clippy::too_many_arguments)] // the gate's own arguments, as the spec names them
pub fn request_message_stamped(after: &str, who: &str, what: &str, rule: &str, when: &str, data: &Value, stamp: &Value) -> Value {
    match request_message(after, who, what, rule, when, data) {
        Value::List(mut parts) => {
            parts.push(stamp.clone());
            Value::List(parts)
        }
        other => other,
    }
}

/// The largest whole number every language reads back as it was written.
const MAX_COUNT: u64 = (1 << 53) - 1;

/// The stamp of a rule: the level 0 hash of what the gate reads of it, each part in one form (a
/// list as it is written, a table by its names, `needs` as the count it means).
pub fn rule_stamp(rule: &Rule) -> String {
    let s = |x: &str| Value::Str(x.to_string());
    let listed = |xs: &[String]| Value::List(xs.iter().map(|x| s(x)).collect());
    let table = |t: &BTreeMap<String, String>| Value::Object(t.iter().map(|(k, v)| (k.clone(), s(v))).collect());
    let mut parts = BTreeMap::from([
        ("approval".to_string(), Value::Bool(rule.approval)),
        ("approvers".to_string(), listed(&rule.approvers)),
        ("askers".to_string(), table(&rule.askers)),
        ("check".to_string(), Value::Bool(rule.check)),
        ("checkers".to_string(), listed(&rule.checkers)),
        ("keys".to_string(), table(&rule.keys)),
        ("needs".to_string(), Value::Number(rule.count() as f64)),
        ("stamped".to_string(), Value::Bool(rule.stamped)),
    ]);
    if let Some(name) = rule.log_name() {
        parts.insert("log".to_string(), s(name)); // left out when the rule names none: the stamp is then what it was
    }
    // texts, truths and a small whole number always have a hash
    hash(&Value::List(vec![s("uncode-gate"), s("rule"), Value::Object(parts)])).unwrap_or_default()
}

/// The stamp a request under this rule must carry, or None when the rule asks for none.
pub fn stamp_for(rules: &Rules, rule: &str) -> Option<String> {
    rules.get(rule).filter(|r| r.stamped && r.well_formed()).map(rule_stamp)
}

impl Rule {
    /// The log the rule names. Only a text that is not empty is a name, and not one that holds
    /// U+FFFD: that is how the other languages read what is not valid text, so two such names could
    /// have one stamp.
    fn log_name(&self) -> Option<&str> {
        self.log.as_deref().filter(|name| !name.is_empty() && !name.contains('\u{FFFD}'))
    }

    /// A log is a name, on a stamped rule: a name no stamp covers would promise what it does not
    /// give. The other fields are typed and cannot be ill formed.
    fn well_formed(&self) -> bool {
        // (24 Dec 2026) A count above the largest whole number every language reads back as written
        // is refused: the stamp of such a rule differed between the languages.
        self.needs as u64 <= MAX_COUNT && (self.log.is_none() || (self.stamped && self.log_name().is_some()))
    }

    fn count(&self) -> usize {
        self.needs.max(1)
    }

    /// Whether `who`, deciding on a request, holds the key its asker asked with: the key listed
    /// for `who` under `keys` is the key listed for the asker under `askers`, whatever the names.
    fn own_key(&self, who: &str, asker: Option<&str>) -> bool {
        match (self.keys.get(who), asker.and_then(|a| self.askers.get(a))) {
            (Some(mine), Some(theirs)) => mine == theirs,
            _ => false,
        }
    }

    /// Whether the key listed for `who` is the key of someone who has approved already: two names
    /// with one key are one party, and count once (25 Dec 2026).
    fn key_used(&self, who: &str, approved: &[String]) -> bool {
        self.keys.get(who).is_some_and(|mine| approved.iter().any(|a| self.keys.get(a) == Some(mine)))
    }
}

/// What an approver signs: the decision ("approval" or "denial"), the request it answers, who they are, and when.
pub fn approval_message(kind: &str, id: &str, who: &str, when: &str) -> Value {
    Value::List(["uncode-gate", kind, id, who, when].iter().map(|x| Value::Str(x.to_string())).collect())
}

/// What an approver signs for an approval that has an end (27 Dec 2026): until is the last time it is good.
pub fn approval_message_until(kind: &str, id: &str, who: &str, when: &str, until: &str) -> Value {
    Value::List(["uncode-gate", kind, id, who, when, until].iter().map(|x| Value::Str(x.to_string())).collect())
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
    /// None for a request that finished in an older file: a carry record does not say who asked.
    who: Option<String>,
    rule: String,
    status: Status,
    approved: Vec<String>,
    checked: Option<bool>,
    /// The end of each approval, or None, in the order of `approved` (27 Dec 2026).
    until: Vec<Option<String>>,
}

/// Take out the approvals whose end is before `when` (27 Dec 2026). An allowed request that then has
/// too few waits again, and whoever approved it may approve it again. What has started stays.
fn lapse(rules: &Rules, q: &mut Req, when: &str) {
    let over = |end: &Option<String>| end.as_deref().is_some_and(|end| end < when);
    if !matches!(q.status, Status::Waiting | Status::Allowed) || !q.until.iter().any(over) {
        return;
    }
    let given = std::mem::take(&mut q.approved).into_iter().zip(std::mem::take(&mut q.until));
    (q.approved, q.until) = given.filter(|(_, end)| !over(end)).unzip();
    if q.approved.len() < rules.get(&q.rule).map_or(1, Rule::count) {
        q.status = Status::Waiting;
    }
}

type State = BTreeMap<String, Req>;

fn detail(kind: &str, key: &str, value: Value) -> Value {
    Value::Object(BTreeMap::from([("kind".to_string(), Value::Str(kind.to_string())), (key.to_string(), value)]))
}

/// Apply one record to the state. Returns the reason it is refused, or "" when accepted.
/// `after` is the seal of the record before this one: the place a signed request is signed for.
fn step(rules: &Rules, state: &mut State, r: &Record, seal: &str, after: &str) -> &'static str {
    let empty = BTreeMap::new();
    let d = if let Value::Object(m) = &r.detail { m } else { &empty };
    let kind = if let Some(Value::Str(k)) = d.get("kind") { k.as_str() } else { "" };
    if kind == "request" {
        let Some(rule) = rules.get(&r.rule) else { return "unknown rule" };
        if !rule.well_formed() {
            return "rule is not well formed";
        }
        let status = if rule.approval || rule.check { Status::Waiting } else { Status::Allowed };
        let usable: std::collections::BTreeSet<&String> = rule.approvers.iter().filter(|a| **a != r.who).collect();
        if rule.approval && !rule.approvers.is_empty() && rule.count() > usable.len() {
            return "rule asks for more approvers than it lists";
        }
        if rule.log.is_some() && rules.values().any(|other| other.log_name().is_some() && other.log != rule.log) {
            return "rules name more than one log";
        }
        let stamp = d.get("stamp").filter(|s| !matches!(s, Value::Nothing));
        match stamp {
            None if rule.stamped => return "no rule stamp",
            Some(Value::Str(s)) if *s == rule_stamp(rule) => {}
            Some(_) => return "rule does not match its stamp",
            None => {}
        }
        if !rule.askers.is_empty() {
            let Some(key) = rule.askers.get(&r.who) else { return "no key for asker" };
            let sig = if let Some(Value::Str(s)) = d.get("sig") { s.as_str() } else { "" };
            let data = d.get("data").cloned().unwrap_or(Value::Nothing);
            let message = match stamp {
                Some(stamp) => request_message_stamped(after, &r.who, &r.what, &r.rule, &r.when, &data, stamp),
                None => request_message(after, &r.who, &r.what, &r.rule, &r.when, &data),
            };
            if !signature::verify(&message, sig, key) {
                return "bad signature";
            }
        }
        state.insert(seal.to_string(), Req { who: Some(r.who.clone()), rule: r.rule.clone(), status, approved: Vec::new(), checked: None, until: Vec::new() });
        return "";
    }
    if !matches!(kind, "approval" | "denial" | "check" | "start" | "done" | "failure") {
        return "not a gate record";
    }
    let Some(Value::Str(id)) = d.get("ref") else { return "no such request" };
    let Some(q) = state.get_mut(id) else { return "no such request" };
    // (25 Dec 2026) The record's own words say what its detail says: a signed approval could be
    // sealed again as a record that reads "deny" under another rule, and the audit passed it.
    let word = match kind {
        "approval" => "approve",
        "denial" => "deny",
        "failure" => "fail",
        same => same,
    };
    if r.what != word || r.rule != q.rule {
        return "not a gate record";
    }
    lapse(rules, q, &r.when);
    if matches!(kind, "start" | "done" | "failure") {
        let (ready, next) = match kind {
            "start" => (q.status == Status::Allowed, Status::Started),
            "done" => (matches!(q.status, Status::Allowed | Status::Started), Status::Done),
            _ => (q.status == Status::Started, Status::Failed),
        };
        if !ready {
            return if kind == "failure" { "not started" } else { "not allowed" };
        }
        if q.who.as_deref() != Some(r.who.as_str()) {
            return "wrong actor";
        }
        q.status = next;
        return "";
    }
    let rule = rules.get(&q.rule).cloned().unwrap_or_default();
    if kind == "check" {
        if !rule.check {
            return "no check needed";
        }
        if q.status != Status::Waiting {
            return "already decided";
        }
        if q.who.as_deref() == Some(r.who.as_str()) || rule.own_key(&r.who, q.who.as_deref()) {
            return "self check";
        }
        if !rule.checkers.is_empty() && !rule.checkers.contains(&r.who) {
            return "not a checker";
        }
        let Some(Value::Bool(passed)) = d.get("passed") else { return "not a gate record" };
        if !rule.keys.is_empty() {
            let Some(key) = rule.keys.get(&r.who) else { return "no key for checker" };
            let sig = if let Some(Value::Str(s)) = d.get("sig") { s.as_str() } else { "" };
            let evidence = d.get("evidence").cloned().unwrap_or(Value::Nothing);
            if !signature::verify(&check_message(id, &r.who, &r.when, *passed, &evidence), sig, key) {
                return "bad signature";
            }
        }
        q.checked = Some(*passed);
        if *passed && !rule.approval {
            q.status = Status::Allowed;
        }
        return "";
    }
    if !rule.approval {
        return "no approval needed";
    }
    // (27 Dec 2026) a no counts until the action starts
    if q.status != Status::Waiting && !(kind == "denial" && q.status == Status::Allowed) {
        return "already decided";
    }
    if q.who.as_deref() == Some(r.who.as_str()) || rule.own_key(&r.who, q.who.as_deref()) {
        return "self approval";
    }
    if !rule.approvers.is_empty() && !rule.approvers.contains(&r.who) {
        return "not an approver";
    }
    let until = match d.get("until") {
        None | Some(Value::Nothing) => None,
        Some(_) if kind == "denial" => None,
        Some(Value::Str(end)) if record::is_when(end) => Some(end.clone()),
        Some(_) => return "not a gate record",
    };
    if !rule.keys.is_empty() {
        let Some(key) = rule.keys.get(&r.who) else { return "no key for approver" };
        let sig = if let Some(Value::Str(s)) = d.get("sig") { s.as_str() } else { "" };
        let message = match &until {
            Some(end) => approval_message_until(kind, id, &r.who, &r.when, end),
            None => approval_message(kind, id, &r.who, &r.when),
        };
        if !signature::verify(&message, sig, key) {
            return "bad signature";
        }
    }
    if kind == "denial" {
        q.status = Status::Denied;
        return "";
    }
    if rule.check && q.checked != Some(true) {
        return "not checked";
    }
    if q.approved.contains(&r.who) {
        return "already approved by this person";
    }
    if rule.key_used(&r.who, &q.approved) {
        return "already approved with this key";
    }
    q.approved.push(r.who.clone());
    q.until.push(until);
    if q.approved.len() >= rule.count() {
        q.status = Status::Allowed;
    }
    ""
}

// ---- a log in several files (7 Dec 2026; specs/level-4/keeper/SPEC.md, "A log in several files") ----
// A keeper may go on in a new file once its log is long. The first record of the new file is then
// a carry record: what the gate had read from all the files before it. The gate takes its state
// from that record and replays the rest of the file as before. A carry record anywhere else in a
// log is refused like any record that is not the gate's.
//
// (26 Dec 2026) The third form of the carry record names, beside the open requests, those that
// ended in the file before it, in `ended`: rows of { id, who, rule, how } and, where a request has
// them, its `key`, its `machine` and the `slip` it was made of. The second form named every finished
// request of all the files before, in `finished`, so that each file was as long as the history. A log
// with records of the second form is read as before. A request that ended two files back or more is
// one the gate no longer knows from the newest file alone: the file keepers look it up in the carry
// records of the older files (SPEC.md of the keeper, "The third form").
const BAD_CARRY: &str = "carry record is not well formed";

// The second form of the carry record (7 Dec 2026, the same day; SPEC.md, "The keys and the
// machines"). A carry record also holds `keys` and `machines`, which the toolbox and the kept
// machine of level 5 read. The gate reads neither, but it takes a carry record only when both
// have their shape, and it refuses by name the form of that morning, which has neither. In
// Python and Go the file keeper says this when it reads a file; Rust has no file keeper (its
// keeper is the model), so the gate, which is what reads a log here, says the same words.
/// Why a carry record without `keys` and `machines` is refused: the words of the Python keeper.
pub const FIRST_FORM: &str =
    "starts with a carry record of the first form, without \"keys\" and \"machines\": no released keeper wrote that form, and this keeper does not read it";

/// Why `carry_state` cannot go on from a carry record of the third form.
const NOT_ALL: &str = "gate: the carry record this log starts with does not name every finished request";

fn as_id(x: &Value) -> Option<&str> {
    match x {
        Value::Str(s) if s.len() == 64 && s.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)) => Some(s),
        _ => None,
    }
}

fn text(x: Option<&Value>) -> Option<&str> {
    match x {
        Some(Value::Str(s)) if !s.is_empty() => Some(s),
        _ => None,
    }
}

/// The detail of the carry record a log starts with, or None when it starts with none.
pub fn carried(log: &[Link]) -> Option<&BTreeMap<String, Value>> {
    let Value::Object(entry) = &log.first()?.entry else { return None };
    match entry.get("detail") {
        Some(Value::Object(d)) if matches!(d.get("kind"), Some(Value::Str(k)) if k == "carry") => Some(d),
        _ => None,
    }
}

/// Whether this carry record is of the second form, which names every finished request of all the
/// files before it. One of the third form names those that ended in the file before.
pub fn names_all(carry: &BTreeMap<String, Value>) -> bool {
    carry.contains_key("finished")
}

/// One row of `ended`, of a carry record of the third form: the id of the request, its rule and how
/// it ended. None when the row is not of its shape.
fn ended_row(row: &Value) -> Option<(&str, &str, Status)> {
    let Value::Object(m) = row else { return None };
    let known = |k: &str| matches!(k, "id" | "who" | "rule" | "how" | "key" | "machine" | "slip");
    if !m.iter().all(|(k, v)| known(k) && matches!(v, Value::Str(_))) || (m.contains_key("slip") && m.get("slip").and_then(as_id).is_none()) {
        return None;
    }
    let (_, rule, how) = (text(m.get("who"))?, text(m.get("rule"))?, ended_as(text(m.get("how"))?)?);
    Some((as_id(m.get("id")?)?, rule, how))
}

/// How a finished request ended, from its name.
fn ended_as(how: &str) -> Option<Status> {
    match how {
        "denied" => Some(Status::Denied),
        "done" => Some(Status::Done),
        "failed" => Some(Status::Failed),
        _ => None,
    }
}

/// One open request of a carry record: its id and what the gate keeps of it. None when the row
/// is not exactly `{ id, who, what, rule, when, data, status, approvals, checked }` or holds
/// something a request that is open cannot hold.
fn open_row(row: &Value) -> Option<(&str, Req)> {
    let Value::Object(m) = row else { return None };
    if m.len() != 9 + usize::from(m.contains_key("stamp")) + usize::from(m.contains_key("until")) || !m.contains_key("data") {
        return None;
    }
    let id = as_id(m.get("id")?)?;
    let (who, _, rule) = (text(m.get("who"))?, text(m.get("what"))?, text(m.get("rule"))?);
    if !matches!(m.get("when"), Some(Value::Str(w)) if record::is_when(w)) {
        return None;
    }
    let status = match m.get("status") {
        Some(Value::Str(s)) if s == "waiting" => Status::Waiting,
        Some(Value::Str(s)) if s == "allowed" => Status::Allowed,
        Some(Value::Str(s)) if s == "started" => Status::Started,
        _ => return None,
    };
    let Some(Value::List(names)) = m.get("approvals") else { return None };
    let mut approved: Vec<String> = Vec::new();
    for a in names {
        let a = text(Some(a))?;
        if approved.iter().any(|b| b == a) {
            return None;
        }
        approved.push(a.to_string());
    }
    let checked = match m.get("checked") {
        Some(Value::Nothing) => None,
        Some(Value::Bool(b)) => Some(*b),
        _ => return None,
    };
    let mut until = vec![None; approved.len()];
    if let Some(ends) = m.get("until") {
        let Value::List(ends) = ends else { return None };
        if ends.len() != approved.len() || ends.iter().all(|end| matches!(end, Value::Nothing)) {
            return None;
        }
        for (i, end) in ends.iter().enumerate() {
            until[i] = match end {
                Value::Nothing => None,
                Value::Str(end) if record::is_when(end) => Some(end.clone()),
                _ => return None,
            };
        }
    }
    Some((id, Req { who: Some(who.to_string()), rule: rule.to_string(), status, approved, checked, until }))
}

/// A whole number from 1 to `top`. A number of this crate is an f64, so 2 and 2.0 are one value
/// here: the Python and Go keepers also refuse a number written with a fraction part.
fn whole(x: Option<&Value>, top: f64) -> Option<f64> {
    match x {
        Some(Value::Number(n)) if n.fract() == 0.0 && *n >= 1.0 && *n <= top => Some(*n),
        _ => None,
    }
}

/// `keys` of a carry record: `{ who: { key: [[id, file], ...] } }`, no empty part, each file from
/// 1 to the number of the file before (`top`), and the files of one key never go down.
fn keys_ok(keys: Option<&Value>, top: f64) -> bool {
    let Some(Value::Object(keys)) = keys else { return false };
    keys.iter().all(|(who, by)| {
        let Value::Object(by) = by else { return false };
        !who.is_empty() && !by.is_empty() && by.values().all(|ended| {
            let Value::List(pairs) = ended else { return false };
            let mut last = 1.0;
            !pairs.is_empty() && pairs.iter().all(|pair| match pair {
                Value::List(p) if p.len() == 2 && as_id(&p[0]).is_some() => match whole(p.get(1), top) {
                    Some(n) if n >= last => {
                        last = n;
                        true
                    }
                    _ => false,
                },
                _ => false,
            })
        })
    })
}

/// `machines` of a carry record: `{ who: { machine: { last, file, steps } } }`, no empty part: the
/// id of the last step, the file it is in (from 1 to `top`) and how many steps, at least 1.
fn machines_ok(machines: Option<&Value>, top: f64) -> bool {
    let Some(Value::Object(machines)) = machines else { return false };
    machines.iter().all(|(who, by)| {
        let Value::Object(by) = by else { return false };
        !who.is_empty() && !by.is_empty() && by.values().all(|m| {
            let Value::Object(m) = m else { return false };
            m.len() == 3 && m.get("last").and_then(as_id).is_some() && whole(m.get("file"), top).is_some() && whole(m.get("steps"), f64::INFINITY).is_some()
        })
    })
}

/// The stamp a carried row holds, when it holds one.
fn row_stamp(row: &Value) -> Option<&Value> {
    if let Value::Object(m) = row { m.get("stamp") } else { None }
}

/// Take the state from a carry record. Returns the reason it is refused, or "".
/// `open` holds every request that is waiting, allowed or started, in full, oldest first.
/// `ended` holds those that ended in the file before: of a finished request the gate reads only
/// its rule and that it is finished.
/// The second form has `finished` in its place: by rule and by how it ended, the ids of all of them
/// in text order. Its `keys` and `machines` must have their shape; the gate reads nothing from
/// them. A carry record with `finished` and neither of the two is the first form and is refused by
/// that name, before anything else is asked of it, as the Python keeper does when it reads the file.
fn seed(state: &mut State, r: &Record, rules: &Rules) -> &'static str {
    let Value::Object(d) = &r.detail else { return BAD_CARRY };
    if names_all(d) && !d.contains_key("keys") && !d.contains_key("machines") {
        return FIRST_FORM;
    }
    let Some(Value::List(rows)) = d.get("open") else { return BAD_CARRY };
    if (r.who.as_str(), r.what.as_str(), r.rule.as_str()) != ("keeper", "carry", "carry") {
        return BAD_CARRY;
    }
    let Some(top) = whole(d.get("file"), f64::INFINITY) else { return BAD_CARRY };
    let ended: Option<Vec<_>> = match (d.get("finished"), d.get("ended")) {
        (Some(Value::Object(_)), None) if keys_ok(d.get("keys"), top) && machines_ok(d.get("machines"), top) => Some(Vec::new()),
        (None, Some(Value::List(rows))) if !["slips", "keys", "machines"].iter().any(|&k| d.contains_key(k)) => rows.iter().map(ended_row).collect(),
        _ => None,
    };
    let Some(ended) = ended else { return BAD_CARRY };
    for row in rows {
        let Some((id, q)) = open_row(row) else { return BAD_CARRY };
        if state.contains_key(id) {
            return BAD_CARRY;
        }
        // An open request keeps the stamp of its rule across a roll-over (24 Dec 2026), and is
        // held to it as on the day it was asked: the carried request is judged by the same rule.
        let judged = rules.get(&q.rule);
        match row_stamp(row) {
            Some(Value::Nothing) => return BAD_CARRY,
            // (27 Dec 2026) A stamp leaves out a log that is no name, so it can fit a rule that is not well formed.
            Some(Value::Str(s)) if judged.is_some_and(|rule| rule.well_formed() && *s == rule_stamp(rule)) => {}
            Some(_) => return "rule does not match its stamp",
            // A rule that is gone, or is not well formed, refuses the log here as it does in a single
            // file (27 Dec 2026).
            None => match judged {
                None => return "unknown rule",
                Some(rule) if !rule.well_formed() => return "rule is not well formed",
                Some(rule) if rule.stamped => return "no rule stamp",
                Some(_) => {}
            },
        }
        state.insert(id.to_string(), q);
    }
    let past = |rule: &str, status| Req { who: None, rule: rule.to_string(), status, approved: Vec::new(), checked: None, until: Vec::new() };
    for (id, rule, how) in ended {
        if state.insert(id.to_string(), past(rule, how)).is_some() {
            return BAD_CARRY;
        }
    }
    let Some(Value::Object(finished)) = d.get("finished") else { return "" };
    for (rule, by) in finished {
        let Value::Object(by) = by else { return BAD_CARRY };
        if rule.is_empty() || by.is_empty() {
            return BAD_CARRY;
        }
        for (how, ids) in by {
            let Some(status) = ended_as(how) else { return BAD_CARRY };
            let Value::List(ids) = ids else { return BAD_CARRY };
            let mut last = "";
            for id in ids {
                let Some(id) = as_id(id) else { return BAD_CARRY };
                if id <= last || state.contains_key(id) {
                    return BAD_CARRY;
                }
                state.insert(id.to_string(), past(rule, status));
                last = id;
            }
            if ids.is_empty() {
                return BAD_CARRY;
            }
        }
    }
    ""
}

/// What a carry record of the second form, written after this log, holds of the gate's state:
/// `{ open, finished }`. No keeper writes that form since 26 Dec 2026; the logs that have it are
/// checked. An error for a log that starts with one of the third form. It is a function of the
/// rules and the log alone, so whoever checks a log in several files computes it again from the
/// file before and compares. The log may itself start with a carry record of the second form.
pub fn carry_state(rules: &Rules, log: &[Link]) -> Result<Value, String> {
    let rows = requests(rules, log)?;
    if carried(log).is_some_and(|d| !names_all(d)) {
        return Err(NOT_ALL.to_string());
    }
    let mut ended: BTreeMap<String, BTreeMap<String, Vec<String>>> = BTreeMap::new();
    if let Some(Value::Object(before)) = carried(log).and_then(|d| d.get("finished")) {
        for (rule, by) in before {
            let Value::Object(by) = by else { continue };
            for (how, ids) in by {
                let Value::List(ids) = ids else { continue };
                ended.entry(rule.clone()).or_default().entry(how.clone()).or_default().extend(ids.iter().filter_map(as_id).map(str::to_string));
            }
        }
    }
    let is_open = |q: &RequestInfo| matches!(q.status, Status::Waiting | Status::Allowed | Status::Started);
    for q in rows.iter().filter(|q| !is_open(q)) {
        ended.entry(q.rule.clone()).or_default().entry(q.status.name().to_string()).or_default().push(q.id.clone());
    }
    let finished = ended.into_iter().map(|(rule, by)| {
        let by = by.into_iter().map(|(how, mut ids)| {
            ids.sort();
            (how, Value::List(ids.into_iter().map(Value::Str).collect()))
        });
        (rule, Value::Object(by.collect()))
    });
    Ok(Value::Object(BTreeMap::from([
        ("open".to_string(), Value::List(rows.iter().filter(|q| is_open(q)).map(|q| q.value()).collect())),
        ("finished".to_string(), Value::Object(finished.collect())),
    ])))
}

fn replay(rules: &Rules, log: &[Link]) -> (State, usize, &'static str) {
    let mut state = State::new();
    for (at, link) in log.iter().enumerate() {
        let Some(r) = Record::from_value(&link.entry) else { return (state, at, "not a record") };
        if at == 0 && carried(log).is_some() {
            let reason = seed(&mut state, &r, rules);
            if !reason.is_empty() {
                return (state, 0, reason);
            }
            continue;
        }
        let reason = step(rules, &mut state, &r, &link.seal, &link.prev);
        if !reason.is_empty() {
            return (state, at, reason);
        }
    }
    (state, log.len(), "")
}

/// The log checked and replayed, once: its state, or the first entry that should not be there.
fn judge(rules: &Rules, log: &[Link]) -> Result<State, Check> {
    let c = record::check(log);
    if !c.ok {
        return Err(c);
    }
    match replay(rules, log) {
        (state, _, "") => Ok(state),
        (_, at, reason) => Err(Check { ok: false, at: Some(at), reason }),
    }
}

/// Replay the whole log against the rules: the first entry that should not be there.
pub fn audit(rules: &Rules, log: &[Link]) -> Check {
    judge(rules, log).err().unwrap_or(Check { ok: true, at: None, reason: "" })
}

fn state_of(rules: &Rules, log: &[Link]) -> Result<State, String> {
    judge(rules, log).map_err(|_| "gate: the log does not check out".into())
}

/// Add one record, if the rules let it. state: that of this same log.
fn put(rules: &Rules, log: &[Link], mut state: State, r: Record) -> Result<Vec<Link>, String> {
    let reason = step(rules, &mut state, &r, "", &chain::head(log));
    if !reason.is_empty() {
        return Err(format!("gate: {reason}"));
    }
    record::add(log, &r)
}

/// Ask to do something under a rule. The id of the request is the head of the log returned.
/// Under a stamped rule the request carries the stamp of the rule; the gate puts it there.
pub fn request(rules: &Rules, log: &[Link], who: &str, what: &str, rule: &str, when: &str, data: Value) -> Result<Vec<Link>, String> {
    let r = record::make(who, what, rule, when, asked(rules, rule, data, None))?;
    put(rules, log, state_of(rules, log)?, r)
}

/// The detail of a request: its data, the stamp of its rule when the rule is stamped, its signature when it has one.
fn asked(rules: &Rules, rule: &str, data: Value, sig: Option<&str>) -> Value {
    let mut d = detail("request", "data", data);
    if let Value::Object(m) = &mut d {
        if let Some(stamp) = stamp_for(rules, rule) {
            m.insert("stamp".to_string(), Value::Str(stamp));
        }
        if let Some(sig) = sig {
            m.insert("sig".to_string(), Value::Str(sig.to_string()));
        }
    }
    d
}

/// For a rule that lists askers: sig is the asker's signature of
/// request_message(head of the log, who, what, rule, when, data). It is stored in the record's
/// detail as `sig`. Under a rule without askers it is kept and not read. Under a stamped rule the
/// signature is of request_message_stamped(..., the stamp of the rule).
#[allow(clippy::too_many_arguments)] // the gate's own arguments, as the spec names them
pub fn request_signed(rules: &Rules, log: &[Link], who: &str, what: &str, rule: &str, when: &str, data: Value, sig: &str) -> Result<Vec<Link>, String> {
    let r = record::make(who, what, rule, when, asked(rules, rule, data, Some(sig)))?;
    put(rules, log, state_of(rules, log)?, r)
}

#[allow(clippy::too_many_arguments)] // the gate's own arguments, as the spec names them
fn answer(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str, what: &str, mut d: Value, sig: Option<&str>) -> Result<Vec<Link>, String> {
    let state = state_of(rules, log)?;
    let q = state.get(id).ok_or("gate: no such request")?;
    if let (Value::Object(m), Some(sig)) = (&mut d, sig) {
        m.insert("sig".to_string(), Value::Str(sig.to_string()));
    }
    let r = record::make(who, what, &q.rule, when, d)?;
    put(rules, log, state, r)
}

/// The detail of a record about the request with this id.
fn referring(kind: &str, id: &str) -> Value {
    detail(kind, "ref", Value::Str(id.to_string()))
}

/// Record that who ran the request's check and whether it passed, with what they saw.
/// sig: the checker's signature of check_message(...), when the rule lists keys.
#[allow(clippy::too_many_arguments)] // the gate's own arguments, as the spec names them
pub fn checked(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str, passed: bool, evidence: Value, sig: Option<&str>) -> Result<Vec<Link>, String> {
    let s = |x: &str| Value::Str(x.to_string());
    let d = BTreeMap::from([("kind".to_string(), s("check")), ("ref".to_string(), s(id)), ("passed".to_string(), Value::Bool(passed)), ("evidence".to_string(), evidence)]);
    answer(rules, log, who, id, when, "check", Value::Object(d), sig)
}

pub fn approve(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "approve", referring("approval", id), None)
}

/// An approval with an end: until is the last time at which it is good, after which the request waits
/// again. sig: the signature of approval_message_until("approval", id, who, when, until), when the rule lists keys.
#[allow(clippy::too_many_arguments)] // the gate's own arguments, as the spec names them
pub fn approve_until(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str, until: &str, sig: Option<&str>) -> Result<Vec<Link>, String> {
    let mut d = referring("approval", id);
    if let Value::Object(m) = &mut d {
        m.insert("until".to_string(), Value::Str(until.to_string()));
    }
    answer(rules, log, who, id, when, "approve", d, sig)
}

/// A denial is final, and good until the action starts: it also takes back an approval (27 Dec 2026).
pub fn deny(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "deny", referring("denial", id), None)
}

/// For a rule that lists keys: sig is the approver's signature of approval_message("approval", id, who, when).
pub fn approve_signed(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str, sig: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "approve", referring("approval", id), Some(sig))
}

pub fn deny_signed(rules: &Rules, log: &[Link], who: &str, id: &str, when: &str, sig: &str) -> Result<Vec<Link>, String> {
    answer(rules, log, who, id, when, "deny", referring("denial", id), Some(sig))
}

fn own(rules: &Rules, log: &[Link], id: &str, when: &str, kind: &str, what: &str, extra: Option<(&str, Value)>) -> Result<Vec<Link>, String> {
    let state = state_of(rules, log)?;
    let q = state.get(id).ok_or("gate: no such request")?;
    let mut d = referring(kind, id);
    if let (Value::Object(m), Some((key, value))) = (&mut d, extra) {
        m.insert(key.to_string(), value);
    }
    // A request that finished in an older file: the gate takes from the carry record its rule and
    // how it ended, not who asked. It is refused as it would be with the whole history in one file.
    let Some(who) = &q.who else { return Err(format!("gate: {}", if kind == "failure" { "not started" } else { "not allowed" })) };
    let r = record::make(who, what, &q.rule, when, d)?;
    put(rules, log, state, r)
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
    /// None when no check was recorded, else whether the last one passed.
    pub checked: Option<bool>,
    /// The stamp of the rule the request was asked under, when it carries one.
    pub stamp: Option<String>,
    /// The end of each approval, or None, in the order of `approvals`.
    pub until: Vec<Option<String>>,
}

impl RequestInfo {
    /// The request as plain data.
    pub fn value(&self) -> Value {
        let s = |x: &str| Value::Str(x.to_string());
        let mut out = BTreeMap::from([
            ("id".to_string(), s(&self.id)),
            ("who".to_string(), s(&self.who)),
            ("what".to_string(), s(&self.what)),
            ("rule".to_string(), s(&self.rule)),
            ("when".to_string(), s(&self.when)),
            ("data".to_string(), self.data.clone()),
            ("status".to_string(), s(self.status.name())),
            ("approvals".to_string(), Value::List(self.approvals.iter().map(|a| s(a)).collect())),
            ("checked".to_string(), self.checked.map(Value::Bool).unwrap_or(Value::Nothing)),
        ]);
        if let Some(stamp) = &self.stamp {
            out.insert("stamp".to_string(), s(stamp));
        }
        if self.until.iter().any(Option::is_some) {
            out.insert("until".to_string(), Value::List(self.until.iter().map(|end| end.as_deref().map_or(Value::Nothing, s)).collect()));
        }
        Value::Object(out)
    }
}

/// Every request in the log, oldest first. A log that starts with a carry record gives the open
/// requests it carries first; the requests that finished in older files are not in it.
/// Each is given as it stood at the last record about it; `requests_at` gives where it stands at a time.
pub fn requests(rules: &Rules, log: &[Link]) -> Result<Vec<RequestInfo>, String> {
    Ok(listed(log, state_of(rules, log)?))
}

/// `requests` with where each stands at a time: an approval whose end is before it no longer counts.
pub fn requests_at(rules: &Rules, log: &[Link], at: &str) -> Result<Vec<RequestInfo>, String> {
    let mut state = state_of(rules, log)?;
    state.values_mut().for_each(|q| lapse(rules, q, at));
    Ok(listed(log, state))
}

fn listed(log: &[Link], state: State) -> Vec<RequestInfo> {
    let mut out = Vec::new();
    if let Some(Value::List(rows)) = carried(log).and_then(|d| d.get("open")) {
        for row in rows {
            // The replay has taken this record: every row has these fields, as text.
            let Value::Object(m) = row else { continue };
            let s = |key: &str| text(m.get(key)).unwrap_or_default().to_string();
            let Some(q) = state.get(&s("id")) else { continue };
            out.push(RequestInfo { id: s("id"), who: s("who"), what: s("what"), rule: s("rule"), when: s("when"),
                data: m.get("data").cloned().unwrap_or(Value::Nothing), status: q.status, approvals: q.approved.clone(), checked: q.checked,
                stamp: text(m.get("stamp")).map(str::to_string), until: q.until.clone() });
        }
    }
    for link in log {
        let Some(r) = Record::from_value(&link.entry) else { continue };
        let Value::Object(d) = &r.detail else { continue };
        if !matches!(d.get("kind"), Some(Value::Str(k)) if k == "request") {
            continue;
        }
        if let Some(q) = state.get(&link.seal) {
            out.push(RequestInfo { id: link.seal.clone(), who: r.who.clone(), what: r.what.clone(), rule: r.rule.clone(), when: r.when.clone(),
                data: d.get("data").cloned().unwrap_or(Value::Nothing), status: q.status, approvals: q.approved.clone(), checked: q.checked,
                stamp: text(d.get("stamp")).map(str::to_string), until: q.until.clone() });
        }
    }
    out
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
        // 25 Dec 2026: an approval whose own words say "deny", or name another rule
        assert_eq!(audit(&r, &slip(&a[3], "person:ana", "deny", OVER, T2, detail("approval", "ref", id()))), found(3, "not a gate record"));
        assert_eq!(audit(&r, &slip(&a[3], "person:ana", "approve", "refunds-under-50", T2, detail("approval", "ref", id()))), found(3, "not a gate record"));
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
            ..Rule::default()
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

    /// A yes that ends, and a no that takes a yes back (27 Dec 2026). The same story in every language.
    mod ends {
        use super::*;
        const T5: &str = "2026-11-22T10:05:00Z";
        const T9: &str = "2026-11-22T10:09:00Z";
        const T9L: &str = "2026-11-22T10:09:01Z";
        const ANA: &str = "person:ana";
        const BEN: &str = "person:ben";

        fn ending() -> Rules {
            let two = Rule { approval: true, approvers: vec![ANA.into(), BEN.into()], needs: 2, ..Rule::default() };
            Rules::from([("two".to_string(), two), ("one".to_string(), Rule { approval: true, ..Rule::default() })])
        }
        /// A request that needs two, one yes without an end and one good until T9.
        fn story() -> (Vec<Link>, Vec<Link>, String) {
            let asked = request(&ending(), &[], "agent:pay-1", "wire 25000 to ACME", "two", "2026-11-22T10:00:00Z", amount(25000.0)).unwrap();
            let id = chain::head(&asked);
            let one = approve(&ending(), &asked, ANA, &id, T5).unwrap();
            let both = approve_until(&ending(), &one, BEN, &id, T5, T9, None).unwrap();
            (asked, both, id)
        }
        fn text(x: &str) -> Value {
            Value::Str(x.into())
        }
        fn canon(x: &Value) -> Vec<u8> {
            uncode_level0::hash::canonical(x).unwrap()
        }
        /// A new file that goes on from log, the one open request of it with other ends when they are given.
        fn carry_of(log: &[Link], until: Option<Value>) -> Vec<Link> {
            let Value::Object(mut row) = requests(&ending(), log).unwrap()[0].value() else { panic!("an object") };
            if let Some(until) = until {
                row.insert("until".into(), until);
            }
            let d = BTreeMap::from([("kind".to_string(), text("carry")), ("file".to_string(), Value::Number(1.0)), ("open".to_string(), Value::List(vec![Value::Object(row)])), ("ended".to_string(), Value::List(vec![]))]);
            record::add(&[], &record::make("keeper", "carry", "carry", T9, Value::Object(d)).unwrap()).unwrap()
        }

        #[test]
        fn are_signed_and_good_up_to_their_last_second() {
            const SK: &str = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60";
            const PK: &str = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a";
            let rule = Rule { approval: true, approvers: vec![ANA.into(), BEN.into()], keys: BTreeMap::from([(ANA.to_string(), PK.to_string())]), ..Rule::default() };
            let signed = Rules::from([("wire-transfer".to_string(), rule)]);
            let w1 = request(&signed, &[], "agent:pay-1", "wire 9000 to ACME", "wire-transfer", "2026-11-22T10:00:00Z", amount(9000.0)).unwrap();
            let wire = chain::head(&w1);
            let plain = signature::sign(&approval_message("approval", &wire, ANA, T5), SK).unwrap();
            let until = signature::sign(&approval_message_until("approval", &wire, ANA, T5, T9), SK).unwrap();
            assert_eq!(until, "c50c073f41203c394d2992b0138593bfa99eb66150643a998465556729865caff58293bb39aaff2d53f40de28771b7f0f22be96af5728e80fb52dbe409b43209");
            let w5 = approve_until(&signed, &w1, ANA, &wire, T5, T9, Some(&until)).unwrap();
            let begun = start(&signed, &w5, &wire, T9).unwrap();
            assert_eq!(chain::head(&w5), "a42dfc953b71046af7c4aed977d4fda4568887e527be9d76241b0fd6ae3d146f");
            assert_eq!(chain::head(&begun), "069dd6a943fdf72906ac25ca745f5624c30e5d217f1155981fb1569484ee5690");
            assert_eq!(chain::head(&story().1), "6923c24145f1305c602e101deaadfb5f8fe00beb6af6088963347be539bb273d");
            assert_eq!(chain::head(&carry_of(&story().1, None)), "b6e6a21b1eb50a8405806de5c0a1c3e00558ef4f082c5d561e688a7a80ecf8a0");
            assert_eq!(status(&signed, &begun, &wire), Ok(Status::Started));
            assert!(audit(&signed, &done(&signed, &begun, &wire, "2026-11-22T11:00:00Z").unwrap()).ok); // what started in time may end later
            assert_eq!(why(start(&signed, &w5, &wire, T9L)), "gate: not allowed");
            assert_eq!(why(done(&signed, &w5, &wire, T9L)), "gate: not allowed");
            let late = slip(&w5, "agent:pay-1", "start", "wire-transfer", T9L, detail("start", "ref", text(&wire)));
            assert_eq!(audit(&signed, &late), found(2, "not allowed"));
            assert_eq!(why(approve_until(&signed, &w1, ANA, &wire, T5, T9, Some(&plain))), "gate: bad signature");
            assert_eq!(why(approve_signed(&signed, &w1, ANA, &wire, T5, &until)), "gate: bad signature");
            assert_eq!(why(approve_until(&signed, &w1, ANA, &wire, T5, T9L, Some(&until))), "gate: bad signature");
        }

        #[test]
        fn are_times_and_null_is_none() {
            let (asked, _, id) = story();
            let slipped = |kind: &str, word: &str, until: Value| slip(&asked, ANA, word, "two", T5, obj(&[("kind", text(kind)), ("ref", text(&id)), ("until", until)]));
            for odd in [text(""), text("tomorrow"), text("2026-11-22"), text("2026-11-22T10:09:00z"), Value::Number(7.0), Value::Bool(true), Value::List(vec![]), obj(&[])] {
                assert_eq!(audit(&ending(), &slipped("approval", "approve", odd)), found(1, "not a gate record"));
            }
            let none = slipped("approval", "approve", Value::Nothing);
            assert!(audit(&ending(), &none).ok && requests(&ending(), &none).unwrap()[0].until == [None]);
            assert!(audit(&ending(), &slipped("denial", "deny", text("tomorrow"))).ok); // a no has no end
        }

        #[test]
        fn leave_the_request_waiting_and_the_same_person_may_say_yes_again() {
            let (_, both, id) = story();
            let r = ending();
            let (now, then, late) = (&requests(&r, &both).unwrap()[0], &requests_at(&r, &both, T9).unwrap()[0], &requests_at(&r, &both, T9L).unwrap()[0]);
            assert!(now.status == Status::Allowed && canon(&now.value()) == canon(&then.value()) && now.until == [None, Some(T9.to_string())]);
            assert!(late.status == Status::Waiting && late.approvals == [ANA] && late.until == [None]);
            assert_eq!(why(approve(&r, &both, BEN, &id, T9)), "gate: already decided");
            assert_eq!(why(approve(&r, &both, ANA, &id, T9L)), "gate: already approved by this person");
            let again = approve_until(&r, &both, BEN, &id, T9L, T9L, None).unwrap();
            assert!(requests(&r, &again).unwrap()[0].until == [None, Some(T9L.to_string())] && start(&r, &again, &id, T9L).is_ok());
        }

        #[test]
        fn are_held_in_a_carry_record() {
            let (_, both, id) = story();
            let (r, next) = (ending(), carry_of(&both, None));
            assert!(audit(&r, &next).ok && canon(&requests(&r, &next).unwrap()[0].value()) == canon(&requests(&r, &both).unwrap()[0].value()));
            assert!(start(&r, &next, &id, T9).is_ok());
            assert_eq!(why(start(&r, &next, &id, T9L)), "gate: not allowed");
            let list = |xs: &[Value]| Value::List(xs.to_vec());
            let no = Value::Nothing;
            for odd in [list(&[]), list(&[text(T9)]), list(&[no.clone(), no.clone()]), list(&[no.clone(), text(T9), no.clone()]), list(&[no.clone(), text("tomorrow")]), list(&[no.clone(), Value::Number(7.0)]), obj(&[(BEN, text(T9))]), text(T9), Value::Number(0.0), no] {
                assert_eq!(audit(&r, &carry_of(&both, Some(odd))), found(0, "carry record is not well formed"));
            }
        }

        #[test]
        fn a_no_takes_a_yes_back_until_the_action_starts() {
            let r = ending();
            let asked = request(&r, &[], BOT, "x", "one", "2026-11-22T10:00:00Z", Value::Nothing).unwrap();
            let id = chain::head(&asked);
            let yes = approve(&r, &asked, ANA, &id, T5).unwrap();
            for who in [ANA, BEN] {
                let no = deny(&r, &yes, who, &id, T5).unwrap();
                assert_eq!(status(&r, &no, &id), Ok(Status::Denied));
                assert_eq!(why(start(&r, &no, &id, T5)), "gate: not allowed");
                assert_eq!(why(approve(&r, &no, ANA, &id, T5)), "gate: already decided");
            }
            assert_eq!(why(deny(&r, &yes, BOT, &id, T5)), "gate: self approval");
            let begun = start(&r, &yes, &id, T5).unwrap();
            assert_eq!(why(deny(&r, &begun, ANA, &id, T5)), "gate: already decided");
            assert_eq!(why(deny(&r, &done(&r, &begun, &id, T5).unwrap(), ANA, &id, T5)), "gate: already decided");
        }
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
    fn checks() {
        const SK: &str = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60";
        let keys = BTreeMap::from([("person:ana".to_string(), "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a".to_string())]);
        let ck = Rules::from([
            ("close-checked".to_string(), Rule { approval: true, approvers: vec!["person:ana".into()], check: true, checkers: vec!["person:ana".into()], keys, ..Rule::default() }),
            ("tidy".to_string(), Rule { check: true, ..Rule::default() }),
        ]);
        let saw = |exit: f64, out: &str| Value::Object(BTreeMap::from([("exit".to_string(), Value::Number(exit)), ("output".to_string(), Value::Str(out.into()))]));
        let (bad, good) = (saw(1.0, "13 lines"), saw(0.0, "0 lines"));
        let data = Value::Object(BTreeMap::from([("check".to_string(), Value::Str("git status".into()))]));
        let c1 = request(&ck, &[], "agent:wo-1", "close: push the commits", "close-checked", "2026-11-22T10:00:00Z", data).unwrap();
        let cid = chain::head(&c1);
        let sig_fail = signature::sign(&check_message(&cid, "person:ana", "2026-11-22T10:01:00Z", false, &bad), SK).unwrap();
        let sig_pass = signature::sign(&check_message(&cid, "person:ana", "2026-11-22T10:02:00Z", true, &good), SK).unwrap();
        let sig_yes = signature::sign(&approval_message("approval", &cid, "person:ana", "2026-11-22T10:03:00Z"), SK).unwrap();
        let c2 = checked(&ck, &c1, "person:ana", &cid, "2026-11-22T10:01:00Z", false, bad.clone(), Some(&sig_fail)).unwrap();
        let c3 = checked(&ck, &c2, "person:ana", &cid, "2026-11-22T10:02:00Z", true, good.clone(), Some(&sig_pass)).unwrap();
        let c4 = approve_signed(&ck, &c3, "person:ana", &cid, "2026-11-22T10:03:00Z", &sig_yes).unwrap();
        assert_eq!(cid, "d11045c8647814bd45d5105b50b74296c55b07c7054bcf1e482ee291f30f502f");
        assert_eq!(sig_fail, "25c4190e3b830e950495bf6be96f56c4149732467a6e69bf677f80e34f28792c5ddddafe85861a3d95a8c8568b08f939f5b2cd8cab0dac5336abae6b7799b40a");
        assert_eq!(sig_pass, "4179b49060deaa0378dc456e3ede13a1a0ccf975b1b53d784ed368473b1b623ff95de12839f3cf87df147ef10ac47cb7aba1b62ff0acb282fcdc551ff1599909");
        assert_eq!(chain::head(&c4), "1a2eb407f6a26f55f2f070ae0dcc7ab0fdfc9fc98fc827176026360e2768bb5e");
        let seen: Vec<Option<bool>> = [&c1, &c2, &c3].iter().map(|l| requests(&ck, l).unwrap()[0].checked).collect();
        assert_eq!(seen, vec![None, Some(false), Some(true)]);
        assert!(status(&ck, &c3, &cid) == Ok(Status::Waiting) && status(&ck, &c4, &cid) == Ok(Status::Allowed) && audit(&ck, &c4).ok);
        assert_eq!(why(approve_signed(&ck, &c1, "person:ana", &cid, "2026-11-22T10:03:00Z", &sig_yes)), "gate: not checked");
        assert_eq!(why(approve_signed(&ck, &c2, "person:ana", &cid, "2026-11-22T10:03:00Z", &sig_yes)), "gate: not checked");
        assert_eq!(why(checked(&ck, &c1, "agent:wo-1", &cid, "2026-11-22T10:01:00Z", true, good.clone(), None)), "gate: self check");
        assert_eq!(why(checked(&ck, &c1, "person:eve", &cid, "2026-11-22T10:01:00Z", true, good.clone(), None)), "gate: not a checker");
        assert_eq!(why(checked(&ck, &c1, "person:ana", &cid, "2026-11-22T10:02:00Z", true, good.clone(), None)), "gate: bad signature");
        assert_eq!(why(checked(&ck, &c1, "person:ana", &cid, "2026-11-22T10:01:00Z", true, bad.clone(), Some(&sig_fail))), "gate: bad signature");
        assert_eq!(why(checked(&ck, &c1, "person:ana", &cid, "2026-11-22T10:02:00Z", true, bad.clone(), Some(&sig_pass))), "gate: bad signature");
        let t1 = request(&ck, &[], "agent:wo-1", "tidy up", "tidy", "2026-11-22T10:00:00Z", Value::Nothing).unwrap();
        let tid = chain::head(&t1);
        let t2 = checked(&ck, &t1, "person:bob", &tid, "2026-11-22T10:01:00Z", true, Value::Nothing, None).unwrap();
        assert!(status(&ck, &t1, &tid) == Ok(Status::Waiting) && status(&ck, &t2, &tid) == Ok(Status::Allowed));
        assert_eq!(chain::head(&t2), "d769d983dcc469bb08cf6561f9507b2ed901cac3fad8e6012b794d49be82f5cb");
        assert_eq!(why(checked(&ck, &t2, "person:bob", &tid, "2026-11-22T10:02:00Z", false, Value::Nothing, None)), "gate: already decided");
        let mut d = BTreeMap::from([("kind".to_string(), Value::Str("approval".into())), ("ref".to_string(), Value::Str(cid.clone()))]);
        d.insert("sig".to_string(), Value::Str(sig_yes.clone()));
        let slipped = slip(&c2, "person:ana", "approve", "close-checked", "2026-11-22T10:03:00Z", Value::Object(d));
        assert_eq!(audit(&ck, &slipped), found(2, "not checked"));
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
        assert_eq!(uncode_level0::hash::hash(&plain).unwrap(), "44e88d951d3868d3d41518de23beecd8bc9e7e2cfb4212af62093ca5a1d50a75");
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

    // ---- a log that starts with a carry record ----
    // The rules of it are proved in Lean on a model (the keeper_roll_* theorems of Level4.lean,
    // each cited where this test checks the same on the gate itself). The hashes are those the
    // Python gate gives for the same story: the carry record is the same to the byte.

    fn at(n: u32) -> String {
        format!("2026-12-07T10:00:{n:02}Z")
    }
    fn carry_rules() -> Rules {
        let two = Rule { approval: true, approvers: vec!["person:ana".into(), "person:ben".into(), "person:cho".into()], needs: 2, ..Rule::default() };
        Rules::from([("free".to_string(), Rule::default()), ("one".to_string(), Rule { approval: true, ..Rule::default() }), ("two".to_string(), two)])
    }
    fn obj(pairs: &[(&str, Value)]) -> Value {
        Value::Object(pairs.iter().map(|(k, v)| (k.to_string(), v.clone())).collect())
    }
    /// What a carry record of the third form says of the requests that ended in `old`, in the order
    /// `requests` gives them. (No request of these stories has a key, a machine or a slip.)
    fn ended_in(r: &Rules, old: &[Link]) -> Value {
        let ended = requests(r, old).unwrap().into_iter().filter(|q| ended_as(q.status.name()).is_some());
        Value::List(ended.map(|q| obj(&[("id", Value::Str(q.id)), ("who", Value::Str(q.who)), ("rule", Value::Str(q.rule)), ("how", Value::Str(q.status.name().into()))])).collect())
    }
    /// A carry record as the keeper writes it after `old`, alone in a new log: the third form, or
    /// with `second` the one before it, with `keys` and `machines`, both empty here because no
    /// request of these stories has a key.
    fn carry_after(r: &Rules, old: &[Link], when: &str, second: bool) -> Vec<Link> {
        let mut d = BTreeMap::from([("open".to_string(), Value::List(requests(r, old).unwrap().iter().filter(|q| ended_as(q.status.name()).is_none()).map(|q| q.value()).collect()))]);
        if second {
            let Value::Object(state) = carry_state(r, old).unwrap() else { panic!("an object") };
            d = state;
            d.insert("slips".into(), Value::List(vec![]));
            d.insert("keys".into(), Value::Object(BTreeMap::new()));
            d.insert("machines".into(), Value::Object(BTreeMap::new()));
        } else {
            d.insert("ended".into(), ended_in(r, old));
        }
        d.insert("kind".into(), Value::Str("carry".into()));
        let file = |c: &BTreeMap<String, Value>, key: &str| if let Some(Value::Number(n)) = c.get(key) { *n } else { panic!("a number") };
        d.insert("file".into(), Value::Number(carried(old).map_or(0.0, |c| file(c, "file")) + 1.0));
        d.insert("from".into(), Value::Str(chain::head(old)));
        d.insert("records".into(), Value::Number(carried(old).map_or(0.0, |c| file(c, "records")) + old.len() as f64));
        record::add(&[], &record::make("keeper", "carry", "carry", when, Value::Object(d)).unwrap()).unwrap()
    }
    /// An old file with one request done, one waiting for a second approval, one denied, one
    /// started and one failed; its ids; and the new file, which holds the carry record alone,
    /// in the third form or, with `second`, in the one before it.
    fn rolled(second: bool) -> (Vec<Link>, [String; 5], Vec<Link>) {
        let r = carry_rules();
        let bot = "agent:pay-1";
        let n = |x: f64| obj(&[("n", Value::Number(x))]);
        let mut log = request(&r, &[], bot, "send 1", "free", &at(0), n(1.0)).unwrap();
        let r1 = chain::head(&log);
        log = done(&r, &log, &r1, &at(1)).unwrap();
        log = request(&r, &log, bot, "wire 2", "two", &at(2), n(2.0)).unwrap();
        let r2 = chain::head(&log);
        log = approve(&r, &log, "person:ana", &r2, &at(3)).unwrap();
        log = request(&r, &log, bot, "delete 3", "one", &at(4), Value::Nothing).unwrap();
        let r3 = chain::head(&log);
        log = deny(&r, &log, "person:eve", &r3, &at(5)).unwrap();
        log = request(&r, &log, bot, "send 4", "free", &at(6), Value::Nothing).unwrap();
        let r4 = chain::head(&log);
        log = start(&r, &log, &r4, &at(7)).unwrap();
        log = request(&r, &log, bot, "send 5", "free", &at(8), Value::Nothing).unwrap();
        let r5 = chain::head(&log);
        log = start(&r, &log, &r5, &at(9)).unwrap();
        log = fail(&r, &log, &r5, &at(10), "x").unwrap();
        let new = carry_after(&r, &log, &at(10), second);
        (log, [r1, r2, r3, r4, r5], new)
    }

    #[test]
    fn a_carry_record_is_the_one_the_python_gate_writes() {
        let r = carry_rules();
        // the third form
        let (old, _, new) = rolled(false);
        assert_eq!(chain::head(&new), "11f27d664cef41420f066589d0dbcdb69a27e51c94a5e40310f7c66d7c00991c");
        assert!(!names_all(carried(&new).unwrap()));
        assert_eq!(uncode_level0::hash::hash(&ended_in(&r, &old)).unwrap(), "8c1e5d5b906992e91aeb61537e49516dae829d21390f3d7a5e8a4f5492816ca0");
        let plain = Value::List(requests(&r, &new).unwrap().iter().map(|q| q.value()).collect());
        assert_eq!(uncode_level0::hash::hash(&plain).unwrap(), "2c4a5ae4e61f7dd9d9d5a28d2188e56589e4e57d7cfc731f618911548a4b1f47");
        assert_eq!(carry_state(&r, &new).unwrap_err(), "gate: the carry record this log starts with does not name every finished request");
        // the second
        let (old, ids, new) = rolled(true);
        assert!(names_all(carried(&new).unwrap()));
        assert_eq!(chain::head(&old), "d68b15672d47901ac00c6556e30bd19f2683cd5c717563b63d2c4562c8fc8e35");
        assert_eq!(uncode_level0::hash::hash(&carry_state(&r, &old).unwrap()).unwrap(), "fafba4862701aa11d8a65b5966609742b2cd08893534cfc5871aa3483718c98a");
        assert_eq!(chain::head(&new), "97e542bfc22b4cc5b68e5e0158769f814a4ff03e6969d714340968ab58101dfe");
        assert!(carried(&old).is_none() && carried(&new).is_some() && carried(&[]).is_none());
        // requests: the open ones the carry holds, oldest first, as they stood
        let rows = requests(&r, &new).unwrap();
        assert_eq!(rows.iter().map(|q| (q.id.clone(), q.status)).collect::<Vec<_>>(), vec![(ids[1].clone(), Status::Waiting), (ids[3].clone(), Status::Started)]);
        assert_eq!(rows[0].approvals, vec!["person:ana"]);
        let plain = Value::List(rows.iter().map(|q| q.value()).collect());
        assert_eq!(uncode_level0::hash::hash(&plain).unwrap(), "2c4a5ae4e61f7dd9d9d5a28d2188e56589e4e57d7cfc731f618911548a4b1f47");
    }

    #[test]
    fn a_log_seeded_from_a_carry_answers_as_the_whole_history() {
        for second in [false, true] {
            answers_as_the_whole_history(second);
        }
    }

    fn answers_as_the_whole_history(second: bool) {
        let r = carry_rules();
        let (old, ids, new) = rolled(second);
        let [r1, r2, r3, r4, r5] = &ids;
        assert!(audit(&r, &new).ok);
        // keeper_roll_carry_reads_as_the_whole_history: where each request stands, from either
        for id in &ids {
            assert_eq!(status(&r, &new, id), status(&r, &old, id));
        }
        assert_eq!(approvals(&r, &new, r2).unwrap(), vec!["person:ana"]);
        assert!(approvals(&r, &new, r1).unwrap().is_empty());
        // keeper_roll_changes_no_answer: every call is refused for the reason the old file gives
        type Call<'a> = Box<dyn Fn(&[Link]) -> Result<Vec<Link>, String> + 'a>;
        let calls: Vec<(&str, Call)> = vec![
            ("gate: not allowed", Box::new(|l| start(&r, l, r1, &at(11)))), // keeper_roll_starts_at_most_once: a carried finished id does not start again
            ("gate: not allowed", Box::new(|l| done(&r, l, r1, &at(11)))),
            ("gate: not allowed", Box::new(|l| start(&r, l, r3, &at(11)))),
            ("gate: not allowed", Box::new(|l| start(&r, l, r5, &at(11)))),
            ("gate: not started", Box::new(|l| fail(&r, l, r5, &at(11), "y"))),
            ("gate: not started", Box::new(|l| fail(&r, l, r1, &at(11), "y"))),
            ("gate: already decided", Box::new(|l| approve(&r, l, "person:ana", r3, &at(11)))),
            ("gate: already decided", Box::new(|l| deny(&r, l, "person:ana", r3, &at(11)))),
            ("gate: no approval needed", Box::new(|l| approve(&r, l, "person:ana", r1, &at(11)))),
            ("gate: no check needed", Box::new(|l| checked(&r, l, "person:ana", r1, &at(11), true, Value::Nothing, None))),
            ("gate: not allowed", Box::new(|l| start(&r, l, r4, &at(11)))), // started in the old file: carried open, not started twice
            ("gate: not allowed", Box::new(|l| start(&r, l, r2, &at(11)))),
            ("gate: already approved by this person", Box::new(|l| approve(&r, l, "person:ana", r2, &at(11)))),
            ("gate: no such request", Box::new(|l| start(&r, l, &"0".repeat(64), &at(11)))),
        ];
        for (want, call) in &calls {
            assert_eq!(why(call(&new)), *want);
            assert_eq!(why(call(&old)), *want);
        }
        // an approval pending across the roll-over still counts, and the work goes on
        let mut n = approve(&r, &new, "person:ben", r2, &at(11)).unwrap();
        assert_eq!(status(&r, &n, r2), Ok(Status::Allowed));
        n = done(&r, &n, r2, &at(12)).unwrap();
        n = done(&r, &n, r4, &at(13)).unwrap();
        assert_eq!(chain::head(&n), if second { "1a104d0a14440196fd0c847fdaf4d89c210f04b219493d5a05e0c6cdfe620096" } else { "ec903e9dc639f30658008471b792f8cfa520b53763710c6d7e73ba700fdf002c" });
        assert!(audit(&r, &n).ok && requests(&r, &n).unwrap().iter().all(|q| q.status == Status::Done));
        // the next carry names what ended in the file before it, and in the second form what ended
        // in either file (keeper_roll_needs_the_finished_keys)
        let third = carry_after(&r, &n, &at(13), second);
        assert_eq!(why(start(&r, &third, r2, &at(14))), "gate: not allowed");
        assert_eq!(why(start(&r, &third, r4, &at(14))), "gate: not allowed");
        if second {
            let next = carry_state(&r, &n).unwrap();
            assert_eq!(uncode_level0::hash::hash(&next).unwrap(), "8def0442fbdedf34f78faedbd403bc5a71bc9862da03ebd4d719acec850a0503");
            assert_eq!(chain::head(&third), "f69049471e10b801bac3b276ba1b5634488bfefdd4bb485ae7fde74656ede2de");
            assert_eq!(why(start(&r, &third, r1, &at(14))), "gate: not allowed");
            assert_eq!(status(&r, &third, r5), Ok(Status::Failed));
        } else {
            // What ended two files back is not in the newest file: the call is refused all the same,
            // as no request the gate knows. A file keeper reads the older carry record that names it.
            assert_eq!(chain::head(&third), "d4941193f10c88b6c71fd4d28bd8c729dd0ed2e6c70ed74035558d237a93956e");
            assert_eq!(why(start(&r, &third, r1, &at(14))), "gate: no such request");
            assert_eq!(status(&r, &third, r5), Ok(Status::Unknown));
        }
    }

    #[test]
    fn a_carry_record_that_is_not_well_formed_or_not_first_is_refused() {
        let r = carry_rules();
        let (old, ids, new) = rolled(true);
        let entry = Record::from_value(&new[0].entry).unwrap();
        // anywhere but first it is not a gate record
        let late = record::add(&new, &record::make("keeper", "carry", "carry", &at(11), entry.detail.clone()).unwrap()).unwrap();
        assert_eq!(audit(&r, &late), found(1, "not a gate record"));
        let after_old = record::add(&old, &record::make("keeper", "carry", "carry", &at(11), entry.detail.clone()).unwrap()).unwrap();
        assert_eq!(audit(&r, &after_old), found(old.len(), "not a gate record"));
        // forged: each change to the record, and the same refusal
        let Value::Object(good) = entry.detail.clone() else { panic!("an object") };
        let forged = |who: &str, change: &dyn Fn(&mut BTreeMap<String, Value>)| {
            let mut d = good.clone();
            change(&mut d);
            let log = record::add(&[], &record::make(who, "carry", "carry", &at(10), Value::Object(d)).unwrap()).unwrap();
            (audit(&r, &log), why(start(&r, &log, &ids[0], &at(11))))
        };
        let rows = |d: &BTreeMap<String, Value>| if let Some(Value::List(x)) = d.get("open") { x.clone() } else { panic!("open") };
        let row_with = |d: &mut BTreeMap<String, Value>, key: &str, v: Option<Value>| {
            let mut all = rows(d);
            if let Value::Object(m) = &mut all[0] {
                match v {
                    Some(v) => m.insert(key.to_string(), v),
                    None => m.remove(key),
                };
            }
            d.insert("open".into(), Value::List(all));
        };
        let s = |x: &str| Value::Str(x.to_string());
        let ended = |d: &mut BTreeMap<String, Value>, rule: &str, how: &str, list: Vec<Value>| {
            let Some(Value::Object(f)) = d.get_mut("finished") else { panic!("finished") };
            let by = f.entry(rule.to_string()).or_insert_with(|| Value::Object(BTreeMap::new()));
            if let Value::Object(by) = by {
                by.insert(how.to_string(), Value::List(list));
            }
        };
        let (r1, r2) = (ids[0].clone(), ids[1].clone());
        type Change<'a> = Box<dyn Fn(&mut BTreeMap<String, Value>) + 'a>;
        let changes: Vec<(&str, Change)> = vec![
            ("open is not a list", Box::new(|d| drop(d.insert("open".into(), Value::Nothing)))),
            ("no finished", Box::new(|d| drop(d.remove("finished")))),
            ("finished is not an object", Box::new(|d| drop(d.insert("finished".into(), Value::List(vec![]))))),
            ("finished and ended", Box::new(|d| drop(d.insert("ended".into(), Value::List(vec![]))))),
            ("an open request twice", Box::new(|d| { let mut all = rows(d); all.push(all[0].clone()); d.insert("open".into(), Value::List(all)); })),
            ("an open request that is done", Box::new(|d| row_with(d, "status", Some(s("done"))))),
            ("a row with a field too many", Box::new(|d| row_with(d, "extra", Some(Value::Nothing)))),
            ("a row with a field missing", Box::new(|d| row_with(d, "data", None))),
            ("a row with no asker", Box::new(|d| row_with(d, "who", Some(s(""))))),
            ("a row with a bad time", Box::new(|d| row_with(d, "when", Some(s("yesterday"))))),
            ("a row with a bad id", Box::new(|d| row_with(d, "id", Some(s("abc"))))),
            ("an approver twice", Box::new(|d| row_with(d, "approvals", Some(Value::List(vec![s("person:ana"), s("person:ana")]))))),
            ("checked that is not yes, no or nothing", Box::new(|d| row_with(d, "checked", Some(s("yes"))))),
            ("a finished id that is also open", Box::new({ let r2 = r2.clone(); move |d| ended(d, "two", "done", vec![s(&r2)]) })),
            ("finished ids out of order", Box::new({ let a = r1.clone(); move |d| ended(d, "free", "done", vec![s(&a), s(&"0".repeat(64))]) })),
            ("a finished id twice", Box::new({ let a = r1.clone(); move |d| ended(d, "free", "done", vec![s(&a), s(&a)]) })),
            ("an empty list of finished ids", Box::new(|d| ended(d, "one", "done", vec![]))),
            ("an ending that is none", Box::new({ let a = "f".repeat(64); move |d| ended(d, "one", "started", vec![s(&a)]) })),
            ("an empty rule", Box::new(|d| { if let Some(Value::Object(f)) = d.get_mut("finished") { f.insert("x".into(), Value::Object(BTreeMap::new())); } })),
        ];
        for (name, change) in &changes {
            let (check, call) = forged("keeper", change.as_ref());
            assert_eq!(check, found(0, BAD_CARRY), "{name}");
            assert_eq!(call, "gate: the log does not check out", "{name}");
        }
        assert_eq!(forged("agent:pay-1", &|_| {}).0, found(0, BAD_CARRY)); // written by someone who is not the keeper
        assert!(forged("keeper", &|_| {}).0.ok); // and the record as it was is taken
        assert!(forged("keeper", &|d| ended(d, "free", "done", vec![s(&"0".repeat(64)), s(&ids[0])])).0.ok); // the same two ids in text order too
    }

    // ---- the third form of the carry record: `ended` (26 Dec 2026) ----

    #[test]
    fn the_ended_rows_of_a_carry_record_have_their_shape() {
        let s = |x: &str| Value::Str(x.to_string());
        let good = carry_in(false, &|_| {});
        assert_eq!((good.0.ok, good.1.as_str()), (true, "gate: not allowed"));
        // the first row of `ended` with a field set, or taken away
        let row = |key: &'static str, v: Option<Value>| {
            move |d: &mut BTreeMap<String, Value>| {
                let Some(Value::List(rows)) = d.get_mut("ended") else { panic!("ended") };
                let Value::Object(m) = &mut rows[0] else { panic!("a row") };
                match &v {
                    Some(v) => m.insert(key.into(), v.clone()),
                    None => m.remove(key),
                };
            }
        };
        let id = "e".repeat(64);
        // what a request was asked with may stand beside it, and an empty key is a key
        for (key, v) in [("key", s("k1")), ("key", s("")), ("machine", s("run")), ("slip", s(&id)), ("id", s(&id))] {
            assert!(carry_in(false, &row(key, Some(v))).0.ok, "{key}");
        }
        assert!(carry_in(false, &|d| drop(d.insert("ended".into(), Value::List(vec![])))).0.ok);
        type Change<'a> = Box<dyn Fn(&mut BTreeMap<String, Value>) + 'a>;
        let changes: Vec<(&str, Change)> = vec![
            ("no ended", Box::new(|d| drop(d.remove("ended")))),
            ("ended is not a list", Box::new(|d| drop(d.insert("ended".into(), obj(&[]))))),
            ("a row that is no object", Box::new(|d| drop(d.insert("ended".into(), Value::List(vec![s(&id)]))))),
            ("a request that ended twice", Box::new(|d| if let Some(Value::List(rows)) = d.get_mut("ended") { rows.push(rows[0].clone()) })),
            ("a request that ended and is open", Box::new(|d| {
                let Some(Value::List(open)) = d.get("open") else { panic!("open") };
                let Value::Object(first) = &open[0] else { panic!("a row") };
                let id = first["id"].clone();
                row("id", Some(id))(d)
            })),
            ("a row without its id", Box::new(row("id", None))),
            ("an id that is none", Box::new(row("id", Some(s("abc"))))),
            ("a row without who asked", Box::new(row("who", None))),
            ("a row with no asker", Box::new(row("who", Some(s(""))))),
            ("a row without its rule", Box::new(row("rule", None))),
            ("a row with an empty rule", Box::new(row("rule", Some(s(""))))),
            ("a row without how it ended", Box::new(row("how", None))),
            ("an ending that is none", Box::new(row("how", Some(s("started"))))),
            ("a key that is no text", Box::new(row("key", Some(Value::Number(1.0))))),
            ("a machine that is no text", Box::new(row("machine", Some(Value::Nothing)))),
            ("a slip that is no id", Box::new(row("slip", Some(s("abc"))))),
            ("a field that has no place", Box::new(row("extra", Some(s("x"))))),
            ("the slips of the second form", Box::new(|d| drop(d.insert("slips".into(), Value::List(vec![]))))),
            ("the keys of the second form", Box::new(|d| drop(d.insert("keys".into(), obj(&[]))))),
            ("the machines of the second form", Box::new(|d| drop(d.insert("machines".into(), obj(&[]))))),
            ("no number of the file before", Box::new(|d| drop(d.remove("file")))),
            ("the file before with the number 0", Box::new(|d| drop(d.insert("file".into(), Value::Number(0.0))))),
            ("open is not a list", Box::new(|d| drop(d.insert("open".into(), Value::Nothing)))),
        ];
        for (name, change) in &changes {
            let (check, call) = carry_in(false, change.as_ref());
            assert_eq!(check, found(0, BAD_CARRY), "{name}");
            assert_eq!(call, "gate: the log does not check out", "{name}");
        }
    }

    // ---- the second form of the carry record: `keys` and `machines` (7 Dec 2026) ----

    /// The carry record of `rolled()` with its detail changed, alone in a log: what audit says
    /// of it and what a call on it is told.
    fn carry_with(change: &dyn Fn(&mut BTreeMap<String, Value>)) -> (Check, String) {
        carry_in(true, change)
    }
    fn carry_in(second: bool, change: &dyn Fn(&mut BTreeMap<String, Value>)) -> (Check, String) {
        let r = carry_rules();
        let (_, ids, new) = rolled(second);
        let Value::Object(mut d) = Record::from_value(&new[0].entry).unwrap().detail else { panic!("an object") };
        change(&mut d);
        let log = record::add(&[], &record::make("keeper", "carry", "carry", &at(10), Value::Object(d)).unwrap()).unwrap();
        (audit(&r, &log), why(start(&r, &log, &ids[3], &at(11))))
    }
    fn pair(id: &str, file: f64) -> Value {
        Value::List(vec![Value::Str(id.to_string()), Value::Number(file)])
    }
    /// A third file's carry: under `agent:a` two keys and the machine `run`, as the SPEC's example.
    fn with_keys(d: &mut BTreeMap<String, Value>) {
        let (a, b, c) = ("a".repeat(64), "b".repeat(64), "c".repeat(64));
        d.insert("file".into(), Value::Number(2.0));
        d.insert("keys".into(), obj(&[("agent:a", obj(&[("k1", Value::List(vec![pair(&a, 1.0), pair(&b, 2.0)])), ("k2", Value::List(vec![pair(&c, 2.0)]))]))]));
        let run = obj(&[("last", Value::Str(b)), ("file", Value::Number(2.0)), ("steps", Value::Number(2.0))]);
        d.insert("machines".into(), obj(&[("agent:a", obj(&[("run", run)]))]));
    }
    /// The object under `field`, then under each name of `path`, changed.
    fn inside(d: &mut BTreeMap<String, Value>, field: &str, path: &[&str], change: &dyn Fn(&mut BTreeMap<String, Value>)) {
        let mut at = d.get_mut(field).expect("the field");
        for name in path {
            let Value::Object(m) = at else { panic!("an object") };
            at = m.get_mut(*name).expect("the name");
        }
        let Value::Object(m) = at else { panic!("an object") };
        change(m);
    }

    #[test]
    fn a_carry_record_of_the_first_form_is_refused_by_name() {
        // The words are the Python keeper's (FIRST_FORM in implementations/python/level-4/keeper).
        let words = "starts with a carry record of the first form, without \"keys\" and \"machines\": no released keeper wrote that form, and this keeper does not read it";
        assert_eq!(FIRST_FORM, words);
        let first = |d: &mut BTreeMap<String, Value>| {
            d.remove("keys");
            d.remove("machines");
        };
        let (check, call) = carry_with(&first);
        assert_eq!(check, found(0, FIRST_FORM));
        assert_eq!(call, "gate: the log does not check out");
        // whatever else is wrong with it, a carry record without both is told by that name
        assert_eq!(carry_with(&|d| { first(d); d.remove("open"); }).0, found(0, FIRST_FORM));
        // one of the two and not the other is not the first form: it is not well formed
        assert_eq!(carry_with(&|d| drop(d.remove("keys"))).0, found(0, BAD_CARRY));
        assert_eq!(carry_with(&|d| drop(d.remove("machines"))).0, found(0, BAD_CARRY));
        // and the second form is read
        assert_eq!(carry_with(&|_| {}), (Check { ok: true, at: None, reason: "" }, "gate: not allowed".to_string()));
    }

    #[test]
    fn keys_and_machines_of_a_carry_record_have_their_shape() {
        let (check, call) = carry_with(&with_keys);
        assert_eq!((check.ok, call.as_str()), (true, "gate: not allowed")); // taken, and the gate answers from it as before
        let (e, f) = ("e".repeat(64), "f".repeat(64));
        let s = |x: &str| Value::Str(x.to_string());
        let list = |x: Vec<Value>| Value::List(x);
        type Change<'a> = Box<dyn Fn(&mut BTreeMap<String, Value>) + 'a>;
        let k1 = |v: Value| -> Change { Box::new(move |d| inside(d, "keys", &["agent:a"], &|m| drop(m.insert("k1".into(), v.clone())))) };
        let run = |name: &'static str, v: Option<Value>| -> Change {
            Box::new(move |d| {
                inside(d, "machines", &["agent:a", "run"], &|m| {
                    drop(match &v {
                        Some(v) => m.insert(name.into(), v.clone()),
                        None => m.remove(name),
                    })
                })
            })
        };
        let changes: Vec<(&str, Change)> = vec![
            ("a file the log does not have yet", k1(list(vec![pair(&e, 3.0)]))),
            ("the file 0", k1(list(vec![pair(&e, 0.0)]))),
            ("a file with a fraction", k1(list(vec![pair(&e, 1.5)]))),
            ("the files of one key going down", k1(list(vec![pair(&f, 2.0), pair(&e, 1.0)]))),
            ("a key with no request", k1(list(vec![]))),
            ("a key that holds no list", k1(obj(&[]))),
            ("a pair that is not an id and a file", k1(list(vec![pair("k1", 1.0)]))),
            ("a pair of three", k1(list(vec![list(vec![s(&e), Value::Number(1.0), Value::Number(1.0)])]))),
            ("a pair that is no list", k1(list(vec![s(&e)]))),
            ("true for the file", k1(list(vec![list(vec![s(&e), Value::Bool(true)])]))),
            ("an asker with no key", Box::new(|d| inside(d, "keys", &[], &|m| drop(m.insert("agent:z".into(), obj(&[])))))),
            ("an asker that is the empty text", Box::new(|d| inside(d, "keys", &[], &|m| drop(m.insert(String::new(), m["agent:a"].clone()))))),
            ("an asker that holds no object", Box::new(|d| inside(d, "keys", &[], &|m| drop(m.insert("agent:z".into(), Value::List(vec![])))))),
            ("the keys as a list", Box::new(|d| drop(d.insert("keys".into(), Value::List(vec![]))))),
            ("no keys", Box::new(|d| drop(d.remove("keys")))),
            ("a machine of no steps", run("steps", Some(Value::Number(0.0)))),
            ("steps with a fraction", run("steps", Some(Value::Number(1.5)))),
            ("a machine with one field more", run("state", Some(s("s9")))),
            ("a machine with one field less", run("steps", None)),
            ("a last step that is no id", run("last", Some(s("s1")))),
            ("a machine in a file the log does not have yet", run("file", Some(Value::Number(3.0)))),
            ("a machine that is no object", Box::new(|d| inside(d, "machines", &["agent:a"], &|m| drop(m.insert("run".into(), Value::Number(2.0)))))),
            ("an asker with no machine", Box::new(|d| inside(d, "machines", &[], &|m| drop(m.insert("agent:z".into(), obj(&[])))))),
            ("a machine of the empty asker", Box::new(|d| inside(d, "machines", &[], &|m| drop(m.insert(String::new(), m["agent:a"].clone()))))),
            ("the machines as a list", Box::new(|d| drop(d.insert("machines".into(), Value::List(vec![]))))),
            ("no machines", Box::new(|d| drop(d.remove("machines")))),
            ("no number of the file before", Box::new(|d| drop(d.remove("file")))),
            ("the file before with the number 0", Box::new(|d| drop(d.insert("file".into(), Value::Number(0.0))))),
        ];
        for (name, change) in &changes {
            let (check, call) = carry_with(&|d| {
                with_keys(d);
                change(d);
            });
            assert_eq!(check, found(0, BAD_CARRY), "{name}");
            assert_eq!(call, "gate: the log does not check out", "{name}");
        }
        // the same file twice under one key is not going down, and two askers may hold the same key
        let twice = k1(list(vec![pair(&e, 2.0), pair(&f, 2.0)]));
        assert!(carry_with(&|d| { with_keys(d); twice(d); }).0.ok);
        assert!(carry_with(&|d| { with_keys(d); inside(d, "keys", &[], &|m| drop(m.insert("agent:b".into(), m["agent:a"].clone()))); }).0.ok);
    }

    // ---- signed requests (13 Dec 2026; SPEC.md, "Signed requests") ----
    // The rules are proved in Lean on a model (`gate_no_self_approval_by_key`,
    // `gate_no_self_decision_by_key`, `gate_a_request_is_signed_for_one_place` in Level3.lean); the
    // code is tested against them here, on the cases of the Python gate (test_gate_askers.py).
    // The keys are test keys, used nowhere else. bo is listed with the asker's own key.

    const SA: &str = "1111111111111111111111111111111111111111111111111111111111111111";
    const SB: &str = "2222222222222222222222222222222222222222222222222222222222222222";
    const SC: &str = "3333333333333333333333333333333333333333333333333333333333333333";
    const ASKER: &str = "agent:a";
    const ANA: &str = "person:ana";
    const BO: &str = "person:bo";
    const D0: &str = "2026-12-13T10:00:00Z";
    const D1: &str = "2026-12-13T10:00:01Z";
    const D2: &str = "2026-12-13T10:00:02Z";

    fn table(pairs: &[(&str, String)]) -> BTreeMap<String, String> {
        pairs.iter().map(|(who, key)| (who.to_string(), key.clone())).collect()
    }
    fn asker_rules() -> Rules {
        let (pa, pb) = (signature::public_key(SA).unwrap(), signature::public_key(SB).unwrap());
        let keys = table(&[(ANA, pb), (BO, pa.clone())]);
        let askers = table(&[(ASKER, pa)]);
        Rules::from([
            ("money".to_string(), Rule { approval: true, approvers: vec![ANA.into(), BO.into()], keys: keys.clone(), askers: askers.clone(), ..Rule::default() }),
            ("looked".to_string(), Rule { check: true, keys, askers, ..Rule::default() }),
            ("free".to_string(), Rule::default()),
        ])
    }
    /// Two values are the same value: `Value` has no `==`, its hash says it.
    fn same(a: &Value, b: &Value) -> bool {
        uncode_level0::hash::hash(a).unwrap() == uncode_level0::hash::hash(b).unwrap()
    }
    fn n(x: f64) -> Value {
        Value::Object(BTreeMap::from([("n".to_string(), Value::Number(x))]))
    }
    /// A request signed with `secret` for the head of `log`, as the asker's own process makes it.
    fn ask(r: &Rules, log: &[Link], who: &str, secret: &str, rule: &str, when: &str, data: Value) -> Result<Vec<Link>, String> {
        let sig = signature::sign(&request_message(&chain::head(log), who, "pay", rule, when, &data), secret).unwrap();
        request_signed(r, log, who, "pay", rule, when, data, &sig)
    }
    fn asked(rule: &str) -> (Rules, Vec<Link>, String) {
        let r = asker_rules();
        let log = ask(&r, &[], ASKER, SA, rule, D0, n(1.0)).unwrap();
        let id = chain::head(&log);
        (r, log, id)
    }

    #[test]
    fn a_signed_request_is_the_one_the_python_gate_takes() {
        let zeros = "0".repeat(64);
        let s = |x: &str| Value::Str(x.to_string());
        let shared = Value::List(vec![s("uncode-gate"), s("request"), s(&zeros), s(ASKER), s("pay"), s("money"), s(D0), n(1.0)]);
        assert!(same(&request_message(&zeros, ASKER, "pay", "money", D0, &n(1.0)), &shared));
        assert_eq!(chain::head(&[]), zeros); // the place of the first record
        let (r, log, id) = asked("money");
        assert!(status(&r, &log, &id) == Ok(Status::Waiting) && audit(&r, &log).ok);
        let Value::Object(entry) = &log[0].entry else { panic!("a record") };
        let Some(Value::Object(d)) = entry.get("detail") else { panic!("a detail") };
        // The signature and the id the Python gate gives for the same request.
        assert!(matches!(d.get("sig"), Some(Value::Str(x)) if x == "e8ca782b47b4b18bad034969bdd0ce53e2675d0347a90110010a444b1e59d286d4a7421e7202988c3ccf3194a5149e41140caed5c07018debe8909c91241d509"));
        assert_eq!(id, "0f324ae3e46ef4c3a4bc97f06c0d42176d7d68b4c08a4e52a00657b346be76c8");
    }

    #[test]
    fn a_request_that_is_unsigned_wrongly_signed_or_from_an_unlisted_asker_is_refused() {
        let r = asker_rules();
        assert_eq!(why(request(&r, &[], ASKER, "pay", "money", D0, n(1.0))), "gate: bad signature");
        assert_eq!(why(ask(&r, &[], ASKER, SC, "money", D0, n(1.0))), "gate: bad signature");
        assert_eq!(why(ask(&r, &[], ASKER, SB, "money", D0, n(1.0))), "gate: bad signature"); // a listed approver's key is not the asker's
        assert_eq!(why(ask(&r, &[], "agent:x", SA, "money", D0, n(1.0))), "gate: no key for asker");
        assert_eq!(why(ask(&r, &[], ANA, SB, "money", D0, n(1.0))), "gate: no key for asker"); // an approver may not ask under this rule
        // The order of the questions: the rule first, then who asks, then the signature.
        assert_eq!(why(ask(&r, &[], "agent:x", SA, "made-up-rule", D0, n(1.0))), "gate: unknown rule");
        let mut few = asker_rules();
        few.get_mut("money").unwrap().needs = 3;
        assert_eq!(why(ask(&few, &[], "agent:x", SA, "money", D0, n(1.0))), "gate: rule asks for more approvers than it lists");
    }

    /// 25 Dec 2026, `gate_keyed_approvers_hold_different_keys` in Level3.lean: ana and cy are
    /// listed with one key under a rule that wants two people.
    #[test]
    fn two_names_with_one_key_count_as_one_approver() {
        const CY: &str = "person:cy";
        let key = |s: &str| signature::public_key(s).unwrap();
        let (mut r, log, id) = asked("money");
        let rule = r.get_mut("money").unwrap();
        (rule.needs, rule.approvers) = (2, vec![ANA.into(), CY.into(), BO.into()]);
        rule.keys = table(&[(ANA, key(SB)), (CY, key(SB)), (BO, key(SC))]);
        let say = |who: &str, when: &str, secret: &str| signature::sign(&approval_message("approval", &id, who, when), secret).unwrap();
        let once = approve_signed(&r, &log, ANA, &id, D1, &say(ANA, D1, SB)).unwrap();
        assert_eq!(why(approve_signed(&r, &once, CY, &id, D2, &say(CY, D2, SB))), "gate: already approved with this key");
        assert!(status(&r, &once, &id) == Ok(Status::Waiting));
        let twice = approve_signed(&r, &once, BO, &id, D2, &say(BO, D2, SC)).unwrap(); // a second key is a second person
        assert!(status(&r, &twice, &id) == Ok(Status::Allowed) && audit(&r, &twice).ok);
    }

    #[test]
    fn a_signature_covers_every_part_of_the_request() {
        let r = asker_rules();
        let good = signature::sign(&request_message(&chain::head(&[]), ASKER, "pay", "money", D0, &n(1.0)), SA).unwrap();
        assert_eq!(why(request_signed(&r, &[], ASKER, "pay", "money", D0, n(1.0), &good)), "accepted");
        assert_eq!(why(request_signed(&r, &[], ASKER, "pay more", "money", D0, n(1.0), &good)), "gate: bad signature");
        assert_eq!(why(request_signed(&r, &[], ASKER, "pay", "money", D1, n(1.0), &good)), "gate: bad signature");
        assert_eq!(why(request_signed(&r, &[], ASKER, "pay", "money", D0, n(2.0), &good)), "gate: bad signature");
        assert_eq!(why(request_signed(&r, &[], ASKER, "pay", "looked", D0, n(1.0), &good)), "gate: bad signature");
    }

    #[test]
    fn a_signed_request_cannot_be_copied_to_another_place() {
        let (r, log, _) = asked("money");
        let first = Record::from_value(&log[0].entry).unwrap();
        let twice = record::add(&log, &first).unwrap(); // the very same record, signature and all, a second time
        assert_eq!(audit(&r, &twice), found(1, "bad signature"));
        let other = request(&r, &[], "agent:z", "look", "free", D0, Value::Nothing).unwrap();
        assert_eq!(audit(&r, &record::add(&other, &first).unwrap()), found(1, "bad signature")); // or in another log
        // The same thing asked again is a new request with a new signature.
        let again = ask(&r, &log, ASKER, SA, "money", D1, n(1.0)).unwrap();
        assert!(audit(&r, &again).ok && requests(&r, &again).unwrap().len() == 2);
        // A signature made for an older head is refused.
        let stale = signature::sign(&request_message(&chain::head(&[]), ASKER, "pay", "money", D1, &n(1.0)), SA).unwrap();
        assert_eq!(why(request_signed(&r, &log, ASKER, "pay", "money", D1, n(1.0), &stale)), "gate: bad signature");
    }

    #[test]
    fn signed_requests_after_other_records_use_the_head_before_them() {
        let r = asker_rules();
        let log = request(&r, &[], "agent:z", "look", "free", D0, Value::Nothing).unwrap();
        let log = ask(&r, &log, ASKER, SA, "money", D1, n(1.0)).unwrap();
        let log = ask(&r, &log, ASKER, SA, "money", D1, n(2.0)).unwrap();
        assert!(audit(&r, &log).ok);
        let rec = |i: usize| Record::from_value(&log[i].entry).unwrap();
        let swapped = record::add(&record::add(&log[..1], &rec(2)).unwrap(), &rec(1)).unwrap(); // the two signed requests in the other order
        assert_eq!(audit(&r, &swapped), found(1, "bad signature"));
    }

    #[test]
    fn whoever_holds_the_askers_key_cannot_approve_or_deny_under_another_name() {
        let (r, log, id) = asked("money");
        // bo's signatures are good ones, made with the key the rule lists for bo: the asker's.
        let own = signature::sign(&approval_message("approval", &id, BO, D1), SA).unwrap();
        assert_eq!(why(approve_signed(&r, &log, BO, &id, D1, &own)), "gate: self approval");
        let no = signature::sign(&approval_message("denial", &id, BO, D1), SA).unwrap();
        assert_eq!(why(deny_signed(&r, &log, BO, &id, D1, &no)), "gate: self approval");
        // A log forged around the gate fails the audit at that record.
        let mut d = BTreeMap::from([("kind".to_string(), Value::Str("approval".into())), ("ref".to_string(), Value::Str(id.clone()))]);
        d.insert("sig".to_string(), Value::Str(own));
        assert_eq!(audit(&r, &slip(&log, BO, "approve", "money", D1, Value::Object(d))), found(1, "self approval"));
        // Someone with another key approves, or denies.
        let other = signature::sign(&approval_message("approval", &id, ANA, D1), SB).unwrap();
        let ended = done(&r, &approve_signed(&r, &log, ANA, &id, D1, &other).unwrap(), &id, D2).unwrap();
        assert!(status(&r, &ended, &id) == Ok(Status::Done) && audit(&r, &ended).ok);
        assert_eq!(chain::head(&ended), "32f00a365c1bdaafbe3aa86ee260b3649230ef9775220d7aa9d60b4a67b5a021"); // as the Python gate
        let other_no = signature::sign(&approval_message("denial", &id, ANA, D1), SB).unwrap();
        assert_eq!(status(&r, &deny_signed(&r, &log, ANA, &id, D1, &other_no).unwrap(), &id), Ok(Status::Denied));
    }

    #[test]
    fn whoever_holds_the_askers_key_cannot_check_under_another_name() {
        let (r, log, id) = asked("looked");
        let own = signature::sign(&check_message(&id, BO, D1, true, &Value::Nothing), SA).unwrap();
        assert_eq!(why(checked(&r, &log, BO, &id, D1, true, Value::Nothing, Some(&own))), "gate: self check");
        let other = signature::sign(&check_message(&id, ANA, D1, true, &Value::Nothing), SB).unwrap();
        assert_eq!(status(&r, &checked(&r, &log, ANA, &id, D1, true, Value::Nothing, Some(&other)).unwrap(), &id), Ok(Status::Allowed));
    }

    #[test]
    fn the_name_is_still_compared() {
        let (pa, pb) = (signature::public_key(SA).unwrap(), signature::public_key(SB).unwrap());
        let r = Rules::from([("m".to_string(), Rule { approval: true, keys: table(&[(ASKER, pb)]), askers: table(&[(ASKER, pa)]), ..Rule::default() })]);
        let log = ask(&r, &[], ASKER, SA, "m", D0, Value::Nothing).unwrap();
        let id = chain::head(&log);
        let sig = signature::sign(&approval_message("approval", &id, ASKER, D1), SB).unwrap();
        assert_eq!(why(approve_signed(&r, &log, ASKER, &id, D1, &sig)), "gate: self approval");
    }

    #[test]
    fn a_rule_without_askers_is_as_before() {
        let r = asker_rules();
        let detail_of = |log: &[Link]| Record::from_value(&log[0].entry).unwrap().detail;
        let plain = request(&r, &[], "agent:z", "look", "free", D0, n(1.0)).unwrap();
        assert!(same(&detail_of(&plain), &detail("request", "data", n(1.0)))); // no sig key appears by itself
        // A signature on a request under such a rule is kept and not read.
        let kept = request_signed(&r, &[], "agent:z", "look", "free", D0, n(1.0), "not even hex").unwrap();
        let Value::Object(d) = detail_of(&kept) else { panic!("a detail") };
        assert!(matches!(d.get("sig"), Some(Value::Str(x)) if x == "not even hex") && audit(&r, &kept).ok);
        // An empty table is no table: anyone asks, unsigned.
        let empty = Rules::from([("m".to_string(), Rule { askers: BTreeMap::new(), ..Rule::default() })]);
        assert!(audit(&empty, &request(&empty, &[], "anyone", "x", "m", D0, Value::Nothing).unwrap()).ok);
        // Two names with one key under `keys`, and no askers: the keys are not compared.
        let mut old = asker_rules();
        old.get_mut("money").unwrap().askers.clear();
        let log = request(&old, &[], ASKER, "pay", "money", D0, n(1.0)).unwrap();
        let id = chain::head(&log);
        let own = signature::sign(&approval_message("approval", &id, BO, D1), SA).unwrap();
        assert_eq!(why(approve_signed(&old, &log, BO, &id, D1, &own)), "accepted");
        // A log signed under askers replays as before against rules that list none.
        let (_, signed, _) = asked("money");
        assert!(audit(&old, &signed).ok);
    }

    #[test]
    fn a_bad_key_in_the_table_refuses_every_request() {
        let r = Rules::from([("m".to_string(), Rule { askers: table(&[(ASKER, "zz".to_string())]), ..Rule::default() })]);
        assert_eq!(why(ask(&r, &[], ASKER, SA, "m", D0, Value::Nothing)), "gate: bad signature");
        // An audit against another key for the asker refuses the old request.
        let (mut swapped, log, _) = asked("money");
        swapped.get_mut("money").unwrap().askers = table(&[(ASKER, signature::public_key(SC).unwrap())]);
        assert_eq!(audit(&swapped, &log), found(0, "bad signature"));
    }

    // A request names the rule it was asked under (24 Dec 2026): the cases of the Python gate's
    // test_gate_stamp.py. Proved in Lean on a model (gate_wrong_stamp_is_refused,
    // gate_stamped_log_is_refused_under_another_rule).
    fn money() -> Rule {
        Rule { approval: true, approvers: vec![ANA.into()], stamped: true, ..Rule::default() }
    }
    fn stamp_rules(money: Rule) -> Rules {
        Rules::from([("money".to_string(), money), ("free".to_string(), Rule::default())])
    }
    /// The detail of the first record of a log.
    fn first_detail(log: &[Link]) -> Value {
        Record::from_value(&log[0].entry).unwrap().detail
    }
    /// A log of one request with its seal right and this detail: only the rules can object.
    fn one_request(rule: &str, stamp: Option<Value>) -> Vec<Link> {
        let mut d = BTreeMap::from([("kind".to_string(), Value::Str("request".into())), ("data".to_string(), Value::Nothing)]);
        if let Some(stamp) = stamp {
            d.insert("stamp".to_string(), stamp);
        }
        record::add(&[], &record::make(ASKER, "pay", rule, D0, Value::Object(d)).unwrap()).unwrap()
    }

    #[test]
    fn the_stamp_of_a_fixed_rule_is_the_same_in_every_language() {
        let fixed = Rule {
            approval: true,
            approvers: vec!["person:ana".into(), "person:bo".into()],
            needs: 2,
            check: true,
            checkers: vec!["person:cy".into()],
            keys: table(&[("person:ana", "aa".to_string()), ("person:bo", "bb".to_string())]),
            askers: table(&[("agent:a", "cc".to_string())]),
            stamped: true,
            log: None,
        };
        assert_eq!(rule_stamp(&fixed), "76603c5a0483ce189063299550e8455425a2ab7d1ea288bb6584d2783fa674ae");
        // needs 0 and 1 both mean one, and the stamp says so
        assert_eq!(rule_stamp(&Rule { needs: 1, ..money() }), rule_stamp(&money()));
    }

    #[test]
    fn a_request_under_a_stamped_rule_carries_the_stamp() {
        let r = stamp_rules(money());
        let log = request(&r, &[], ASKER, "pay", "money", D0, n(1.0)).unwrap();
        let id = chain::head(&log);
        let Value::Object(d) = first_detail(&log) else { panic!("a detail") };
        assert!(matches!(d.get("stamp"), Some(Value::Str(x)) if *x == rule_stamp(&money())) && stamp_for(&r, "money") == Some(rule_stamp(&money())));
        let log = approve(&r, &log, ANA, &id, D1).unwrap();
        assert!(status(&r, &log, &id).unwrap() == Status::Allowed && audit(&r, &log).ok);
        let free = request(&r, &[], ASKER, "look", "free", D0, Value::Nothing).unwrap();
        let Value::Object(d) = first_detail(&free) else { panic!("a detail") };
        assert!(!d.contains_key("stamp") && stamp_for(&r, "free").is_none() && audit(&r, &free).ok);
    }

    #[test]
    fn the_same_log_is_refused_under_a_changed_rule() {
        let log = request(&stamp_rules(money()), &[], ASKER, "pay", "money", D0, n(1.0)).unwrap();
        let changed = [
            Rule { approval: false, ..money() },
            Rule { approvers: vec![ANA.into(), ASKER.into()], ..money() },
            Rule { needs: 2, approvers: vec![ANA.into(), BO.into()], ..money() },
            Rule { check: true, ..money() },
            Rule { keys: table(&[(ANA, "aa".to_string())]), ..money() },
            Rule { stamped: false, ..money() },
        ];
        for other in changed {
            assert_eq!(audit(&stamp_rules(other), &log), found(0, "rule does not match its stamp"));
        }
        // a change to another rule leaves the log good
        let mut other = stamp_rules(money());
        other.get_mut("free").unwrap().approval = true;
        other.insert("new".to_string(), Rule::default());
        assert!(audit(&other, &log).ok);
    }

    #[test]
    fn a_request_without_its_stamp_or_with_another_is_refused() {
        let r = stamp_rules(money());
        assert_eq!(audit(&r, &one_request("money", None)), found(0, "no rule stamp"));
        assert_eq!(audit(&r, &one_request("money", Some(Value::Nothing))), found(0, "no rule stamp"));
        assert_eq!(audit(&r, &one_request("money", Some(Value::Str("0".repeat(64))))), found(0, "rule does not match its stamp"));
        assert_eq!(audit(&r, &one_request("money", Some(Value::Number(7.0)))), found(0, "rule does not match its stamp"));
        // a stamp is held to even under a rule that asks for none
        let good = one_request("free", Some(Value::Str(rule_stamp(&Rule::default()))));
        assert!(audit(&r, &good).ok);
        let mut other = stamp_rules(money());
        other.get_mut("free").unwrap().approval = true;
        assert_eq!(audit(&other, &good), found(0, "rule does not match its stamp"));
    }

    #[test]
    fn with_askers_the_asker_signs_the_stamp_too() {
        let (pa, pb) = (signature::public_key(SA).unwrap(), signature::public_key(SB).unwrap());
        let rule = Rule { askers: table(&[(ASKER, pa)]), keys: table(&[(ANA, pb)]), ..money() };
        let r = Rules::from([("money".to_string(), rule.clone())]);
        let stamp = Value::Str(stamp_for(&r, "money").unwrap());
        let zeros = chain::head(&[]);
        let good = signature::sign(&request_message_stamped(&zeros, ASKER, "pay", "money", D0, &n(1.0), &stamp), SA).unwrap();
        let without = signature::sign(&request_message(&zeros, ASKER, "pay", "money", D0, &n(1.0)), SA).unwrap();
        assert_eq!(why(request_signed(&r, &[], ASKER, "pay", "money", D0, n(1.0), &without)), "gate: bad signature");
        let log = request_signed(&r, &[], ASKER, "pay", "money", D0, n(1.0), &good).unwrap();
        assert!(audit(&r, &log).ok);
        // whoever holds the log cannot move it to a changed rule by writing the new stamp in: the asker signed the old one
        let other = Rule { approvers: vec![ANA.into(), "person:eve".into()], ..rule };
        let changed = Rules::from([("money".to_string(), other.clone())]);
        assert_eq!(audit(&changed, &log), found(0, "rule does not match its stamp"));
        let Value::Object(mut d) = first_detail(&log) else { panic!("a detail") };
        d.insert("stamp".to_string(), Value::Str(rule_stamp(&other)));
        let restamped = record::add(&[], &record::make(ASKER, "pay", "money", D0, Value::Object(d)).unwrap()).unwrap();
        assert_eq!(audit(&changed, &restamped), found(0, "bad signature"));
    }

    // A rule names the log it is for (25 Dec 2026): the cases of the Python gate's test_gate_log.py.
    // Proved in Lean on a model (gate_named_log_is_refused_under_another_name).
    const OURS: &str = "payments-2026";
    const THEIRS: &str = "payments-2027";
    const X0: &str = "2026-12-25T00:00:00Z";
    const X1: &str = "2026-12-25T00:00:01Z";
    const X2: &str = "2026-12-25T00:00:02Z";
    const NOT_ITS_STAMP: &str = "rule does not match its stamp";
    const TWO_LOGS: &str = "rules name more than one log";

    /// The money rule, signed by asker and approver, naming this log or none.
    fn signed_money(name: Option<&str>) -> Rule {
        let (pa, pb) = (signature::public_key(SA).unwrap(), signature::public_key(SB).unwrap());
        Rule { keys: table(&[(ANA, pb)]), askers: table(&[(ASKER, pa)]), log: name.map(str::to_string), ..money() }
    }
    /// The request to pay added to a log, with the asker's signature where the rule lists askers.
    fn pay(r: &Rules, log: &[Link], when: &str) -> Result<Vec<Link>, String> {
        let after = chain::head(log);
        let message = match stamp_for(r, "money") {
            Some(stamp) => request_message_stamped(&after, ASKER, "pay", "money", when, &n(1.0), &Value::Str(stamp)),
            None => request_message(&after, ASKER, "pay", "money", when, &n(1.0)),
        };
        if r["money"].askers.is_empty() {
            return request(r, log, ASKER, "pay", "money", when, n(1.0));
        }
        request_signed(r, log, ASKER, "pay", "money", when, n(1.0), &signature::sign(&message, SA).unwrap())
    }
    fn ana_approves(r: &Rules, log: &[Link], id: &str) -> Vec<Link> {
        let sig = signature::sign(&approval_message("approval", id, ANA, X1), SB).unwrap();
        approve_signed(r, log, ANA, id, X1, &sig).unwrap()
    }
    /// A log with the request to pay and its approval, and the id of the request.
    fn paid(r: &Rules) -> (Vec<Link>, String) {
        let log = pay(r, &[], X0).unwrap();
        let id = chain::head(&log);
        (ana_approves(r, &log, &id), id)
    }
    /// These records in a new empty log: every seal is computed again.
    fn rebuilt(records: &[Record]) -> Vec<Link> {
        records.iter().fold(Vec::new(), |log, r| record::add(&log, r).unwrap())
    }
    fn records(log: &[Link]) -> Vec<Record> {
        log.iter().map(|link| Record::from_value(&link.entry).unwrap()).collect()
    }
    /// The record with one text of its detail written over.
    fn written(r: &Record, field: &str, text: &str) -> Record {
        let Value::Object(mut d) = r.detail.clone() else { panic!("a detail") };
        d.insert(field.to_string(), Value::Str(text.to_string()));
        Record { detail: Value::Object(d), ..r.clone() }
    }
    fn detail_text(log: &[Link], at: usize, field: &str) -> Option<String> {
        let Value::Object(d) = &records(log)[at].detail else { panic!("a detail") };
        match d.get(field) {
            Some(Value::Str(s)) => Some(s.clone()),
            _ => None,
        }
    }

    #[test]
    fn the_stamp_of_a_fixed_rule_that_names_a_log_is_the_same_in_every_language() {
        let fixed = Rule {
            approvers: vec![ANA.into(), BO.into()],
            needs: 2,
            check: true,
            checkers: vec!["person:cy".into()],
            keys: table(&[(ANA, "aa".to_string()), (BO, "bb".to_string())]),
            askers: table(&[(ASKER, "cc".to_string())]),
            log: Some(OURS.into()),
            ..money()
        };
        assert_eq!(rule_stamp(&fixed), "a28fcbff59169693a67b09ee112693392621195eaff5c3f1cfb6d03a679c83ae");
        assert_eq!(rule_stamp(&Rule { log: None, ..fixed }), "76603c5a0483ce189063299550e8455425a2ab7d1ea288bb6584d2783fa674ae");
    }

    #[test]
    fn a_request_under_a_rule_that_names_its_log_is_the_one_the_python_gate_takes() {
        let (ours, theirs) = (stamp_rules(signed_money(Some(OURS))), stamp_rules(signed_money(Some(THEIRS))));
        assert_eq!(stamp_for(&ours, "money").unwrap(), "c7a45ef433b0c0fbbd6186c464563c0746b470cffb9ecd9bafaca1740a50b8e8");
        assert_eq!(stamp_for(&theirs, "money").unwrap(), "593262f80026c4f1a8ad58cf8f8e4c7b8eccc4f3c31d94708e116c2c9aba28ba");
        assert_eq!(stamp_for(&stamp_rules(signed_money(None)), "money").unwrap(), "af9ed3a35358a400819b09b476d64cdc56b995902f570d4f72b99b79e6518f3f");
        let (log, id) = paid(&ours);
        assert_eq!(detail_text(&log, 0, "sig").unwrap(), "5d2e20f280d2db86aa300d2571149e14e1d8cecb8b62f8c67b36b42d204224fc3b18f9e05dcc35bd3be9459060c7c9fd8c906f97b00575250f135c45bc80c401");
        assert_eq!(detail_text(&log, 1, "sig").unwrap(), "f7fa48eaaebe446406ea20ab63a82855154cea9ca37edf3a41120fc3f217c300124ab98654ea7f2a8d206494b77ad9cbdfd2fa39c0db1e61c63980776c3ded0b");
        assert_eq!(id, "7d99112fd98a4e3a03291681ab88b05be7ffc2db6f5665217344c2bc8d6a8b64");
        assert_eq!(chain::head(&log), "5a92c96d686a0d7dad00b369029980ffbab297d57f5d3bd936029ea080d5b1de");
        assert!(status(&ours, &log, &id) == Ok(Status::Allowed) && audit(&ours, &log).ok);
        assert_eq!(audit(&theirs, &log), found(0, NOT_ITS_STAMP));
        // a name is compared character for character
        for other in ["Payments-2026", "payments-2026 ", " payments-2026", "payments-2026\n"] {
            let other = stamp_rules(signed_money(Some(other)));
            assert!(audit(&other, &paid(&other).0).ok);
            assert_eq!(audit(&other, &log), found(0, NOT_ITS_STAMP));
        }
    }

    #[test]
    fn the_start_of_a_log_copied_into_a_log_of_another_name_is_refused() {
        let (ours, theirs) = (stamp_rules(signed_money(Some(OURS))), stamp_rules(signed_money(Some(THEIRS))));
        let (log, id) = paid(&ours);
        let copy = rebuilt(&records(&log));
        assert_eq!(audit(&theirs, &rebuilt(&records(&log)[..1])), found(0, NOT_ITS_STAMP)); // the request alone
        assert_eq!(audit(&theirs, &copy), found(0, NOT_ITS_STAMP)); // with its approval
        assert_eq!(status(&theirs, &copy, &id), Err("gate: the log does not check out".to_string()));
        assert_eq!(why(start(&theirs, &copy, &id, X2)), "gate: the log does not check out");
        // an unsigned first record, then the signed request and its approval
        let free = request(&ours, &[], "agent:z", "look", "free", X0, Value::Nothing).unwrap();
        let asked = pay(&ours, &free, X0).unwrap();
        let after_free = ana_approves(&ours, &asked, &chain::head(&asked));
        assert!(audit(&ours, &after_free).ok);
        assert_eq!(audit(&theirs, &rebuilt(&records(&after_free))), found(1, NOT_ITS_STAMP));
        // the whole log, handed over with the rules of another
        let ended = done(&ours, &start(&ours, &log, &id, X2).unwrap(), &id, X2).unwrap();
        assert!(audit(&ours, &ended).ok);
        assert_eq!(audit(&theirs, &ended), found(0, NOT_ITS_STAMP));
    }

    #[test]
    fn the_copied_request_with_the_other_stamp_written_in_is_refused_by_a_signature() {
        let (ours, theirs) = (stamp_rules(signed_money(Some(OURS))), stamp_rules(signed_money(Some(THEIRS))));
        let stamp = stamp_for(&theirs, "money").unwrap();
        let moved = written(&records(&paid(&ours).0)[0], "stamp", &stamp);
        assert_eq!(audit(&theirs, &rebuilt(&[moved])), found(0, "bad signature"));
        // no askers: nobody signed the request, and the approval was signed for the id it had
        let no_askers = |name| stamp_rules(Rule { askers: BTreeMap::new(), ..signed_money(Some(name)) });
        let (ours, theirs) = (no_askers(OURS), no_askers(THEIRS));
        let old = records(&paid(&ours).0);
        let moved = written(&old[0], "stamp", &stamp_for(&theirs, "money").unwrap());
        let asked = rebuilt(std::slice::from_ref(&moved));
        assert!(audit(&theirs, &asked).ok);
        let pointed = written(&old[1], "ref", &chain::head(&asked));
        assert_eq!(audit(&theirs, &rebuilt(&[moved.clone(), pointed])), found(1, "bad signature"));
        assert_eq!(audit(&theirs, &rebuilt(&[moved, old[1].clone()])), found(1, "no such request"));
    }

    #[test]
    fn a_log_asked_under_a_name_and_the_same_rule_without_one_refuse_each_other() {
        let (ours, none) = (stamp_rules(signed_money(Some(OURS))), stamp_rules(signed_money(None)));
        let bare = stamp_rules(Rule { stamped: false, ..signed_money(None) });
        assert!(audit(&none, &paid(&none).0).ok && audit(&bare, &paid(&bare).0).ok);
        assert_eq!(audit(&none, &paid(&ours).0), found(0, NOT_ITS_STAMP));
        assert_eq!(audit(&bare, &paid(&ours).0), found(0, NOT_ITS_STAMP)); // a stamp is held to under any rule
        assert_eq!(audit(&ours, &paid(&none).0), found(0, NOT_ITS_STAMP));
        assert_eq!(audit(&ours, &paid(&bare).0), found(0, "no rule stamp")); // a log with no stamps at all
    }

    #[test]
    fn one_table_of_rules_is_for_one_log() {
        let ours = stamp_rules(signed_money(Some(OURS)));
        let beside = |other: Rule| {
            let mut r = ours.clone();
            r.insert("other".to_string(), other);
            r
        };
        let (log, _) = paid(&ours);
        let both = beside(signed_money(Some(THEIRS)));
        assert_eq!(audit(&both, &log), found(0, TWO_LOGS));
        assert_eq!(why(pay(&both, &[], X0)), "gate: rules name more than one log");
        assert_eq!(why(request(&both, &[], ASKER, "pay", "other", X0, Value::Nothing)), "gate: rules name more than one log");
        // a request under a rule that names no log is not touched by the names of the others
        let free = request(&both, &[], "agent:z", "look", "free", X0, Value::Nothing).unwrap();
        assert!(audit(&both, &free).ok);
        assert_eq!(why(pay(&both, &free, X0)), "gate: rules name more than one log");
        // rules that name the same log, or none, stand beside a named one
        let stamped = |name: Option<&str>| Rule { stamped: true, log: name.map(str::to_string), ..Rule::default() };
        for other in [Rule { approval: true, ..Rule::default() }, stamped(None), stamped(Some(OURS))] {
            let r = beside(other);
            assert!(audit(&r, &log).ok && audit(&r, &request(&r, &log, ASKER, "look", "other", X2, Value::Nothing).unwrap()).ok);
        }
        // a log that is not a name is not counted: that rule is refused when it is used
        let r = beside(stamped(Some("")));
        assert!(audit(&r, &log).ok);
        assert_eq!(why(request(&r, &log, ASKER, "look", "other", X2, Value::Nothing)), "gate: rule is not well formed");
    }

    #[test]
    fn a_log_that_is_no_name_or_stands_on_a_rule_without_a_stamp_is_refused() {
        let ours = stamp_rules(signed_money(Some(OURS)));
        let (log, _) = paid(&ours);
        let empty = signed_money(Some(""));
        // U+FFFD is how the other languages read what is not valid text, so it is in no name
        let replaced = signed_money(Some("a\u{FFFD}"));
        assert!(audit(&Rules::from([("money".to_string(), ours["money"].clone()), ("other".to_string(), replaced.clone())]), &log).ok);
        let unstamped = Rule { stamped: false, ..signed_money(Some(OURS)) };
        let bare = Rule { log: Some(OURS.into()), ..Rule::default() };
        for bad in [empty, replaced, unstamped, bare] {
            let r = stamp_rules(bad);
            assert_eq!(stamp_for(&r, "money"), None);
            assert_eq!(why(pay(&r, &[], X0)), "gate: rule is not well formed");
            assert_eq!(audit(&r, &log), found(0, "rule is not well formed"));
        }
    }

    #[test]
    fn the_order_of_the_reasons() {
        let no_stamp = one_request("money", None);
        let both = |money: Rule| Rules::from([("money".to_string(), money), ("other".to_string(), signed_money(Some(THEIRS)))]);
        let short = Rule { needs: 2, ..signed_money(Some(OURS)) };
        assert_eq!(audit(&both(Rule { stamped: false, ..short.clone() }), &no_stamp), found(0, "rule is not well formed"));
        assert_eq!(audit(&both(short), &no_stamp), found(0, "rule asks for more approvers than it lists"));
        assert_eq!(audit(&both(signed_money(Some(OURS))), &no_stamp), found(0, TWO_LOGS));
        assert_eq!(audit(&stamp_rules(signed_money(Some(OURS))), &no_stamp), found(0, "no rule stamp"));
    }

    #[test]
    fn the_same_copy_under_the_same_name_is_accepted_and_only_a_head_that_moved_on_tells() {
        // The known limit (SPEC.md, "What this leaves open"): the copy is, value for value, the log
        // as it once was, and the gate sees only the rules and the log. The request reads allowed a
        // second time. Only the head kept elsewhere tells the two apart, and only once the first log
        // has gone on.
        let ours = stamp_rules(signed_money(Some(OURS)));
        let (log, id) = paid(&ours);
        let ended = done(&ours, &start(&ours, &log, &id, X2).unwrap(), &id, X2).unwrap();
        let copy = rebuilt(&records(&ended)[..2]);
        assert!(audit(&ours, &copy).ok && status(&ours, &copy, &id) == Ok(Status::Allowed));
        assert!(chain::head(&copy) == chain::head(&log) && chain::head(&copy) != chain::head(&ended));
    }

    /// The carry record after a stamped request and a free one, its open rows changed by `change`.
    fn stamped_carry(second: bool, change: &dyn Fn(&mut Vec<Value>)) -> Vec<Link> {
        let r = stamp_rules(money());
        let log = request(&r, &[], ASKER, "pay", "money", D0, n(1.0)).unwrap();
        let log = request(&r, &log, ASKER, "look", "free", D0, Value::Nothing).unwrap();
        let next = carry_after(&r, &log, D1, second);
        let Value::Object(mut d) = first_detail(&next) else { panic!("a detail") };
        if let Some(Value::List(open)) = d.get_mut("open") {
            change(open);
        }
        record::add(&[], &record::make("keeper", "carry", "carry", D1, Value::Object(d)).unwrap()).unwrap()
    }
    fn set(row: &mut Value, stamp: Option<Value>) {
        let Value::Object(m) = row else { panic!("a row") };
        match stamp {
            Some(stamp) => m.insert("stamp".to_string(), stamp),
            None => m.remove("stamp"),
        };
    }

    // 27 Dec 2026: the new file passed the audit, and what was approved under a rule could still be
    // started after the rule was taken away. A single file refuses the request itself.
    #[test]
    fn a_carried_request_whose_rule_is_gone_is_refused_as_in_a_single_file() {
        for stamped in [false, true] {
            let rule = Rule { approval: true, approvers: vec![ANA.into()], stamped, ..Rule::default() };
            let good = Rules::from([("x".to_string(), rule), ("y".to_string(), Rule::default())]);
            let gone = Rules::from([("y".to_string(), Rule::default())]);
            let waiting = request(&good, &[], ASKER, "w", "x", D0, Value::Nothing).unwrap();
            let id = chain::head(&waiting);
            let approved = approve(&good, &waiting, ANA, &id, D0).unwrap();
            let started = start(&good, &approved, &id, D0).unwrap();
            let want = if stamped { "rule does not match its stamp" } else { "unknown rule" };
            for second in [false, true] {
                for log in [&waiting, &approved, &started] {
                    let next = carry_after(&good, log, D1, second);
                    assert!(audit(&good, &next).ok);
                    assert_eq!(audit(&gone, log), found(0, "unknown rule"));
                    assert_eq!(audit(&gone, &next), found(0, want), "{} records", log.len());
                    // nothing else goes on in this log either
                    for call in [approve(&gone, &next, ANA, &id, D1), start(&gone, &next, &id, D1), done(&gone, &next, &id, D1), request(&gone, &next, ASKER, "w", "y", D1, Value::Nothing)] {
                        assert_eq!(why(call), "gate: the log does not check out");
                    }
                }
                // what has finished needs its rule no more
                assert!(audit(&gone, &carry_after(&good, &done(&good, &started, &id, D0).unwrap(), D1, second)).ok);
            }
        }
    }

    // 27 Dec 2026: the new file passed the audit under a rule that is there and is not well formed,
    // and what was approved under it before could be started. A single file refuses the request itself.
    #[test]
    fn a_carried_request_under_a_rule_that_is_not_well_formed_is_refused() {
        let plain = Rule { approval: true, approvers: vec![ANA.into()], ..Rule::default() };
        let stamped = Rule { stamped: true, ..plain.clone() };
        let no_name = Rule { log: Some("a\u{FFFD}".into()), ..stamped.clone() };
        let cases = [
            (plain.clone(), Rule { needs: MAX_COUNT as usize + 1, ..plain.clone() }, "rule is not well formed"),
            (plain.clone(), Rule { log: Some("payments".into()), ..plain.clone() }, "rule is not well formed"),
            (plain, no_name.clone(), "rule is not well formed"),
            // the stamp leaves out a log that is no name, so the stamp of the two rules is one
            (stamped, no_name, "rule does not match its stamp"),
        ];
        for (n, (was, now, want)) in cases.into_iter().enumerate() {
            let rules = |x: Rule| Rules::from([("x".to_string(), x), ("y".to_string(), Rule::default())]);
            let (good, bad) = (rules(was), rules(now));
            let waiting = request(&good, &[], ASKER, "w", "x", D0, Value::Nothing).unwrap();
            let id = chain::head(&waiting);
            let approved = approve(&good, &waiting, ANA, &id, D0).unwrap();
            let started = start(&good, &approved, &id, D0).unwrap();
            for second in [false, true] {
                for log in [&waiting, &approved, &started] {
                    let next = carry_after(&good, log, D1, second);
                    assert!(audit(&good, &next).ok);
                    assert_eq!(audit(&bad, log), found(0, "rule is not well formed"), "case {n}");
                    assert_eq!(audit(&bad, &next), found(0, want), "case {n}, {} records", log.len());
                    for call in [approve(&bad, &next, ANA, &id, D1), start(&bad, &next, &id, D1), done(&bad, &next, &id, D1)] {
                        assert_eq!(why(call), "gate: the log does not check out");
                    }
                }
                // what has finished needs its rule no more
                assert!(audit(&bad, &carry_after(&good, &done(&good, &started, &id, D0).unwrap(), D1, second)).ok);
            }
        }
    }

    #[test]
    fn a_carried_request_keeps_the_stamp_of_its_rule() {
        for second in [false, true] {
            let r = stamp_rules(money());
            let next = stamped_carry(second, &|_| {});
            let rows = requests(&r, &next).unwrap();
            assert!(audit(&r, &next).ok && rows[0].stamp == Some(rule_stamp(&money())) && rows[1].stamp.is_none());
            // the new file alone is refused under a changed rule
            let other = stamp_rules(Rule { approvers: vec![ANA.into(), "person:eve".into()], ..money() });
            assert_eq!(audit(&other, &next), found(0, "rule does not match its stamp"));
            assert_eq!(audit(&r, &stamped_carry(second, &|open| set(&mut open[0], None))), found(0, "no rule stamp"));
            assert_eq!(audit(&r, &stamped_carry(second, &|open| set(&mut open[0], Some(Value::Nothing)))), found(0, "carry record is not well formed"));
            assert_eq!(audit(&r, &stamped_carry(second, &|open| set(&mut open[0], Some(Value::Number(7.0))))), found(0, "rule does not match its stamp"));
            assert_eq!(audit(&r, &stamped_carry(second, &|open| set(&mut open[1], Some(Value::Str(rule_stamp(&money())))))), found(0, "rule does not match its stamp"));
        }
    }

    // 24 Dec 2026, found by comparing the stamps of 400 odd rules in Python and TypeScript: a
    // count above the largest whole number every language reads alike gave the rule two stamps.
    #[test]
    fn a_count_above_the_largest_safe_whole_number_is_refused() {
        for stamped in [true, false] {
            let r = Rules::from([("r".to_string(), Rule { approval: true, needs: 1 << 53, stamped, ..Rule::default() })]);
            assert_eq!(why(request(&r, &[], ASKER, "pay", "r", D0, Value::Nothing)), "gate: rule is not well formed");
        }
        let top = Rules::from([("r".to_string(), Rule { approval: true, needs: (1 << 53) - 1, ..Rule::default() })]);
        assert!(audit(&top, &request(&top, &[], ASKER, "pay", "r", D0, Value::Nothing).unwrap()).ok);
    }
}
