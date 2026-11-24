//! timeout: give work a time limit (specs/level-1/timeout/SPEC.md).
//! Proofs: the `timeout` section of `proofs/lean/Uncode/Level1.lean`.
//!
//! The work runs on its own thread and the caller waits for it no longer than the limit.
//! The work is not stopped: after the limit it keeps running in the background and its
//! late result is dropped. Whether the limit passed is read from the wait, never from the
//! kind of error, so the work's own error always comes out unchanged.

use std::sync::mpsc;
use std::thread;
use std::time::Duration;

/// How a limited call can end without a value.
#[derive(Debug, PartialEq)]
pub enum TimeoutError<E> {
    /// The limit passed (or was zero or less). Carries the limit and the message.
    TimedOut { ms: i64, message: String },
    /// The work failed in time, with its own error, unchanged.
    Failed(E),
    /// The work panicked before the limit.
    Panicked,
}

impl<E> TimeoutError<E> {
    pub fn is_timeout(&self) -> bool {
        matches!(self, TimeoutError::TimedOut { .. })
    }
}

fn timed_out<E>(ms: i64, message: Option<&str>) -> TimeoutError<E> {
    TimeoutError::TimedOut {
        ms,
        message: message.map(str::to_string).unwrap_or_else(|| format!("operation timed out after {ms}ms")),
    }
}

/// Run `operation` with a limit of `ms` milliseconds.
pub fn timeout<T, E, F>(operation: F, ms: i64) -> Result<T, TimeoutError<E>>
where
    T: Send + 'static,
    E: Send + 'static,
    F: FnOnce() -> Result<T, E> + Send + 'static,
{
    timeout_with(operation, ms, None::<fn()>, None)
}

/// The same, with a cleanup called when the limit passes and a message for the error.
/// A limit of zero or less fails at once and does not start the work.
pub fn timeout_with<T, E, F, C>(operation: F, ms: i64, on_timeout: Option<C>, message: Option<&str>) -> Result<T, TimeoutError<E>>
where
    T: Send + 'static,
    E: Send + 'static,
    F: FnOnce() -> Result<T, E> + Send + 'static,
    C: FnOnce(),
{
    if ms <= 0 {
        if let Some(cleanup) = on_timeout {
            cleanup();
        }
        return Err(timed_out(ms, message));
    }
    let (send, receive) = mpsc::channel();
    thread::spawn(move || {
        // After the limit nobody listens: the late result is dropped here.
        let _ = send.send(operation());
    });
    match receive.recv_timeout(Duration::from_millis(ms as u64)) {
        Ok(Ok(value)) => Ok(value),
        Ok(Err(own)) => Err(TimeoutError::Failed(own)),
        Err(mpsc::RecvTimeoutError::Timeout) => {
            if let Some(cleanup) = on_timeout {
                cleanup();
            }
            Err(timed_out(ms, message))
        }
        Err(mpsc::RecvTimeoutError::Disconnected) => Err(TimeoutError::Panicked),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;
    use std::sync::atomic::{AtomicBool, Ordering};
    use std::sync::Arc;
    use std::time::Instant;

    fn slow(ms: u64, value: i32) -> impl FnOnce() -> Result<i32, String> + Send + 'static {
        move || {
            thread::sleep(Duration::from_millis(ms));
            Ok(value)
        }
    }

    #[test]
    fn s1_work_that_ends_in_time_gives_its_value() {
        assert_eq!(timeout(slow(20, 42), 500), Ok(42));
    }

    #[test]
    fn s2_s4_work_that_is_too_slow_times_out_with_the_message() {
        let r = timeout_with(slow(500, 1), 50, None::<fn()>, Some("API took too long"));
        assert_eq!(r, Err(TimeoutError::TimedOut { ms: 50, message: "API took too long".into() }));
        assert!(timeout(slow(500, 1), 50).unwrap_err().is_timeout());
    }

    #[test]
    fn s5_cleanup_runs_on_timeout_only() {
        let cleaned = Cell::new(0);
        let _ = timeout_with(slow(300, 1), 30, Some(|| cleaned.set(cleaned.get() + 1)), None);
        assert_eq!(cleaned.get(), 1);
        let _ = timeout_with(slow(10, 1), 300, Some(|| cleaned.set(cleaned.get() + 1)), None);
        assert_eq!(cleaned.get(), 1);
    }

    #[test]
    fn s7_s8_zero_or_less_fails_at_once_and_does_not_start_the_work() {
        for ms in [0, -5] {
            let started = Arc::new(AtomicBool::new(false));
            let flag = started.clone();
            let r: Result<i32, TimeoutError<String>> = timeout(move || { flag.store(true, Ordering::SeqCst); Ok(1) }, ms);
            assert!(r.unwrap_err().is_timeout());
            thread::sleep(Duration::from_millis(30));
            assert!(!started.load(Ordering::SeqCst));
        }
    }

    #[test]
    fn s9_the_works_own_error_comes_out_unchanged() {
        let r: Result<i32, TimeoutError<String>> = timeout(|| Err("custom error".to_string()), 300);
        assert_eq!(r, Err(TimeoutError::Failed("custom error".to_string())));
    }

    #[test]
    fn s11_the_limit_is_a_limit() {
        let start = Instant::now();
        assert!(timeout(slow(1000, 1), 100).unwrap_err().is_timeout());
        assert!(start.elapsed() < Duration::from_millis(500));
    }

    #[test]
    fn s12_the_works_own_timeout_error_is_not_renamed() {
        #[derive(Debug, PartialEq)]
        struct SocketTimedOut;
        let cleaned = Cell::new(false);
        let r: Result<i32, TimeoutError<SocketTimedOut>> = timeout_with(|| Err(SocketTimedOut), 500, Some(|| cleaned.set(true)), None);
        assert_eq!(r, Err(TimeoutError::Failed(SocketTimedOut)));
        assert!(!r.unwrap_err().is_timeout() && !cleaned.get());
    }

    #[test]
    fn work_that_panics_ends_the_call() {
        // A long limit on purpose: with RUST_BACKTRACE set, printing the panic's backtrace can
        // take longer than half a second, and the call would then honestly report "timed out".
        let r: Result<i32, TimeoutError<String>> = timeout(|| panic!("boom"), 30_000);
        assert_eq!(r, Err(TimeoutError::Panicked));
    }
}
