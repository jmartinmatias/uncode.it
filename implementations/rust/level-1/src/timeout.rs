//! timeout: give work a time limit (specs/level-1/timeout/SPEC.md).
//! Proofs: the `timeout` section of `proofs/lean/Uncode/Level1.lean`.
//!
//! The work runs on its own thread and the caller waits for it no longer than the limit.
//! At the limit the work is told to stop: `timeout_cancellable` gives it a `Cancel` to look at.
//! Rust cannot stop a thread that does not look, so other work runs to its end in the
//! background, and what it gives is dropped. Whether the limit passed is read from the wait, never from the
//! kind of error, so the work's own error always comes out unchanged.

use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{mpsc, Arc};
use std::thread;
use std::time::Duration;

/// Tells work that its limit has passed. Work that takes long asks now and then, and ends. A copy
/// can be handed on to other threads the work starts.
#[derive(Clone, Debug, Default)]
pub struct Cancel(Arc<AtomicBool>);

impl Cancel {
    /// True once the limit has passed; never for work that ended in time.
    pub fn is_cancelled(&self) -> bool {
        self.0.load(Ordering::SeqCst)
    }
}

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
    timeout_cancellable_with(move |_| operation(), ms, on_timeout, message)
}

/// Run `operation` with a limit of `ms` milliseconds; at the limit it is told to stop, by the
/// `Cancel` it was given.
pub fn timeout_cancellable<T, E, F>(operation: F, ms: i64) -> Result<T, TimeoutError<E>>
where
    T: Send + 'static,
    E: Send + 'static,
    F: FnOnce(&Cancel) -> Result<T, E> + Send + 'static,
{
    timeout_cancellable_with(operation, ms, None::<fn()>, None)
}

/// The same, with a cleanup and a message, as `timeout_with`. The work is told before the cleanup runs.
pub fn timeout_cancellable_with<T, E, F, C>(operation: F, ms: i64, on_timeout: Option<C>, message: Option<&str>) -> Result<T, TimeoutError<E>>
where
    T: Send + 'static,
    E: Send + 'static,
    F: FnOnce(&Cancel) -> Result<T, E> + Send + 'static,
    C: FnOnce(),
{
    if ms <= 0 {
        if let Some(cleanup) = on_timeout {
            cleanup();
        }
        return Err(timed_out(ms, message));
    }
    let (send, receive) = mpsc::channel();
    let cancel = Cancel::default();
    let given = cancel.clone();
    thread::spawn(move || {
        // After the limit nobody listens: the late result is dropped here.
        let _ = send.send(operation(&given));
    });
    match receive.recv_timeout(Duration::from_millis(ms as u64)) {
        Ok(Ok(value)) => Ok(value),
        Ok(Err(own)) => Err(TimeoutError::Failed(own)),
        Err(mpsc::RecvTimeoutError::Timeout) => {
            cancel.0.store(true, Ordering::SeqCst);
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
    use std::panic::{catch_unwind, AssertUnwindSafe};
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

    /// Work that looks: it ends when it is told to, or by itself after `ms`; it says whether it was told.
    fn watching(ms: u64, ended: mpsc::Sender<(bool, Duration)>) -> impl FnOnce(&Cancel) -> Result<i32, String> + Send + 'static {
        move |cancel| {
            let start = Instant::now();
            while !cancel.is_cancelled() && start.elapsed() < Duration::from_millis(ms) {
                thread::sleep(Duration::from_millis(2));
            }
            ended.send((cancel.is_cancelled(), start.elapsed())).unwrap();
            Ok(7)
        }
    }

    #[test]
    fn s14_at_the_limit_the_work_is_told_to_stop() {
        let (send, ended) = mpsc::channel();
        assert!(timeout_cancellable(watching(5000, send.clone()), 50).unwrap_err().is_timeout());
        let (told, after) = ended.recv_timeout(Duration::from_secs(4)).expect("the work was not told");
        assert!(told && after < Duration::from_secs(2));

        // before the cleanup, and also when the cleanup panics
        let at_cleanup = Cell::new(None);
        let r = timeout_cancellable_with(watching(5000, send.clone()), 50, Some(|| at_cleanup.set(ended.recv_timeout(Duration::from_secs(4)).ok())), Some("too slow"));
        assert_eq!(r, Err(TimeoutError::TimedOut { ms: 50, message: "too slow".into() }));
        assert!(matches!(at_cleanup.get(), Some((true, _))));
        assert!(catch_unwind(AssertUnwindSafe(|| timeout_cancellable_with(watching(5000, send), 50, Some(|| panic!("cleanup failed")), None))).is_err());
        assert!(ended.recv_timeout(Duration::from_secs(4)).expect("the work was not told").0);
    }

    #[test]
    fn s15_work_that_ends_in_time_is_never_told() {
        let (send, ended) = mpsc::channel();
        assert_eq!(timeout_cancellable(watching(20, send), 5000), Ok(7));
        assert!(!ended.recv().unwrap().0);
        let kept = Arc::new(std::sync::Mutex::new(None));
        let keep = kept.clone();
        let r: Result<i32, TimeoutError<String>> = timeout_cancellable(move |c| { *keep.lock().unwrap() = Some(c.clone()); Err("own".into()) }, 30);
        assert_eq!(r, Err(TimeoutError::Failed("own".into())));
        thread::sleep(Duration::from_millis(60));
        assert!(!kept.lock().unwrap().as_ref().unwrap().is_cancelled());
    }

    #[test]
    fn work_that_panics_ends_the_call() {
        // A long limit on purpose: with RUST_BACKTRACE set, printing the panic's backtrace can
        // take longer than half a second, and the call would then honestly report "timed out".
        let r: Result<i32, TimeoutError<String>> = timeout(|| panic!("boom"), 30_000);
        assert_eq!(r, Err(TimeoutError::Panicked));
    }
}
