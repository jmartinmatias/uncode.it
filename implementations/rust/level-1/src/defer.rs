//! defer: do this later, unless cancelled (specs/level-1/defer/SPEC.md).
//! Proofs: the `defer` section of `proofs/lean/Uncode/Level1.lean`.
//!
//! Like `debounce` and `throttle`, time is handed in as a number instead of read from a
//! clock. `Deferred` holds the work until it is due; a caller with a real clock calls
//! `advance` when its timer runs out. The work is an `FnOnce`, so the compiler itself
//! guarantees it cannot run twice.

/// How a deferred piece of work can end.
#[derive(Debug, Clone, PartialEq)]
pub enum Outcome<A, E> {
    Value(A),
    Failed(E),
    Cancelled,
}

/// Work scheduled for later.
pub struct Deferred<F> {
    due: u64,
    work: Option<F>,
}

impl<A, E, F: FnOnce() -> Result<A, E>> Deferred<F> {
    /// Schedule `work` for `delay` after `now`.
    pub fn new(now: u64, delay: u64, work: F) -> Self {
        Deferred { due: now.saturating_add(delay), work: Some(work) }
    }

    /// When the work is due.
    pub fn due(&self) -> u64 {
        self.due
    }

    /// Whether the work is still waiting: not run, not cancelled.
    pub fn is_pending(&self) -> bool {
        self.work.is_some()
    }

    /// Cancel. Returns the outcome if the cancel took effect, `None` if the work had
    /// already run or was already cancelled: then it changes nothing.
    pub fn cancel(&mut self) -> Option<Outcome<A, E>> {
        self.work.take().map(|_| Outcome::Cancelled)
    }

    /// Let time pass up to `now`. Runs the work if it is due and still waiting.
    pub fn advance(&mut self, now: u64) -> Option<Outcome<A, E>> {
        if now < self.due {
            return None;
        }
        self.work.take().map(|work| match work() {
            Ok(value) => Outcome::Value(value),
            Err(error) => Outcome::Failed(error),
        })
    }
}

/// The outcome, how many times the work ran, and when the promise settled.
#[derive(Debug, Clone, PartialEq)]
pub struct Report<A, E> {
    pub outcome: Outcome<A, E>,
    pub runs: u32,
    pub settled_at: u64,
}

/// The model the proofs use: the work is scheduled at time 0 for `delay` later, and cancel is
/// called at each of the `cancels` times, given in time order. A cancel no later than the delay wins.
pub fn run<A, E, F: FnOnce() -> Result<A, E>>(delay: u64, work: F, cancels: &[u64]) -> Report<A, E> {
    let mut runs = 0;
    let mut deferred = Deferred::new(0, delay, || {
        runs += 1;
        work()
    });
    let mut settled = None;
    for &at in cancels {
        if at > delay {
            settled = settled.or(deferred.advance(at).map(|o| (o, delay)));
        }
        settled = settled.or(deferred.cancel().map(|o| (o, at)));
    }
    let (outcome, settled_at) = settled.or(deferred.advance(delay).map(|o| (o, delay))).expect("due work always settles");
    drop(deferred);
    Report { outcome, runs, settled_at }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ok(v: i32) -> impl FnOnce() -> Result<i32, String> {
        move || Ok(v)
    }

    #[test]
    fn s1_s6_it_runs_once_at_the_delay_and_gives_the_value() {
        assert_eq!(run(100, ok(42), &[]), Report { outcome: Outcome::Value(42), runs: 1, settled_at: 100 });
        let mut d = Deferred::new(10, 100, ok(42));
        assert_eq!(d.due(), 110);
        assert_eq!(d.advance(109), None);
        assert!(d.is_pending());
        assert_eq!(d.advance(110), Some(Outcome::Value(42)));
        assert_eq!(d.advance(500), None);
    }

    #[test]
    fn s3_s4_s12_cancelled_in_time_it_never_runs_and_settles_at_once() {
        assert_eq!(run(100, ok(42), &[10]), Report { outcome: Outcome::Cancelled, runs: 0, settled_at: 10 });
    }

    #[test]
    fn s5_the_works_own_error_comes_out_unchanged() {
        let r = run(10, || Err::<i32, _>("boom".to_string()), &[]);
        assert_eq!(r.outcome, Outcome::Failed("boom".to_string()));
        assert_eq!(r.runs, 1);
    }

    #[test]
    fn s8_a_cancel_after_it_ran_changes_nothing() {
        assert_eq!(run(10, ok(42), &[11]), run(10, ok(42), &[]));
        let mut d = Deferred::new(0, 10, ok(1));
        assert_eq!(d.advance(10), Some(Outcome::Value(1)));
        assert_eq!(d.cancel(), None);
    }

    #[test]
    fn s9_s13_a_delay_of_zero_can_still_be_cancelled() {
        assert_eq!(run(0, ok(1), &[0]), Report { outcome: Outcome::Cancelled, runs: 0, settled_at: 0 });
    }

    #[test]
    fn s11_it_runs_at_most_once_and_did_not_run_exactly_when_a_cancel_came_in_time() {
        // Every list of up to four cancel times below 6, in time order, for every delay below 6.
        for delay in 0..6u64 {
            for code in 0..7u32.pow(4) {
                let mut cancels = Vec::new();
                let mut c = code;
                for _ in 0..4 {
                    if c % 7 < 6 {
                        cancels.push(u64::from(c % 7));
                    }
                    c /= 7;
                }
                cancels.sort_unstable(); // time only goes forward
                let r = run(delay, ok(9), &cancels);
                let in_time = cancels.iter().find(|at| **at <= delay);
                assert!(r.runs <= 1);
                assert_eq!(r.runs == 0, in_time.is_some());
                match in_time {
                    Some(at) => assert_eq!(r, Report { outcome: Outcome::Cancelled, runs: 0, settled_at: *at }),
                    None => assert_eq!(r, Report { outcome: Outcome::Value(9), runs: 1, settled_at: delay }),
                }
            }
        }
    }

    #[test]
    fn s15_a_delay_too_large_to_add_is_never_due_but_can_be_cancelled() {
        let mut d = Deferred::new(5, u64::MAX, ok(1));
        assert_eq!(d.advance(u64::MAX - 1), None);
        assert_eq!(d.cancel(), Some(Outcome::Cancelled));
        assert_eq!(d.cancel(), None);
    }
}
