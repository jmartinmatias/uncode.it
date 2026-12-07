//! Rust genesis model on the cases of scripts/genesis_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/GenesisDiff.lean) reads them: `<max spawned> ; <known primitives> ; <op> ; ...`
//! with the ops `a <spec>` (analyze), `p <spec>` (spawn) and `s` (status); a spec is its sections,
//! `|` between them, each its words `.` separated, `-` for the empty spec. Words are numbers.
//! Prints the answer of each op, ` ; ` between them.
use std::io::{self, BufRead, Write};
use uncode_level7::genesis::{analyze, covered, gaps, initial, spawn, total_gaps, total_subs, Sub, DEFAULT};

fn nums(s: &str) -> Vec<u32> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('.').filter_map(|x| x.parse().ok()).collect()
    }
}

fn spec(s: &str) -> Vec<Vec<u32>> {
    if s == "-" {
        Vec::new()
    } else {
        s.split('|').map(nums).collect()
    }
}

fn show_nums(xs: &[u32]) -> String {
    if xs.is_empty() {
        return "-".to_string();
    }
    xs.iter().map(|&x| if x == DEFAULT { "dc".to_string() } else { x.to_string() }).collect::<Vec<_>>().join(".")
}

fn show_analysis(a: &[Sub]) -> String {
    let mapped: Vec<String> = a.iter().map(|s| show_nums(&s.mapped)).collect();
    format!("{} {}/{} {} {}", mapped.join(","), covered(a), a.len(), gaps(a), show_nums(&initial(a)))
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let max: usize = parts.next().expect("max").trim().parse().expect("max");
        let known = nums(parts.next().expect("known").trim());
        let mut spawned: Vec<Vec<Sub>> = Vec::new();
        let mut said: Vec<String> = Vec::new();
        for op in parts {
            let w: Vec<&str> = op.split_whitespace().collect();
            said.push(match w[0] {
                "a" => {
                    let a = analyze(&known, &spec(w[1]));
                    if a.is_empty() { "bad".to_string() } else { show_analysis(&a) }
                }
                "p" => {
                    if spawn(&known, max, &mut spawned, &spec(w[1])) {
                        show_analysis(spawned.last().expect("the spawned analysis"))
                    } else {
                        "bad".to_string()
                    }
                }
                "s" => format!("{} {} {}", spawned.len(), total_subs(&spawned), total_gaps(&spawned)),
                _ => "?".to_string(),
            });
        }
        writeln!(out, "{}", said.join(" ; ")).expect("write");
    }
}
