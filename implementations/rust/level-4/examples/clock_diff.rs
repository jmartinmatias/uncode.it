//! Rust keeper clock model (`stamps`) on the cases of scripts/clock_diff.py: one case per line,
//! the clock's readings in seconds. Prints the times given, starting from no record.
use std::io::{self, BufRead, Write};
use uncode_level4::keeper::stamps;

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let clocks: Vec<u64> = line.expect("a line").split_whitespace().map(|x| x.parse().expect("seconds")).collect();
        let times: Vec<String> = stamps(0, &clocks).iter().map(|t| t.to_string()).collect();
        writeln!(out, "{}", times.join(" ")).expect("write");
    }
}
