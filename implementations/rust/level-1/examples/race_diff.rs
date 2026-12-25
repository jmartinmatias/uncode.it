//! The Rust race on the cases of scripts/race_diff.py, one per line in the Lean driver's form:
//! "<form> <makes> ; <start> <work> ... ; ...", a work `ok3`, `er3` or `-` (never finishes). Each use is a
//! race of its own here, so its start says nothing. Prints per use `<outcome>@<instant>` or `-`, then `|`
//! and all the work that finished.
//!
//! The race is real threads, and nothing here measures time. Every function waits at a gate. The gates of
//! one instant are opened together; the next ones only when the threads of these have ended, for then what
//! they gave has arrived (a thread's own values are dropped after its last statement, which is the send).
//! After each instant the driver looks whether the race has ended. A race that ends without being seen
//! in time gives itself away, for its outcome is that of an earlier instant: it is run again with more
//! patience, so a busy machine is no fault, and a race that waits too long is one, every time. The work that
//! never finishes is let go at the end, each with a failure of its own: a race that gives one of
//! those had not ended before.
use std::cell::RefCell;
use std::io::{self, BufRead};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::mpsc::{channel, Sender};
use std::thread;
use std::time::Duration;
use uncode_level1::race::{race, race_settled, RaceError, Runner};

const INPUT: u32 = 42;
/// Set when a race hung that should not. The comparison has failed by then, so the rest wait less long.
static HUNG: AtomicBool = AtomicBool::new(false);

fn hangs() -> Duration {
    Duration::from_secs(if HUNG.load(Relaxed) { 1 } else { 20 })
}

/// Dropped when the thread it was left on has ended.
struct Gone(Sender<usize>, usize);
impl Drop for Gone {
    fn drop(&mut self) {
        let _ = self.0.send(self.1);
    }
}
thread_local! { static GONE: RefCell<Option<Gone>> = const { RefCell::new(None) }; }

/// `None` never finishes; else the instant and whether it succeeds.
type Work = Option<(u64, bool)>;

fn work(word: &str) -> Work {
    (word != "-").then(|| (word[2..].parse().expect("an instant"), word.starts_with("ok")))
}

/// What the race showed, and whether it was seen to end at the instant its outcome belongs to.
fn play(settled: bool, runs: &[Work], patience: Duration) -> (String, bool) {
    let (gone, arrived) = channel();
    let (mut gates, mut fns) = (Vec::new(), Vec::<Runner<u32, usize, usize>>::new());
    for (place, run) in runs.iter().enumerate() {
        let (gate, opened) = channel::<()>();
        gates.push(Some(gate));
        let (gone, succeeds) = (gone.clone(), matches!(run, Some((_, true))));
        fns.push(Box::new(move |input| {
            GONE.with(|g| *g.borrow_mut() = Some(Gone(gone, place)));
            let _ = opened.recv(); // until the gate is dropped
            assert_eq!(input, INPUT);
            if succeeds { Ok(place) } else { Err(place) }
        }));
    }
    let (end, ended) = channel();
    thread::spawn(move || end.send(if settled { race_settled(fns, INPUT) } else { race(fns, INPUT) }));
    let mut instants: Vec<u64> = runs.iter().flatten().map(|r| r.0).collect();
    instants.sort_unstable();
    instants.dedup();
    let (mut out, mut finished) = (None, Vec::new());
    for t in instants {
        let due: Vec<usize> = (0..runs.len()).filter(|&i| runs[i].is_some_and(|r| r.0 == t)).collect();
        due.iter().for_each(|&i| gates[i] = None);
        for _ in &due {
            let Ok(place) = arrived.recv_timeout(hangs()) else {
                HUNG.store(true, Relaxed);
                return (format!("a function due at {t} did not end though it could"), true);
            };
            finished.push((place, t));
        }
        out = out.or_else(|| ended.recv_timeout(patience).ok().map(|r| (r, Some(t))));
    }
    gates.clear();
    let Some((result, at)) = out.or_else(|| ended.recv_timeout(hangs()).ok().map(|r| (r, None))) else {
        HUNG.store(true, Relaxed);
        return ("no end though every function has ended".to_string(), true);
    };
    let (word, place) = match result {
        Ok(place) => ("ok", place),
        Err(RaceError::Failed(place)) => ("er", place),
        Err(RaceError::Empty) => return ("refused".to_string(), true),
        Err(RaceError::NoneFinished) => return ("none finished".to_string(), true),
    };
    let own = runs[place].map(|r| r.0);
    let answer = match at {
        None if own.is_none() => "-".to_string(),
        None => format!("{word}{place}@the end"),
        Some(t) => format!("{word}{place}@{t}"),
    };
    finished.sort_unstable();
    let finished: Vec<String> = finished.iter().map(|&(i, t)| format!("{}{i}@{t}", if runs[i].is_some_and(|r| r.1) { "ok" } else { "er" })).collect();
    (format!("{answer} | {}", finished.join(" ")), at == own)
}

fn answer(line: &str) -> String {
    let mut parts = line.split(';');
    let settled = parts.next().expect("a form").starts_with("settled");
    let uses = parts.map(|part| {
        let runs: Vec<Work> = part.split_whitespace().skip(1).map(work).collect();
        let mut shown = (String::new(), false);
        for patience in [2, 20, 200, 2000] {
            shown = play(settled, &runs, Duration::from_millis(patience));
            if shown.1 {
                break;
            }
        }
        shown.0
    });
    uses.collect::<Vec<_>>().join(" ; ")
}

fn main() {
    let lines: Vec<String> = io::stdin().lock().lines().map(|l| l.expect("a line")).collect();
    thread::scope(|s| {
        let parts: Vec<_> = lines.chunks(lines.len() / 8 + 1).map(|part| s.spawn(move || part.iter().map(|l| answer(l)).collect::<Vec<_>>())).collect();
        for row in parts.into_iter().flat_map(|p| p.join().expect("a part")) {
            println!("{row}");
        }
    });
}
