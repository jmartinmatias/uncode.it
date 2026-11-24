//! debounce: wait for calm (specs/level-1/debounce/SPEC.md).
//! Proofs: the `debounce` section of `proofs/lean/Uncode/Level1.lean`.
//!
//! This is the machine the proofs are about, with time handed in as a number instead of
//! read from a clock: you tell it what happens and when, and it tells you what fires. A
//! caller with a real clock calls `advance` when its timer runs out. Nothing here sleeps,
//! spawns a thread or can race, so the rules hold exactly as proved.
//!
//! It holds a timer (a deadline) and at most one waiting call. Times must not go backwards.

/// What can happen to a debounced function, each with the time it happens.
#[derive(Debug, Clone, PartialEq)]
pub enum Event<A> {
    Call(u64, A),
    Cancel(u64),
    Flush(u64),
}

/// A debounced function's memory.
#[derive(Debug, Clone, PartialEq)]
pub struct Debouncer<A> {
    delay: u64,
    leading: bool,
    timer: Option<u64>,
    pending: Option<A>,
}

impl<A> Debouncer<A> {
    /// Trailing mode: a burst fires once, `delay` after its last call.
    pub fn new(delay: u64) -> Self {
        Debouncer { delay, leading: false, timer: None, pending: None }
    }

    /// Leading mode: the first call of a burst fires at once, the last later one when the burst ends.
    pub fn leading(delay: u64) -> Self {
        Debouncer { delay, leading: true, timer: None, pending: None }
    }

    /// When the timer runs out, if one is running.
    pub fn deadline(&self) -> Option<u64> {
        self.timer
    }

    /// Let time pass up to `now`: a timer whose deadline has passed fires the waiting call, at the deadline.
    pub fn advance(&mut self, now: u64) -> Option<(u64, A)> {
        match self.timer {
            Some(deadline) if deadline <= now => {
                self.timer = None;
                self.pending.take().map(|a| (deadline, a))
            }
            _ => None,
        }
    }

    /// A call at `now`. Returns what fires because of it: an older burst that ended, a leading call.
    pub fn call(&mut self, now: u64, arg: A) -> Vec<(u64, A)> {
        let mut out: Vec<(u64, A)> = self.advance(now).into_iter().collect();
        if self.leading && self.timer.is_none() {
            out.push((now, arg));
        } else {
            self.pending = Some(arg);
        }
        self.timer = Some(now.saturating_add(self.delay));
        out
    }

    /// Cancel at `now`: the waiting call is dropped and the burst is over.
    pub fn cancel(&mut self, now: u64) -> Vec<(u64, A)> {
        let out = self.advance(now).into_iter().collect();
        self.timer = None;
        self.pending = None;
        out
    }

    /// Flush at `now`: the waiting call fires at once, and the burst is over.
    pub fn flush(&mut self, now: u64) -> Vec<(u64, A)> {
        let mut out: Vec<(u64, A)> = self.advance(now).into_iter().collect();
        self.timer = None;
        out.extend(self.pending.take().map(|a| (now, a)));
        out
    }

    /// No more events: a running timer fires its waiting call at its deadline.
    pub fn finish(&mut self) -> Option<(u64, A)> {
        let deadline = self.timer.take()?;
        self.pending.take().map(|a| (deadline, a))
    }
}

/// Every firing, as (time, argument), given everything that happened, in time order.
pub fn run<A>(leading: bool, delay: u64, events: Vec<Event<A>>) -> Vec<(u64, A)> {
    let mut d = if leading { Debouncer::leading(delay) } else { Debouncer::new(delay) };
    let mut out = Vec::new();
    for event in events {
        out.extend(match event {
            Event::Call(t, a) => d.call(t, a),
            Event::Cancel(t) => d.cancel(t),
            Event::Flush(t) => d.flush(t),
        });
    }
    out.extend(d.finish());
    out
}

#[cfg(test)]
mod tests {
    use super::Event::{Call, Cancel, Flush};
    use super::*;

    #[test]
    fn s1_s8_one_call_fires_once_after_the_delay() {
        assert_eq!(run(false, 100, vec![Call(0, 42)]), vec![(100, 42)]);
        let mut d = Debouncer::new(100);
        assert!(d.call(0, 42).is_empty());
        assert_eq!(d.advance(50), None);
        assert_eq!(d.advance(100), Some((100, 42)));
        assert_eq!(d.advance(500), None);
    }

    #[test]
    fn s2_s3_s10_a_burst_fires_the_last_call_only() {
        assert_eq!(run(false, 100, vec![Call(0, 1), Call(1, 2), Call(2, 3)]), vec![(102, 3)]);
        assert_eq!(run(false, 100, vec![Call(0, 1), Call(50, 2), Call(100, 3)]), vec![(200, 3)]);
        for n in 0..8u64 {
            let mut events = vec![Call(10, 0)];
            events.extend((1..=n).map(|i| Call(10 + i * 99, i)));
            assert_eq!(run(false, 100, events), vec![(10 + n * 99 + 100, n)]);
        }
    }

    #[test]
    fn calls_far_apart_both_fire() {
        assert_eq!(run(false, 100, vec![Call(0, 1), Call(100, 2)]), vec![(100, 1), (200, 2)]);
    }

    #[test]
    fn s4_cancel_fires_nothing() {
        assert_eq!(run(false, 100, vec![Call(0, 1), Cancel(10)]), vec![]);
    }

    #[test]
    fn s5_s6_s12_flush_fires_now_once_and_does_nothing_when_idle() {
        assert_eq!(run(false, 100, vec![Call(0, 42), Flush(10), Flush(11)]), vec![(10, 42)]);
        assert_eq!(run::<i32>(false, 100, vec![Flush(5)]), vec![]);
        assert_eq!(run::<i32>(true, 100, vec![Flush(5)]), vec![]);
    }

    #[test]
    fn s7_s11_leading_fires_first_at_once_and_last_when_the_burst_ends() {
        assert_eq!(run(true, 100, vec![Call(0, 1), Call(1, 2), Call(2, 3)]), vec![(0, 1), (102, 3)]);
        assert_eq!(run(true, 100, vec![Call(0, 1)]), vec![(0, 1)]);
        assert_eq!(run(true, 100, vec![Call(0, 1), Call(100, 2)]), vec![(0, 1), (100, 2)]);
    }

    #[test]
    fn s13_leading_flush_and_cancel_end_the_burst() {
        assert_eq!(run(true, 100, vec![Call(0, 1), Flush(5), Call(6, 2)]), vec![(0, 1), (6, 2)]);
        assert_eq!(run(true, 100, vec![Call(0, 1), Cancel(5), Call(6, 2)]), vec![(0, 1), (6, 2)]);
    }

    #[test]
    fn s14_it_never_fires_more_than_called_and_only_what_was_called() {
        // Every mixed history of length 6 over a small alphabet, both modes, several delays.
        let alphabet = 3u32;
        for code in 0..alphabet.pow(6) {
            for delay in [0u64, 1, 2, 5] {
                for leading in [false, true] {
                    let mut t = 0u64;
                    let mut calls = Vec::new();
                    let mut events = Vec::new();
                    let mut c = code;
                    for i in 0..6u64 {
                        t += (u64::from(c) + i) % 3;
                        events.push(match c % alphabet {
                            0 => {
                                calls.push(i);
                                Call(t, i)
                            }
                            1 => Flush(t),
                            _ => Cancel(t),
                        });
                        c /= alphabet;
                    }
                    let fired = run(leading, delay, events);
                    assert!(fired.len() <= calls.len());
                    assert!(fired.iter().all(|(_, a)| calls.contains(a)));
                    assert!(fired.windows(2).all(|w| w[0].0 <= w[1].0), "firings are in time order");
                }
            }
        }
    }

    #[test]
    fn s17_a_delay_too_large_to_add_never_runs_out_but_can_be_flushed() {
        let mut d = Debouncer::new(u64::MAX);
        d.call(5, 'x');
        assert_eq!(d.advance(u64::MAX - 1), None);
        assert_eq!(d.flush(u64::MAX - 1), vec![(u64::MAX - 1, 'x')]);
    }
}
