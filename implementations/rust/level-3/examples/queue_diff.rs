//! Rust queue model (`queue::Machine`) on the cases of scripts/queue_diff.py, one per line in the
//! Lean driver's form: "<cap> <retries> ; <events>", an event `p<m>` (push), `b<m>,<m>,...` (push a
//! batch), `ok`, `fail` or `clear`. As the Lean driver does, a `take` follows every event. Prints,
//! for each event, "<line>/<out>/<consumed>/<dead>", each a list of messages joined by commas
//! (`-` for none).
use std::io::{self, BufRead, Write};
use uncode_level3::queue::{Happens, Machine};

fn show(xs: impl Iterator<Item = u64>) -> String {
    let words: Vec<String> = xs.map(|x| x.to_string()).collect();
    if words.is_empty() {
        "-".to_string()
    } else {
        words.join(",")
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, events) = line.split_once(';').expect("a case");
        let f: Vec<&str> = head.split_whitespace().collect();
        let (cap, retries): (usize, u32) = (f[0].parse().expect("a limit"), f[1].parse().expect("retries"));
        let mut s: Machine<u64> = Machine::default();
        let mut answers = Vec::new();
        for e in events.split_whitespace() {
            let event = match e {
                "ok" => Happens::Ok,
                "fail" => Happens::Fail,
                "clear" => Happens::Clear,
                _ if e.starts_with('p') => Happens::Push(e[1..].parse().expect("a message")),
                _ => Happens::Batch(e[1..].split(',').map(|m| m.parse().expect("a message")).collect()),
            };
            s = s.step(cap, retries, event).step(cap, retries, Happens::Take);
            answers.push(format!(
                "{}/{}/{}/{}",
                show(s.line.iter().map(|x| x.0)),
                show(s.out.iter().map(|x| x.0)),
                show(s.consumed.iter().copied()),
                show(s.dead.iter().copied())
            ));
        }
        writeln!(out, "{}", answers.join(" ")).expect("write");
    }
}
