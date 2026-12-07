//! Rust agent model (`run`) on the cases of scripts/agent_diff.py, one per line in the Lean
//! driver's form: "<max cost> <max steps> <tries> ; <tools> ; <plan>". A tool is
//! `<cost>:<allowed 0|1>:<fails>`, `fails` a string of 0 and 1, one per call of that tool. The plan
//! is tool numbers. Prints "<calls, comma separated> | <spent> | <end>", the end one of `ok`,
//! `denied:t`, `cost`, `steps`, `failed:t`.
use std::io::{self, BufRead, Write};
use uncode_level5::agent::{run, Cfg, End, Tool};

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let f: Vec<&str> = line.split(';').collect();
        let h: Vec<u64> = f[0].split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let tools = f[1]
            .split_whitespace()
            .map(|s| {
                let p: Vec<&str> = s.split(':').collect();
                Tool { cost: p[0].parse().expect("a cost"), allowed: p[1] == "1", fails: p[2].chars().map(|c| c == '1').collect() }
            })
            .collect();
        let c = Cfg { tools, max_cost: h[0], max_steps: h[1] as usize, tries: h[2] as usize };
        let plan: Vec<usize> = f[2].split_whitespace().map(|x| x.parse().expect("a tool")).collect();
        let (st, end) = run(&c, &plan);
        let calls: Vec<String> = st.calls.iter().map(|t| t.to_string()).collect();
        let end = match end {
            End::Ok => "ok".to_string(),
            End::Denied(t) => format!("denied:{t}"),
            End::OverCost => "cost".to_string(),
            End::OverSteps => "steps".to_string(),
            End::Failed(t) => format!("failed:{t}"),
        };
        writeln!(out, "{} | {} | {}", calls.join(","), st.spent, end).expect("write");
    }
}
