//! Rust evolver model on the cases of scripts/evolver_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/EvolverDiff.lean) reads them: `<threshold> ; <hypothesis>/<control>/<variant> ; ...`,
//! each side a `,` list of `<brick>:<ok 0|1>:<score or ->` (or `-` for none).
//! Prints per experiment `<winner> <gap> <scale> [<regressions>]`, then ` | <applied hypotheses>`.
//! The order of analyze, which the Lean driver also prints, is no definition of the model: left out.
use std::io::{self, BufRead, Write};
use uncode_level6::evolver::{apply, gap, regressions, scale, winner, Res, Winner};

fn side(s: &str) -> Vec<Res> {
    s.split(',')
        .filter(|x| x.contains(':'))
        .map(|x| {
            let p: Vec<&str> = x.split(':').collect();
            Res { brick: p[0].parse().expect("a brick"), ok: p[1] == "1", score: if p[2] == "-" { None } else { Some(p[2].parse().expect("a score")) } }
        })
        .collect()
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line").replace(' ', "");
        let mut parts = line.split(';');
        let thr: i64 = parts.next().expect("a threshold").parse().expect("a threshold");
        let mut rows = Vec::new();
        let mut history: Vec<(u32, Winner)> = Vec::new();
        let mut names: Vec<u32> = Vec::new();
        for e in parts {
            let p: Vec<&str> = e.split('/').collect();
            let (name, c, v) = (p[0].parse::<u32>().expect("a hypothesis"), side(p[1]), side(p[2]));
            let w = winner(thr, &c, &v);
            let word = match w {
                Winner::Control => "control",
                Winner::Variant => "variant",
                Winner::Tie => "tie",
            };
            let regs: Vec<String> = regressions(thr, &c, &v).iter().map(|b| b.to_string()).collect();
            rows.push(format!("{} {} {} [{}]", word, gap(&c, &v), scale(&c, &v), regs.join(",")));
            history.push((name, w));
            if !names.contains(&name) {
                names.push(name);
            }
        }
        let applied: Vec<String> = names.iter().filter(|n| apply(&history, **n)).map(|n| n.to_string()).collect();
        writeln!(out, "{} | {}", rows.join(" "), applied.join(" ")).expect("write");
    }
}
