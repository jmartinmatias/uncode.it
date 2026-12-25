//! The Rust throttle model on the cases of scripts/throttle_diff.py, one per line:
//! "<leading> <trailing> <interval> ; <history>", an event `c<instant>:<argument>` (call) or
//! `x<instant>` (cancel). Prints every firing as `<argument>@<instant>`, or `-`, with `+` after the
//! argument when the call fired at once, then ` of ` and the number of calls, then ` ; ` and when the
//! open interval ends after each event, or `-`.
//!
//! Each case is played twice: by `run`, and one step at a time as a caller with a clock does, who
//! calls `advance` just before an interval ends and when it ends. Both must fire the same.
use std::io::{self, BufRead};
use uncode_level1::throttle::{run, Event, Throttler};

fn show(fired: &[(u64, u32)], at_once: &[(u64, u32)]) -> String {
    let fired: Vec<String> = fired.iter().map(|f| format!("{}{}@{}", f.1, if at_once.contains(f) { "+" } else { "" }, f.0)).collect();
    if fired.is_empty() { "-".to_string() } else { fired.join(" ") }
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, events) = line.split_once(';').expect("a case");
        let head: Vec<u64> = head.split_whitespace().map(|w| w.parse().expect("a number")).collect();
        let (leading, trailing, interval) = (head[0] == 1, head[1] == 1, head[2]);
        let events: Vec<Event<u32>> = events
            .split_whitespace()
            .map(|w| match w[1..].split_once(':') {
                Some((t, a)) => Event::Call(t.parse().expect("an instant"), a.parse().expect("an argument")),
                None => Event::Cancel(w[1..].parse().expect("an instant")),
            })
            .collect();
        let whole = run(leading, trailing, interval, events.clone());
        let mut t = Throttler::with(interval, leading, trailing);
        let (mut steps, mut at_once, mut ends, mut calls) = (Vec::new(), Vec::new(), Vec::new(), 0);
        for event in events {
            let (Event::Call(now, _) | Event::Cancel(now)) = event;
            while let Some(end) = t.window_end().filter(|end| *end <= now) {
                steps.extend(t.advance(end.saturating_sub(1)));
                steps.extend(t.advance(end));
                if t.window_end() == Some(end) {
                    break; // an interval that does not end when it should: do not wait for it for ever
                }
            }
            let own = match event {
                Event::Call(now, a) => {
                    calls += 1;
                    t.call(now, a)
                }
                Event::Cancel(now) => t.cancel(now),
            };
            at_once.extend(own.iter().copied());
            steps.extend(own);
            ends.push(t.window_end().map_or("-".to_string(), |end| end.to_string()));
        }
        steps.extend(t.finish());
        let fired = if whole == steps { show(&whole, &at_once) } else { format!("run: {}, step by step: {}", show(&whole, &at_once), show(&steps, &at_once)) };
        println!("{fired} of {calls} ; {}", ends.join(" "));
    }
}
