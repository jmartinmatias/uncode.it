//! keeper: one log in a file, shared without losing or repeating anything
//! (specs/level-4/keeper/SPEC.md).
//! Proofs: the `keeper` section of `proofs/lean/Uncode/Level4.lean`. This is not the keeper,
//! which reads and writes a JSON file: it is the four small models its rules are proved on,
//! tested against those rules. The clock, slips, acting at most once, and the lock.

use uncode_level1::retry::{retry_with_sleep, Options};

/// The time for the next record: the clock, but never before the last record.
pub fn now(last: u64, clock: u64) -> u64 {
    last.max(clock)
}

/// The times given to a run of records, each from what the clock said then.
pub fn stamps(mut last: u64, clocks: &[u64]) -> Vec<u64> {
    clocks
        .iter()
        .map(|&c| {
            last = now(last, c);
            last
        })
        .collect()
}

/// Take the slips of an inbox into the log: each one that is not there yet goes to the end.
/// A slip is named after its content, so a slip is its name.
pub fn ingest<S: PartialEq + Clone>(mut log: Vec<S>, inbox: &[S]) -> Vec<S> {
    for slip in inbox {
        if !log.contains(slip) {
            log.push(slip.clone());
        }
    }
    log
}

/// Where a request stands.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum State {
    Waiting,
    Allowed,
    Started,
    Done,
    Failed,
}

/// What can happen: someone calls `act` (the process may die while the effect runs, and the
/// effect may fail), or a person resolves a request that was left started.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Event {
    Act { dies: bool, ok: bool },
    Resolve { ok: bool },
}

/// One event on a request and its count of effect runs. `act` first writes "start", then runs
/// the effect, then writes how it ended; if the process dies in between, it stays started.
pub fn step((state, runs): (State, u32), event: Event) -> (State, u32) {
    let ended = |ok| if ok { State::Done } else { State::Failed };
    match (state, event) {
        (State::Allowed, Event::Act { dies, ok }) => (if dies { State::Started } else { ended(ok) }, runs + 1),
        (State::Started, Event::Resolve { ok }) => (ended(ok), runs),
        _ => (state, runs),
    }
}

pub fn run(start: (State, u32), events: &[Event]) -> (State, u32) {
    events.iter().fold(start, |s, &e| step(s, e))
}

/// What can happen when tries are allowed: `act` with a limit, how each attempt would go
/// (`outs[k - 1]` for attempt `k`; past the end every attempt fails), and whether the process
/// dies on the way; or a person resolves a request left started.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Try {
    Act { limit: i64, outs: Vec<bool>, dies: bool },
    Resolve { ok: bool },
}

/// The tries of one `act`, by the level 1 `retry`: whether the last attempt succeeded, and how
/// many were made.
pub fn tries(limit: i64, outs: &[bool]) -> (bool, u32) {
    let mut made = 0u32;
    let result = retry_with_sleep(
        || {
            made += 1;
            if outs.get(made as usize - 1).copied().unwrap_or(false) {
                Ok(())
            } else {
                Err(())
            }
        },
        Options { max_attempts: limit, delay_ms: 0, ..Options::default() },
        |_| {},
    );
    (result.is_ok(), made)
}

/// One event, counting attempts of the effect.
pub fn step_try((state, runs): (State, u32), event: &Try) -> (State, u32) {
    let ended = |ok| if ok { State::Done } else { State::Failed };
    match (state, event) {
        (State::Allowed, Try::Act { limit, outs, dies }) => {
            let (ok, made) = tries(*limit, outs);
            (if *dies { State::Started } else { ended(ok) }, runs + made)
        }
        (State::Started, Try::Resolve { ok }) => (ended(*ok), runs),
        _ => (state, runs),
    }
}

/// How far a writer has got: take the lock, load the file, save it with one more record.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Pc {
    Idle,
    Locked,
    Loaded,
    Finished,
}

/// The file (counted by its length), who holds the lock, and each writer's place and copy.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Disk {
    pub file: u32,
    pub lock: Option<usize>,
    pub pc: [Pc; 2],
    pub copy: [u32; 2],
}

impl Default for Disk {
    fn default() -> Self {
        Disk { file: 0, lock: None, pc: [Pc::Idle; 2], copy: [0; 2] }
    }
}

impl Disk {
    /// Writer `w` takes one step. A writer who finds the lock taken waits.
    pub fn step(mut self, w: usize) -> Self {
        match self.pc[w] {
            Pc::Idle => {
                if self.lock.is_none() {
                    self.lock = Some(w);
                    self.pc[w] = Pc::Locked;
                }
            }
            Pc::Locked => {
                self.copy[w] = self.file;
                self.pc[w] = Pc::Loaded;
            }
            Pc::Loaded => {
                self.file = self.copy[w] + 1;
                self.lock = None;
                self.pc[w] = Pc::Finished;
            }
            Pc::Finished => {}
        }
        self
    }

    /// The same step with no lock: load, then save.
    pub fn step_without_lock(mut self, w: usize) -> Self {
        match self.pc[w] {
            Pc::Idle => {
                self.copy[w] = self.file;
                self.pc[w] = Pc::Loaded;
            }
            Pc::Loaded => {
                self.file = self.copy[w] + 1;
                self.pc[w] = Pc::Finished;
            }
            _ => {}
        }
        self
    }

    pub fn finished(&self) -> u32 {
        self.pc.iter().filter(|&&p| p == Pc::Finished).count() as u32
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Every list of up to `len` numbers below `base`.
    fn lists(base: u64, len: u32) -> Vec<Vec<u64>> {
        let mut all = Vec::new();
        for n in 0..=len {
            for code in 0..base.pow(n) {
                all.push((0..n).map(|i| code / base.pow(i) % base).collect());
            }
        }
        all
    }

    #[test]
    fn the_clock() {
        for clocks in lists(4, 5) {
            for last in 0..4 {
                let times = stamps(last, &clocks);
                assert!(times.windows(2).all(|w| w[0] <= w[1])); // keeper_times_never_go_back
                assert!(times.iter().all(|&t| last <= t)); // keeper_now_never_before_the_last_record
            }
        }
        assert_eq!(now(3, 7), 7); // keeper_now_is_the_clock_when_it_runs_forward
        assert_eq!(stamps(0, &[3, 1, 5, 0, 5, 2, 9]), vec![3, 3, 5, 5, 5, 5, 9]);
    }

    #[test]
    fn slips() {
        let inboxes = lists(3, 4);
        for log in [vec![], vec![0], vec![2, 0], vec![5, 1]] {
            for a in &inboxes {
                let got = ingest(log.clone(), a);
                assert_eq!(got[..log.len()], log[..]); // keeper_ingest_only_appends
                assert!(a.iter().all(|s| got.contains(s))); // keeper_ingest_takes_every_slip
                assert!(got.iter().all(|s| log.contains(s) || a.contains(s))); // keeper_ingest_adds_nothing_else
                assert!(got.iter().enumerate().all(|(i, s)| !got[..i].contains(s))); // keeper_ingest_takes_no_slip_twice
                assert_eq!(ingest(got.clone(), a), got); // keeper_ingest_again_changes_nothing
                for b in inboxes.iter().take(40) {
                    let both: Vec<u64> = a.iter().chain(b).cloned().collect();
                    assert_eq!(ingest(log.clone(), &both), ingest(got.clone(), b)); // keeper_ingest_in_pieces
                }
            }
        }
    }

    #[test]
    fn acting_at_most_once() {
        let kinds = [
            Event::Act { dies: true, ok: true },
            Event::Act { dies: false, ok: true },
            Event::Act { dies: false, ok: false },
            Event::Resolve { ok: true },
            Event::Resolve { ok: false },
        ];
        for codes in lists(5, 6) {
            let events: Vec<Event> = codes.iter().map(|&c| kinds[c as usize]).collect();
            for start in [State::Waiting, State::Allowed, State::Started, State::Done, State::Failed] {
                assert!(run((start, 0), &events).1 <= 1); // keeper_effect_runs_at_most_once
            }
            // keeper_done_means_the_effect_ran
            let (state, runs) = run((State::Allowed, 0), &events);
            assert_eq!(runs, if state == State::Allowed { 0 } else { 1 });
            assert!(state != State::Waiting);
            // keeper_a_death_leaves_it_started: no further act moves it
            let acts: Vec<Event> = events.iter().cloned().filter(|e| matches!(e, Event::Act { .. })).collect();
            let died = step((State::Allowed, 0), Event::Act { dies: true, ok: true });
            assert_eq!(run(died, &acts), (State::Started, 1));
        }
        // keeper_only_a_death_leaves_it_started, keeper_tries_only_a_death_leaves_it_started
        for dies in [false, true] {
            for ok in [false, true] {
                assert_eq!(step((State::Allowed, 0), Event::Act { dies, ok }).0 == State::Started, dies);
                let t = Try::Act { limit: 3, outs: vec![false, ok], dies };
                assert_eq!(step_try((State::Allowed, 0), &t).0 == State::Started, dies);
            }
        }
        // keeper_started_is_not_run_again
        assert_eq!(step((State::Started, 4), Event::Act { dies: false, ok: true }), (State::Started, 4));
    }

    #[test]
    fn acting_with_several_tries() {
        let states = [State::Waiting, State::Allowed, State::Started, State::Done, State::Failed];
        for codes in lists(2, 5) {
            let outs: Vec<bool> = codes.iter().map(|&c| c == 1).collect();
            for limit in 0..=5i64 {
                let cap = limit.max(1) as u32;
                for dies in [false, true] {
                    let act = Try::Act { limit, outs: outs.clone(), dies };
                    for start in states {
                        // keeper_tries_stay_within_the_limit: whatever follows, never more than the limit
                        let mut s = (start, 0);
                        for e in [&act, &Try::Resolve { ok: true }, &act, &act] {
                            s = step_try(s, e);
                        }
                        assert!(s.1 <= cap);
                    }
                    let (state, runs) = step_try((State::Allowed, 0), &act);
                    if !dies && state == State::Failed {
                        // keeper_failed_means_every_try_failed
                        assert_eq!(runs, cap);
                        assert!((0..cap as usize).all(|j| !outs.get(j).copied().unwrap_or(false)));
                    }
                    if !dies && outs.first() == Some(&true) {
                        assert_eq!((state, runs), (State::Done, 1)); // keeper_first_success_ends_the_tries
                    }
                }
            }
            // keeper_one_try_is_act
            let ok = outs.first().copied().unwrap_or(false);
            for start in states {
                for dies in [false, true] {
                    let one = Try::Act { limit: 1, outs: outs.clone(), dies };
                    assert_eq!(step_try((start, 3), &one), step((start, 3), Event::Act { dies, ok }));
                }
            }
        }
    }

    #[test]
    fn the_lock() {
        // Every schedule of up to 12 turns between the two writers.
        for len in 0..=12u32 {
            for code in 0..2u32.pow(len) {
                let d = (0..len).fold(Disk::default(), |d, i| d.step((code >> i & 1) as usize));
                assert_eq!(d.file, d.finished()); // keeper_lock_loses_no_update
                assert!(!(d.pc[0] == Pc::Loaded && d.pc[1] == Pc::Loaded)); // keeper_lock_lets_one_writer_in
            }
        }
        // keeper_without_the_lock_an_update_is_lost
        let d = [0, 1, 0, 1].iter().fold(Disk::default(), |d, &w| d.step_without_lock(w));
        assert_eq!((d.finished(), d.file), (2, 1));
    }
}
