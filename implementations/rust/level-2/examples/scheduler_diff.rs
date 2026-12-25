//! The Rust scheduler models on the cases of scripts/scheduler_diff.py, one per line in the Lean driver's
//! form: "<form> ; <cancels> ; <not read>", a form `once <delay> v<value>`, `once <delay> e<error>`,
//! `every <interval>` or `atonce <interval>`. A repeating schedule is played twice, by the function and by
//! the machine `Repeating`, whose clock is read at every tick (at 100 instants in a long wait); both must
//! say the same.
use std::io::{self, BufRead};
use uncode_level2::scheduler::{repeat_times, repeat_times_immediate, schedule_run, Outcome, Repeating};

fn ran(times: &[u64]) -> String {
    if times.is_empty() {
        return "ran -".to_string();
    }
    format!("ran {}", times.iter().map(u64::to_string).collect::<Vec<_>>().join(" "))
}

/// None when it says it is active after the cancel, or not active before it.
fn machine(interval: u64, immediate: bool, stop: u64) -> Option<Vec<u64>> {
    let mut r = Repeating::new(interval, immediate);
    let step = (stop / 100 + 1) as usize; // every tick, unless it is a long wait
    let mut times: Vec<u64> = (0..stop).step_by(step).chain(stop.checked_sub(1)).flat_map(|now| r.advance(now)).collect();
    let before = r.is_active();
    r.cancel();
    times.extend(r.advance(stop + 3 * interval));
    (before && !r.is_active()).then_some(times)
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let mut parts = line.split(';');
        let form: Vec<&str> = parts.next().expect("a form").split_whitespace().collect();
        let cancels: Vec<u64> = parts.next().expect("the cancels").split_whitespace().map(|w| w.parse().expect("an instant")).collect();
        let d: u64 = form[1].parse().expect("a delay");
        if form[0] == "once" {
            let n: u64 = form[2][1..].parse().expect("a value");
            let fails = form[2].starts_with('e');
            let r = schedule_run(d, || if fails { Err(n) } else { Ok(n) }, &cancels);
            let said = match r.outcome {
                Outcome::Value(v) => format!("value {v}"),
                Outcome::Failed(e) => format!("failed {e}"),
                Outcome::Cancelled => "cancelled".to_string(),
            };
            println!("{said} told {} {}", r.settled_at, ran(&vec![r.settled_at; r.runs as usize]));
            continue;
        }
        let (immediate, stop) = (form[0] == "atonce", cancels[0]);
        let times = if immediate { repeat_times_immediate(d, stop) } else { repeat_times(d, stop) };
        let played = machine(d, immediate, stop);
        println!("{}{}", ran(&times), if played.as_ref() == Some(&times) { String::new() } else { format!(" but the machine {played:?}") });
    }
}
