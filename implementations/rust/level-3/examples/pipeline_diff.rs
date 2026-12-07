//! Rust pipeline model (`pipeline::run`) on the cases of scripts/pipeline_diff.py, one per line in
//! the Lean driver's form: "<input> ; <stages>", a stage "<fails>,<add>,<retry>,<v|x>,<r|n>".
//! Prints `ok<v>` or `err<stage>@<input>`, then `/` and the marks joined by commas: `s<i>` stage i
//! started, `t<i>` its function was tried, `d<i>` it completed, `u<i>` its rollback ran.
use std::io::{self, BufRead, Write};
use uncode_level3::pipeline::{run, Mark, Outcome, Stage};

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, stages) = line.split_once(';').expect("a case");
        let x: u32 = head.trim().parse().expect("an input");
        let ps: Vec<Stage> = stages
            .split_whitespace()
            .map(|w| {
                let f: Vec<&str> = w.split(',').collect();
                let n = |i: usize| f[i].parse::<u32>().expect("a number");
                Stage { fails: n(0), add: n(1), retry: n(2), valid: f[3] == "v", rb: f[4] == "r" }
            })
            .collect();
        let (result, marks) = run(&ps, x);
        let said = match result {
            Outcome::Ok(v) => format!("ok{v}"),
            Outcome::Err { stage, input } => format!("err{stage}@{input}"),
        };
        let marks: Vec<String> = marks
            .iter()
            .map(|m| match m {
                Mark::Start(i) => format!("s{i}"),
                Mark::Try(i) => format!("t{i}"),
                Mark::Done(i) => format!("d{i}"),
                Mark::Undo(i) => format!("u{i}"),
            })
            .collect();
        writeln!(out, "{said}/{}", marks.join(",")).expect("write");
    }
}
