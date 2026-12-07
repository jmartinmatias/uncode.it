//! Rust observer model on the cases of scripts/observer_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/ObserverDiff.lean) reads them: `<pattern threshold> <deprecation threshold> ;
//! e <id> <primitive>/<primitive>... ; ... ; <op> ; ...`, a primitive `name:deps:tags:score:deprecated`,
//! the ops `o <id>` (observe), `u <id>` (unobserve), `p`, `m`, `d` and `a`.
//! Prints the answer of each op, ` ; ` between them. Which ecosystems are observed is the driver's
//! to keep, as in the Lean driver: the model is asked about the pool they make.
use std::io::{self, BufRead, Write};
use uncode_level8::observer::{deprecation, freq, merge, outlier, patterns, Prim};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

fn prim(eco: u32, s: &str) -> Prim {
    let p: Vec<&str> = s.split(':').collect();
    Prim {
        eco,
        name: p[0].parse().expect("a name"),
        deps: nums(p[1]),
        tags: nums(p[2]),
        score: if p[3] == "-" { None } else { Some(p[3].parse().expect("a score")) },
        deprecated: p[4] == "1",
    }
}

fn show_pairs(pool: &[Prim], ps: &[(u32, u32)]) -> String {
    if ps.is_empty() {
        return "-".to_string();
    }
    let one = |&(a, b): &(u32, u32)| {
        let mut ecos: Vec<u32> = pool.iter().filter(|p| p.deps.contains(&a) && p.deps.contains(&b)).map(|p| p.eco).collect();
        ecos.sort();
        ecos.dedup();
        format!("{}-{}:{}:{}", a, b, freq(pool, a, b), ecos.iter().map(|e| e.to_string()).collect::<Vec<_>>().join("."))
    };
    ps.iter().map(one).collect::<Vec<_>>().join(",")
}

fn show_nums(xs: &[u32]) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",") }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let head: Vec<usize> = parts.next().expect("a head").split_whitespace().map(|x| x.parse().expect("a threshold")).collect();
        let (th, dth) = (head[0], head[1]);
        let mut ecos: Vec<(u32, Vec<Prim>)> = Vec::new();
        let mut seen: Vec<u32> = Vec::new();
        let mut said: Vec<String> = Vec::new();
        for part in parts {
            let w: Vec<&str> = part.split_whitespace().collect();
            let id = || w[1].parse::<u32>().expect("an id");
            let pool: Vec<Prim> = seen.iter().flat_map(|i| ecos.iter().find(|e| e.0 == *i).map(|e| e.1.clone()).unwrap_or_default()).collect();
            match w[0] {
                "e" => ecos.push((id(), w.get(2).map(|ps| ps.split('/').map(|s| prim(id(), s)).collect()).unwrap_or_default())),
                "o" => {
                    if !seen.contains(&id()) {
                        seen.push(id());
                    }
                    said.push("ok".to_string());
                }
                "u" => {
                    said.push(seen.contains(&id()).to_string());
                    seen.retain(|k| *k != id());
                }
                "p" => said.push(show_pairs(&pool, &patterns(th, &pool))),
                "m" => said.push(show_pairs(&pool, &merge(th, &pool))),
                "d" => said.push(show_nums(&deprecation(dth, &pool))),
                "a" => {
                    let xs: Vec<i64> = pool.iter().filter_map(|p| p.score).collect();
                    let names: Vec<u32> = pool.iter().filter(|p| p.score.is_some_and(|x| outlier(&xs, x))).map(|p| p.name).collect();
                    said.push(show_nums(&names));
                }
                _ => said.push("?".to_string()),
            }
        }
        writeln!(out, "{}", said.join(" ; ")).expect("write");
    }
}
