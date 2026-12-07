//! Rust toolbox model of a whole call (`step`) on the cases of scripts/toolbox_diff.py, one per
//! line in the Lean driver's form: "<rep> <gated> ; <events>". An event is `cY<limit>:<outs>` or
//! `cN...` (a call, the tool's only_if saying yes or no; attempt i succeeds when the i-th character
//! of outs is `+`), `kY...` / `kN...` (the same call, during which the process dies), `a` / `d`
//! (approve, deny), `r+` / `r-` (resolve), `R` (retry). Prints, per event, the statuses of the key's
//! requests, oldest first, joined with commas (`-` for none), then `/` and the attempts it made.
use std::io::{self, BufRead, Write};
use uncode_level5::toolbox::{step, Ev, Status, Tool};

fn event(w: &str) -> Ev {
    match w {
        "a" => Ev::Approve,
        "d" => Ev::Deny,
        "R" => Ev::Retry,
        "r+" => Ev::Resolve { ok: true },
        "r-" => Ev::Resolve { ok: false },
        _ => {
            let (limit, outs) = w[2..].split_once(':').expect("a call");
            Ev::Call {
                now: &w[1..2] == "Y",
                limit: limit.parse().expect("a limit"),
                outs: outs.chars().map(|c| c == '+').collect(),
                dies: w.starts_with('k'),
            }
        }
    }
}

fn name(s: &Status) -> &'static str {
    match s {
        Status::Waiting => "waiting",
        Status::Allowed => "allowed",
        Status::Denied => "denied",
        Status::Started => "started",
        Status::Done => "done",
        Status::Failed => "failed",
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, events) = line.split_once(';').expect("a case");
        let h: Vec<&str> = head.split_whitespace().collect();
        let tool = Tool { rep: h[0] == "1", gated: h[1] == "1" };
        let mut s = (Vec::new(), 0u32);
        let mut row: Vec<String> = Vec::new();
        for w in events.split_whitespace() {
            let before = s.1;
            s = step(tool, s, &event(w));
            let names: Vec<&str> = s.0.iter().map(name).collect();
            row.push(format!("{}/{}", if names.is_empty() { "-".to_string() } else { names.join(",") }, s.1 - before));
        }
        writeln!(out, "{}", row.join(" ")).expect("write");
    }
}
