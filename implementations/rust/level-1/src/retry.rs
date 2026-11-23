//! retry: try again when the work fails (specs/level-1/retry/SPEC.md).
//! Proofs: the `retry` section of `proofs/lean/Uncode/Level1.lean`.
//!
//! At least one attempt is always made and never more than `max_attempts`. The first success
//! wins. The error that comes out is the last attempt's. There is one wait between two
//! attempts and none after the last; the wait after attempt k is given by `wait_after`.

use std::thread;
use std::time::Duration;

#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Backoff {
    Fixed,
    Linear,
    Exponential,
}

/// The wait in milliseconds after attempt `attempt` (counting from 1). A negative base means no wait.
pub fn wait_after(backoff: Backoff, base_ms: i64, attempt: u32) -> u64 {
    let base = base_ms.max(0) as u64;
    match backoff {
        Backoff::Fixed => base,
        Backoff::Linear => base.saturating_mul(attempt as u64),
        Backoff::Exponential => base.saturating_mul(1u64.checked_shl(attempt.saturating_sub(1)).unwrap_or(u64::MAX)),
    }
}

/// Should the work be tried again after this error on this attempt?
pub type ShouldRetry<'a, E> = &'a dyn Fn(&E, u32) -> bool;
/// Called before each wait with the error and the attempt that just failed.
pub type OnRetry<'a, E> = &'a mut dyn FnMut(&E, u32);

pub struct Options<'a, E> {
    /// Total attempts, the first one included (default 3). Below 1 still means one attempt.
    pub max_attempts: i64,
    /// Base delay in milliseconds (default 1000). Negative means none.
    pub delay_ms: i64,
    pub backoff: Backoff,
    pub should_retry: Option<ShouldRetry<'a, E>>,
    pub on_retry: Option<OnRetry<'a, E>>,
}

impl<E> Default for Options<'_, E> {
    fn default() -> Self {
        Options { max_attempts: 3, delay_ms: 1000, backoff: Backoff::Exponential, should_retry: None, on_retry: None }
    }
}

/// Run `operation` until it succeeds, the attempts run out, or `should_retry` says stop.
pub fn retry<T, E, F: FnMut() -> Result<T, E>>(operation: F, options: Options<E>) -> Result<T, E> {
    retry_with_sleep(operation, options, |ms| thread::sleep(Duration::from_millis(ms)))
}

/// The same with the wait handed in, so a caller (or a test) decides how waiting is done.
pub fn retry_with_sleep<T, E, F, S>(mut operation: F, mut options: Options<E>, mut sleep: S) -> Result<T, E>
where
    F: FnMut() -> Result<T, E>,
    S: FnMut(u64),
{
    let max = options.max_attempts.clamp(1, u32::MAX as i64) as u32;
    let mut attempt = 1;
    loop {
        let error = match operation() {
            Ok(value) => return Ok(value),
            Err(error) => error,
        };
        let wanted = options.should_retry.map(|f| f(&error, attempt)).unwrap_or(true);
        if attempt >= max || !wanted {
            return Err(error);
        }
        if let Some(callback) = options.on_retry.as_mut() {
            callback(&error, attempt);
        }
        let wait = wait_after(options.backoff, options.delay_ms, attempt);
        if wait > 0 {
            sleep(wait);
        }
        attempt += 1;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    fn fast<'a, E>(max_attempts: i64) -> Options<'a, E> {
        Options { max_attempts, delay_ms: 0, ..Options::default() }
    }

    /// Fails `fails` times with "e1", "e2", ... then succeeds with the attempt number.
    fn flaky(fails: u32, calls: &RefCell<u32>) -> impl FnMut() -> Result<u32, String> + '_ {
        move || {
            *calls.borrow_mut() += 1;
            let n = *calls.borrow();
            if n <= fails { Err(format!("e{n}")) } else { Ok(n) }
        }
    }

    #[test]
    fn s1_s2_the_first_success_wins_and_nothing_runs_after_it() {
        let calls = RefCell::new(0);
        assert_eq!(retry(flaky(0, &calls), fast(3)), Ok(1));
        assert_eq!(*calls.borrow(), 1);
        let calls = RefCell::new(0);
        assert_eq!(retry(flaky(2, &calls), fast(5)), Ok(3));
        assert_eq!(*calls.borrow(), 3);
    }

    #[test]
    fn s3_the_error_that_comes_out_is_the_last_attempts() {
        let calls = RefCell::new(0);
        assert_eq!(retry(flaky(9, &calls), fast(3)), Err("e3".to_string()));
        assert_eq!(*calls.borrow(), 3);
    }

    #[test]
    fn s4_s5_s6_the_waits_under_each_strategy_and_none_after_the_last() {
        for (backoff, want) in [(Backoff::Exponential, vec![100, 200, 400]), (Backoff::Linear, vec![100, 200, 300]), (Backoff::Fixed, vec![100, 100, 100])] {
            let calls = RefCell::new(0);
            let mut waits = Vec::new();
            let options = Options { max_attempts: 4, delay_ms: 100, backoff, ..Options::default() };
            let _ = retry_with_sleep(flaky(9, &calls), options, |ms| waits.push(ms));
            assert_eq!(waits, want, "{backoff:?}");
            assert_eq!(*calls.borrow(), 4);
        }
    }

    #[test]
    fn s7_should_retry_false_stops_at_once() {
        let calls = RefCell::new(0);
        let stop = |e: &String, _n: u32| e != "e2";
        let mut waits = Vec::new();
        let options = Options { max_attempts: 5, delay_ms: 10, should_retry: Some(&stop), ..Options::default() };
        assert_eq!(retry_with_sleep(flaky(9, &calls), options, |ms| waits.push(ms)), Err("e2".to_string()));
        assert_eq!((*calls.borrow(), waits.len()), (2, 1));
    }

    #[test]
    fn s8_s14_callbacks_are_one_fewer_than_attempts_numbered_from_one() {
        let calls = RefCell::new(0);
        let mut seen = Vec::new();
        let mut note = |e: &String, n: u32| seen.push((e.clone(), n));
        let options = Options { max_attempts: 4, delay_ms: 0, on_retry: Some(&mut note), ..Options::default() };
        let _ = retry(flaky(9, &calls), options);
        assert_eq!(seen, vec![("e1".to_string(), 1), ("e2".to_string(), 2), ("e3".to_string(), 3)]);
    }

    #[test]
    fn s9_the_defaults_are_three_attempts_exponential_from_1000() {
        let calls = RefCell::new(0);
        let mut waits = Vec::new();
        let _ = retry_with_sleep(flaky(9, &calls), Options::default(), |ms| waits.push(ms));
        assert_eq!((*calls.borrow(), waits), (3, vec![1000, 2000]));
    }

    #[test]
    fn s10_s13_at_least_one_attempt_is_always_made() {
        for max in [1, 0, -3] {
            let calls = RefCell::new(0);
            assert_eq!(retry(flaky(0, &calls), fast(max)), Ok(1));
            let calls = RefCell::new(0);
            assert_eq!(retry(flaky(9, &calls), fast(max)), Err("e1".to_string()));
            assert_eq!(*calls.borrow(), 1);
        }
    }

    #[test]
    fn s16_a_negative_delay_means_no_wait_and_never_hides_the_error() {
        let calls = RefCell::new(0);
        let mut waits = Vec::new();
        let options = Options { max_attempts: 2, delay_ms: -5, backoff: Backoff::Fixed, ..Options::default() };
        assert_eq!(retry_with_sleep(flaky(9, &calls), options, |ms| waits.push(ms)), Err("e2".to_string()));
        assert!(waits.is_empty() && *calls.borrow() == 2);
    }

    #[test]
    fn the_wait_formulas_match_the_proofs() {
        for b in [Backoff::Fixed, Backoff::Linear, Backoff::Exponential] {
            assert_eq!(wait_after(b, 70, 1), 70); // waitAfter_first
        }
        for k in 1..20 {
            assert_eq!(wait_after(Backoff::Exponential, 3, k + 1), 2 * wait_after(Backoff::Exponential, 3, k)); // waitAfter_exponential_doubles
        }
        let total: u64 = (1..=7).map(|k| wait_after(Backoff::Exponential, 5, k)).sum();
        assert_eq!(total + 5, 5 * 2u64.pow(7)); // waits_total_exponential
        assert_eq!(wait_after(Backoff::Exponential, 1000, 200), u64::MAX); // no overflow, no wrap to zero
    }

    #[test]
    fn it_really_waits() {
        let calls = RefCell::new(0);
        let start = std::time::Instant::now();
        let options = Options { max_attempts: 3, delay_ms: 30, backoff: Backoff::Fixed, ..Options::default() };
        assert_eq!(retry(flaky(2, &calls), options), Ok(3));
        assert!(start.elapsed() >= Duration::from_millis(55));
    }
}
