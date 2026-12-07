//! Rust council model on the cases of scripts/council_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/CouncilDiff.lean) reads them: `<threshold> <unanimous 0|1> ; <raw>:<weight>:<threshold> ...`.
//! Prints what the Lean driver prints: `<pass> <weighted sum> <weights> | <failing members>`.
use std::io::{self, BufRead, Write};
use uncode_level6::council::{den, failing, num, overall, Member, Raw};

fn member(s: &str) -> Member {
    let p: Vec<&str> = s.split(':').collect();
    // `e`: the evaluator failed. `n`: it gave NaN, which the Lean driver reads as a raw score of 0.
    let raw = match p[0] {
        "e" => Raw::Fail,
        "n" => Raw::Val(0),
        x => Raw::Val(x.parse().expect("a raw score")),
    };
    Member { raw, weight: p[1].parse().expect("a weight"), threshold: p[2].parse().expect("a threshold") }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, ms) = line.split_once(';').expect("a case");
        let head: Vec<&str> = head.split_whitespace().collect();
        let ms: Vec<Member> = ms.split_whitespace().map(member).collect();
        let fails: Vec<String> = failing(&ms).iter().map(|i| i.to_string()).collect();
        let pass = overall(&ms, head[0].parse().expect("a threshold"), head[1] == "1");
        writeln!(out, "{} {} {} | {}", pass, num(&ms), den(&ms), fails.join(",")).expect("write");
    }
}
