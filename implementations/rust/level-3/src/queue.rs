//! queue: a work buffer where nothing is lost and nothing is done twice
//! (specs/level-3/queue/SPEC.md).
//! Proofs: the `queue` section of `proofs/lean/Uncode/Level3.lean`. They are about a model: the
//! line is worked through one message at a time, in order. This code is that model and is
//! tested against the rules. Time, several consumers taking turns, pause and clear are outside it.
//!
//! Handling one message is the level 1 `retry` with `max_retries + 1` attempts, so the bounds on
//! attempts come from there and are not written again here.

use uncode_level1::retry::{retry_with_sleep, Options};

/// What became of a line of messages.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Outcome<M> {
    /// Messages the handler succeeded on, in the order they came.
    pub consumed: Vec<M>,
    /// Messages that failed every time, in the order they came.
    pub dead: Vec<M>,
    /// How many times the handler was called in all.
    pub attempts: u64,
}

/// Handle one message: whether it was consumed, and after how many attempts.
/// `handle(m, k)` is attempt number `k` (from 1) on message `m`.
pub fn one<M, E, H: FnMut(&M, u32) -> Result<(), E>>(max_retries: u32, handle: &mut H, message: &M) -> (bool, u32) {
    let mut attempt = 0u32;
    let result = retry_with_sleep(
        || {
            attempt += 1;
            handle(message, attempt)
        },
        Options { max_attempts: max_retries as i64 + 1, delay_ms: 0, ..Options::default() },
        |_| {},
    );
    (result.is_ok(), attempt)
}

/// Work through the line.
pub fn process<M, E, H: FnMut(&M, u32) -> Result<(), E>>(max_retries: u32, mut handle: H, messages: Vec<M>) -> Outcome<M> {
    let mut out = Outcome { consumed: Vec::new(), dead: Vec::new(), attempts: 0 };
    for message in messages {
        let (done, attempts) = one(max_retries, &mut handle, &message);
        out.attempts += attempts as u64;
        if done {
            out.consumed.push(message);
        } else {
            out.dead.push(message);
        }
    }
    out
}

/// The queue as a machine: messages pushed while others are out, drain, clear, a size limit and
/// a batch. One message at a time is out: taken off the line, being handled or waiting for its
/// retry. Each message in the line carries the attempts already made on it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Machine<M> {
    pub line: Vec<(M, u32)>,
    pub out: Option<(M, u32)>,
    pub consumed: Vec<M>,
    pub dead: Vec<M>,
    pub accepted: usize,
    pub dropped: usize,
}

/// What can happen to it. `Ok` and `Fail` are how the handling of the message that is out ends.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Happens<M> {
    Push(M),
    Batch(Vec<M>),
    Take,
    Ok,
    Fail,
    Clear,
}

impl<M> Default for Machine<M> {
    fn default() -> Self {
        Machine { line: Vec::new(), out: None, consumed: Vec::new(), dead: Vec::new(), accepted: 0, dropped: 0 }
    }
}

impl<M> Machine<M> {
    /// What `drain` waits for: nothing in the line and nothing out.
    pub fn drained(&self) -> bool {
        self.line.is_empty() && self.out.is_none()
    }

    /// The messages the queue still holds: the line and the one that is out.
    pub fn held(&self) -> usize {
        self.line.len() + usize::from(self.out.is_some())
    }

    /// One event. `cap` is the size limit of the line, `retries` how often a message is tried again.
    pub fn step(mut self, cap: usize, retries: u32, event: Happens<M>) -> Self {
        match event {
            Happens::Push(m) => self.step(cap, retries, Happens::Batch(vec![m])),
            Happens::Batch(ms) => {
                // All or nothing: a batch that does not fit is refused whole.
                if self.line.len() + ms.len() <= cap {
                    self.accepted += ms.len();
                    self.line.extend(ms.into_iter().map(|m| (m, 0)));
                }
                self
            }
            Happens::Take => {
                if self.out.is_none() && !self.line.is_empty() {
                    self.out = Some(self.line.remove(0));
                }
                self
            }
            Happens::Ok => {
                if let Some((m, _)) = self.out.take() {
                    self.consumed.push(m);
                }
                self
            }
            Happens::Fail => {
                if let Some((m, k)) = self.out.take() {
                    if k < retries {
                        self.line.insert(0, (m, k + 1)); // back to the front, not checked against the limit
                    } else {
                        self.dead.push(m);
                    }
                }
                self
            }
            Happens::Clear => {
                self.dropped += self.held();
                self.line.clear();
                self.out = None;
                self
            }
        }
    }

    pub fn run(self, cap: usize, retries: u32, events: impl IntoIterator<Item = Happens<M>>) -> Self {
        events.into_iter().fold(self, |s, e| s.step(cap, retries, e))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn happens(code: u32, n: u32) -> Happens<u32> {
        match code {
            0 => Happens::Push(n),
            1 => Happens::Batch(vec![n, n + 100]),
            2 => Happens::Take,
            3 => Happens::Ok,
            4 => Happens::Fail,
            _ => Happens::Clear,
        }
    }

    #[test]
    fn machine_rules_over_every_short_run() {
        for len in 0..=6u32 {
            for code in 0..6u32.pow(len) {
                let events: Vec<Happens<u32>> = (0..len).map(|i| happens(code / 6u32.pow(i) % 6, i)).collect();
                for (cap, retries) in [(0usize, 0u32), (1, 1), (2, 1), (3, 2)] {
                    let s = Machine::default().run(cap, retries, events.clone());
                    // queue_machine_loses_nothing
                    assert_eq!(s.accepted, s.held() + s.consumed.len() + s.dead.len() + s.dropped);
                    assert!(s.held() <= cap + 1); // queue_at_most_one_over_the_limit
                    // queue_machine_attempts_stay_bounded
                    assert!(s.line.iter().chain(s.out.iter()).all(|x| x.1 <= retries));
                    // queue_drained_means_nothing_waiting_and_nothing_out
                    assert_eq!(s.drained(), s.held() == 0);
                    if let Some(out) = s.out.clone() {
                        for e in [Happens::Push(9), Happens::Batch(vec![8, 9]), Happens::Take] {
                            let after = s.clone().step(cap, retries, e); // queue_not_drained_while_a_message_is_out
                            assert!(!after.drained() && after.out == Some(out.clone()));
                        }
                        if out.1 < retries {
                            let back = s.clone().step(cap, retries, Happens::Fail).step(cap, retries, Happens::Take);
                            assert_eq!(back.out, Some((out.0, out.1 + 1))); // queue_retried_message_keeps_its_place
                        }
                    }
                    // queue_clear_leaves_it_drained, queue_cleared_message_never_comes_back
                    let c = s.clone().step(cap, retries, Happens::Clear);
                    assert!(c.drained() && c.consumed == s.consumed && c.dead == s.dead);
                    assert_eq!(c.clone().run(cap, retries, [Happens::Ok, Happens::Fail, Happens::Ok]), c);
                    // queue_batch_is_all_or_nothing
                    let b = s.clone().step(cap, retries, Happens::Batch(vec![50, 51, 52]));
                    let mut whole = s.line.clone();
                    whole.extend([(50, 0), (51, 0), (52, 0)]);
                    assert!(b == s || b.line == whole);
                }
            }
        }
    }

    #[test]
    fn one_over_the_limit_can_happen() {
        // queue_one_over_the_limit_can_happen
        let s = Machine::default().run(1, 1, [Happens::Push(7), Happens::Take, Happens::Push(8), Happens::Fail]);
        assert_eq!(s.line, vec![(7, 1), (8, 0)]);
    }

    /// A message `(id, need)` succeeds from attempt number `need` on.
    fn handle(m: &(u32, u32), k: u32) -> Result<(), &'static str> {
        if k >= m.1 {
            Ok(())
        } else {
            Err("not yet")
        }
    }

    /// Every line of up to 4 messages whose `need` is 1..=5.
    fn lines() -> Vec<Vec<(u32, u32)>> {
        let mut all = Vec::new();
        for len in 0..=4u32 {
            for code in 0..5u32.pow(len) {
                all.push((0..len).map(|i| (i, code / 5u32.pow(i) % 5 + 1)).collect());
            }
        }
        all
    }

    #[test]
    fn rules_over_every_short_line() {
        for max_retries in 0..=4u32 {
            for line in lines() {
                let mut calls: Vec<((u32, u32), u32)> = Vec::new();
                let out = process(
                    max_retries,
                    |m: &(u32, u32), k| {
                        calls.push((*m, k));
                        handle(m, k)
                    },
                    line.clone(),
                );
                // queue_every_message_ends_in_one_place
                assert_eq!(out.consumed.len() + out.dead.len(), line.len());
                for m in &line {
                    assert!(out.consumed.contains(m) != out.dead.contains(m));
                }
                // queue_keeps_the_order
                let done = |m: &&(u32, u32)| m.1 <= max_retries + 1;
                assert_eq!(out.consumed, line.iter().filter(done).cloned().collect::<Vec<_>>());
                assert_eq!(out.dead, line.iter().filter(|m| !done(m)).cloned().collect::<Vec<_>>());
                for m in &line {
                    let tries: Vec<u32> = calls.iter().filter(|c| c.0 == *m).map(|c| c.1).collect();
                    // queue_attempts_per_message: counted 1, 2, 3, ... and within the bounds
                    assert_eq!(tries, (1..=tries.len() as u32).collect::<Vec<_>>());
                    assert!(!tries.is_empty() && tries.len() as u32 <= max_retries + 1);
                    if out.consumed.contains(m) {
                        // queue_consumed_means_the_handler_succeeded
                        assert!(handle(m, tries.len() as u32).is_ok());
                    } else {
                        // queue_dead_letter_was_tried_every_time
                        assert_eq!(tries.len() as u32, max_retries + 1);
                        assert!(handle(m, max_retries + 1).is_err());
                    }
                }
                // queue_total_attempts_are_bounded
                assert_eq!(out.attempts, calls.len() as u64);
                assert!(line.len() as u64 <= out.attempts && out.attempts <= line.len() as u64 * (max_retries as u64 + 1));
                // queue_later_pushes_change_nothing_earlier
                for split in 0..=line.len() {
                    let a = process(max_retries, handle, line[..split].to_vec());
                    let b = process(max_retries, handle, line[split..].to_vec());
                    assert_eq!(out.consumed, [a.consumed, b.consumed].concat());
                    assert_eq!(out.dead, [a.dead, b.dead].concat());
                    assert_eq!(out.attempts, a.attempts + b.attempts);
                }
            }
        }
    }

    #[test]
    fn nothing_fails() {
        // queue_first_success_is_one_attempt, queue_nothing_fails
        let line: Vec<(u32, u32)> = (0..50).map(|i| (i, 1)).collect();
        let out = process(3, handle, line.clone());
        assert_eq!(out, Outcome { consumed: line, dead: vec![], attempts: 50 });
        assert_eq!(one(3, &mut handle, &(0, 1)), (true, 1));
    }

    #[test]
    fn scenarios() {
        // S5: fails twice, consumed on the third try. S6: a dead letter after every try.
        assert_eq!(one(3, &mut handle, &(0, 3)), (true, 3));
        let out = process(2, handle, vec![(0, 9), (1, 1)]);
        assert_eq!(out, Outcome { consumed: vec![(1, 1)], dead: vec![(0, 9)], attempts: 4 });
        // No retries: one try each.
        assert_eq!(process(0, handle, vec![(0, 2), (1, 1)]).attempts, 2);
    }
}
