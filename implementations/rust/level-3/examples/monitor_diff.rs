//! Rust monitor model (`monitor::run`, `monitor::status`) on the cases of scripts/monitor_diff.py,
//! one per line in the Lean driver's form: "<cooldown> <window> ; <thresholds> ; <readings>". A
//! threshold is `>k` or `<k`, with `!` after it when critical; a reading is `t:v` or `t:x` (the
//! probe failed). Prints the events joined by commas (`r<t>` reading, `a<i>@<t>` alert of threshold
//! i, `v<i>` its recovery, `e<t>` error), then `/` and the status (`h`, `d`, `c`), then `/` and
//! the history.
use std::io::{self, BufRead, Write};
use uncode_level3::monitor::{run, status, Event, Obs, Status, Threshold};

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let parts: Vec<&str> = line.split(';').collect();
        let head: Vec<&str> = parts[0].split_whitespace().collect();
        let (cooldown, window): (u64, usize) = (head[0].parse().expect("a cooldown"), head[1].parse().expect("a window"));
        let ths: Vec<Threshold> = parts[1]
            .split_whitespace()
            .map(|w| {
                let critical = w.ends_with('!');
                let k = w[1..].trim_end_matches('!').parse().expect("a limit");
                Threshold { above: w.starts_with('>'), k, critical }
            })
            .collect();
        let os: Vec<Obs> = parts[2]
            .split_whitespace()
            .map(|w| {
                let (t, v) = w.split_once(':').expect("a reading");
                let t = t.parse().expect("a time");
                if v == "x" {
                    Obs::Fail(t)
                } else {
                    Obs::Ok(t, v.parse().expect("a value"))
                }
            })
            .collect();
        let (st, evs) = run(&ths, cooldown, window, &os);
        let evs: Vec<String> = evs
            .iter()
            .map(|e| match e {
                Event::Reading(t) => format!("r{t}"),
                Event::Alert(i, t) => format!("a{i}@{t}"),
                Event::Recovery(i) => format!("v{i}"),
                Event::Error(t) => format!("e{t}"),
            })
            .collect();
        let hist: Vec<String> = st
            .history
            .iter()
            .map(|o| match o {
                Obs::Ok(t, v) => format!("{t}:{v}"),
                Obs::Fail(t) => format!("{t}:x"),
            })
            .collect();
        let s = match status(&ths, &st) {
            Status::Healthy => "h",
            Status::Degraded => "d",
            Status::Critical => "c",
        };
        writeln!(out, "{}/{s}/{}", evs.join(","), hist.join(",")).expect("write");
    }
}
