//! circuit-breaker: stop calling what keeps failing (specs/level-2/circuit-breaker/SPEC.md).
//! Proofs: the `breaker` section of `proofs/lean/Uncode/Level2.lean`. They are about a model;
//! this code is that model, with time handed in as a number, and is tested against the rules.
//!
//! Closed: calls go through and failures in a row are counted. Open: calls are refused
//! without being made until the wait has passed. Half-open: calls go through as trials; one
//! failure reopens, enough successes close. `call` takes `&mut self`, so the borrow checker
//! itself rules out two calls in flight at once: there is never more than one trial.

/// The three states.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Mode {
    Closed,
    Open,
    HalfOpen,
}

/// How a call through the breaker ended.
#[derive(Debug, Clone, PartialEq)]
pub enum Outcome<T, E> {
    /// The work ran and gave a value.
    Value(T),
    /// The work ran and failed with its own error, unchanged.
    Failed(E),
    /// The breaker was open: the work was not run.
    Refused,
}

/// A breaker. Limits below 1 count as 1.
#[derive(Debug, Clone, PartialEq)]
pub struct Breaker {
    fail_max: u32,
    succ_max: u32,
    wait: u64,
    mode: Mode,
    failures: u32,
    successes: u32,
    opened_at: u64,
}

impl Breaker {
    /// Open after `fail_max` failures in a row; try again `wait` later; close after `succ_max` good trials.
    pub fn new(fail_max: u32, succ_max: u32, wait: u64) -> Self {
        Breaker { fail_max: fail_max.max(1), succ_max: succ_max.max(1), wait, mode: Mode::Closed, failures: 0, successes: 0, opened_at: 0 }
    }

    /// The state at time `now`: an open breaker whose wait is over is half-open.
    pub fn mode(&mut self, now: u64) -> Mode {
        if self.mode == Mode::Open && self.opened_at.saturating_add(self.wait) <= now {
            self.mode = Mode::HalfOpen;
            self.successes = 0;
        }
        self.mode
    }

    /// Failures in a row counted so far.
    pub fn failures(&self) -> u32 {
        self.failures
    }

    /// Call `work` through the breaker at time `now`.
    pub fn call<T, E>(&mut self, now: u64, work: impl FnOnce() -> Result<T, E>) -> Outcome<T, E> {
        if self.mode(now) == Mode::Open {
            return Outcome::Refused;
        }
        match work() {
            Ok(value) => {
                self.record(now, true);
                Outcome::Value(value)
            }
            Err(error) => {
                self.record(now, false);
                Outcome::Failed(error)
            }
        }
    }

    fn record(&mut self, now: u64, ok: bool) {
        match (self.mode, ok) {
            (Mode::Closed, true) => self.failures = 0,
            (Mode::Closed, false) => {
                self.failures += 1;
                if self.failures >= self.fail_max {
                    self.open(now);
                }
            }
            (Mode::HalfOpen, true) => {
                self.successes += 1;
                if self.successes >= self.succ_max {
                    self.reset();
                }
            }
            (Mode::HalfOpen, false) => self.open(now),
            (Mode::Open, _) => {}
        }
    }

    fn open(&mut self, now: u64) {
        self.mode = Mode::Open;
        self.failures = 0;
        self.successes = 0;
        self.opened_at = now;
    }

    /// Close by hand, with nothing counted.
    pub fn reset(&mut self) {
        self.mode = Mode::Closed;
        self.failures = 0;
        self.successes = 0;
    }

    /// Open by hand at time `now`.
    pub fn force_open(&mut self, now: u64) {
        self.open(now);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fail() -> Result<i32, &'static str> {
        Err("x")
    }

    fn ok() -> Result<i32, &'static str> {
        Ok(7)
    }

    #[test]
    fn s1_a_success_while_closed_goes_through() {
        let mut b = Breaker::new(3, 1, 100);
        assert_eq!(b.call(0, ok), Outcome::Value(7));
        assert_eq!(b.mode(0), Mode::Closed);
    }

    #[test]
    fn s2_s3_enough_failures_in_a_row_open_it_fewer_do_not_whenever_they_happen() {
        for limit in [1u32, 2, 5] {
            for had in 0..limit {
                let mut b = Breaker::new(limit, 1, 100);
                for i in 0..had {
                    assert_eq!(b.call(u64::from(i) * 1_000_000, fail), Outcome::Failed("x"));
                }
                assert_eq!(b.failures(), had);
                for i in had..limit - 1 {
                    b.call(u64::from(i) * 1_000_000, fail);
                    assert_eq!(b.mode, Mode::Closed);
                }
                b.call(u64::from(limit) * 1_000_000, fail);
                assert_eq!(b.mode, Mode::Open);
            }
        }
    }

    #[test]
    fn s4_open_refuses_without_calling_and_nothing_changes() {
        let mut b = Breaker::new(1, 1, 100);
        b.call(0, fail);
        let before = b.clone();
        let mut ran = false;
        let out: Outcome<i32, &str> = b.call(99, || {
            ran = true;
            Ok(1)
        });
        assert_eq!(out, Outcome::Refused);
        assert!(!ran);
        assert_eq!(b, before);
    }

    #[test]
    fn s5_s6_s7_after_the_wait_a_trial_runs_a_bad_one_reopens_a_good_one_closes() {
        let mut b = Breaker::new(1, 1, 100);
        b.call(0, fail);
        assert_eq!(b.mode(100), Mode::HalfOpen);
        assert_eq!(b.call(100, fail), Outcome::Failed("x"));
        assert_eq!(b.mode(199), Mode::Open, "the wait starts again from the failed trial");
        assert_eq!(b.call(200, ok), Outcome::Value(7));
        assert_eq!(b.mode(200), Mode::Closed);
        assert_eq!(b.failures(), 0);
    }

    #[test]
    fn s8_a_success_wipes_the_count() {
        let mut b = Breaker::new(2, 1, 100);
        b.call(0, fail);
        b.call(1, ok);
        b.call(2, fail);
        assert_eq!(b.mode(2), Mode::Closed);
        assert_eq!(b.failures(), 1);
    }

    #[test]
    fn too_few_good_trials_leave_it_half_open() {
        let mut b = Breaker::new(1, 3, 100);
        b.call(0, fail);
        b.call(100, ok);
        b.call(101, ok);
        assert_eq!(b.mode(101), Mode::HalfOpen);
        b.call(102, ok);
        assert_eq!(b.mode(102), Mode::Closed);
    }

    #[test]
    fn s9_reset_closes_it_from_any_state_with_nothing_counted() {
        let mut b = Breaker::new(3, 1, 100);
        b.call(0, fail);
        b.call(1, fail);
        b.reset();
        b.call(2, fail);
        assert_eq!((b.mode(2), b.failures()), (Mode::Closed, 1));
        b.force_open(3);
        b.reset();
        assert_eq!((b.mode(3), b.failures()), (Mode::Closed, 0));
    }

    #[test]
    fn the_count_stays_below_the_limit_for_every_short_history() {
        // Every history of 8 calls that succeed or fail, at several limits and waits.
        for code in 0..(1u32 << 8) {
            for limit in [1u32, 2, 3] {
                for wait in [0u64, 2, 5] {
                    let mut b = Breaker::new(limit, 2, wait);
                    let mut calls_run = 0;
                    for i in 0..8u64 {
                        let good = (code >> i) & 1 == 1;
                        let out = b.call(i, || if good { ok() } else { fail() });
                        if out != Outcome::Refused {
                            calls_run += 1;
                        }
                        assert!(b.mode != Mode::Closed || b.failures < limit);
                    }
                    assert!(calls_run >= 1);
                }
            }
        }
    }

    #[test]
    fn limits_below_one_count_as_one() {
        let mut b = Breaker::new(0, 0, 10);
        b.call(0, fail);
        assert_eq!(b.mode(0), Mode::Open);
        b.call(10, ok);
        assert_eq!(b.mode(10), Mode::Closed);
    }
}
