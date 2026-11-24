//! scheduler: run this later, or again and again (specs/level-2/scheduler/SPEC.md).
//! Proofs: the `scheduler` section of `proofs/lean/Uncode/Level2.lean`. They are about a model;
//! this code is that model, with time handed in as a number, and is tested against the rules.
//!
//! A one-time schedule is the level 1 `defer` under another name, as in the proofs: it is
//! re-exported here and nothing is written twice. A repeating schedule is a small machine: a
//! caller with a real clock calls `advance` and runs the task once for each time it gets back.

pub use uncode_level1::defer::{run as schedule_run, Deferred as Scheduled, Outcome, Report};

/// The times a repeating task runs when it is cancelled at `stop`: every `interval`, strictly
/// before `stop`. A cancel at the very instant of a run wins. An interval of 0 counts as 1.
pub fn repeat_times(interval: u64, stop: u64) -> Vec<u64> {
    let interval = interval.max(1);
    (1..=stop.saturating_sub(1) / interval).map(|k| k * interval).collect()
}

/// The same with `immediate`: one more run, at the start.
pub fn repeat_times_immediate(interval: u64, stop: u64) -> Vec<u64> {
    if stop == 0 {
        return Vec::new();
    }
    let mut times = vec![0];
    times.extend(repeat_times(interval, stop));
    times
}

/// A repeating schedule, started at time 0.
#[derive(Debug, Clone, PartialEq)]
pub struct Repeating {
    interval: u64,
    next: Option<u64>,
}

impl Repeating {
    /// Runs at `interval`, `2 * interval` and so on; with `immediate`, also at 0.
    pub fn new(interval: u64, immediate: bool) -> Self {
        let interval = interval.max(1);
        Repeating { interval, next: Some(if immediate { 0 } else { interval }) }
    }

    /// Whether it has not been cancelled.
    pub fn is_active(&self) -> bool {
        self.next.is_some()
    }

    /// Let time pass up to `now`. Gives the planned times of every run that is due, in order.
    pub fn advance(&mut self, now: u64) -> Vec<u64> {
        let mut due = Vec::new();
        while let Some(at) = self.next.filter(|at| *at <= now) {
            due.push(at);
            self.next = Some(at.saturating_add(self.interval)).filter(|n| *n > at);
        }
        due
    }

    /// Cancel. Nothing runs from now on, also not a run that is due at this very instant.
    pub fn cancel(&mut self) {
        self.next = None;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_one_time_schedule_is_defer() {
        let ok = || Ok::<_, String>(7);
        assert_eq!(schedule_run(100, ok, &[]), Report { outcome: Outcome::Value(7), runs: 1, settled_at: 100 });
        assert_eq!(schedule_run(100, ok, &[10]), Report { outcome: Outcome::Cancelled, runs: 0, settled_at: 10 });
        assert_eq!(schedule_run(100, ok, &[101]), schedule_run(100, ok, &[]));
        assert_eq!(schedule_run(10, || Err::<i32, _>("boom"), &[]).outcome, Outcome::Failed("boom"));
    }

    #[test]
    fn repeating_runs_on_the_interval_strictly_before_the_cancel() {
        assert_eq!(repeat_times(1000, 3500), vec![1000, 2000, 3000]);
        assert_eq!(repeat_times(1000, 3000), vec![1000, 2000], "a cancel at the instant of a run wins");
        for interval in 1..12u64 {
            for stop in 0..200u64 {
                let times = repeat_times(interval, stop);
                assert_eq!(times.len() as u64, stop.saturating_sub(1) / interval);
                assert!(times.iter().enumerate().all(|(k, t)| *t == (k as u64 + 1) * interval && *t < stop));
                if stop <= interval {
                    assert!(times.is_empty(), "cancelled before the first interval is over");
                }
                let longer = repeat_times(interval, stop + 37);
                assert_eq!(&longer[..times.len()], &times[..], "letting it run longer only adds runs");
            }
        }
    }

    #[test]
    fn immediate_adds_exactly_one_run_at_the_start() {
        assert_eq!(repeat_times_immediate(1000, 2500), vec![0, 1000, 2000]);
        assert_eq!(repeat_times_immediate(1000, 0), Vec::<u64>::new());
        for stop in 1..100u64 {
            let mut expect = vec![0];
            expect.extend(repeat_times(7, stop));
            assert_eq!(repeat_times_immediate(7, stop), expect);
        }
    }

    #[test]
    fn the_machine_gives_the_same_times_however_often_the_clock_is_read() {
        for immediate in [false, true] {
            for interval in 1..9u64 {
                for stop in 0..80u64 {
                    for step in [1u64, 3, 10] {
                        let mut r = Repeating::new(interval, immediate);
                        let mut seen = Vec::new();
                        let mut now = 0;
                        while now < stop {
                            seen.extend(r.advance(now));
                            now += step;
                        }
                        // every run planned strictly before the cancel has happened by now, or is still due
                        seen.extend(r.advance(stop.saturating_sub(1)).into_iter().filter(|_| stop > 0));
                        r.cancel();
                        assert!(r.advance(u64::MAX).is_empty(), "nothing runs after the cancel");
                        assert!(!r.is_active());
                        let expect = if immediate { repeat_times_immediate(interval, stop) } else { repeat_times(interval, stop) };
                        assert_eq!(seen, expect, "interval {interval}, stop {stop}, clock read every {step}");
                    }
                }
            }
        }
    }
}
