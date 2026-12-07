//! Rust federation model on the cases of scripts/federation_diff.py, one per line, as the Lean
//! driver (proofs/lean/diff/FederationDiff.lean) reads them: `<strategy> <max factories> ; <op> ; ...`
//! with the ops `a <name> <langs> <levels> <domain>`, `d <name>`, `r <lang> <level> <domain>`,
//! `h <names that fail>`, `u`, `s` and `n`. Prints the answer of each op, ` ; ` between them.
use std::io::{self, BufRead, Write};
use uncode_level7::federation::{add, health_check, remove, route, Fac, Health, Req, Strategy};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

/// What a broadcast answers: each factory and whether the update was applied to it.
fn applied(pool: &[Fac], fails: &[u32]) -> String {
    if pool.is_empty() {
        return "-".to_string();
    }
    pool.iter().map(|f| format!("{}:{}", f.name, if fails.contains(&f.name) { 0 } else { 1 })).collect::<Vec<_>>().join(",")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let head: Vec<usize> = parts.next().expect("a head").split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let (s, max) = ([Strategy::Capability, Strategy::Load, Strategy::Domain][head[0]], head[1]);
        let mut pool: Vec<Fac> = Vec::new();
        let mut said: Vec<String> = Vec::new();
        for op in parts {
            let w: Vec<&str> = op.split_whitespace().collect();
            let n = |i: usize| w[i].parse::<u32>().expect("a number");
            said.push(match w[0] {
                "a" => {
                    let f = Fac { name: n(1), langs: nums(w[2]), levels: nums(w[3]), domain: n(4), health: Health::Healthy, builds: 0 };
                    if add(max, &mut pool, &f) { "ok" } else { "bad" }.to_string()
                }
                "d" => remove(&mut pool, n(1)).to_string(),
                "r" => route(s, &Req { lang: n(1), level: n(2), domain: n(3) }, &mut pool).map(|c| c.to_string()).unwrap_or("-".to_string()),
                "h" => {
                    let fails = nums(w[1]);
                    health_check(&mut pool, &fails);
                    applied(&pool, &fails)
                }
                // any other update changes no health: the model has nothing to do
                "u" => applied(&pool, &[]),
                "s" => {
                    let c = |h: Health| pool.iter().filter(|f| f.health == h).count();
                    format!("{} {} {} {} {}", pool.len(), c(Health::Healthy), c(Health::Degraded), c(Health::Offline), pool.iter().map(|f| f.builds).sum::<i64>())
                }
                "n" => {
                    if pool.is_empty() { "-".to_string() } else { pool.iter().map(|f| f.name.to_string()).collect::<Vec<_>>().join(",") }
                }
                _ => "?".to_string(),
            });
        }
        writeln!(out, "{}", said.join(" ; ")).expect("write");
    }
}
