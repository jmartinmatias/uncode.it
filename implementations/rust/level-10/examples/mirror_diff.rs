//! Rust mirror model on the cases of scripts/mirror_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/MirrorDiff.lean) reads them: `<threshold> <capacity> ; <op> ; ...`, the ops
//! `t <outcome> <alternatives> <steps>` (trace a decision; a step is `description:confidence:evidence`),
//! `b` (the biases), `s` (the blind spots), `j` (write a journal entry) and `x` (destroy and attach
//! again). Prints the answer of each op, ` ; ` between them. What a mirror remembers between the
//! calls (what was told of, what was last found, the number of the next entry) is the driver's to
//! keep, as in the Lean driver; the key of the outcome `n` is `n / 10`.
use std::io::{self, BufRead, Write};
use uncode_level10::mirror::{bias_id, biases, fresh, last_seen, shared, spots, trace, write, Bias, Dec, Kind, Spot, SpotKind, Step};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

fn dots<T: ToString>(xs: &[T]) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(".") }
}

fn commas(xs: Vec<String>) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(",") }
}

fn key(n: u32) -> u32 {
    n / 10
}

#[derive(Default)]
struct St {
    ds: Vec<Dec>,
    seen_b: Vec<(Kind, u32)>,
    seen_s: Vec<Spot>,
    last_b: usize,
    last_s: usize,
    journal: Vec<(usize, usize, usize)>,
    written: usize,
}

fn show_bias(ds: &[Dec], b: &Bias) -> String {
    match b.kind {
        Kind::Confirmation => format!("c:{}:{}", b.key, dots(&b.ids)),
        Kind::Anchoring => format!("a:{}:{}", b.key, dots(&b.ids)),
        Kind::Recency => match &ds[ds.len().saturating_sub(3)..] {
            [x, y, z] => format!("r:{}:{}", dots(&shared(x, y, z)), dots(&b.ids)),
            _ => "r:?".to_string(),
        },
    }
}

fn show_spot(ds: &[Dec], s: &Spot) -> String {
    match s.kind {
        SpotKind::Assumed => format!("A:{}", s.text),
        SpotKind::Unexplored => format!("U:{}", s.text),
        SpotKind::Neglected => format!("N:{}@{}", s.text, last_seen(ds, s.text).unwrap_or(0)),
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let head: Vec<usize> = parts.next().expect("a head").split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let (th, cap) = (head[0], head[1]);
        let mut st = St::default();
        let mut said: Vec<String> = Vec::new();
        for part in parts {
            let w: Vec<&str> = part.split_whitespace().collect();
            match w[0] {
                "t" => {
                    let chain = w[3]
                        .split('/')
                        .map(|s| {
                            let p: Vec<&str> = s.split(':').collect();
                            Step { desc: p[0].parse().expect("a step"), conf: p[1].parse().expect("a confidence"), evidence: nums(p[2]) }
                        })
                        .collect();
                    st.ds = trace(&st.ds, w[1].parse().expect("an outcome"), nums(w[2]), chain);
                    said.push(st.ds.len().to_string());
                }
                "b" => {
                    let found = biases(th, key, &st.ds);
                    let new = fresh(bias_id, &st.seen_b, &found);
                    st.seen_b.extend(new.iter().map(bias_id));
                    st.last_b = found.len();
                    said.push(format!("{} +{}", commas(found.iter().map(|b| show_bias(&st.ds, b)).collect()), new.len()));
                }
                "s" => {
                    let found = spots(&st.ds);
                    let new = fresh(|s: &Spot| *s, &st.seen_s, &found);
                    st.seen_s.extend(new.iter().copied());
                    st.last_s = found.len();
                    said.push(format!("{} +{}", commas(found.iter().map(|s| show_spot(&st.ds, s)).collect()), new.len()));
                }
                "j" => {
                    st.written += 1;
                    st.journal = write(cap, &st.journal, (st.written, st.last_b, st.last_s));
                    said.push(commas(st.journal.iter().map(|e| format!("{}={}/{}", e.0, e.1, e.2)).collect()));
                }
                "x" => {
                    st = St::default();
                    said.push("ok".to_string());
                }
                _ => said.push("?".to_string()),
            }
        }
        writeln!(out, "{}", said.join(" ; ")).expect("write");
    }
}
