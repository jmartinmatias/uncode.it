//! Rust middleware model (`middleware::run`) on the cases of scripts/middleware_diff.py, one per
//! line in the Lean driver's form: "<input> ; <layers>", outermost first, a layer `p<a>,<b>` (pass
//! on), `s<v>` (stop and answer v), `f` (fail before calling the next) or `F<a>` (call the next,
//! then fail). Prints the answer (`v<n>` or `err`), then `/` and the marks joined by commas:
//! `e<k>` when layer k was entered, `l<k>` when it was left normally.
use std::io::{self, BufRead, Write};
use uncode_level3::middleware::{run, Mark, Plan};

fn num(s: &str) -> u32 {
    s.parse().expect("a number")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, layers) = line.split_once(';').expect("a case");
        let ps: Vec<Plan> = layers
            .split_whitespace()
            .map(|w| match &w[..1] {
                "p" => {
                    let (a, b) = w[1..].split_once(',').expect("two numbers");
                    Plan::Pass(num(a), num(b))
                }
                "s" => Plan::Stop(num(&w[1..])),
                "f" => Plan::FailBefore,
                _ => Plan::FailAfter(num(&w[1..])),
            })
            .collect();
        let (r, marks) = run(&ps, 0, num(head.trim()));
        let marks: Vec<String> = marks
            .iter()
            .map(|m| match m {
                Mark::Enter(k) => format!("e{k}"),
                Mark::Leave(k) => format!("l{k}"),
            })
            .collect();
        writeln!(out, "{}/{}", r.map(|v| format!("v{v}")).unwrap_or("err".to_string()), marks.join(",")).expect("write");
    }
}
