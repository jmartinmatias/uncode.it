//! The Rust defer model on the cases of scripts/defer_diff.py, one per line in the Lean driver's form:
//! pieces of work between `;`, each "start delay given takes leaves heard work cancel cancel ...", the
//! work `v` and its value or `e` and its error, the cancels in half ticks after the start, `o` before
//! one that the work makes itself. Each piece of work goes through `run`, the model as one function, and
//! through a `Deferred` begun at its start and moved from one instant that matters to the next. Prints
//! the outcome (`?` when heard is `no`), `@`, the tick it settled (`?` unless heard is `now`) and the
//! ticks the work ran at, or `-`.
use std::io::{self, BufRead};
use uncode_level1::defer::{run, Deferred, Outcome, Report};

fn number(s: &str) -> u64 {
    s.trim_start_matches(['o', 'v', 'e']).parse().expect("a number")
}

/// The same work on a `Deferred`, moved to the start, to every cancel, to half a tick before the work is
/// due, to that instant, and past it. The cancels of an instant come first.
fn stepped(start: u64, delay: u64, work: impl Fn() -> Result<u64, u64>, cancels: &[u64]) -> Report<u64, u64> {
    let mut runs = 0;
    let mut settled = None;
    let mut deferred = Deferred::new(start, delay, || {
        runs += 1;
        work()
    });
    let mut instants: Vec<u64> = cancels.iter().map(|c| start + c).collect();
    instants.extend([start, start.max(deferred.due().saturating_sub(1)), deferred.due(), deferred.due() + 8]);
    instants.sort_unstable();
    instants.dedup();
    for now in instants {
        for _ in cancels.iter().filter(|c| start + **c == now) {
            settled = settled.or(deferred.cancel().map(|o| (o, now - start)));
        }
        settled = settled.or(deferred.advance(now).map(|o| (o, now - start)));
        assert_eq!(deferred.is_pending(), settled.is_none());
    }
    let (outcome, settled_at) = settled.expect("due work always settles");
    Report { outcome, runs, settled_at }
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let answers: Vec<String> = line
            .split(';')
            .map(|text| {
                let words: Vec<&str> = text.split_whitespace().collect();
                let (start, delay, value) = (2 * number(words[0]), 2 * number(words[1]), number(words[6]));
                let work = || if words[6].starts_with('e') { Err(value) } else { Ok(value) };
                let cancels: Vec<u64> = words[7..].iter().map(|w| number(w)).collect();
                let report = run(delay, work, &cancels);
                assert_eq!(report, stepped(start, delay, work, &cancels), "run and Deferred differ on {text}");
                let outcome = match report.outcome {
                    Outcome::Value(v) => format!("v{v}"),
                    Outcome::Failed(e) => format!("e{e}"),
                    Outcome::Cancelled => "x".to_string(),
                };
                let tick = (report.settled_at / 2).to_string();
                let ran = if report.runs == 0 { "-".to_string() } else { vec![tick.as_str(); report.runs as usize].join(",") };
                let outcome = if words[5] == "no" { "?" } else { outcome.as_str() };
                format!("{outcome}@{} ran {ran}", if words[5] == "now" { tick.as_str() } else { "?" })
            })
            .collect();
        println!("{}", answers.join(" ; "));
    }
}
