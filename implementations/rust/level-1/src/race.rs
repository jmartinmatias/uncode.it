//! race: start several pieces of work at once; the first to finish wins
//! (specs/level-1/race/SPEC.md). Proofs: the `race` section of `proofs/lean/Uncode/Level1.lean`.
//!
//! Each function runs on its own thread with its own copy of the input. The losers are not
//! stopped: they run to their end and their results are dropped.

use std::sync::mpsc;
use std::thread;

/// One piece of work in a race.
pub type Runner<A, B, E> = Box<dyn FnOnce(A) -> Result<B, E> + Send + 'static>;

/// How a race can end without a value.
#[derive(Debug, PartialEq)]
pub enum RaceError<E> {
    /// A race needs at least one function.
    Empty,
    /// Plain race: the first to finish failed. Settled race: all failed, and this is the last failure to arrive.
    Failed(E),
    /// Every function ended without an outcome (they panicked).
    NoneFinished,
}

fn start<A, B, E>(fns: Vec<Runner<A, B, E>>, input: A) -> mpsc::Receiver<Result<B, E>>
where
    A: Clone + Send + 'static,
    B: Send + 'static,
    E: Send + 'static,
{
    let (send, receive) = mpsc::channel();
    for f in fns {
        let (send, input) = (send.clone(), input.clone());
        thread::spawn(move || {
            // Once the race is over nobody listens: a loser's result is dropped here.
            let _ = send.send(f(input));
        });
    }
    receive
}

/// The first to finish wins, result or error. It does not wait for a success.
pub fn race<A, B, E>(fns: Vec<Runner<A, B, E>>, input: A) -> Result<B, RaceError<E>>
where
    A: Clone + Send + 'static,
    B: Send + 'static,
    E: Send + 'static,
{
    if fns.is_empty() {
        return Err(RaceError::Empty);
    }
    match start(fns, input).recv() {
        Ok(Ok(value)) => Ok(value),
        Ok(Err(error)) => Err(RaceError::Failed(error)),
        Err(_) => Err(RaceError::NoneFinished),
    }
}

/// The first success wins, whatever the others do. It fails only when every function has
/// finished and failed, with the last failure to arrive. With no success and a function that
/// never finishes, it never returns.
pub fn race_settled<A, B, E>(fns: Vec<Runner<A, B, E>>, input: A) -> Result<B, RaceError<E>>
where
    A: Clone + Send + 'static,
    B: Send + 'static,
    E: Send + 'static,
{
    if fns.is_empty() {
        return Err(RaceError::Empty);
    }
    let receive = start(fns, input);
    let mut last = None;
    loop {
        match receive.recv() {
            Ok(Ok(value)) => return Ok(value),
            Ok(Err(error)) => last = Some(error),
            Err(_) => return Err(last.map(RaceError::Failed).unwrap_or(RaceError::NoneFinished)),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::{Arc, Mutex};
    use std::time::{Duration, Instant};

    fn after(ms: u64, outcome: Result<&'static str, &'static str>) -> Runner<i32, &'static str, &'static str> {
        Box::new(move |_x| {
            thread::sleep(Duration::from_millis(ms));
            outcome
        })
    }

    #[test]
    fn s1_the_fastest_wins() {
        assert_eq!(race(vec![after(500, Ok("slow")), after(10, Ok("fast"))], 1), Ok("fast"));
    }

    #[test]
    fn s2_every_function_gets_the_same_input() {
        let seen = Arc::new(Mutex::new(Vec::new()));
        let note = |ms: u64| -> Runner<i32, i32, &'static str> {
            let seen = seen.clone();
            Box::new(move |x| { seen.lock().unwrap().push(x); thread::sleep(Duration::from_millis(ms)); Ok(x) })
        };
        assert_eq!(race(vec![note(10), note(30)], 7), Ok(7));
        thread::sleep(Duration::from_millis(60));
        assert_eq!(*seen.lock().unwrap(), vec![7, 7]);
    }

    #[test]
    fn s3_an_error_that_arrives_first_wins() {
        assert_eq!(race(vec![after(10, Err("fail")), after(500, Ok("ok"))], 1), Err(RaceError::Failed("fail")));
    }

    #[test]
    fn s4_s5_one_function_is_that_function_and_none_is_refused() {
        assert_eq!(race(vec![after(1, Ok("only"))], 1), Ok("only"));
        assert_eq!(race::<i32, &str, &str>(vec![], 1), Err(RaceError::Empty));
        assert_eq!(race_settled::<i32, &str, &str>(vec![], 1), Err(RaceError::Empty));
    }

    #[test]
    fn s6_the_losers_are_not_stopped() {
        let finished = Arc::new(Mutex::new(Vec::new()));
        let run = |ms: u64, name: &'static str| -> Runner<i32, &'static str, &'static str> {
            let finished = finished.clone();
            Box::new(move |_x| { thread::sleep(Duration::from_millis(ms)); finished.lock().unwrap().push(name); Ok(name) })
        };
        assert_eq!(race(vec![run(10, "fast"), run(300, "slow")], 1), Ok("fast"));
        assert_eq!(*finished.lock().unwrap(), vec!["fast"]);
        thread::sleep(Duration::from_millis(600));
        assert_eq!(*finished.lock().unwrap(), vec!["fast", "slow"]);
    }

    #[test]
    fn s7_s12_settled_waits_for_the_first_success() {
        assert_eq!(race_settled(vec![after(5, Err("early")), after(200, Ok("ok")), after(400, Err("late"))], 1), Ok("ok"));
    }

    #[test]
    fn s8_s11_settled_all_fail_gives_the_last_failure_to_arrive() {
        // Changed 29 Nov 2026: with 40 ms against 5 ms, a busy machine started B late enough that it
        // arrived last (seen in the full suite). The gaps in these tests are now several times wider.
        assert_eq!(race_settled(vec![after(300, Err("A")), after(5, Err("B"))], 1), Err(RaceError::Failed("A")));
    }

    #[test]
    fn s10_they_run_at_once_not_one_after_another() {
        let start = Instant::now();
        assert!(race(vec![after(500, Ok("a")), after(500, Ok("b"))], 1).is_ok());
        assert!(start.elapsed() < Duration::from_millis(800)); // one after the other: 1000 ms
    }

    #[test]
    fn s14_no_success_and_one_that_never_finishes_never_ends() {
        let (done, ended) = mpsc::channel();
        thread::spawn(move || {
            let never: Runner<i32, &str, &str> = Box::new(|_| loop { thread::sleep(Duration::from_secs(3600)) });
            let _ = race_settled(vec![never, after(5, Err("x"))], 1);
            let _ = done.send(());
        });
        assert!(ended.recv_timeout(Duration::from_millis(100)).is_err());
    }
}
