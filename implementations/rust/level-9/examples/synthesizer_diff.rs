//! Rust synthesizer model on the cases of scripts/synthesizer_diff.py, one per line, as the Lean
//! driver (proofs/lean/diff/SynthesizerDiff.lean) reads them: `<similarity> <novelty> <cap>
//! <snapshots> ; d <key> <id> <primitives> <relationships> ; ... ; <op> ; ...`, a primitive
//! `name:props`, a relationship `from.to.type`, the ops `a <key>` (add that domain), `r <id>`
//! (remove), `i` (the isomorphisms), `g` (the gaps), `x` (the abstractions kept) and `s`
//! (synthesize). A property or a relationship given twice is kept once, as the Lean driver keeps it.
//! Prints the answer of each op, ` ; ` between them.
use std::io::{self, BufRead, Write};
use uncode_level9::synthesizer::{add, cands, confidence, exact, gaps_a, gaps_b, iso, keep, preserved, remove, retain, valid, Abs, Dom, Kind, Prim, Rel};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

fn once<T: PartialEq>(xs: Vec<T>) -> Vec<T> {
    let mut out = Vec::new();
    for x in xs {
        if !out.contains(&x) {
            out.push(x);
        }
    }
    out
}

fn items(s: &str) -> Vec<&str> {
    if s == "-" { Vec::new() } else { s.split('/').collect() }
}

fn dom(w: &[&str]) -> (usize, Dom) {
    let prims = items(w[3])
        .iter()
        .map(|x| {
            let (n, ps) = x.split_once(':').expect("name:props");
            Prim { name: n.parse().expect("a name"), props: once(nums(ps)) }
        })
        .collect();
    let rels = items(w[4])
        .iter()
        .map(|x| {
            let r = nums(x);
            Rel { src: r[0], tgt: r[1], kind: r[2] }
        })
        .collect();
    (w[1].parse().expect("a key"), Dom { id: w[2].parse().expect("an id"), prims, rels: once(rels) })
}

fn commas(xs: Vec<String>, sep: &str) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(sep) }
}

/// The domains two by two, each with the ones after it.
fn pairs(doms: &[Dom]) -> Vec<(&Dom, &Dom)> {
    doms.iter().enumerate().flat_map(|(i, a)| doms[i + 1..].iter().map(move |b| (a, b))).collect()
}

fn show_isos(th: u64, doms: &[Dom]) -> String {
    let one = |(a, b): &(&Dom, &Dom)| {
        let m = iso(th, a, b);
        if m.is_empty() {
            return None;
        }
        let ps: Vec<String> = m.iter().map(|p| format!("{}={}:{}", p.a, p.b, p.sim)).collect();
        Some(format!("{}>{}[{}]c{}p{}e{}", a.id, b.id, ps.join(","), confidence(&m), preserved(&m, a, b), u8::from(exact(&m, a, b))))
    };
    commas(pairs(doms).iter().filter_map(one).collect(), "+")
}

fn show_gaps(th: u64, doms: &[Dom]) -> String {
    let mut out = Vec::new();
    for (a, b) in pairs(doms) {
        let m = iso(th, a, b);
        out.extend(gaps_a(&m, &a.prims).iter().map(|n| format!("{}>{}:{}", a.id, b.id, n)));
        out.extend(gaps_b(&m, &b.prims).iter().map(|n| format!("{}>{}:{}", b.id, a.id, n)));
    }
    commas(out, ",")
}

fn show_abs(q: &Abs) -> String {
    let k = match q.kind {
        Kind::Fusion => "f",
        Kind::Bridge => "b",
        Kind::Transpose => "t",
    };
    let c = match q.b {
        Some(b) => format!("{}={}", q.a, b),
        None => q.a.to_string(),
    };
    format!("{}:{}>{}:{}:{}:{}:{}", k, q.src, q.tgt, c, q.novelty, q.utility, q.feasibility)
}

fn show_kept(th: u64, nv: u64, cap: usize, doms: &[Dom]) -> String {
    commas(keep(nv, cap, &cands(th, doms)).iter().map(show_abs).collect(), ",")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let head: Vec<u64> = parts.next().expect("a head").split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let (th, nv, cap, snap_cap) = (head[0], head[1], head[2] as usize, head[3] as usize);
        let mut given: Vec<(usize, Dom)> = Vec::new();
        let mut doms: Vec<Dom> = Vec::new();
        let mut snaps: Vec<()> = Vec::new();
        let mut said: Vec<String> = Vec::new();
        for part in parts {
            let w: Vec<&str> = part.split_whitespace().collect();
            match w[0] {
                "d" => given.push(dom(&w)),
                "a" => {
                    let key: usize = w[1].parse().expect("a key");
                    let d = &given.iter().find(|g| g.0 == key).expect("a domain given").1;
                    if valid(d) {
                        doms = add(&doms, d.clone());
                        said.push("ok".to_string());
                    } else {
                        said.push("refused".to_string());
                    }
                }
                "r" => {
                    let id: u32 = w[1].parse().expect("an id");
                    said.push(doms.iter().any(|d| d.id == id).to_string());
                    doms = remove(&doms, id);
                }
                "i" => said.push(show_isos(th, &doms)),
                "g" => said.push(show_gaps(th, &doms)),
                "x" => said.push(show_kept(th, nv, cap, &doms)),
                "s" => {
                    snaps = retain(snap_cap, &snaps, ());
                    said.push(format!("{} | {} | {} | {}", show_isos(th, &doms), show_gaps(th, &doms), show_kept(th, nv, cap, &doms), snaps.len()));
                }
                _ => said.push("?".to_string()),
            }
        }
        writeln!(out, "{}", said.join(" ; ")).expect("write");
    }
}
