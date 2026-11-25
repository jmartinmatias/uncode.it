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
