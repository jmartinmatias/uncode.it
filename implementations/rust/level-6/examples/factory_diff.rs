//! Rust factory model on the cases of scripts/factory_diff.py, one per line, as the Lean driver
//! (proofs/lean/diff/FactoryDiff.lean) reads them: `<maxRetries> <lock threshold> ; <levels> ; <tries> ; <ops>`.
//! Prints what the Lean driver prints, per brick: `<state>:<tries in its last build>:<tries in all>`.
use std::io::{self, BufRead, Write};
use uncode_level6::factory::{build, build_all, Cfg, Factory, State};

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let parts: Vec<&str> = line.split(';').collect();
        let head: Vec<usize> = parts[0].split_whitespace().map(|x| x.parse().expect("a number")).collect();
        let levels: Vec<Vec<usize>> = parts[1]
            .split('/')
            .map(|g| g.trim().split(',').filter(|x| !x.is_empty()).map(|x| x.trim().parse().expect("a brick")).collect())
            .collect();
        // `e`: the try fails; a number: its score; `-`: no try given (past the end a try scores 0).
        let tries: Vec<Vec<Option<u64>>> = parts[2]
            .split_whitespace()
            .map(|w| w.split(',').filter(|x| *x != "-").map(|x| if x == "e" { None } else { Some(x.parse().expect("a score")) }).collect())
            .collect();
        let n = tries.len();
        let c = Cfg { retries: head[0], threshold: head[1] as u64, tries };
        let mut f = Factory::new(n);
        for op in parts[3].split_whitespace() {
            if op == "all" {
                build_all(&c, &mut f, &levels);
            } else {
                build(&c, &mut f, op[1..].parse().expect("a brick"));
            }
        }
        let row: Vec<String> = (0..n)
            .map(|p| {
                let s = match f.state[p] {
                    State::Pending => "pending",
                    State::Locked => "locked",
                    State::Failed => "failed",
                };
                format!("{}:{}:{}", s, f.attempts[p], f.calls[p])
            })
            .collect();
        writeln!(out, "{}", row.join(" ")).expect("write");
    }
}
