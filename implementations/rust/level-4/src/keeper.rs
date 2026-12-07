//! keeper: one log in a file, shared without losing or repeating anything
//! (specs/level-4/keeper/SPEC.md).
//! Proofs: the `keeper` section of `proofs/lean/Uncode/Level4.lean`. This is not the keeper,
//! which reads and writes a JSON file: it is the four small models its rules are proved on,
//! tested against those rules. The clock, slips, acting at most once, and the lock; and, since
//! 7 Dec 2026, a fifth: a log that goes on in a new file (the `r_` names, as in Lean).

use std::collections::BTreeMap;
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

// ---- a log in several files (7 Dec 2026; specs/level-4/keeper/SPEC.md, "A log in several files") ----
// Once a file holds a set number of records the keeper goes on in a new file, whose first record
// is a carry record: every open request in full and, of each finished one, its key, its rule and
// how it ended. This is the model the `keeper_roll_*` theorems are proved on, name for name: a
// request is a number, the files are values, and there are no checks, signatures, slips or disk.

/// Where a request stands at the gate.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RStatus {
    Waiting,
    Allowed,
    Denied,
    Started,
    Done,
    Failed,
}

/// Why the gate refuses a record.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RNo {
    Known,
    Unknown,
    NotAllowed,
    NotStarted,
    WrongActor,
    NoApprovalNeeded,
    AlreadyDecided,
    SelfApproval,
    Twice,
}

/// One request: who asked, how many approvals its rule needs (0: none), where it stands, who approved.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RReq {
    pub who: u64,
    pub needs: u64,
    pub status: RStatus,
    pub approvals: Vec<u64>,
}

/// One record of the log: a request is asked, or someone answers, starts or ends the request named.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RRec {
    Ask { id: u64, who: u64, needs: u64 },
    Approve { id: u64, a: u64 },
    Deny { id: u64, a: u64 },
    Start { id: u64, a: u64 },
    Done { id: u64, a: u64 },
    Fail { id: u64, a: u64 },
}

/// What the gate reads from a log: each request by its key. The empty map is the empty log.
pub type RState = BTreeMap<u64, RReq>;

/// The request a record names.
pub fn r_id(r: &RRec) -> u64 {
    match *r {
        RRec::Ask { id, .. } | RRec::Approve { id, .. } | RRec::Deny { id, .. } | RRec::Start { id, .. } | RRec::Done { id, .. } | RRec::Fail { id, .. } => id,
    }
}

/// One record on the request it names, in the order the gate asks its questions.
pub fn r_on(q: &RReq, r: &RRec) -> Result<RReq, RNo> {
    let to = |status| Ok(RReq { status, ..q.clone() });
    match *r {
        RRec::Ask { .. } => Err(RNo::Known),
        RRec::Approve { a, .. } => {
            if q.needs == 0 {
                Err(RNo::NoApprovalNeeded)
            } else if q.status != RStatus::Waiting {
                Err(RNo::AlreadyDecided)
            } else if a == q.who {
                Err(RNo::SelfApproval)
            } else if q.approvals.contains(&a) {
                Err(RNo::Twice)
            } else {
                let mut approvals = q.approvals.clone();
                approvals.push(a);
                let status = if q.needs <= approvals.len() as u64 { RStatus::Allowed } else { RStatus::Waiting };
                Ok(RReq { approvals, status, ..q.clone() })
            }
        }
        RRec::Deny { a, .. } => {
            if q.needs == 0 {
                Err(RNo::NoApprovalNeeded)
            } else if q.status != RStatus::Waiting {
                Err(RNo::AlreadyDecided)
            } else if a == q.who {
                Err(RNo::SelfApproval)
            } else {
                to(RStatus::Denied)
            }
        }
        RRec::Start { a, .. } => {
            if q.status != RStatus::Allowed {
                Err(RNo::NotAllowed)
            } else if a != q.who {
                Err(RNo::WrongActor)
            } else {
                to(RStatus::Started)
            }
        }
        RRec::Done { a, .. } => {
            if q.status != RStatus::Allowed && q.status != RStatus::Started {
                Err(RNo::NotAllowed)
            } else if a != q.who {
                Err(RNo::WrongActor)
            } else {
                to(RStatus::Done)
            }
        }
        RRec::Fail { a, .. } => {
            if q.status != RStatus::Started {
                Err(RNo::NotStarted)
            } else if a != q.who {
                Err(RNo::WrongActor)
            } else {
                to(RStatus::Failed)
            }
        }
    }
}

/// One record on the state. An error is the gate's refusal, with its reason.
pub fn r_step(s: &RState, r: &RRec) -> Result<RState, RNo> {
    let mut t = s.clone();
    match (*r, s.get(&r_id(r))) {
        (RRec::Ask { .. }, Some(_)) => return Err(RNo::Known),
        (RRec::Ask { id, who, needs }, None) => {
            let status = if needs == 0 { RStatus::Allowed } else { RStatus::Waiting };
            t.insert(id, RReq { who, needs, status, approvals: Vec::new() });
        }
        (_, None) => return Err(RNo::Unknown),
        (_, Some(q)) => {
            t.insert(r_id(r), r_on(q, r)?);
        }
    }
    Ok(t)
}

/// A whole log, as the audit reads it: every record must be accepted.
pub fn r_replay(s: &RState, rs: &[RRec]) -> Result<RState, RNo> {
    rs.iter().try_fold(s.clone(), |t, r| r_step(&t, r))
}

/// A request that will never change again.
pub fn r_final(status: RStatus) -> bool {
    matches!(status, RStatus::Denied | RStatus::Done | RStatus::Failed)
}

/// What a carry record keeps of one request: all of an open one; of a finished one its key (its
/// place in the state), its rule and how it ended.
pub fn r_forget_req(q: &RReq) -> RReq {
    if r_final(q.status) {
        RReq { who: 0, approvals: Vec::new(), ..q.clone() }
    } else {
        q.clone()
    }
}

/// What a carry record holds of a state.
pub fn r_forget(s: &RState) -> RState {
    s.iter().map(|(&id, q)| (id, r_forget_req(q))).collect()
}

/// A result as far as a call can read it: the refusal with its reason, or the state as a carry holds it.
pub fn r_seen(x: Result<RState, RNo>) -> Result<RState, RNo> {
    x.map(|s| r_forget(&s))
}

/// How many records of a history start the request `id`.
pub fn r_starts(id: u64, rs: &[RRec]) -> usize {
    rs.iter().filter(|r| matches!(r, RRec::Start { id: j, .. } if *j == id)).count()
}

// (7 Dec 2026, second form of the carry record.) A carry record holds, beside the state, facts
// that a reader would otherwise look for in every older file: under each key the finished
// requests asked with it, each with the number of the file it ended in, and for each machine its
// last step, the file that holds it and how many steps there were. Each such fact is a function
// of the fact the file before carried, the number of that file and its records: `step`. The
// first file starts from `init`. The checks below are about any such `step`; `r_key_step` further
// down is the one for the finished requests and the files they ended in.

/// One file of a log: the carry it starts with (none in the first file) and its records. A
/// carry is the last stamp of the file before it, the state it carries and the facts it carries.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RFile<H, F> {
    pub carry: Option<(H, RState, F)>,
    pub recs: Vec<RRec>,
}

/// The facts the files of a history give, read from the first file on: `k` is what was carried
/// into the file with the number `n` (`rFacts`).
pub fn r_facts<F>(step: &impl Fn(&F, u64, &[RRec]) -> F, k: F, n: u64, files: &[Vec<RRec>]) -> F {
    files.iter().zip(n..).fold(k, |k, (f, n)| step(&k, n, f))
}

/// The check of a log in several files, one file at a time: each from its own carry, never
/// further back (`rChecks`, `rChecksFrom`). The carry must hold the last stamp of the file
/// before it, exactly what the state at the end of that file implies, and exactly the facts that
/// file implies: computed from the facts of its own carry and its records.
pub fn r_checks<H: PartialEq, F: PartialEq>(head_of: impl Fn(&RFile<H, F>) -> H, step: impl Fn(&F, u64, &[RRec]) -> F, init: F, fs: &[RFile<H, F>]) -> bool {
    let Some((first, rest)) = fs.split_first() else { return false };
    if first.carry.is_some() {
        return false;
    }
    let Ok(mut s) = r_replay(&RState::new(), &first.recs) else { return false };
    let mut k = step(&init, 1, &first.recs);
    let mut p = first;
    for (f, n) in rest.iter().zip(2..) {
        let Some((head, held, facts)) = &f.carry else { return false };
        if *head != head_of(p) || *held != r_forget(&s) || *facts != k {
            return false;
        }
        let Ok(t) = r_replay(&r_forget(&s), &f.recs) else { return false };
        (p, s, k) = (f, t, step(&k, n, &f.recs));
    }
    true
}

/// The files tell one true history: replayed from nothing as one log, never reading a carry
/// (`rTrue`, `rTrueFrom`). Each carry holds the last stamp of the file before it, what the whole
/// history implies of the state, and the facts the whole history gives, computed from the first
/// file on.
pub fn r_true<H: PartialEq, F: PartialEq + Clone>(head_of: impl Fn(&RFile<H, F>) -> H, step: impl Fn(&F, u64, &[RRec]) -> F, init: F, fs: &[RFile<H, F>]) -> bool {
    let Some((first, rest)) = fs.split_first() else { return false };
    if first.carry.is_some() {
        return false;
    }
    let Ok(mut s) = r_replay(&RState::new(), &first.recs) else { return false };
    let mut hist = vec![first.recs.clone()];
    let mut p = first;
    for f in rest {
        let Some((head, held, facts)) = &f.carry else { return false };
        if *head != head_of(p) || *held != r_forget(&s) || *facts != r_facts(&step, init.clone(), 1, &hist) {
            return false;
        }
        let Ok(t) = r_replay(&s, &f.recs) else { return false };
        hist.push(f.recs.clone());
        (p, s) = (f, t);
    }
    true
}

/// The whole history of the files, as one log.
pub fn r_whole<H, F>(fs: &[RFile<H, F>]) -> Vec<RRec> {
    fs.iter().flat_map(|f| f.recs.iter().copied()).collect()
}

// The finished requests and the files they ended in (7 Dec 2026). The carry record names, for
// every finished request, the number of the file it ended in, oldest ending first. (In the code
// they stand under who asked and the key they were asked with; the model keeps the list.)

/// The request a record asks for (`rAsks`).
pub fn r_asks(r: &RRec) -> Option<u64> {
    match r {
        RRec::Ask { id, .. } => Some(*id),
        _ => None,
    }
}

/// The request a record ends, when the gate accepts it: denied, done or failed (`rEnds`).
pub fn r_ends(r: &RRec) -> Option<u64> {
    match r {
        RRec::Deny { id, .. } | RRec::Done { id, .. } | RRec::Fail { id, .. } => Some(*id),
        _ => None,
    }
}

/// What the carry record after the file `n` holds: what was carried into that file, and the
/// requests its records end, each with the number `n` (`rKeyStep`). It takes the list as the
/// `step` of `r_facts` is given it, a `&F`.
#[allow(clippy::ptr_arg)]
pub fn r_key_step(k: &Vec<(u64, u64)>, n: u64, recs: &[RRec]) -> Vec<(u64, u64)> {
    k.iter().copied().chain(recs.iter().filter_map(r_ends).map(|id| (id, n))).collect()
}

/// What a call is told: nothing when its record was written, or the reason it was refused.
pub fn r_answer(s: &RState, r: &RRec) -> Option<RNo> {
    r_step(s, r).err()
}

/// A keeper with one file: a call that is refused writes nothing.
pub fn r_call(s: &RState, r: &RRec) -> RState {
    r_step(s, r).unwrap_or_else(|_| s.clone())
}

/// The answers a keeper with one file gives to a run of calls.
pub fn r_calls(s: &RState, rs: &[RRec]) -> Vec<Option<RNo>> {
    let mut s = s.clone();
    rs.iter()
        .map(|r| {
            let answer = r_answer(&s, r);
            s = r_call(&s, r);
            answer
        })
        .collect()
}

/// A keeper that rolls: how many records its newest file holds, how many older files there are,
/// and the state its gate reads from the newest file.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct RKeeper {
    pub count: u64,
    pub older: u64,
    pub state: RState,
}

/// The newest file as it would be after a roll-over: the carry record alone. A limit of 0
/// means the log never rolls.
pub fn r_rolled(limit: u64, k: &RKeeper) -> RKeeper {
    if 0 < limit && limit <= k.count {
        RKeeper { count: 1, older: k.older + 1, state: r_forget(&k.state) }
    } else {
        k.clone()
    }
}

/// One call on a keeper that rolls. When the newest file is full the record is tried on what
/// the carry holds; only a record that is accepted is written, the carry with it. A call that is
/// refused leaves the files as they were: nothing rolls without a record.
pub fn r_write(limit: u64, k: &RKeeper, r: &RRec) -> RKeeper {
    let rolled = r_rolled(limit, k);
    match r_step(&rolled.state, r) {
        Ok(state) => RKeeper { count: rolled.count + 1, state, ..rolled },
        Err(_) => k.clone(),
    }
}

/// The answers a keeper that rolls gives to a run of calls.
pub fn r_writes(limit: u64, k: &RKeeper, rs: &[RRec]) -> Vec<Option<RNo>> {
    let mut k = k.clone();
    rs.iter()
        .map(|r| {
            let answer = r_answer(&r_rolled(limit, &k).state, r);
            k = r_write(limit, &k, r);
            answer
        })
        .collect()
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

    // ---- a log in several files ----

    /// Numbers that look random and are the same on every run.
    struct Dice(u64);
    impl Dice {
        fn roll(&mut self, n: u64) -> u64 {
            self.0 = self.0.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            (self.0 >> 33) % n
        }
    }

    /// Up to `len` records on up to 6 requests: mostly sensible ones, so that requests finish,
    /// with wrong people, second tries and requests nobody asked among them.
    fn some_recs(d: &mut Dice, len: u64) -> Vec<RRec> {
        let mut who: Vec<u64> = Vec::new();
        let mut out = Vec::new();
        for _ in 0..d.roll(len + 1) {
            if who.is_empty() || (who.len() < 6 && d.roll(10) < 3) {
                who.push(1 + d.roll(3));
                out.push(RRec::Ask { id: who.len() as u64 - 1, who: who[who.len() - 1], needs: [0, 0, 1, 1, 2][d.roll(5) as usize] });
                continue;
            }
            let id = d.roll(who.len() as u64 + 1); // now and then a request nobody asked
            let asked = who.get(id as usize).copied().unwrap_or(1);
            let own = if d.roll(8) == 0 { 1 + d.roll(4) } else { asked };
            out.push(match d.roll(9) {
                0 | 1 => RRec::Approve { id, a: 1 + d.roll(4) },
                2 => RRec::Deny { id, a: 1 + d.roll(4) },
                3 | 4 => RRec::Start { id, a: own },
                5 | 6 => RRec::Done { id, a: own },
                7 => RRec::Fail { id, a: own },
                _ => RRec::Ask { id, who: 1, needs: 0 },
            });
        }
        out
    }

    /// The records of a run that a keeper starting from `s` accepts, and the state they leave.
    fn accepted(s: &RState, rs: &[RRec]) -> (Vec<RRec>, RState) {
        let mut s = s.clone();
        let mut kept = Vec::new();
        for r in rs {
            if let Ok(t) = r_step(&s, r) {
                kept.push(*r);
                s = t;
            }
        }
        (kept, s)
    }

    /// A stamp for a file in the tests: any function of the file will do.
    fn stamp<F>(f: &RFile<u64, F>) -> u64 {
        let base = f.carry.as_ref().map_or(7, |(h, s, _)| h.wrapping_mul(31).wrapping_add(s.len() as u64));
        f.recs.iter().fold(base, |h, r| h.wrapping_mul(1_000_003).wrapping_add(r_id(r) * 6 + format!("{r:?}").len() as u64))
    }

    /// An accepted history cut into files at the places given, each carry the true one: the
    /// facts are those the files before give, by `step` from `init`.
    fn files_of<F: Clone>(history: &[RRec], cuts: &[usize], step: &impl Fn(&F, u64, &[RRec]) -> F, init: &F) -> Vec<RFile<u64, F>> {
        let mut files: Vec<RFile<u64, F>> = Vec::new();
        let mut s = RState::new();
        let mut from = 0;
        for &to in cuts.iter().chain([history.len()].iter()) {
            let before: Vec<Vec<RRec>> = files.iter().map(|f| f.recs.clone()).collect();
            let carry = files.last().map(|p| (stamp(p), r_forget(&s), r_facts(step, init.clone(), 1, &before)));
            s = r_replay(&s, &history[from..to]).expect("an accepted history");
            files.push(RFile { carry, recs: history[from..to].to_vec() });
            from = to;
        }
        files
    }

    /// Another kind of fact than the keys, for the theorems that hold of any `step`: for each
    /// asker how many of its requests are done and the number of the file of the last one, read
    /// from the records alone (a done names the asker, since the gate takes it from nobody else).
    type Done = BTreeMap<u64, (u64, u64)>;
    fn done_step(k: &Done, n: u64, recs: &[RRec]) -> Done {
        let mut k = k.clone();
        for r in recs {
            if let RRec::Done { a, .. } = r {
                let m = k.entry(*a).or_insert((0, 0));
                *m = (m.0 + 1, n);
            }
        }
        k
    }

    /// The laws below compare the model with itself, so the gate on numbers is pinned here: one
    /// run that reaches every refusal, in the order the gate asks its questions (`rOn`, `rStep`).
    #[test]
    fn the_gate_on_numbers_answers_each_record() {
        use RNo::*;
        let run = [
            (RRec::Ask { id: 0, who: 1, needs: 2 }, None),
            (RRec::Ask { id: 0, who: 1, needs: 0 }, Some(Known)),
            (RRec::Approve { id: 9, a: 2 }, Some(Unknown)),
            (RRec::Approve { id: 0, a: 1 }, Some(SelfApproval)),
            (RRec::Approve { id: 0, a: 2 }, None),
            (RRec::Approve { id: 0, a: 2 }, Some(Twice)),
            (RRec::Start { id: 0, a: 1 }, Some(NotAllowed)),
            (RRec::Approve { id: 0, a: 3 }, None),
            (RRec::Approve { id: 0, a: 4 }, Some(AlreadyDecided)),
            (RRec::Deny { id: 0, a: 4 }, Some(AlreadyDecided)),
            (RRec::Start { id: 0, a: 2 }, Some(WrongActor)),
            (RRec::Fail { id: 0, a: 1 }, Some(NotStarted)),
            (RRec::Start { id: 0, a: 1 }, None),
            (RRec::Start { id: 0, a: 1 }, Some(NotAllowed)),
            (RRec::Done { id: 0, a: 2 }, Some(WrongActor)),
            (RRec::Fail { id: 0, a: 2 }, Some(WrongActor)),
            (RRec::Fail { id: 0, a: 1 }, None),
            (RRec::Done { id: 0, a: 1 }, Some(NotAllowed)),
            (RRec::Ask { id: 1, who: 1, needs: 0 }, None),
            (RRec::Approve { id: 1, a: 2 }, Some(NoApprovalNeeded)),
            (RRec::Deny { id: 1, a: 2 }, Some(NoApprovalNeeded)),
            (RRec::Done { id: 1, a: 1 }, None),
            (RRec::Ask { id: 2, who: 1, needs: 1 }, None),
            (RRec::Deny { id: 2, a: 1 }, Some(SelfApproval)),
            (RRec::Deny { id: 2, a: 2 }, None),
            (RRec::Start { id: 2, a: 1 }, Some(NotAllowed)),
        ];
        let recs: Vec<RRec> = run.iter().map(|x| x.0).collect();
        let want: Vec<Option<RNo>> = run.iter().map(|x| x.1).collect();
        assert_eq!(r_calls(&RState::new(), &recs), want);
        for limit in 0..6 {
            assert_eq!(r_writes(limit, &RKeeper::default(), &recs), want); // keeper_roll_changes_no_answer
        }
        let (_, s) = accepted(&RState::new(), &recs);
        assert_eq!(s.values().map(|q| q.status).collect::<Vec<_>>(), vec![RStatus::Failed, RStatus::Done, RStatus::Denied]);
        assert_eq!(s[&0].approvals, vec![2, 3]);
    }

    #[test]
    fn what_a_carry_holds() {
        let open = RReq { who: 3, needs: 2, status: RStatus::Waiting, approvals: vec![1] };
        assert_eq!(r_forget_req(&open), open);
        for status in [RStatus::Denied, RStatus::Done, RStatus::Failed] {
            let ended = RReq { who: 3, needs: 2, status, approvals: vec![1, 2] };
            assert_eq!(r_forget_req(&ended), RReq { who: 0, needs: 2, status, approvals: vec![] });
        }
        let s = RState::from([(4, open.clone()), (9, RReq { who: 2, needs: 0, status: RStatus::Done, approvals: vec![] })]);
        let held = r_forget(&s);
        assert_eq!(held.keys().collect::<Vec<_>>(), vec![&4, &9]); // every key stays
        assert_eq!((held[&4].clone(), held[&9].who), (open, 0));
    }

    #[test]
    fn a_carry_reads_as_the_whole_history() {
        let mut d = Dice(20261207);
        let (mut refused, mut across) = (0, 0);
        for _ in 0..600 {
            let (old, s) = accepted(&RState::new(), &some_recs(&mut d, 30));
            let new = some_recs(&mut d, 30);
            let whole: Vec<RRec> = old.iter().chain(&new).copied().collect();
            // keeper_roll_carry_reads_as_the_whole_history
            let from_carry = r_seen(r_replay(&r_forget(&s), &new));
            assert_eq!(from_carry, r_seen(r_replay(&RState::new(), &whole)));
            refused += from_carry.is_err() as u32;
            // keeper_roll_starts_at_most_once
            let (new, _) = accepted(&r_forget(&s), &new);
            let both: Vec<RRec> = old.iter().chain(&new).copied().collect();
            for id in 0..8 {
                assert!(r_starts(id, &both) <= 1);
                across += (r_starts(id, &old) == 1 || r_starts(id, &new) == 1) as u32;
            }
        }
        assert!(refused > 100 && across > 100, "the cases reach refusals and starts: {refused} {across}");
    }

    #[test]
    fn files_check_exactly_when_the_history_is_true() {
        type Keys = Vec<(u64, u64)>;
        type Carry = Option<(u64, RState, Keys)>;
        let mut d = Dice(7122026);
        let mut seen = [0u32; 14];
        for _ in 0..400 {
            let (history, _) = accepted(&RState::new(), &some_recs(&mut d, 40));
            let mut cuts: Vec<usize> = (0..d.roll(4)).map(|_| d.roll(history.len() as u64 + 1) as usize).collect();
            cuts.sort();
            let files = files_of(&history, &cuts, &r_key_step, &Keys::new());
            let both = |fs: &[RFile<u64, Keys>]| {
                let (checks, truth) = (r_checks(stamp, r_key_step, Keys::new(), fs), r_true(stamp, r_key_step, Keys::new(), fs));
                assert_eq!(checks, truth); // keeper_roll_files_check_iff_the_history_is_true: the two readings never differ
                checks
            };
            // keeper_roll_files_check_iff_the_history_is_true, on files that are true
            assert!(both(&files));
            // keeper_roll_checked_files_are_one_accepted_history
            assert_eq!(r_whole(&files), history);
            assert!(r_replay(&RState::new(), &r_whole(&files)).is_ok());
            // and on files that are not: every forged carry is refused by both readings
            for at in 1..files.len() {
                let (head, held, facts) = files[at].carry.clone().expect("a carry");
                let ended = held.iter().find(|(_, q)| r_final(q.status)).map(|(&id, _)| id);
                let open = held.iter().find(|(_, q)| !r_final(q.status)).map(|(&id, _)| id);
                let mut forged: Vec<(usize, Carry)> = vec![(0, Some((head + 1, held.clone(), facts.clone()))), (1, None)];
                let mut more = held.clone();
                more.insert(99, RReq { who: 0, needs: 0, status: RStatus::Done, approvals: vec![] });
                forged.push((2, Some((head, more, facts.clone())))); // a finished key the old file does not imply
                if let Some(id) = ended {
                    let mut less = held.clone();
                    less.remove(&id);
                    forged.push((3, Some((head, less, facts.clone())))); // a finished key left out
                    let mut again = held.clone();
                    again.insert(id, RReq { status: RStatus::Allowed, ..held[&id].clone() });
                    forged.push((4, Some((head, again, facts.clone())))); // a finished request opened again
                }
                if let Some(id) = open {
                    let mut dropped = held.clone();
                    dropped.remove(&id);
                    forged.push((5, Some((head, dropped, facts.clone())))); // an open request dropped
                    let mut altered = held.clone();
                    altered.insert(id, RReq { who: held[&id].who + 1, ..held[&id].clone() });
                    forged.push((6, Some((head, altered, facts.clone())))); // an open request altered
                }
                // the facts (the second form): a fact the history does not give, one left out,
                // one with another file, the same facts in another order
                let mut named = facts.clone();
                named.push((99, at as u64));
                forged.push((8, Some((head, held.clone(), named)))); // a request named that never ended
                if !facts.is_empty() {
                    forged.push((9, Some((head, held.clone(), facts[1..].to_vec())))); // a finished request left out
                    let mut moved = facts.clone();
                    moved[0].1 += 1;
                    forged.push((10, Some((head, held.clone(), moved)))); // named with another file
                    let mut twice = facts.clone();
                    twice.push(facts[0]);
                    forged.push((11, Some((head, held.clone(), twice)))); // named twice
                }
                if facts.len() > 1 && facts[0] != facts[1] {
                    let mut turned = facts.clone();
                    turned.swap(0, 1);
                    forged.push((12, Some((head, held.clone(), turned)))); // in another order
                }
                for (kind, carry) in forged {
                    let mut bad = files.clone();
                    bad[at].carry = carry;
                    assert!(!both(&bad), "forged carry {kind} in file {at}");
                    seen[kind] += 1;
                }
            }
            // a record the gate refuses, and a first file with a carry
            let mut bad = files.clone();
            let last = bad.len() - 1;
            bad[last].recs.push(RRec::Start { id: 77, a: 1 });
            assert!(!both(&bad));
            let mut bad = files.clone();
            bad[0].carry = Some((0, RState::new(), Keys::new()));
            assert!(!both(&bad));
            seen[7] += 1;
            // The two theorems hold of any `step`: the same files with another kind of fact, the
            // requests done by each asker, and from another start than nothing.
            let init = Done::from([(9, (4, 0))]);
            let other = files_of(&history, &cuts, &done_step, &init);
            assert!(r_checks(stamp, done_step, init.clone(), &other) && r_true(stamp, done_step, init.clone(), &other));
            assert_eq!(r_whole(&other), history);
            for at in 1..other.len() {
                let mut bad = other.clone();
                let (_, _, facts) = bad[at].carry.as_mut().expect("a carry");
                facts.entry(1).or_insert((0, 0)).0 += 1; // one request done too many
                assert!(!r_checks(stamp, done_step, init.clone(), &bad) && !r_true(stamp, done_step, init.clone(), &bad));
                assert!(!r_checks(stamp, done_step, Done::new(), &other) && !r_true(stamp, done_step, Done::new(), &other)); // read from another start
                seen[13] += 1;
            }
        }
        assert!(!r_checks(stamp, r_key_step, Keys::new(), &[]) && !r_true(stamp, r_key_step, Keys::new(), &[])); // no file at all
        assert!(seen.iter().all(|&n| n > 50), "every kind of forged carry was tried: {seen:?}");
    }

    #[test]
    fn the_facts_of_the_files_are_read_file_by_file() {
        // rFacts: the first file has the number `n`, each file takes what the one before gave.
        let files = vec![vec![RRec::Done { id: 0, a: 1 }], vec![], vec![RRec::Fail { id: 2, a: 1 }, RRec::Start { id: 3, a: 1 }, RRec::Deny { id: 1, a: 2 }]];
        assert_eq!(r_facts(&r_key_step, vec![], 1, &files), vec![(0, 1), (2, 3), (1, 3)]);
        assert_eq!(r_facts(&r_key_step, vec![(7, 2)], 5, &files), vec![(7, 2), (0, 5), (2, 7), (1, 7)]);
        assert_eq!(r_facts(&r_key_step, vec![(7, 2)], 5, &[]), vec![(7, 2)]);
        // rAsks, rEnds: one record of each kind
        let kinds = [RRec::Ask { id: 4, who: 1, needs: 0 }, RRec::Approve { id: 4, a: 2 }, RRec::Deny { id: 4, a: 2 }, RRec::Start { id: 4, a: 1 }, RRec::Done { id: 4, a: 1 }, RRec::Fail { id: 4, a: 1 }];
        assert_eq!(kinds.iter().map(r_asks).collect::<Vec<_>>(), vec![Some(4), None, None, None, None, None]);
        assert_eq!(kinds.iter().map(r_ends).collect::<Vec<_>>(), vec![None, None, Some(4), None, Some(4), Some(4)]);
    }

    #[test]
    fn the_carry_names_the_finished_requests_and_the_file_each_ended_in() {
        let mut d = Dice(71220262);
        let (mut named, mut later, mut open) = (0, 0, 0);
        for _ in 0..600 {
            let (history, s) = accepted(&RState::new(), &some_recs(&mut d, 40));
            let mut cuts: Vec<usize> = (0..d.roll(5)).map(|_| d.roll(history.len() as u64 + 1) as usize).collect();
            cuts.sort();
            let mut files: Vec<Vec<RRec>> = Vec::new();
            let mut from = 0;
            for &to in cuts.iter().chain([history.len()].iter()) {
                files.push(history[from..to].to_vec());
                from = to;
            }
            let facts = r_facts(&r_key_step, vec![], 1, &files);
            // keeper_roll_carry_names_the_finished_requests: named exactly when it stands
            // finished at the end of the whole history, replayed from nothing as one log
            for id in 0..10 {
                let finished = s.get(&id).is_some_and(|q| r_final(q.status));
                assert_eq!(facts.iter().any(|f| f.0 == id), finished, "request {id}");
                open += (s.contains_key(&id) && !finished) as u32;
            }
            // keeper_roll_carry_names_the_file_it_ended_in: a record of the file named ends it
            for &(id, n) in &facts {
                assert!(n >= 1);
                let file = files.get(n as usize - 1).expect("a file of the log");
                assert!(file.iter().filter_map(r_ends).any(|j| j == id), "request {id} in file {n}");
                named += 1;
                later += (n > 1) as u32;
            }
            // and no request is named twice: a finished request is ended by one record
            assert!(facts.iter().enumerate().all(|(i, f)| facts[..i].iter().all(|g| g.0 != f.0)));
        }
        assert!(named > 500 && later > 200 && open > 200, "the cases reach finished requests in later files, and open ones: {named} {later} {open}");
    }

    #[test]
    fn rolling_changes_no_answer() {
        let mut d = Dice(1207);
        let (mut rolls, mut refusals) = (0, 0);
        for _ in 0..600 {
            let rs = some_recs(&mut d, 40);
            for limit in [0, 1, 2, 3, 5, 7] {
                // keeper_roll_changes_no_answer, from an empty log
                assert_eq!(r_writes(limit, &RKeeper::default(), &rs), r_calls(&RState::new(), &rs));
                let mut k = RKeeper::default();
                for r in &rs {
                    let next = r_write(limit, &k, r);
                    if r_answer(&r_rolled(limit, &k).state, r).is_some() {
                        assert_eq!(next, k); // keeper_roll_refused_call_changes_no_file
                        refusals += 1;
                    }
                    if limit >= 2 {
                        assert!(next.count <= limit); // keeper_roll_file_stays_within_the_limit
                    } else if limit == 0 {
                        assert_eq!(next.older, 0); // a limit of 0 never rolls
                    }
                    rolls += next.older - k.older;
                    k = next;
                }
            }
            // keeper_roll_changes_no_answer, from any keeper whose state a carry would hold alike
            let (_, s) = accepted(&RState::new(), &some_recs(&mut d, 30));
            let k = RKeeper { count: d.roll(9), older: d.roll(3), state: r_forget(&s) };
            let limit = d.roll(6);
            assert_eq!(r_writes(limit, &k, &rs), r_calls(&s, &rs));
        }
        assert!(rolls > 1000 && refusals > 1000, "the cases roll and are refused: {rolls} {refusals}");
        // keeper_roll_file_stays_within_the_limit: a call on a full file leaves the carry and its record
        let full = RKeeper { count: 3, older: 0, state: RState::new() };
        let next = r_write(3, &full, &RRec::Ask { id: 0, who: 1, needs: 0 });
        assert_eq!((next.count, next.older), (2, 1));
    }

    #[test]
    fn the_finished_keys_are_needed() {
        // keeper_roll_needs_the_finished_keys
        let s = RState::from([(0, RReq { who: 0, needs: 0, status: RStatus::Done, approvals: vec![] })]);
        let r = RRec::Start { id: 0, a: 0 };
        assert_eq!(r_answer(&s, &r), Some(RNo::NotAllowed));
        assert_eq!(r_answer(&RState::new(), &r), Some(RNo::Unknown));
    }
}
