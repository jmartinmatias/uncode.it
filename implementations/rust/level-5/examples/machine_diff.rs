//! Rust state machine (`state_machine::Table`) and kept-machine model (`kept_machine::log`,
//! `kept_machine::read`) on the cases of scripts/machine_diff.py: one case per line, its events
//! separated by spaces, on the table of proofs/lean/diff/MachineDiff.lean (the context is one
//! number n kept below 1000; the machine starts in idle with n = 1).
//! Prints, per case, the state machine's answers, then ` | `, then the kept machine's. An answer
//! is `y:<state>:<n>` when the event was accepted and `n:<state>:<n>` when refused; the kept
//! machine adds `:<records in its log>`. The kept machine here is the model: its log is a list in
//! memory, not a file, read again (`read`) before every event as after a restart.
use std::io::{self, BufRead, Write};
use uncode_level3::state_machine::{Machine, Table};
use uncode_level5::kept_machine;

fn table() -> Table<&'static str, String, u32> {
    let on = |e: &str| e.to_string();
    Table::new(vec!["idle", "busy", "done"])
        .arrow_with("idle", on("START"), "busy", |n| n % 3 != 0, |n| (n + 3) % 1000)
        .arrow_with("idle", on("PING"), "idle", |_| true, |n| (n + 1) % 1000)
        .arrow_with("busy", on("STEP"), "busy", |n| *n < 500, |n| (n + 7) % 1000)
        .arrow_with("busy", on("FINISH"), "done", |n| n % 2 == 0, |n| (n + 1) % 1000)
        .arrow("busy", on("CANCEL"), "idle")
        .on_exit("idle", |n| n * 2 % 1000)
        .on_exit("busy", |n| n * 3 % 1000)
        .on_entry("idle", |n| (n + 2) % 1000)
        .on_entry("busy", |n| (n + 5) % 1000)
        .on_entry("done", |n| (n + 11) % 1000)
}

fn main() {
    let table = table();
    let start = Machine { state: "idle", context: 1u32 };
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (mut plain, mut kept) = (Vec::new(), Vec::new());
        let mut m = start.clone();
        let mut log: Vec<Machine<&'static str, u32>> = Vec::new();
        for e in line.split_whitespace().map(str::to_string) {
            let ok = match table.send(&m, &e) {
                Ok(next) => {
                    m = next;
                    true
                }
                Err(_) => false,
            };
            plain.push(format!("{}:{}:{}", if ok { "y" } else { "n" }, m.state, m.context));
            let at = kept_machine::read(&log, &start); // as after a restart: where the log says it is
            let more = kept_machine::log(&table, &at, std::slice::from_ref(&e));
            let ok = !more.is_empty();
            log.extend(more);
            let now = kept_machine::read(&log, &start);
            kept.push(format!("{}:{}:{}:{}", if ok { "y" } else { "n" }, now.state, now.context, log.len()));
        }
        writeln!(out, "{} | {}", plain.join(" "), kept.join(" ")).expect("write");
    }
}
