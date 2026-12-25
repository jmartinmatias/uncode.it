//! Rust gate on the cases of scripts/gate_diff.py, one per line in the Lean driver's form:
//! "<needs> <need> <check> <approvers> <checkers> ; <events>", where approvers and checkers are
//! "*" or actor numbers joined by commas, and an event is a kind letter, an actor, and for a check
//! "+" or "-". Each event is added as a raw record and kept only if the gate's audit accepts the
//! log, as the TypeScript driver does. Prints one line per case: "n" or "y:<status>" per event.
//! With keys (13 Dec 2026): a sixth word before the " ; ", the public key of each actor joined by
//! commas, and after the events " ; " and the signatures: the request's, then one per event, "-" for none.
use std::collections::BTreeMap;
use std::io::{self, BufRead, Write};
use uncode_level0::is_type::Value;
use uncode_level1::chain;
use uncode_level2::record;
use uncode_level3::gate::{self, Rule};

fn who_list(text: &str) -> Vec<String> {
    if text == "*" {
        Vec::new()
    } else {
        text.split(',').map(|a| format!("p{a}")).collect()
    }
}

fn when(i: usize) -> String {
    format!("2026-11-28T10:{:02}:{:02}Z", i / 60, i % 60)
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, rest) = line.split_once(" ; ").expect("a case");
        let (events, sigs) = match rest.split_once(" ; ") {
            Some((events, sigs)) => (events, sigs.split(' ').collect::<Vec<&str>>()),
            None => (rest, Vec::new()),
        };
        let f: Vec<&str> = head.split(' ').collect();
        let public: Vec<&str> = if f.len() > 5 { f[5].split(',').collect() } else { Vec::new() };
        let rule = Rule {
            keys: public.iter().enumerate().map(|(a, k)| (format!("p{a}"), k.to_string())).collect(),
            askers: public.first().map(|k| ("p0".to_string(), k.to_string())).into_iter().collect(),
            approval: f[0] == "1",
            needs: f[1].parse().expect("a count"),
            check: f[2] == "1",
            approvers: who_list(f[3]),
            checkers: who_list(f[4]),
            ..Rule::default()
        };
        let rules: gate::Rules = BTreeMap::from([("r".to_string(), rule)]);
        let mut log = match sigs.first() {
            Some(sig) => gate::request_signed(&rules, &[], "p0", "act", "r", &when(0), Value::Nothing, sig),
            None => gate::request(&rules, &[], "p0", "act", "r", &when(0), Value::Nothing),
        }
        .expect("a request");
        let id = chain::head(&log);
        let mut answers = Vec::new();
        for (i, e) in events.split(' ').filter(|e| !e.is_empty()).enumerate() {
            let kind = match &e[..1] {
                "a" => "approval",
                "d" => "denial",
                "c" => "check",
                "s" => "start",
                "o" => "done",
                _ => "failure",
            };
            let word = match kind {
                "approval" => "approve",
                "denial" => "deny",
                "failure" => "fail",
                same => same,
            };
            let actor = e[1..].trim_end_matches(['+', '-']);
            let mut detail = BTreeMap::from([("kind".to_string(), Value::Str(kind.into())), ("ref".to_string(), Value::Str(id.clone()))]);
            if kind == "check" {
                detail.insert("passed".into(), Value::Bool(e.ends_with('+')));
                detail.insert("evidence".into(), Value::Nothing);
            }
            if let Some(sig) = sigs.get(i + 1).filter(|s| **s != "-") {
                detail.insert("sig".into(), Value::Str(sig.to_string()));
            }
            let next = record::make(&format!("p{actor}"), word, "r", &when(i + 1), Value::Object(detail)).and_then(|r| record::add(&log, &r));
            match next {
                Ok(next) if gate::audit(&rules, &next).ok => {
                    log = next;
                    answers.push(format!("y:{}", gate::status(&rules, &log, &id).map(|s| s.name()).unwrap_or("error")));
                }
                _ => answers.push("n".to_string()),
            }
        }
        writeln!(out, "{}", answers.join(" ")).expect("write");
    }
}
