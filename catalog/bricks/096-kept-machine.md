# 096 · kept-machine

Level 5 (Organisms) · family: Audit trail · introduced 2026-11-25

## What it is

A state machine that is where it was after a restart. Every accepted event is recorded in a keeper log, with the state and the context it led to. Nothing else holds the machine's state: a new process that opens the same log finds the machine where the last one left it.

## Interface

```
kept_machine(path, rules, who, name, initial, states, context?, rule)   → KeptMachine
  states: as the state-machine brick's
  rule:   a rule that needs no approval; each accepted event is recorded under it

m.state()                          → the state, read from the log
m.context()                        → the context, read from the log
m.can(event, payload?)             → boolean
m.send(event, payload?, key?, at?) → Ok(new state) or Err(reason)
m.events()                         → list of { id, n, event, payload, key, when, state, context }
```

## Built from

Imports, in the TypeScript code: [hash](090-hash.md) (level 0), [chain](091-chain.md) (level 1), [result](049-result.md) (level 2), [gate](094-gate.md) (level 3), [state-machine](061-state-machine.md) (level 3), [keeper](095-keeper.md) (level 4).

## Used by

No other brick imports it.

## Rules proved

5 theorems in `proofs/lean/Uncode/Level5.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `kept_last_record_is_where_the_machine_is`: The last record is where the machine is: reading the log gives exactly the state and context that running the events gives, and the start when nothing was recorded.
- `kept_refused_event_records_nothing`: A refused event records nothing.
- `kept_at_most_one_record_per_event`: At most one record per event sent.
- `kept_stopped_and_resumed_is_the_same_log`: Stopping anywhere and resuming gives the same log as not stopping: the records of two runs of events, the second begun where the first ended, are the records of the two runs joined.
- `kept_key_twice_is_once`: An event sent again with its key is recorded once: the keys recorded are the toolbox's.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-5/kept-machine` |
| Python | `implementations/python/level-5/kept-machine` |
| Go | `implementations/go/level-5/kept-machine` |
| Rust | `implementations/rust/level-5/src/kept_machine.rs` |
| lunna | `implementations/lunna/level-5/kept_machine.lunna` |
| Reasoning pattern | `implementations/reasoning/level-5/kept-machine` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/machine_diff.py`, 400 cases.

## Faults found

1 rows in `BUGS.md`: 1 failed the spec as it stood, 0 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 408.

## Limits and open points

**What it does not do**

- **The context must be plain data,** and all of it is written to the log after every accepted
  event. Keep it small: a step counter, not a transcript.
- **Effects that act on the outside world do not belong in the table.** A guard, an action, an
  entry or an exit should only read and change the context. If the process dies after an effect
  acted and before the event was recorded, the event is not in the log and will be sent again.
  Things that must happen at most once go through the keeper's `act`, or the toolbox.
- **Three log entries per event.** A long-running machine makes a long log; see the keeper's
  note on long logs.

## Spec

`specs/level-5/kept-machine/SPEC.md`, `specs/level-5/kept-machine/SCENARIOS.md`
