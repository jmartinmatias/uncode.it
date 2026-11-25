//! kept-machine: a state machine that is where it was after a restart
//! (specs/level-5/kept-machine/SPEC.md).
//! Proofs: the `kept-machine` section of `proofs/lean/Uncode/Level5.lean`. This is the model its
//! rules are proved on: the log is the list of machines reached by the accepted events, and
//! where the machine is, is the last of them. The machine itself is the level 3 one.

use std::hash::Hash;
use uncode_level3::state_machine::{Machine, Table};

/// The records a run of events leaves: one per accepted event, the machine reached.
pub fn log<S: Clone + Eq + Hash, E: Clone + Eq + Hash, C: Clone>(table: &Table<S, E, C>, start: &Machine<S, C>, events: &[E]) -> Vec<Machine<S, C>> {
    let mut at = start.clone();
    let mut out = Vec::new();
    for event in events {
        if let Ok(next) = table.send(&at, event) {
            at = next.clone();
            out.push(next);
        }
    }
    out
}

/// Where the machine is, read from the log: the last record, or the start when there is none.
pub fn read<S: Clone, C: Clone>(log: &[Machine<S, C>], start: &Machine<S, C>) -> Machine<S, C> {
    log.last().unwrap_or(start).clone()
}

#[cfg(test)]
mod tests {
    use super::*;

    const EVENTS: [&str; 4] = ["PROPOSE", "FAIL", "NEXT", "nope"];

    /// planning --PROPOSE--> acting; acting --FAIL--> acting while fewer than 2 fails; acting --NEXT--> planning.
    fn table() -> Table<&'static str, &'static str, (u32, u32)> {
        Table::new(vec!["planning", "acting"])
            .arrow("planning", "PROPOSE", "acting")
            .arrow_with("acting", "FAIL", "acting", |c: &(u32, u32)| c.1 < 2, |c| (c.0, c.1 + 1))
            .arrow_with("acting", "NEXT", "planning", |_| true, |c| (c.0 + 1, c.1))
    }

    fn start() -> Machine<&'static str, (u32, u32)> {
        Machine { state: "planning", context: (0, 0) }
    }

    #[test]
    fn rules_over_every_short_run() {
        let t = table();
        for len in 0..=6u32 {
            for code in 0..4u32.pow(len) {
                let events: Vec<&str> = (0..len).map(|i| EVENTS[(code / 4u32.pow(i) % 4) as usize]).collect();
                let records = log(&t, &start(), &events);
                // kept_last_record_is_where_the_machine_is
                assert_eq!(read(&records, &start()), t.run(start(), &events).0);
                // kept_at_most_one_record_per_event
                assert!(records.len() <= events.len());
                for split in 0..=events.len() {
                    // kept_stopped_and_resumed_is_the_same_log: a restart reads the last record and goes on
                    let first = log(&t, &start(), &events[..split]);
                    let resumed = read(&first, &start());
                    let second = log(&t, &resumed, &events[split..]);
                    assert_eq!([first, second].concat(), records);
                }
                // kept_refused_event_records_nothing
                let at = read(&records, &start());
                for e in EVENTS {
                    if t.send(&at, &e).is_err() {
                        assert!(log(&t, &at, &[e]).is_empty());
                    }
                }
            }
        }
    }

    #[test]
    fn scenarios() {
        let t = table();
        let records = log(&t, &start(), &["PROPOSE", "FAIL", "nope", "NEXT"]);
        assert_eq!(records.len(), 3);
        assert_eq!(read(&records, &start()), Machine { state: "planning", context: (1, 1) });
        assert_eq!(read(&log(&t, &start(), &["NEXT", "nope"]), &start()), start());
    }
}
