//! Rust philosopher model on the cases of scripts/philosopher_diff.py, one per line, as the Lean
//! driver (proofs/lean/diff/PhilosopherDiff.lean) reads them: `<depth> <budget> ; P <primitive>/... ;
//! R <rule>/... ; <op> ; ...`, a primitive `name:level:deps:essential`, a rule `name:applies`, the
//! ops `r <t>` (remove), `m <a> <b>` (merge), `x <t> <l>` (move), `q` (the questions), `p <change>...`
//! (a proposal) and `n` (how many simulations and proposals are kept).
//! Prints the answer of each op, ` ; ` between them. What is kept, and that a change on a name that
//! is no primitive is refused, are the driver's to say, as in the Lean driver.
use std::io::{self, BufRead, Write};
use uncode_level9::philosopher::{
    candidates, cascade, impact, layers, merge_affected, merge_deps, merge_eliminated, move_impact, rank, recommend, violations, worst, Kind, Prim,
    Recommendation, Rule,
};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

fn dots(xs: &[u32]) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(".") }
}

struct Sys {
    depth: usize,
    budget: usize,
    prims: Vec<Prim>,
    rules: Vec<Rule>,
}

/// One change: its answer and its impact, or nothing when the philosopher refuses it.
fn change(s: &Sys, letter: &str, c: &[u32]) -> Option<(String, u32)> {
    let n = s.prims.len();
    let known = |t: u32| s.prims.iter().any(|p| p.name == t);
    match (letter, c) {
        ("r", &[t]) if known(t) => {
            let ls = layers(&s.prims, s.depth, t);
            let a = cascade(&s.prims, s.depth, t);
            let i = impact(a.len(), n);
            Some((format!("{}|{}|{}|{}", dots(&a), ls.len(), ls.first().map(|l| l.len()).unwrap_or(0), i), i))
        }
        ("m", &[a, b]) if known(a) && known(b) && a != b => {
            let af = merge_affected(&s.prims, a, b);
            let i = impact(af.len(), n);
            Some((format!("{}|{}|{}|{}", dots(&af), dots(&merge_deps(&s.prims, a, b)), merge_eliminated(&s.prims, a, b), i), i))
        }
        ("x", &[t, l]) if known(t) => {
            let rs: Vec<u32> = s.rules.iter().filter(|r| r.applies.contains(&t)).map(|r| r.name).collect();
            let i = move_impact(&s.prims, t, l);
            Some((format!("{}|{}|{}", dots(&violations(&s.prims, t, l)), dots(&rs), i), i))
        }
        _ => None,
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let head: Vec<usize> = parts.next().expect("a head").split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let mut s = Sys { depth: head[0], budget: head[1], prims: Vec::new(), rules: Vec::new() };
        let (mut sims, mut props) = (0, 0);
        let mut said: Vec<String> = Vec::new();
        for part in parts {
            let w: Vec<&str> = part.split_whitespace().collect();
            match w[0] {
                "P" => {
                    for x in w[1].split('/') {
                        let p: Vec<&str> = x.split(':').collect();
                        s.prims.push(Prim { name: p[0].parse().expect("a name"), level: p[1].parse().expect("a level"), deps: nums(p[2]), essential: p[3] == "1" });
                    }
                }
                "R" => {
                    for x in w[1].split('/') {
                        let (n, a) = x.split_once(':').expect("name:applies");
                        s.rules.push(Rule { name: n.parse().expect("a name"), applies: nums(a) });
                    }
                }
                "q" => {
                    let asked = rank(s.budget, &candidates(&s.prims, &s.rules, s.depth));
                    let one = |q: &uncode_level9::philosopher::Question| {
                        let k = match q.kind {
                            Kind::Foundation => "f",
                            Kind::Necessity => "n",
                            Kind::Redundancy => "d",
                            Kind::Missing => "m",
                            Kind::Coherence => "c",
                        };
                        format!("{}:{}:{}:{}", k, q.target, q.other, q.weight)
                    };
                    said.push(if asked.is_empty() { "-".to_string() } else { asked.iter().map(one).collect::<Vec<_>>().join(",") });
                }
                "n" => said.push(format!("{sims}/{props}")),
                "p" => {
                    let done: Vec<Option<(String, u32)>> = w[1..]
                        .iter()
                        .map(|c| {
                            let mut it = c.split('.');
                            let letter = it.next().unwrap_or("");
                            change(&s, letter, &it.filter_map(|x| x.parse().ok()).collect::<Vec<u32>>())
                        })
                        .collect();
                    if done.is_empty() || done.iter().any(|d| d.is_none()) {
                        said.push("refused".to_string());
                    } else {
                        let worst_of = worst(&done.iter().flatten().map(|d| d.1).collect::<Vec<u32>>());
                        let word = match recommend(worst_of) {
                            Recommendation::Proceed => "proceed",
                            Recommendation::Defer => "defer",
                            Recommendation::Reject => "reject",
                        };
                        sims += done.len();
                        props += 1;
                        said.push(format!("{worst_of}:{word}"));
                    }
                }
                letter => match change(&s, letter, &w[1..].iter().filter_map(|x| x.parse().ok()).collect::<Vec<u32>>()) {
                    Some((text, _)) => {
                        sims += 1;
                        said.push(text);
                    }
                    None => said.push("refused".to_string()),
                },
            }
        }
        writeln!(out, "{}", said.join(" ; ")).expect("write");
    }
}
