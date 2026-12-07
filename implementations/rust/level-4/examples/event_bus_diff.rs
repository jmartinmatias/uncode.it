//! Rust event-bus model (`run`) on the cases of scripts/event_bus_diff.py, one per line in the Lean
//! driver's form: "<maxRetries> <c> ; <patterns> ; <topics>". A pattern ending in `!` is for one
//! event; subscription j fails `(7j + 3i + c) mod 4` times on event i. Prints, per subscription,
//! `j=` and its deliveries `i:d<tries>` or `i:x<tries>`, joined by `;`.
use std::io::{self, BufRead, Write};
use uncode_level4::event_bus::run;

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let f: Vec<&str> = line.split(';').collect();
        let head: Vec<usize> = f[0].split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let (retries, c) = (head[0] as u32, head[1]);
        let subs: Vec<(&str, bool)> = f[1].split_whitespace().map(|w| (w.trim_end_matches('!'), w.ends_with('!'))).collect();
        let topics: Vec<&str> = f[2].split_whitespace().collect();
        let log = run(retries, |j, i| ((7 * j + 3 * i + c) % 4) as u32, &subs, &topics);
        let rows: Vec<String> = (0..subs.len())
            .map(|j| {
                let mine: Vec<String> =
                    log.iter().filter(|d| d.0 == j).map(|d| format!("{}:{}{}", d.1, if d.2 { "d" } else { "x" }, d.3)).collect();
                format!("{}={}", j, mine.join(","))
            })
            .collect();
        writeln!(out, "{}", rows.join(";")).expect("write");
    }
}
