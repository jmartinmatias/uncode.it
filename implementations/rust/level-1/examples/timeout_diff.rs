//! The Rust timeout on the cases of scripts/timeout_diff.py, one per line in the Lean driver's form with a
//! 1 in front when the calls are made all at once: "<together> calls <limit>:<work>:<cleanup> ...", a
//! work `n` (never ends) or `v` or `e`, the instant it ends, `,` and its value or error. Prints for each
//! call its answer, the instant, whether the work was started, how often the clean-up ran and whether the
//! work was told to stop. `timeout` and `timeout_with` give the work nothing to look at; each case is
//! played with them and, on its own, with the two forms that give it a `Cancel`. They must agree.
//!
//! The brick waits on the real clock, so a case is played as scripts/diff_clock_go plays it: a tick of
//! the model is two units, a limit runs out half a tick early (a tie goes to it), a playing that ran half
//! a unit late is thrown away, and an answer counts when two playings, with units of different length,
//! gave it. After thirteen playings the program fails and says so.
use std::io::{self, BufRead};
use std::panic::{catch_unwind, panic_any, AssertUnwindSafe};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::SeqCst};
use std::sync::mpsc::{channel, Receiver, Sender};
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};
use uncode_level1::timeout::{timeout, timeout_cancellable, timeout_cancellable_with, timeout_with, Cancel, TimeoutError};

const LONG: i64 = 17179870; // a limit from here on is given in real milliseconds, not in the clock's units
const TICK_MS: i64 = 125;
const AT_ONCE: usize = 48; // playings side by side

#[derive(Clone)]
struct Call {
    limit: i64,
    kind: char,
    end: u64,
    value: u32,
    cleanup: u32,
}

struct Play {
    unit: Duration,
    start: Instant,
    late: AtomicBool,
}

impl Play {
    /// Wait until `n` units after the start.
    fn at(&self, n: u64) {
        let due = self.start + self.unit * n as u32;
        thread::sleep(due.saturating_duration_since(Instant::now()));
        if due.elapsed() >= self.unit / 2 {
            self.late.store(true, SeqCst);
        }
    }

    /// The time in ticks of the model, two units each, rounded up.
    fn tick(&self) -> u64 {
        let (since, unit) = (self.start.elapsed().as_nanos(), self.unit.as_nanos());
        if since % unit >= unit / 2 {
            self.late.store(true, SeqCst);
        }
        ((since / unit) as u64).div_ceil(2)
    }
}

/// What a playing prints for each call, and whether its work was told to stop.
type Rows = Vec<(String, bool)>;

/// What a clean-up that fails panics with.
struct CleanupFailed;

/// Make one call at the tick `began`; what to print once everything is over, and the tick by which it is.
/// Work that never ends waits for `over` to be dropped; `ended` is dropped when the work has ended.
fn one(p: &Arc<Play>, c: &Call, cancellable: bool, began: u64, over: Receiver<()>, ended: Sender<()>) -> (impl FnOnce() -> (String, bool), u64) {
    let (started, told, cleaned) = (Arc::new(AtomicU32::new(0)), Arc::new(AtomicBool::new(false)), AtomicU32::new(0));
    let (play, begun, seen, Call { limit, kind, end, value, cleanup }) = (p.clone(), started.clone(), told.clone(), c.clone());
    let work = move |cancel: &Cancel| -> Result<u32, u32> {
        let _ended = ended;
        begun.fetch_add(1, SeqCst);
        play.at(2 * began); // says so when the work began late
        if kind == 'n' {
            let _ = over.recv();
        } else if end > 0 {
            play.at(2 * (began + end));
        }
        seen.store(cancel.is_cancelled(), SeqCst);
        if kind == 'v' { Ok(value) } else { Err(value) }
    };
    let ms = match limit {
        LONG.. => limit * TICK_MS,
        1.. => (2 * limit - 1) * p.unit.as_millis() as i64,
        _ => limit,
    };
    p.at(2 * began);
    let message = (limit % 2 != 0).then_some("too slow");
    let clean = || {
        cleaned.fetch_add(1, SeqCst);
        if cleanup == 2 {
            panic_any(CleanupFailed);
        }
    };
    let got = catch_unwind(AssertUnwindSafe(|| match (cleanup, message) {
        (0, None) if cancellable => timeout_cancellable(work, ms),
        (0, None) => timeout(move || work(&Cancel::default()), ms),
        _ if cancellable => timeout_cancellable_with(work, ms, (cleanup > 0).then_some(clean), message),
        _ => timeout_with(move || work(&Cancel::default()), ms, (cleanup > 0).then_some(clean), message),
    }));
    let at = p.tick();
    let answer = match got {
        Ok(Ok(v)) => format!("v{v}"),
        Ok(Err(e)) if e.is_timeout() != matches!(e, TimeoutError::TimedOut { .. }) => "is_timeout is wrong about the error".to_string(),
        Ok(Err(TimeoutError::Failed(e))) => format!("e{e}"),
        Ok(Err(TimeoutError::TimedOut { .. })) if cleanup == 2 => "the limit, without the clean-up's panic".to_string(),
        Ok(Err(TimeoutError::TimedOut { ms: of, message: text })) if of == ms && message.map_or(text.contains(&format!("{ms}ms")), |m| m == text) => "T".to_string(),
        Ok(Err(TimeoutError::TimedOut { .. })) => "the limit, with another limit or message".to_string(),
        Ok(Err(TimeoutError::Panicked)) => "the work panicked".to_string(),
        Err(panic) if panic.is::<CleanupFailed>() => "T".to_string(),
        Err(_) => "a panic".to_string(),
    };
    (move || (format!("{answer}@{} {} {}", at - began, started.load(SeqCst), cleaned.load(SeqCst)), told.load(SeqCst)), at.max(began + end))
}

/// The row the two kinds of form agree on, with whether each work was told.
fn agreed(plain: &[(String, bool)], asked: &[(String, bool)]) -> String {
    let join = |rows: &[(String, bool)]| rows.iter().map(|(row, _)| row.clone()).collect::<Vec<_>>().join(" ; ");
    if join(plain) != join(asked) {
        return format!("with a Cancel: {} (but without: {})", join(asked), join(plain));
    }
    asked.iter().map(|(row, told)| format!("{row} {}", *told as u8)).collect::<Vec<_>>().join(" ; ")
}

fn play(p: &Arc<Play>, together: bool, cancellable: bool, calls: &[Call]) -> Rows {
    let (ended, all_ended) = channel();
    let (overs, waits): (Vec<Sender<()>>, Vec<Receiver<()>>) = calls.iter().map(|_| channel()).unzip();
    let asked = calls.iter().zip(waits);
    let rows: Vec<_> = if together {
        thread::scope(|s| {
            let calls: Vec<_> = asked.map(|(c, over)| (c, over, ended.clone())).map(|(c, over, ended)| s.spawn(move || one(p, c, cancellable, 0, over, ended))).collect();
            calls.into_iter().map(|t| t.join().expect("a call")).collect()
        })
    } else {
        let mut began = 0;
        asked.map(|(c, over)| {
            let row = one(p, c, cancellable, began, over, ended.clone());
            began = p.tick();
            row
        }).collect()
    };
    p.at(2 * rows.iter().map(|(_, last)| *last).max().unwrap_or(0) + 1);
    drop((overs, ended));
    let _ = all_ended.recv(); // an error, once every work has ended
    rows.into_iter().map(|(row, _)| row()).collect()
}

fn parse(line: &str) -> (bool, Vec<Call>) {
    let mut words = line.split_whitespace();
    let together = words.next() == Some("1");
    let calls = words.skip(1).map(|w| {
        let parts: Vec<&str> = w.split(':').collect();
        let kind = parts[1].chars().next().expect("a work");
        let (end, value) = parts[1][1..].split_once(',').unwrap_or(("0", "0"));
        Call {
            limit: parts[0].parse().expect("a limit"),
            kind,
            end: end.parse().expect("an instant"),
            value: value.parse().expect("a value"),
            cleanup: parts[2].parse().expect("a clean-up"),
        }
    });
    (together, calls.collect())
}

fn main() {
    std::panic::set_hook(Box::new(|_| {})); // the clean-ups that fail are meant to
    let cases: Vec<_> = io::stdin().lock().lines().map(|l| parse(&l.expect("a line"))).collect();
    // Each case twice, `2 * i` without a Cancel and `2 * i + 1` with one: a playing holds one form, so
    // that a thread that comes late on a busy machine spoils one of them and not both.
    let mut answers: Vec<Option<Rows>> = vec![None; 2 * cases.len()];
    let seen: Vec<Mutex<Vec<Rows>>> = answers.iter().map(|_| Mutex::new(vec![])).collect();
    for unit in [4, 5, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192] {
        let todo: Vec<usize> = (0..answers.len()).filter(|&i| answers[i].is_none()).collect();
        for some in todo.chunks(AT_ONCE) {
            thread::scope(|s| {
                for &i in some {
                    let ((together, calls), seen) = (&cases[i / 2], &seen);
                    s.spawn(move || {
                        let p = Arc::new(Play { unit: Duration::from_millis(unit), start: Instant::now() + Duration::from_millis(20), late: AtomicBool::new(false) });
                        let row = play(&p, *together, i % 2 == 1, calls);
                        if !p.late.load(SeqCst) {
                            seen[i].lock().unwrap().push(row);
                        }
                    });
                }
            });
        }
        for i in todo {
            let mut rows = seen[i].lock().unwrap().clone();
            answers[i] = rows.pop().filter(|last| rows.contains(last));
        }
    }
    let none = answers.iter().filter(|a| a.is_none()).count();
    if none > 0 {
        eprintln!("{none} of {} playings gave no answer twice in thirteen; the machine is too busy, or the brick answers by chance", answers.len());
        std::process::exit(1);
    }
    let two = seen.iter().filter(|s| { let s = s.lock().unwrap(); s.iter().any(|r| r != &s[0]) }).count();
    if two > 0 {
        eprintln!("{two} of {} playings gave more than one answer before one came twice", answers.len());
    }
    let answers: Vec<_> = answers.into_iter().flatten().collect();
    answers.chunks(2).for_each(|pair| println!("{}", agreed(&pair[0], &pair[1])));
}
