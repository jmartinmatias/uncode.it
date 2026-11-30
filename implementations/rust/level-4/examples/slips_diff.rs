//! Rust keeper slips model (`ingest`) on the cases of scripts/slips_diff.py, in the Lean driver's
//! form: one case per line, the inboxes found at each ingest separated by `|`, a slip being a
//! number. Prints, per ingest, the slips the log holds afterwards joined by commas (`-` for none).
use std::io::{self, BufRead, Write};
use uncode_level4::keeper::ingest;

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut log: Vec<u64> = Vec::new();
        let mut answers = Vec::new();
        for batch in line.split('|') {
            let inbox: Vec<u64> = batch.split_whitespace().map(|x| x.parse().expect("a slip")).collect();
            log = ingest(log, &inbox);
            answers.push(if log.is_empty() { "-".to_string() } else { log.iter().map(|s| s.to_string()).collect::<Vec<_>>().join(",") });
        }
        writeln!(out, "{}", answers.join(" ")).expect("write");
    }
}
