//! worker: a background job runner that starts, stops and never loses a task
//! (specs/level-3/worker/SPEC.md).
//! Proofs: the `worker` section of `proofs/lean/Uncode/Level3.lean`. They are about a model: a
//! small machine driven by events. This code is that model and is tested against the rules.
//! Running tasks are counted, not named; time, timeouts and what a task does are outside it.
//! One task is the level 1 `retry` with `retries + 1` attempts.

/// Where a worker is in its life. `Killed` is shown to the outside as stopped, but is final.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status {
    Idle,
    Running,
    Stopping,
    Stopped,
    Killed,
}

/// A worker: its status, the tasks waiting (in order), how many are running, and what became
/// of the others.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Worker<T> {
    pub status: Status,
    pub queue: Vec<T>,
    pub active: usize,
    pub completed: usize,
    pub failed: usize,
    pub rejected: usize,
}

/// What can happen to a worker.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Event<T> {
    Start,
    Stop,
    Kill,
    Submit(T),
    Begin,
    Finish(bool),
}

impl<T> Default for Worker<T> {
    fn default() -> Self {
        Worker { status: Status::Idle, queue: Vec::new(), active: 0, completed: 0, failed: 0, rejected: 0 }
    }
}

impl<T> Worker<T> {
    pub fn new() -> Self {
        Self::default()
    }

    /// Every task the worker knows of: waiting, running, completed, failed or turned away.
    pub fn total(&self) -> usize {
        self.queue.len() + self.active + self.completed + self.failed + self.rejected
    }

    /// A stopping worker with nothing running is stopped, and turns away what was waiting.
    fn settle(mut self) -> Self {
        if self.status == Status::Stopping && self.active == 0 {
            self.rejected += self.queue.len();
            self.queue.clear();
            self.status = Status::Stopped;
        }
        self
    }

    /// One event. The worker is taken by value and the next one given back.
    pub fn step(mut self, limit: usize, event: Event<T>) -> Self {
        match event {
            Event::Start => {
                if matches!(self.status, Status::Idle | Status::Stopped) {
                    self.status = Status::Running;
                }
                self
            }
            Event::Stop => {
                if matches!(self.status, Status::Idle | Status::Running) {
                    self.status = Status::Stopping;
                    self.settle()
                } else {
                    self
                }
            }
            Event::Kill => {
                self.rejected += self.queue.len() + self.active;
                self.queue.clear();
                self.active = 0;
                self.status = Status::Killed;
                self
            }
            Event::Submit(task) => {
                if matches!(self.status, Status::Stopped | Status::Killed) {
                    self.rejected += 1;
                } else {
                    self.queue.push(task);
                }
                self
            }
            Event::Begin => {
                if self.status == Status::Running && self.active < limit && !self.queue.is_empty() {
                    self.queue.remove(0);
                    self.active += 1;
                }
                self
            }
            Event::Finish(ok) => {
                if self.active == 0 {
                    return self;
                }
                self.active -= 1;
                if ok {
                    self.completed += 1;
                } else {
                    self.failed += 1;
                }
                self.settle()
            }
        }
    }

    pub fn run(self, limit: usize, events: impl IntoIterator<Item = Event<T>>) -> Self {
        events.into_iter().fold(self, |w, e| w.step(limit, e))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use uncode_level1::retry::{retry_with_sleep, Options};

    fn event(code: u32, n: u32) -> Event<u32> {
        match code {
            0 => Event::Start,
            1 => Event::Stop,
            2 => Event::Kill,
            3 => Event::Submit(n),
            4 => Event::Begin,
            5 => Event::Finish(true),
            _ => Event::Finish(false),
        }
    }

    /// Every run of up to 6 events out of the 7 kinds.
    fn runs() -> Vec<Vec<Event<u32>>> {
        let mut all = Vec::new();
        for len in 0..=6u32 {
            for code in 0..7u32.pow(len) {
                all.push((0..len).map(|i| event(code / 7u32.pow(i) % 7, i)).collect());
            }
        }
        all
    }

    #[test]
    fn rules_over_every_short_run() {
        for limit in 0..=2usize {
            for events in runs() {
                let submitted = events.iter().filter(|e| matches!(e, Event::Submit(_))).count();
                let w = Worker::new().run(limit, events.clone());
                assert!(w.active <= limit); // worker_never_over_the_limit
                assert_eq!(w.total(), submitted); // worker_every_task_is_in_one_place
                assert!(w.completed + w.failed <= submitted); // worker_counts_never_exceed_submitted
                if w.status == Status::Stopped {
                    assert!(w.active == 0 && w.queue.is_empty()); // worker_stopped_means_nothing_left
                    assert_eq!(w.clone().step(limit, Event::Start).status, Status::Running); // worker_restarts_after_stop
                }
                if w.status != Status::Running {
                    assert_eq!(w.clone().step(limit, Event::Begin), w); // worker_nothing_begins_unless_running
                } else if w.active < limit && !w.queue.is_empty() {
                    let b = w.clone().step(limit, Event::Begin); // worker_first_in_first_begun
                    assert_eq!(b.queue, w.queue[1..].to_vec());
                    assert_eq!(b.active, w.active + 1);
                }
                if w.status == Status::Stopping && w.active > 0 {
                    for ok in [true, false] {
                        let f = w.clone().step(limit, Event::Finish(ok)); // worker_stop_waits_for_the_last_task
                        assert_eq!(f.status == Status::Stopped, w.active == 1);
                    }
                }
                if matches!(w.status, Status::Stopped | Status::Killed) {
                    // worker_killed_means_nothing_left, worker_everyone_is_answered_in_the_end
                    assert!(w.active == 0 && w.queue.is_empty());
                    assert_eq!(w.completed + w.failed + w.rejected, submitted);
                }
                // worker_stop_disturbs_nothing_running
                let s = w.clone().step(limit, Event::Stop);
                assert_eq!((s.active, s.completed, s.failed), (w.active, w.completed, w.failed));
                if matches!(w.status, Status::Idle | Status::Running) {
                    for ok in [true, false] {
                        // worker_stop_always_ends
                        let ended = s.clone().run(limit, (0..w.active).map(|_| Event::Finish(ok)));
                        assert_eq!(ended.status, Status::Stopped);
                    }
                }
                if limit == 0 {
                    assert_eq!((w.active, w.completed, w.failed), (0, 0, 0)); // worker_a_limit_of_zero_runs_nothing
                }
                // worker_killed_is_final: after a kill, the same events again change nothing that counts.
                let k = w.clone().step(limit, Event::Kill);
                let later = k.clone().run(limit, events);
                assert!(k.status == Status::Killed && k.active == 0 && k.queue.is_empty());
                assert!(later.status == Status::Killed && later.active == 0 && later.queue.is_empty());
                assert!(later.completed == w.completed && later.failed == w.failed);
            }
        }
    }

    #[test]
    fn task_attempts() {
        // worker_task_attempts: one task is tried between once and retries + 1 times.
        for retries in 0..=4i64 {
            for succeeds_on in 1..=7u32 {
                let mut calls = 0u32;
                let _ = retry_with_sleep(
                    || {
                        calls += 1;
                        if calls >= succeeds_on {
                            Ok(())
                        } else {
                            Err("no")
                        }
                    },
                    Options { max_attempts: retries + 1, delay_ms: 0, ..Options::default() },
                    |_| {},
                );
                assert!(calls >= 1 && calls as i64 <= retries + 1);
            }
        }
    }

    #[test]
    fn scenarios() {
        use Event::*;
        // S1, S10: submit before start, then it runs.
        let w = Worker::new().run(1, [Submit(5), Start, Begin, Finish(true)]);
        assert_eq!((w.status, w.completed, w.total()), (Status::Running, 1, 1));
        // S3: stop finishes what runs and turns away what waits.
        let w = Worker::new().run(1, [Start, Submit(1), Submit(2), Begin, Stop]);
        assert_eq!(w.status, Status::Stopping);
        let w = w.step(1, Finish(true));
        assert_eq!((w.status, w.completed, w.rejected), (Status::Stopped, 1, 1));
        // S4: kill drops everything, for good.
        let w = Worker::new().run(1, [Start, Submit(1), Submit(2), Begin, Kill, Start, Finish(true)]);
        assert_eq!((w.status, w.completed, w.rejected), (Status::Killed, 0, 2));
    }
}
