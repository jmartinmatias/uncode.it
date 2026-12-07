//! Rust store model (`store::History`) on the cases of scripts/store_diff.py, one per line in the
//! Lean driver's form: "<limit> <init> ; <ops>", an op `s<v>` (set), `u` (undo) or `r` (redo).
//! Prints, for each op, the state, then `/` and how many times subscribers would have been told so
//! far: the model has no subscribers, so, as the Lean driver does, a set counts one and an undo or
//! redo counts one when it moved.
use std::io::{self, BufRead, Write};
use uncode_level3::store::History;

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, ops) = line.split_once(';').expect("a case");
        let f: Vec<&str> = head.split_whitespace().collect();
        let mut h = History::new(f[0].parse().expect("a limit"), f[1].parse().expect("a state"));
        let mut told = 0;
        let mut answers = Vec::new();
        for op in ops.split_whitespace() {
            let moved = match op {
                "u" => h.undo(),
                "r" => h.redo(),
                _ => {
                    h.set(op[1..].parse().expect("a state"));
                    true
                }
            };
            told += usize::from(moved);
            answers.push(format!("{}/{told}", h.state()));
        }
        writeln!(out, "{}", answers.join(" ")).expect("write");
    }
}
