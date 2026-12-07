//! Rust transcender model on the cases of scripts/transcender_diff.py, one per line, as the Lean
//! driver (proofs/lean/diff/TranscenderDiff.lean) reads them: `<sn> <sd> ; <concepts> ;
//! <relationships> ; <primitives>`, each list `/` separated, `-` for an empty one; a concept is
//! `id:words`, a relationship `a>b:k` (k is 1 for builds-on), a primitive `name:level:words`.
//! Prints what the Lean driver prints: the layers, the unlayered, how many relationships were
//! dropped, what each concept builds on, the mappings, the unmapped and the spec items.
use std::io::{self, BufRead, Write};
use uncode_level9::transcender::{deps, keep, layers, mappings, unlayered, unmapped, Prim};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

fn parts(s: &str) -> Vec<&str> {
    if s == "-" { Vec::new() } else { s.split('/').collect() }
}

fn dots(xs: &[u32]) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(".") }
}

fn joined(sep: &str, xs: Vec<String>) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(sep) }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let f: Vec<&str> = line.split(';').map(|x| x.trim()).collect();
        let head: Vec<u64> = f[0].split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let (sn, sd) = (head[0], head[1]);
        let cs: Vec<(u32, Vec<u32>)> = parts(f[1])
            .iter()
            .map(|x| {
                let (i, t) = x.split_once(':').expect("id:words");
                (i.parse().expect("an id"), nums(t))
            })
            .collect();
        // every relationship, and whether it is a builds-on
        let rels: Vec<((u32, u32), bool)> = parts(f[2])
            .iter()
            .map(|x| {
                let (ab, k) = x.split_once(':').expect("a>b:k");
                let (a, b) = ab.split_once('>').expect("a>b");
                ((a.parse().expect("an end"), b.parse().expect("an end")), k == "1")
            })
            .collect();
        let prims: Vec<Prim> = parts(f[3])
            .iter()
            .map(|x| {
                let p: Vec<&str> = x.split(':').collect();
                Prim { name: p[0].parse().expect("a name"), level: p[1].parse().expect("a level"), toks: nums(p[2]) }
            })
            .collect();
        let ids: Vec<u32> = cs.iter().map(|c| c.0).collect();
        let all: Vec<(u32, u32)> = rels.iter().map(|r| r.0).collect();
        let builds: Vec<(u32, u32)> = keep(&ids, &rels.iter().filter(|r| r.1).map(|r| r.0).collect::<Vec<_>>());
        let ls = layers(&builds, &ids);
        let maps = mappings(sn, sd, &prims, &cs);
        let map_of = |k: u32| maps.iter().find(|m| m.concept == k).map(|m| m.prim.name.to_string()).unwrap_or("-".to_string());
        let items: Vec<String> =
            ls.iter().enumerate().flat_map(|(i, l)| l.iter().map(move |&k| (i, k))).map(|(i, k)| format!("{}@{}<{}>{}", k, i, dots(&deps(&builds, k)), map_of(k))).collect();
        let millionths = |x: (u64, u64)| (2 * x.0 * 1_000_000 + x.1) / (2 * x.1);
        let row = [
            format!("L {}", joined("|", ls.iter().map(|l| dots(l)).collect())),
            format!("U {}", dots(&unlayered(&builds, &ids))),
            format!("D {}", all.len() - keep(&ids, &all).len()),
            format!("B {}", joined(",", ids.iter().map(|&k| format!("{}={}", k, dots(&deps(&builds, k)))).collect())),
            format!("M {}", joined(",", maps.iter().map(|m| format!("{}>{}:{}", m.concept, m.prim.name, millionths(m.sim))).collect())),
            format!("N {}", dots(&unmapped(sn, sd, &prims, &cs))),
            format!("I {}", joined(",", items)),
        ];
        writeln!(out, "{}", row.join(" ; ")).expect("write");
    }
}
