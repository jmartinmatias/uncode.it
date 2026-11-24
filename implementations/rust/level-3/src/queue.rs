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

#[cfg(test)]
mod tests {
    use super::*;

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
