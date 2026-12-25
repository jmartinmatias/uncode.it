//! The Rust emitter model on the cases of scripts/emitter_diff.py, one per line in the Lean driver's
//! form (see proofs/lean/diff/EmitterDiff.lean). The model calls nobody: `emit` gives back the numbers
//! of the listeners, and this driver runs them, each doing what its script says to the same emitter.
use std::io::{self, BufRead};
use uncode_level2::emitter::Emitter;

struct Play<'a> {
    e: Emitter<usize>,
    made: Vec<usize>, // the listener function of each subscription
    budgets: Vec<u32>,
    scripts: Vec<Vec<&'a str>>,
    emits: usize,
    out: Vec<String>,
}

impl Play<'_> {
    fn called(&mut self, f: usize, data: &str) {
        self.out.push(format!("{f}={data}"));
        if self.budgets[f] == 0 {
            return;
        }
        self.budgets[f] -= 1;
        for step in self.scripts[f].clone() {
            if step == "!" {
                self.out.push(format!("!{f}"));
                return;
            }
            self.step(step);
        }
    }

    fn step(&mut self, s: &str) {
        let digit = |i: usize| s[i..=i].parse::<usize>().expect("a digit");
        match &s[..1] {
            "+" => {
                self.made.push(digit(1));
                assert_eq!(self.e.on(digit(2)) + 1, self.made.len());
            }
            "1" => {
                self.made.push(digit(1));
                assert_eq!(self.e.once(digit(2)) + 1, self.made.len());
            }
            "-" => self.e.off(s[1..].parse().expect("a number")),
            "x" => self.take_out(digit(2), Some(digit(1))),
            "X" => self.take_out(digit(1), None),
            "C" => self.e.clear(),
            "?" => self.out.push(format!("?{}={}", digit(1), self.e.listener_count(&digit(1)))),
            k => {
                let data = match k {
                    ">" => self.emits.to_string(),
                    "~" => "n".to_string(),
                    _ => "z".to_string(),
                };
                self.emits += 1;
                for id in self.e.emit(&digit(1)) {
                    self.called(self.made[id], &data);
                }
            }
        }
    }

    fn take_out(&mut self, event: usize, f: Option<usize>) {
        let ids: Vec<usize> = self.e.listeners().iter().filter(|l| l.event == event && f.unwrap_or(self.made[l.id]) == self.made[l.id]).map(|l| l.id).collect();
        for id in ids {
            self.e.off(id);
        }
    }
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let parts: Vec<&str> = line.split(';').collect();
        let mut p = Play {
            e: Emitter::new(),
            made: vec![],
            budgets: parts[1].split_whitespace().map(|w| w.parse().expect("a number")).collect(),
            scripts: parts[2].split('|').map(|s| s.split_whitespace().collect()).collect(),
            emits: 0,
            out: vec![],
        };
        for step in parts[3].split_whitespace() {
            p.step(step);
        }
        let end: Vec<String> = (0..10).flat_map(|i| p.e.emit(&(i % 5))).map(|id| p.made[id].to_string()).collect();
        println!("{} / {}", p.out.join(" "), end.join(" "));
    }
}
