//! throttle: at most once per interval (specs/level-1/throttle/SPEC.md).
//! Proofs: the `throttle` section of `proofs/lean/Uncode/Level1.lean`.
//!
//! Like `debounce`, this is the machine the proofs are about, with time handed in as a
//! number instead of read from a clock. A caller with a real clock calls `advance` when the
//! interval ends. Nothing here sleeps, spawns a thread or can race.
//!
//! It holds the end of the open interval and at most one waiting call. A call inside the
//! interval does not move its end. Times must not go backwards.

/// What can happen to a throttled function, each with the time it happens.
#[derive(Debug, Clone, PartialEq)]
pub enum Event<A> {
    Call(u64, A),
    Cancel(u64),
}

/// A throttled function's memory.
#[derive(Debug, Clone, PartialEq)]
pub struct Throttler<A> {
    interval: u64,
    leading: bool,
    trailing: bool,
    window_end: Option<u64>,
    pending: Option<A>,
}

impl<A> Throttler<A> {
    /// The default: the first call of each interval fires, the rest are ignored.
    pub fn new(interval: u64) -> Self {
        Throttler::with(interval, true, false)
    }

    /// `leading`: fire on the first call of an interval. `trailing`: fire the last call that
    /// arrived inside the interval when it ends. With both off nothing ever fires.
    pub fn with(interval: u64, leading: bool, trailing: bool) -> Self {
        Throttler { interval, leading, trailing, window_end: None, pending: None }
    }

    /// When the open interval ends, if one is open.
    pub fn window_end(&self) -> Option<u64> {
        self.window_end
    }

    /// Let time pass up to `now`: an interval whose end has passed fires the waiting call,
    /// at the end, and that firing opens the next interval.
    pub fn advance(&mut self, now: u64) -> Option<(u64, A)> {
        let end = self.window_end.filter(|end| *end <= now)?;
        let fired = self.pending.take().map(|a| (end, a));
        let next = end.saturating_add(self.interval);
        self.window_end = if fired.is_some() && next > now { Some(next) } else { None };
        fired
    }

    /// A call at `now`. Returns what fires because of it.
    pub fn call(&mut self, now: u64, arg: A) -> Vec<(u64, A)> {
        let mut out: Vec<(u64, A)> = self.advance(now).into_iter().collect();
        if self.window_end.is_some() {
            if self.trailing {
                self.pending = Some(arg);
            }
            return out;
        }
        self.window_end = Some(now.saturating_add(self.interval));
        if self.leading {
            out.push((now, arg));
        } else if self.trailing {
            self.pending = Some(arg);
        }
        out
    }

    /// Cancel at `now`: the waiting call is dropped. The interval keeps running.
    pub fn cancel(&mut self, now: u64) -> Vec<(u64, A)> {
        let out = self.advance(now).into_iter().collect();
        self.pending = None;
        out
    }

    /// No more events: the waiting call fires when its interval ends.
    pub fn finish(&mut self) -> Option<(u64, A)> {
        let end = self.window_end?;
        self.pending.take().map(|a| (end, a))
    }
}

/// Every firing, as (time, argument), given everything that happened, in time order.
pub fn run<A>(leading: bool, trailing: bool, interval: u64, events: Vec<Event<A>>) -> Vec<(u64, A)> {
    let mut t = Throttler::with(interval, leading, trailing);
    let mut out = Vec::new();
    for event in events {
        out.extend(match event {
            Event::Call(at, a) => t.call(at, a),
            Event::Cancel(at) => t.cancel(at),
        });
    }
    out.extend(t.finish());
    out
}

#[cfg(test)]
mod tests {
    use super::Event::{Call, Cancel};
    use super::*;

    #[test]
    fn s1_s2_the_first_call_fires_and_the_rest_of_the_interval_is_ignored() {
        assert_eq!(run(true, false, 100, vec![Call(0, 1), Call(1, 2), Call(99, 3)]), vec![(0, 1)]);
    }

    #[test]
    fn s3_s6_a_call_after_the_interval_fires() {
        assert_eq!(run(true, false, 100, vec![Call(0, 1), Call(100, 2), Call(250, 3)]), vec![(0, 1), (100, 2), (250, 3)]);
    }

    #[test]
    fn s4_trailing_fires_the_last_call_at_the_end() {
        assert_eq!(run(true, true, 100, vec![Call(0, 1), Call(1, 2), Call(2, 3)]), vec![(0, 1), (100, 3)]);
        let mut t = Throttler::with(100, true, true);
        assert_eq!(t.call(0, 1), vec![(0, 1)]);
        assert!(t.call(5, 2).is_empty());
        assert_eq!(t.advance(99), None);
        assert_eq!(t.advance(100), Some((100, 2)));
        assert_eq!(t.window_end(), Some(200));
    }

    #[test]
    fn s5_s17_cancel_drops_the_waiting_call_and_keeps_the_gate_shut() {
        assert_eq!(run(true, true, 100, vec![Call(0, 1), Call(1, 2), Cancel(2)]), vec![(0, 1)]);
        assert_eq!(run(true, false, 100, vec![Call(0, 1), Cancel(1), Call(2, 2)]), vec![(0, 1)]);
    }

    #[test]
    fn s9_zero_interval_every_call_fires() {
        assert_eq!(run(true, false, 0, vec![Call(0, 1), Call(0, 2), Call(0, 3)]), vec![(0, 1), (0, 2), (0, 3)]);
    }

    #[test]
    fn s10_leading_off_trailing_on() {
        assert_eq!(run(false, true, 100, vec![Call(0, 1), Call(1, 2), Call(2, 3)]), vec![(100, 3)]);
        assert_eq!(run(false, false, 100, vec![Call(0, 1), Call(500, 2)]), vec![]);
    }

    #[test]
    fn s12_the_trailing_firing_starts_the_next_interval() {
        assert_eq!(run(true, true, 100, vec![Call(0, 1), Call(1, 2), Call(150, 3)]), vec![(0, 1), (100, 2), (200, 3)]);
        assert_eq!(run(true, true, 100, vec![Call(0, 1), Call(1, 2), Call(200, 3)]), vec![(0, 1), (100, 2), (200, 3)]);
    }

    #[test]
    fn s11_s13_spacing_count_and_origin_hold_for_every_small_history() {
        // Every history of length 7 over calls and cancels, all four modes, several intervals.
        for code in 0..3u32.pow(7) {
            for interval in [0u64, 1, 2, 3, 7] {
                for (leading, trailing) in [(true, false), (true, true), (false, true), (false, false)] {
                    let mut at = 0u64;
                    let mut calls = Vec::new();
                    let mut events = Vec::new();
                    let mut c = code;
                    for i in 0..7u64 {
                        at += (u64::from(c) + i) % 4;
                        if c % 3 == 0 {
                            events.push(Cancel(at));
                        } else {
                            calls.push(i);
                            events.push(Call(at, i));
                        }
                        c /= 3;
                    }
                    let fired = run(leading, trailing, interval, events);
                    assert!(fired.len() <= calls.len());
                    assert!(fired.iter().all(|(_, a)| calls.contains(a)));
                    assert!(fired.windows(2).all(|w| w[0].0 + interval <= w[1].0), "two firings closer than the interval");
                }
            }
        }
    }

    #[test]
    fn an_interval_too_large_to_add_lets_one_call_through() {
        let mut t = Throttler::new(u64::MAX);
        assert_eq!(t.call(5, 'x'), vec![(5, 'x')]);
        assert!(t.call(u64::MAX - 1, 'y').is_empty());
    }
}
