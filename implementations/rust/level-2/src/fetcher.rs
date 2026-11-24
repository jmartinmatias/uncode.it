//! fetcher: retry, timeout and fallback put together (specs/level-2/fetcher/SPEC.md).
//! Proofs: the `fetcher` section of `proofs/lean/Uncode/Level2.lean`, built on the level 1
//! retry and timeout proofs. They are about a model; this code is that model and is tested
//! against the rules.
//!
//! There is no network here and no clock. You hand in what each attempt would give and how
//! long it would take, and get back what the caller would see. A real fetch is a caller that
//! supplies those from the world. Attempts are numbered from 1.

/// What a fetch with one limit over the whole chain can give.
#[derive(Debug, Clone, PartialEq)]
pub enum Outcome<T, E> {
    Value(T),
    Failed(E),
    TimedOut,
}

/// The outcome of the last attempt made, and how many attempts were made.
/// At least one attempt is made, and never more than `max` (a limit below 1 counts as 1).
pub fn retry_run<T, E>(
    max: usize,
    should: impl Fn(&E, usize) -> bool,
    mut attempt: impl FnMut(usize) -> Result<T, E>,
) -> (Result<T, E>, usize) {
    let max = max.max(1);
    let mut k = 1;
    loop {
        match attempt(k) {
            Ok(value) => return (Ok(value), k),
            Err(error) if k >= max || !should(&error, k) => return (Err(error), k),
            Err(_) => k += 1,
        }
    }
}

/// A fetch with retry: the result of the last attempt made.
pub fn fetch_run<T, E>(max: usize, should: impl Fn(&E, usize) -> bool, attempt: impl FnMut(usize) -> Result<T, E>) -> Result<T, E> {
    retry_run(max, should, attempt).0
}

/// A fetch with retry and a fallback. The fallback is called only after every attempt has
/// failed, with the last error, and its result is the answer.
pub fn fetch_with_fallback<T, E>(
    max: usize,
    should: impl Fn(&E, usize) -> bool,
    attempt: impl FnMut(usize) -> Result<T, E>,
    fallback: impl FnOnce(E) -> Result<T, E>,
) -> Result<T, E> {
    fetch_run(max, should, attempt).or_else(fallback)
}

/// How long `n` attempts take in all: each attempt, and the pause after each but the last.
pub fn chain_time(dur: impl Fn(usize) -> u64, pause: impl Fn(usize) -> u64, n: usize) -> u64 {
    (1..=n).map(|i| dur(i) + if i < n { pause(i) } else { 0 }).sum()
}

/// One limit over the whole chain of attempts and pauses, as the spec's law says.
pub fn fetch_whole_limit<T, E>(
    limit: u64,
    max: usize,
    should: impl Fn(&E, usize) -> bool,
    attempt: impl FnMut(usize) -> Result<T, E>,
    dur: impl Fn(usize) -> u64,
    pause: impl Fn(usize) -> u64,
) -> Outcome<T, E> {
    let (result, made) = retry_run(max, should, attempt);
    if limit == 0 || chain_time(dur, pause, made) >= limit {
        return Outcome::TimedOut;
    }
    match result {
        Ok(value) => Outcome::Value(value),
        Err(error) => Outcome::Failed(error),
    }
}

/// A limit on each attempt, as scenario S10 says: an attempt that is too slow counts as a
/// failed attempt with the error `too_slow`, and the next attempt gets a fresh limit.
pub fn per_attempt<T, E: Clone>(
    limit: u64,
    too_slow: E,
    dur: impl Fn(usize) -> u64,
    mut attempt: impl FnMut(usize) -> Result<T, E>,
) -> impl FnMut(usize) -> Result<T, E> {
    move |i| if dur(i) < limit { attempt(i) } else { Err(too_slow.clone()) }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Attempt i fails with i * 10 unless i has reached `first_good`.
    fn plan(first_good: usize) -> impl FnMut(usize) -> Result<usize, usize> {
        move |i| if i >= first_good { Ok(i) } else { Err(i * 10) }
    }

    fn always(_: &usize, _: usize) -> bool {
        true
    }

    #[test]
    fn s1_s2_s3_attempts_stay_within_the_limit_and_the_result_is_the_last_attempts() {
        for max in 0..7usize {
            for first_good in 1..9usize {
                let mut made_log = Vec::new();
                let (result, made) = retry_run(max, always, |i| {
                    made_log.push(i);
                    plan(first_good)(i)
                });
                assert!(made >= 1 && made <= max.max(1));
                assert_eq!(made_log, (1..=made).collect::<Vec<_>>(), "attempts are made in order, each once");
                assert_eq!(result, plan(first_good)(made));
                assert!((1..made).all(|j| plan(first_good)(j).is_err()), "every earlier attempt failed");
            }
        }
        assert_eq!(fetch_run(3, always, plan(1)), Ok(1));
        assert_eq!(fetch_run(3, always, plan(3)), Ok(3));
        assert_eq!(fetch_run(3, always, plan(99)), Err(30));
    }

    #[test]
    fn a_first_success_is_the_answer_and_no_other_attempt_is_made() {
        for max in 0..6usize {
            let (r, made) = retry_run(max, always, |i| if i == 1 { Ok::<_, usize>("v") } else { panic!("attempt {i} made") });
            assert_eq!((r, made), (Ok("v"), 1));
        }
    }

    #[test]
    fn an_error_not_worth_retrying_ends_the_chain_at_once() {
        assert_eq!(retry_run(5, |_: &usize, _| false, plan(99)), (Err(10), 1));
    }

    #[test]
    fn s5_the_fallback_is_not_used_on_success_and_decides_after_failure() {
        assert_eq!(fetch_with_fallback(3, always, plan(2), |_| panic!("used")), Ok(2));
        assert_eq!(fetch_with_fallback(2, always, plan(99), |e| Ok(e + 1)), Ok(21));
        assert_eq!(fetch_with_fallback(2, always, plan(99), |e| Err(e + 1)), Err(21));
    }

    #[test]
    fn chain_time_counts_attempts_and_the_pauses_between_them() {
        assert_eq!(chain_time(|_| 10, |_| 3, 3), 36);
        assert_eq!(chain_time(|_| 10, |_| 3, 1), 10);
        assert_eq!(chain_time(|_| 10, |_| 3, 0), 0);
        for n in 1..8usize {
            for seed in 0..5u64 {
                let dur = |i: usize| (i as u64 * 7 + seed) % 9;
                assert!((1..=n).all(|i| dur(i) <= chain_time(dur, |_| seed, n)));
            }
        }
    }

    #[test]
    fn one_limit_over_the_whole_chain() {
        for max in 1..5usize {
            for first_good in 1..7usize {
                let made = retry_run(max, always, plan(first_good)).1;
                let total = chain_time(|i| i as u64, |_| 1, made);
                let inside = fetch_whole_limit(total + 1, max, always, plan(first_good), |i| i as u64, |_| 1);
                let expect = match fetch_run(max, always, plan(first_good)) {
                    Ok(v) => Outcome::Value(v),
                    Err(e) => Outcome::Failed(e),
                };
                assert_eq!(inside, expect, "inside the limit nothing changes");
                assert_eq!(fetch_whole_limit(total, max, always, plan(first_good), |i| i as u64, |_| 1), Outcome::TimedOut);
            }
        }
    }

    #[test]
    fn s10_per_attempt_and_whole_chain_disagree_on_slow_then_good() {
        let dur = |i: usize| if i == 1 { 5000 } else { 1 };
        let good_second = |i: usize| if i == 2 { Ok("v") } else { Err("x") };
        // A limit per attempt: the slow first attempt fails, the second succeeds.
        assert_eq!(fetch_run(2, |_: &&str, _| true, per_attempt(100, "too slow", dur, good_second)), Ok("v"));
        // One limit over the whole chain: the same run times out.
        assert_eq!(fetch_whole_limit(100, 2, |_: &&str, _| true, good_second, dur, |_| 0), Outcome::TimedOut);
    }
}
