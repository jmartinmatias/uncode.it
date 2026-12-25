//! The Rust retry model on the cases of scripts/retry_diff.py, one per line in the Lean driver's form
//! (proofs/lean/diff/RetryDiff.lean says what a line and an answer hold). The wait is handed in, so
//! nothing waits: it is added up. One tick is 125 ms, as in the other languages.
use std::cell::{Cell, RefCell};
use std::io::{self, BufRead};
use uncode_level1::retry::{retry_with_sleep, Backoff, Options};

const TICK_MS: i64 = 125;

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, uses) = line.split_once(';').expect("a case");
        let head: Vec<&str> = head.split_whitespace().collect();
        let (limit, base): (i64, i64) = (head[0].parse().expect("a limit"), head[1].parse().expect("a base"));
        let backoff = match head[2] {
            "fixed" => Backoff::Fixed,
            "linear" => Backoff::Linear,
            _ => Backoff::Exponential,
        };
        let refused: Vec<u32> = head[3].split(',').filter_map(|n| n.parse().ok()).collect();
        let from: u32 = head[4].parse().expect("an attempt");
        let rows: Vec<String> = uses.split(';').map(|outs| {
            let outs: Vec<Result<u32, u32>> = outs.split_whitespace().map(|w| {
                let n = w[1..].parse().expect("a number");
                if w.starts_with('v') { Ok(n) } else { Err(n) }
            }).collect();
            let (trace, slept, made) = (RefCell::new(Vec::new()), Cell::new(0), Cell::new(0));
            // Time slept since the last attempt comes first.
            let say = |said: String| {
                if slept.get() > 0 {
                    trace.borrow_mut().push(format!("+{}", slept.take() / TICK_MS as u64));
                }
                trace.borrow_mut().push(said);
            };
            let should = |e: &u32, k: u32| {
                // Asked after the last allowed attempt too, where the answer changes nothing: not shown.
                if head[5].contains('a') && (k as i64) < limit {
                    say(format!("?{k}:{e}"));
                }
                !refused.contains(e) && (from == 0 || k < from)
            };
            let mut note = |e: &u32, k: u32| say(format!("!{k}:{e}"));
            let options = Options {
                max_attempts: limit,
                delay_ms: base * TICK_MS,
                backoff,
                should_retry: Some(&should),
                on_retry: if head[5].contains('n') { Some(&mut note) } else { None },
            };
            let operation = || {
                let k = made.get();
                if k > 0 && slept.get() == 0 {
                    trace.borrow_mut().push("+0".to_string());
                }
                made.set(k + 1);
                say(format!("{}", k + 1));
                outs[k]
            };
            let out = retry_with_sleep(operation, options, |ms| slept.set(slept.get() + ms));
            say(match out {
                Ok(v) => format!("= v{v}"),
                Err(e) => format!("= e{e}"),
            });
            trace.into_inner().join(" ")
        }).collect();
        println!("{}", rows.join(" ; "));
    }
}
