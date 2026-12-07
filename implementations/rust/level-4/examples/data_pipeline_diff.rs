//! Rust data-pipeline model (`run`) on the cases of scripts/data_pipeline_diff.py, one per line in
//! the Lean driver's form: "<stop|skip|dead> <dedup 0|1> <load fails on multiples of L> ; <stages>
//! ; <records>". A stage is `aK` (add K), `kM` (drop multiples of M) or `fM` (fail on multiples of
//! M). Prints "<loaded, comma separated> | <dead letter, sorted> | <processed> <failed> <skipped>".
use std::io::{self, BufRead, Write};
use uncode_level4::data_pipeline::{run, Cfg, Policy, Stage};

fn csv(xs: &[u64]) -> String {
    xs.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",")
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let f: Vec<&str> = line.split(';').collect();
        let head: Vec<&str> = f[0].split_whitespace().collect();
        let stages = f[1]
            .split_whitespace()
            .map(|s| {
                let n: u64 = s[1..].parse().expect("a number");
                match &s[..1] {
                    "a" => Stage::Add(n),
                    "k" => Stage::Keep(n),
                    _ => Stage::Fail(n),
                }
            })
            .collect();
        let policy = match head[0] {
            "stop" => Policy::Stop,
            "dead" => Policy::Dead,
            _ => Policy::Skip,
        };
        let c = Cfg { stages, load_mod: head[2].parse().expect("a number"), policy, dedup: head[1] == "1" };
        let records: Vec<u64> = f[2].split_whitespace().map(|x| x.parse().expect("a record")).collect();
        let st = run(&c, &records);
        let mut dead = st.dead.clone();
        dead.sort();
        writeln!(out, "{} | {} | {} {} {}", csv(&st.loaded), csv(&dead), st.processed, st.failed, st.skipped).expect("write");
    }
}
