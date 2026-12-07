//! Rust web-service model (`start`, `stop`, `health`) on the cases of scripts/web_service_diff.py,
//! one per line in the Lean driver's form: "<start failures> ; <stop failures> ; <ops>", one word
//! of 0 and 1 per part for each (`-`: no failures). An op is `start`, `stop`, `health`, `sick<i>`
//! or `well<i>`. Prints the answer to each op (`ok`, `fail`, `healthy`, `degraded`, `stopped`,
//! `-`), then `|` and the calls made on the parts, `s<i>` or `x<i>`.
use std::io::{self, BufRead, Write};
use uncode_level5::web_service::{health, start, stop, Call, Cfg, Health, State};

fn words(s: &str) -> Vec<Vec<bool>> {
    s.split_whitespace().map(|w| w.chars().map(|c| c == '1').collect()).collect()
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let f: Vec<&str> = line.split(';').collect();
        let c = Cfg { start_fails: words(f[0]), stop_fails: words(f[1]) };
        let mut st = State::default();
        let mut said: Vec<&str> = Vec::new();
        for op in f[2].split_whitespace() {
            said.push(match op {
                "start" => {
                    if start(&c, &mut st) {
                        "ok"
                    } else {
                        "fail"
                    }
                }
                "stop" => {
                    if stop(&c, &mut st) {
                        "ok"
                    } else {
                        "fail"
                    }
                }
                "health" => match health(&st) {
                    Health::Healthy => "healthy",
                    Health::Degraded => "degraded",
                    Health::Stopped => "stopped",
                },
                _ => {
                    let i: usize = op[4..].parse().expect("a part");
                    if op.starts_with("sick") {
                        st.unwell.push(i);
                    } else {
                        st.unwell.retain(|u| *u != i);
                    }
                    "-"
                }
            });
        }
        let calls: Vec<String> = st
            .calls
            .iter()
            .map(|c| match c {
                Call::Start(i) => format!("s{i}"),
                Call::Stop(i) => format!("x{i}"),
            })
            .collect();
        writeln!(out, "{} | {}", said.join(" "), calls.join(" ")).expect("write");
    }
}
