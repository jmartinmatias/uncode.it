//! Rust governor model on the cases of scripts/governor_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/GovernorDiff.lean) reads them. A cascade line is `<cascade depth> ; p <name>
//! <deps> ; ... ; c <root> ; ...`; a line that starts with `L` is a new governor and what it is
//! asked (`a`, `e`, `d`, `r`, `s`, `u`: add, evolve and deprecate a rule, register and resolve a
//! conflict, audit). Prints what the Lean driver prints for each line.
use std::io::{self, BufRead, Write};
use uncode_level8::governor::{cascade, count, find, findings, heard, passed, try_op, Audited, Check, Op, Prim, RuleStatus, State};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

fn dash(xs: Vec<String>) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(",") }
}

fn run_cascade(parts: &[&str]) -> String {
    let depth: usize = parts[0].trim().parse().expect("a depth");
    let mut g: Vec<Prim> = Vec::new();
    let mut roots: Vec<u32> = Vec::new();
    for part in &parts[1..] {
        let w: Vec<&str> = part.split_whitespace().collect();
        match w[0] {
            "p" => g.push(Prim { name: w[1].parse().expect("a name"), deps: nums(w[2]) }),
            "c" => roots.push(w[1].parse().expect("a root")),
            _ => {}
        }
    }
    let mut reached = 0;
    let mut said: Vec<String> = Vec::new();
    for r in roots {
        if !g.iter().any(|p| p.name == r) {
            said.push("bad".to_string());
            continue;
        }
        // by distance, then by name as text, as the code orders names
        let mut c = cascade(&g, r, depth);
        c.sort_by_key(|&(m, d)| (d, m.to_string()));
        reached += usize::from(!c.is_empty());
        said.push(dash(c.iter().map(|(m, d)| format!("{m}:{d}")).collect()));
    }
    format!("{} # {}", said.join(" ; "), reached)
}

/// The check a word names; `x` (or anything else) is not a function at all. A check that fails to
/// run or gives no verdict counts as failed.
fn check(w: &str) -> Option<Check> {
    match w {
        "all" | "throw" | "junk" => Some(Check::Always),
        "none" => Some(Check::Never),
        _ => w.strip_prefix("lt.").and_then(|t| t.parse().ok()).map(Check::Below),
    }
}

fn run_life(parts: &[&str]) -> String {
    let mut s = State::default();
    let mut said: Vec<String> = Vec::new();
    for part in parts {
        let w: Vec<&str> = part.split_whitespace().collect();
        let id = || w[1].parse::<usize>().expect("an id");
        // the operation, and whether what it names was never made (then a refusal reads `missing`)
        let (op, missing) = match w[0] {
            "a" => (Op::Add { ok: w[1] == "n" && check(w[2]).is_some(), check: check(w[2]).unwrap_or(Check::Never) }, false),
            "e" => (Op::Evolve { id: id(), ok: check(w[2]).is_some(), check: check(w[2]).unwrap_or(Check::Never) }, find(&s, id()).is_none()),
            "d" => (Op::Deprecate { id: id() }, find(&s, id()).is_none()),
            "r" => (Op::Register { prims: nums(w[1]), ok: w[2] == "g" }, false),
            "s" => (Op::Resolve { id: id(), ok: w[2] == "g" }, !s.conflicts.iter().any(|c| c.id == id())),
            _ => {
                let prims = if w[1] == "-" {
                    Vec::new()
                } else {
                    w[1].split(',')
                        .map(|x| {
                            let (n, sc) = x.split_once(':').expect("name:score");
                            Audited { name: n.parse().expect("a name"), score: sc.parse().expect("a score") }
                        })
                        .collect()
                };
                (Op::Audit { prims }, false)
            }
        };
        let announced = dash(heard(&s, &op).iter().map(|e| e.to_string()).collect());
        match try_op(&s, &op) {
            None => said.push(format!("{} {}", if missing { "missing" } else { "refused" }, announced)),
            Some(t) => {
                let text = match &op {
                    Op::Add { .. } => format!("+{}", t.rules.len()),
                    Op::Evolve { .. } => format!("+{}v{}", t.rules.len(), t.rules.last().map(|r| r.version).unwrap_or(0)),
                    Op::Register { .. } => format!("+{}", t.conflicts.len()),
                    Op::Deprecate { .. } | Op::Resolve { .. } => "ok".to_string(),
                    Op::Audit { prims } => {
                        let found = findings(&s, prims);
                        format!("{} p{} f{}", dash(found.iter().map(|(i, p)| format!("{}@{}", i, p.name)).collect()), passed(&s, prims), found.len())
                    }
                };
                said.push(format!("{text} {announced}"));
                s = t;
            }
        }
    }
    let st = |x: RuleStatus| match x {
        RuleStatus::Active => "a",
        RuleStatus::Deprecated => "d",
        RuleStatus::Superseded => "s",
    };
    said.push(format!(
        "S {} {} {},{},{},{},{}",
        dash(s.rules.iter().map(|r| format!("{}:{}:{}", r.id, r.version, st(r.status))).collect()),
        dash(s.conflicts.iter().map(|c| format!("{}:{}", c.id, if c.resolved { "r" } else { "u" })).collect()),
        count(&s, RuleStatus::Active),
        s.rules.len(),
        s.conflicts.len(),
        s.conflicts.iter().filter(|c| c.resolved).count(),
        s.audits
    ));
    said.join(" ; ")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let parts: Vec<&str> = line.split(';').map(|p| p.trim()).filter(|p| !p.is_empty()).collect();
        let row = if parts[0] == "L" { run_life(&parts[1..]) } else { run_cascade(&parts) };
        writeln!(out, "{row}").expect("write");
    }
}
