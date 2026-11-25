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
