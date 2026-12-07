//! Rust discoverer model on the cases of scripts/discoverer_diff.py, one per line, as the Lean
//! driver (proofs/lean/diff/DiscovererDiff.lean) reads them: `<threshold> ; e <id>
//! <primitive>/<primitive>... ; ... ; <op> ; ...`, a primitive `name:level:deps`, the ops `o <id>`
//! (add the registry), `u <id>` (remove it), `g` (the gaps), `p` (propose) and `s <k> <0|1>`
//! (submit the k-th proposal). The joined name of the pair (a, b) is `100 a + b`.
//! Prints the answer of each op, ` ; ` between them. Which registries are added is the driver's to
//! keep, as in the Lean driver: the model is asked about the pool they make.
use std::io::{self, BufRead, Write};
use uncode_level8::discoverer::{freq, gaps, level, propose, submit, Prim, Proposal, Status};

fn join(a: u32, b: u32) -> u32 {
    100 * a + b
}

fn prim(s: &str) -> Prim {
    let p: Vec<&str> = s.split(':').collect();
    let deps = if p[2] == "-" { Vec::new() } else { p[2].split('.').filter_map(|x| x.parse().ok()).collect() };
    Prim { name: p[0].parse().expect("a name"), level: p[1].parse().expect("a level"), deps }
}

fn status(s: Status) -> &'static str {
    match s {
        Status::Draft => "draft",
        Status::Accepted => "accepted",
        Status::Rejected => "rejected",
    }
}

fn commas(xs: Vec<String>) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(",") }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let th: usize = parts.next().expect("a threshold").trim().parse().expect("a threshold");
        let mut regs: Vec<(u32, Vec<Prim>)> = Vec::new();
        let mut seen: Vec<u32> = Vec::new();
        let mut props: Vec<Proposal> = Vec::new();
        let mut said: Vec<String> = Vec::new();
        for part in parts {
            let w: Vec<&str> = part.split_whitespace().collect();
            let id = || w[1].parse::<u32>().expect("an id");
            let pool: Vec<Prim> = seen.iter().flat_map(|i| regs.iter().find(|e| e.0 == *i).map(|e| e.1.clone()).unwrap_or_default()).collect();
            match w[0] {
                "e" => regs.push((id(), w.get(2).map(|ps| ps.split('/').map(prim).collect()).unwrap_or_default())),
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
                "g" => said.push(commas(
                    gaps(th, join, &pool).iter().map(|&(a, b)| format!("{}-{}:{}:{}", a, b, freq(&pool, a, b), level(&pool, a, b))).collect(),
                )),
                "p" => {
                    props = propose(&gaps(th, join, &pool), &props);
                    said.push(commas(props.iter().map(|q| format!("{}-{}:{}", q.pair.0, q.pair.1, status(q.status))).collect()));
                }
                "s" => {
                    // only a draft can be submitted: anything else is refused before the model is asked
                    let i = (id() as usize).wrapping_sub(1);
                    if props.get(i).is_some_and(|q| q.status == Status::Draft) {
                        props = submit(i, w[2] == "1", &props);
                        said.push(status(props[i].status).to_string());
                    } else {
                        said.push("refused".to_string());
                    }
                }
                _ => said.push("?".to_string()),
            }
        }
        writeln!(out, "{}", said.join(" ; ")).expect("write");
    }
}
