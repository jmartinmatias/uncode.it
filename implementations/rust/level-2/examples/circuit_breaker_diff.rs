//! The Rust breaker on the cases of scripts/circuit_breaker_diff.py that have no call that takes time,
//! one per line in the Lean driver's form (proofs/lean/diff/CircuitBreakerDiff.lean says which):
//! `r <limit> <good trials> <wait> <listener> ; <events>` or `n <limit> <good trials> <wait> <before> ;
//! <instants>`. The breaker here has no listener: a change is told by the state before and after.
use std::io::{self, BufRead};
use uncode_level2::circuit_breaker::{Breaker, Mode, Outcome};

struct Run {
    breaker: Breaker,
    limit: u32,
    listener: u32,
    log: Vec<String>,
}

fn name(mode: Mode) -> &'static str {
    match mode {
        Mode::Closed => "closed",
        Mode::Open => "open",
        Mode::HalfOpen => "half-open",
    }
}

impl Run {
    /// The state as it is, with no wait ended: asked of a copy, at an instant before every event.
    fn still(&self) -> Mode {
        self.breaker.clone().mode(0)
    }

    /// What somebody who looks sees; looking may end the wait. `before` is the last state told.
    fn look(&mut self, before: Mode, now: u64) -> String {
        let mode = self.breaker.mode(now);
        self.told(before, mode, now);
        match mode {
            Mode::Closed => {
                let count = self.breaker.failures();
                format!("closed:{count}{}", if count < self.limit { "" } else { "!" })
            }
            _ if self.breaker.failures() == 0 => name(mode).to_string(),
            _ => format!("{}:{}", name(mode), self.breaker.failures()),
        }
    }

    /// The state went from `from` to `to`: say so when there is a listener, and let it look.
    fn told(&mut self, from: Mode, to: Mode, now: u64) {
        if from == to || self.listener == 0 {
            return;
        }
        self.log.push(format!("{}>{}@{now}", name(from), name(to)));
        if self.listener == 2 {
            let seen = self.look(to, now);
            self.log.push(format!("({seen})"));
        }
    }

    fn call(&mut self, now: u64, n: u32, ok: bool) {
        // what the call will find when it asks whether the wait is over
        let found = self.breaker.clone().mode(now);
        self.told(self.still(), found, now);
        let log = &mut self.log;
        let back = self.breaker.call(now, || {
            log.push(format!("run{n}"));
            if ok { Ok(n) } else { Err(n) }
        });
        self.told(found, self.still(), now);
        self.log.push(match back {
            Outcome::Value(n) => format!("ok{n}"),
            Outcome::Failed(n) => format!("err{n}"),
            Outcome::Refused => format!("no{n}"),
        });
    }
}

fn numbers(words: &str) -> Vec<u64> {
    words.split_whitespace().map(|w| w.parse().expect("a number")).collect()
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, rest) = line.split_once(';').expect("a case");
        let head_numbers = numbers(&head[1..]);
        let [limit, good, wait, last] = head_numbers[..] else { panic!("four numbers") };
        let mut run = Run { breaker: Breaker::new(limit as u32, good as u32, wait), limit: limit as u32, listener: 0, log: Vec::new() };
        if head.starts_with('n') {
            let times = numbers(rest);
            for &now in vec![0; last as usize].iter().chain(&times) {
                run.call(now, 1, false);
            }
            let seen = run.look(run.still(), times.last().copied().unwrap_or(0));
            println!("[{seen}]");
            continue;
        }
        run.listener = last as u32;
        for event in rest.split_whitespace() {
            let (now, n) = event[1..].split_once(':').expect("an event");
            let (now, n) = (now.parse().expect("an instant"), n.parse().expect("a number"));
            match &event[..1] {
                "o" => run.call(now, n, true),
                "x" => run.call(now, n, false),
                "r" => {
                    let before = run.still();
                    run.breaker.reset();
                    run.told(before, Mode::Closed, now);
                }
                "p" => {
                    run.look(run.still(), now);
                    let before = run.still();
                    if before != Mode::Open {
                        run.breaker.force_open(now);
                        run.told(before, Mode::Open, now);
                    }
                }
                _ => {
                    let seen = run.look(run.still(), now);
                    run.log.push(format!("[{seen}]"));
                }
            }
        }
        println!("{}", run.log.join(" "));
    }
}
