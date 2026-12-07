//! Rust task-engine model (`accepted`, `run`) on the cases of scripts/task_engine_diff.py, one per
//! line in the Lean driver's form: "<retries> ; <steps>", a step `<deps>/<fails>` with its
//! dependencies by number joined by `.` (or `-` for none). Prints `refused`, or the tries in order
//! (`t<i>`), then `|` and each step's end (`d`, `f`, `-`), then `|` and `ok`, `failed` or `blocked`.
use std::io::{self, BufRead, Write};
use uncode_level4::task_engine::{accepted, run, End, Outcome, Step};

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (r, steps) = line.split_once(';').expect("a case");
        let retries: u32 = r.trim().parse().expect("retries");
        let steps: Vec<Step> = steps
            .split_whitespace()
            .map(|w| {
                let (ds, f) = w.split_once('/').expect("a step");
                let deps = if ds == "-" { vec![] } else { ds.split('.').map(|d| d.parse().expect("a step number")).collect() };
                Step { deps, fails: f.parse().expect("failures") }
            })
            .collect();
        if !accepted(&steps) {
            writeln!(out, "refused").expect("write");
            continue;
        }
        let (res, ends, tries) = run(retries, &steps);
        let tries: Vec<String> = tries.iter().map(|i| format!("t{i}")).collect();
        let ends: String = ends
            .iter()
            .map(|e| match e {
                End::Done => 'd',
                End::Failed => 'f',
                End::Pending => '-',
            })
            .collect();
        let res = match res {
            Outcome::Ok => "ok",
            Outcome::Failed => "failed",
            Outcome::Blocked => "blocked",
        };
        writeln!(out, "{}|{}|{}", tries.join(","), ends, res).expect("write");
    }
}
