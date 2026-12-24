//! The Rust debounce model on the cases of scripts/debounce_diff.py, one per line in the Lean driver's
//! form: "<leading> <delay> ; <events>", an event a kind (`c` call, `x` cancel, `f` flush), its instant,
//! `:` and its argument. Prints every firing as `<argument>@<instant>`, or `-`.
use std::io::{self, BufRead};
use uncode_level1::debounce::{run, Event};

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, events) = line.split_once(';').expect("a case");
        let head: Vec<u64> = head.split_whitespace().map(|w| w.parse().expect("a number")).collect();
        let events = events.split_whitespace().map(|w| {
            let (t, a) = w[1..].split_once(':').expect("an event");
            let (t, a): (u64, u32) = (t.parse().expect("an instant"), a.parse().expect("an argument"));
            match &w[..1] {
                "c" => Event::Call(t, a),
                "x" => Event::Cancel(t),
                _ => Event::Flush(t),
            }
        });
        let fired: Vec<String> = run(head[0] == 1, head[1], events.collect()).iter().map(|(t, a)| format!("{a}@{t}")).collect();
        println!("{}", if fired.is_empty() { "-".to_string() } else { fired.join(" ") });
    }
}
