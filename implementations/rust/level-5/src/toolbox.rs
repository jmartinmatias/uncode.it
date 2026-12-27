//! toolbox: an agent's tools, reachable only through the gate (specs/level-5/toolbox/SPEC.md).
//! Proofs: the `toolbox` section of `proofs/lean/Uncode/Level5.lean`. This is not the toolbox:
//! it is the model its rules are proved on, which is the keeper's own. A key is a number, the
//! log is the list of keys asked so far, and one call is one keeper `act` with tries.

use uncode_level4::keeper::{ingest, step_try, State, Try};

/// Ask with a key: the keys in the log afterwards. A key already there adds nothing.
pub fn ask(log: Vec<u64>, key: u64) -> Vec<u64> {
    ingest(log, &[key])
}

/// Call a request any number of times: its state and how often its tool was attempted.
pub fn calls(start: (State, u32), calls: &[Try]) -> (State, u32) {
    calls.iter().fold(start, step_try)
}

/// A request has ended: it is done or failed, and nothing will run under it again.
pub fn ended(s: State) -> bool {
    matches!(s, State::Done | State::Failed)
}

/// Calling a repeatable tool again with its key: the requests filed under the key, oldest first.
/// If the newest was left started it is closed as failed and one new request is filed, allowed.
pub fn again(mut requests: Vec<State>) -> Vec<State> {
    if requests.last() == Some(&State::Started) {
        *requests.last_mut().unwrap() = State::Failed;
        requests.push(State::Allowed);
    }
    requests
}

/// The process dies while the newest request runs: it is left started.
pub fn death(mut requests: Vec<State>) -> Vec<State> {
    if requests.last() == Some(&State::Allowed) {
        *requests.last_mut().unwrap() = State::Started;
    }
    requests
}

/// Every request of the key but the newest has ended.
pub fn one_open(requests: &[State]) -> bool {
    requests.iter().rev().skip(1).all(|&s| ended(s))
}

/// Run a request of a tool that may be used only now and then: when its answer is no, the
/// keeper's act is never called. Asking is not changed.
pub fn run_if(now: bool, at: (State, u32), call: &Try) -> (State, u32) {
    if now { step_try(at, call) } else { at }
}

/// Where one request of a key stands, as the toolbox's history shows it: the keeper's states, and
/// `Denied` for a request a person refused.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status {
    Waiting,
    Allowed,
    Denied,
    Started,
    Done,
    Failed,
}

impl From<State> for Status {
    fn from(s: State) -> Status {
        match s {
            State::Waiting => Status::Waiting,
            State::Allowed => Status::Allowed,
            State::Started => Status::Started,
            State::Done => Status::Done,
            State::Failed => Status::Failed,
        }
    }
}

/// A tool: whether it may be asked again under its key, and whether its rule needs an approval.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Tool {
    pub rep: bool,
    pub gated: bool,
}

/// What can happen to one key: a call (whether the tool's `only_if` says yes now, the tool's tries
/// and how each would go, whether the process dies while it runs), a person approving, denying or
/// resolving the newest request, or asking once more after a failure.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Ev {
    Call { now: bool, limit: i64, outs: Vec<bool>, dies: bool },
    Approve,
    Deny,
    Resolve { ok: bool },
    Retry,
}

/// A new request: waiting for an approval, or allowed at once.
pub fn fresh(t: Tool) -> Status {
    if t.gated { Status::Waiting } else { Status::Allowed }
}

fn set_last(mut rs: Vec<Status>, s: Status) -> Vec<Status> {
    rs.pop();
    rs.push(s);
    rs
}

/// Run the newest request if it is allowed and the tool may be used now: the keeper's act with tries.
fn run_newest(now: bool, call: &Try, rs: Vec<Status>, n: u32) -> (Vec<Status>, u32) {
    if rs.last() == Some(&Status::Allowed) && now {
        let (state, n) = run_if(now, (State::Allowed, n), call);
        (set_last(rs, state.into()), n)
    } else {
        (rs, n)
    }
}

/// One whole call or answer on one key, as the code does it (Lean `tStep`): the requests filed
/// under the key, oldest first, and how often the tool was attempted. A call asks (a request is
/// filed only if the key has none), asks again if the tool is repeatable and the newest was left
/// started (writing nothing when the tool may not be used now), then runs the newest if allowed.
pub fn step(t: Tool, (rs, n): (Vec<Status>, u32), e: &Ev) -> (Vec<Status>, u32) {
    let newest = rs.last().copied();
    match e {
        Ev::Call { now, limit, outs, dies } => {
            let call = Try::Act { limit: *limit, outs: outs.clone(), dies: *dies };
            let rs = if rs.is_empty() { vec![fresh(t)] } else { rs };
            if t.rep && rs.last() == Some(&Status::Started) {
                if *now {
                    let mut again = set_last(rs, Status::Failed);
                    again.push(fresh(t));
                    run_newest(*now, &call, again, n)
                } else {
                    (rs, n)
                }
            } else {
                run_newest(*now, &call, rs, n)
            }
        }
        Ev::Approve if newest == Some(Status::Waiting) => (set_last(rs, Status::Allowed), n),
        Ev::Deny if newest == Some(Status::Waiting) || (t.gated && newest == Some(Status::Allowed)) => (set_last(rs, Status::Denied), n),
        Ev::Resolve { ok } if newest == Some(Status::Started) => (set_last(rs, if *ok { Status::Done } else { Status::Failed }), n),
        Ev::Retry if t.rep && newest == Some(Status::Failed) => {
            let mut rs = rs;
            rs.push(fresh(t));
            (rs, n)
        }
        _ => (rs, n),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use uncode_level3::worker::{Event, Worker};

    #[test]
    fn one_request_per_key() {
        for code in 0..4u64.pow(5) {
            let keys: Vec<u64> = (0..5).map(|i| code / 4u64.pow(i) % 4).collect();
            let log = keys.iter().fold(vec![], |l, &k| ask(l, k));
            // toolbox_keys_are_never_asked_twice
            assert!(log.iter().enumerate().all(|(i, k)| !log[..i].contains(k)));
            for &k in &keys {
                assert_eq!(ask(log.clone(), k), log); // toolbox_ask_twice_is_once
            }
            let more = ask(log.clone(), 9); // toolbox_ask_files_the_key
            assert!(more.contains(&9) && more[..log.len()] == log[..]);
        }
    }

    #[test]
    fn a_call_runs_only_when_allowed_and_within_its_tries() {
        let states = [State::Waiting, State::Allowed, State::Started, State::Done, State::Failed];
        for limit in 0..=3i64 {
            for code in 0..2u32.pow(3) {
                let outs: Vec<bool> = (0..3).map(|i| code >> i & 1 == 1).collect();
                for dies in [false, true] {
                    let call = Try::Act { limit, outs: outs.clone(), dies };
                    for start in states {
                        let (state, runs) = calls((start, 0), &[call.clone(), call.clone(), call.clone()]);
                        // toolbox_call_repeated_stays_within_the_tries
                        assert!(runs <= limit.max(1) as u32);
                        if start != State::Allowed {
                            assert_eq!((state, runs), (start, 0)); // toolbox_not_allowed_never_runs
                        }
                    }
                    // toolbox_only_a_death_leaves_it_started
                    assert_eq!(calls((State::Allowed, 0), &[call]).0 == State::Started, dies);
                }
            }
        }
    }

    #[test]
    fn a_repeatable_call_is_asked_again_only_after_a_death() {
        let states = [State::Waiting, State::Allowed, State::Started, State::Done, State::Failed];
        // every list of up to four requests whose older ones have ended
        for len in 0..=4usize {
            for code in 0..5usize.pow(len as u32) {
                let rs: Vec<State> = (0..len).map(|i| states[code / 5usize.pow(i as u32) % 5]).collect();
                if !one_open(&rs) {
                    continue;
                }
                let after = again(rs.clone());
                if rs.last() == Some(&State::Started) {
                    // toolbox_again_closes_the_old_and_files_one
                    assert_eq!(after.len(), rs.len() + 1);
                    assert_eq!(after[rs.len() - 1..], [State::Failed, State::Allowed]);
                    assert_eq!(after[..rs.len() - 1], rs[..rs.len() - 1]);
                } else {
                    assert_eq!(after, rs); // toolbox_again_only_after_a_death
                }
                assert!(one_open(&after)); // toolbox_again_keeps_one_open
                assert!(one_open(&death(rs.clone()))); // toolbox_death_keeps_one_open
                for (i, s) in rs.iter().enumerate() {
                    if *s == State::Done {
                        assert_eq!(after[i], State::Done); // toolbox_again_keeps_what_was_done
                    }
                }
                // toolbox_again_after_any_number_of_deaths: deaths and calls in every order of six steps
                for steps in 0..2u32.pow(6) {
                    let end = (0..6).fold(rs.clone(), |r, i| if steps >> i & 1 == 1 { death(r) } else { again(r) });
                    assert!(one_open(&end));
                }
            }
        }
    }

    #[test]
    fn a_tool_refused_now_runs_nothing_and_changes_no_request() {
        let states = [State::Waiting, State::Allowed, State::Started, State::Done, State::Failed];
        for dies in [false, true] {
            let call = Try::Act { limit: 3, outs: vec![false, true, true], dies };
            for start in states {
                assert_eq!(run_if(false, (start, 1), &call), (start, 1)); // toolbox_refused_now_changes_nothing
                assert_eq!(run_if(true, (start, 0), &call), step_try((start, 0), &call)); // toolbox_allowed_now_changes_nothing
            }
            // toolbox_refused_now_runs_nothing: still allowed, tries unused, however often it is called
            assert_eq!((0..5).fold((State::Allowed, 2), |s, _| run_if(false, s, &call)), (State::Allowed, 2));
        }
    }

    #[test]
    fn a_whole_call_keeps_one_request_open_and_tries_nothing_while_refused_or_waiting() {
        let call = |now, limit, dies| Ev::Call { now, limit, outs: vec![false, true], dies };
        let kinds = [
            call(true, 2, false),
            call(true, 1, false),
            call(true, 2, true),
            call(false, 2, false),
            Ev::Approve,
            Ev::Deny,
            Ev::Resolve { ok: true },
            Ev::Resolve { ok: false },
            Ev::Retry,
        ];
        for (rep, gated) in [(false, false), (false, true), (true, false), (true, true)] {
            let t = Tool { rep, gated };
            for code in 0..9usize.pow(5) {
                let mut s = (vec![], 0u32);
                for i in 0..5 {
                    let e = &kinds[code / 9usize.pow(i) % 9];
                    let before = s.clone();
                    s = step(t, s, e);
                    // toolbox_call_keeps_one_open: every request but the newest is closed as failed
                    assert!(s.0[..s.0.len().saturating_sub(1)].iter().all(|x| *x == Status::Failed));
                    // toolbox_call_one_request_per_key
                    assert!(rep || s.0.len() <= 1);
                    match e {
                        // toolbox_call_refused_now_tries_nothing, toolbox_call_waiting_tries_nothing
                        Ev::Call { now, .. } => {
                            if !now || before.0.last() == Some(&Status::Waiting) {
                                assert_eq!(s.1, before.1);
                            }
                        }
                        // toolbox_retry_only_after_a_failure
                        Ev::Retry => {
                            let mut want = before.clone();
                            if rep && before.0.last() == Some(&Status::Failed) {
                                want.0.push(fresh(t));
                            }
                            assert_eq!(s, want);
                        }
                        _ => assert_eq!(s.1, before.1),
                    }
                }
            }
        }
        // a no takes a yes back until the call runs, and says nothing about a tool that needs none (27 Dec 2026)
        let t = Tool { rep: false, gated: true };
        let yes = step(t, step(t, (vec![], 0), &call(true, 2, false)), &Ev::Approve);
        assert_eq!(step(t, step(t, yes.clone(), &Ev::Deny), &call(true, 2, false)), (vec![Status::Denied], 0));
        assert_eq!(step(t, step(t, yes, &call(true, 2, false)), &Ev::Deny), (vec![Status::Done], 2));
        let t = Tool { rep: false, gated: false };
        assert_eq!(step(t, (vec![Status::Allowed], 0), &Ev::Deny), (vec![Status::Allowed], 0));
        // a call left started by a death is closed and asked again, and the new request runs
        let t = Tool { rep: true, gated: false };
        let died = step(t, (vec![], 0), &call(true, 2, true));
        assert_eq!(died, (vec![Status::Started], 2));
        assert_eq!(step(t, died.clone(), &call(false, 2, false)), died);
        assert_eq!(step(t, died, &call(true, 2, false)), (vec![Status::Failed, Status::Done], 4));
    }

    #[test]
    fn never_more_than_the_limit_at_once() {
        // toolbox_never_more_than_the_limit_at_once: the worker's rule, for every short run of events
        let kinds = [Event::Start, Event::Submit(0u8), Event::Begin, Event::Finish(true), Event::Stop];
        for limit in 0..=2usize {
            for code in 0..5u32.pow(6) {
                let events = (0..6).map(|i| kinds[(code / 5u32.pow(i) % 5) as usize].clone());
                assert!(Worker::new().run(limit, events).active <= limit);
            }
        }
    }
}
