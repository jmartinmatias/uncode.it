//! Rust keeper model (`step_try`) on the cases of scripts/keeper_diff.py, one per line in the Lean
//! driver's form: "<allowed|waiting> ; <events>", an event being `t<limit>:<outs>` (act),
//! `x<limit>:<outs>` (act, and the process dies), or `r+` / `r-` (a person resolves).
//! Prints, per case, "<status>/<attempts made by the event>" for each event.
use std::io::{self, BufRead, Write};
use uncode_level4::keeper::{step_try, State, Try};

fn name(s: State) -> &'static str {
    match s {
        State::Waiting => "waiting",
        State::Allowed => "allowed",
        State::Started => "started",
        State::Done => "done",
        State::Failed => "failed",
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (start, events) = line.split_once(';').expect("a case");
        let mut s = (if start.trim() == "waiting" { State::Waiting } else { State::Allowed }, 0u32);
        let mut answers = Vec::new();
        for w in events.split_whitespace() {
            let e = match w {
                "r+" => Try::Resolve { ok: true },
                "r-" => Try::Resolve { ok: false },
                _ => {
                    let (limit, outs) = w[1..].split_once(':').expect("limit:outs");
                    Try::Act { limit: limit.parse().expect("a limit"), outs: outs.chars().map(|c| c == '+').collect(), dies: w.starts_with('x') }
                }
            };
            let next = step_try(s, &e);
            answers.push(format!("{}/{}", name(next.0), next.1 - s.1));
            s = next;
        }
        writeln!(out, "{}", answers.join(" ")).expect("write");
    }
}
