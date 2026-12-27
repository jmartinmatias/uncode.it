# 096 · kept-machine

Level 5 (Organisms) · family: Audit trail · introduced 2026-11-25

## What it is

A state machine that is where it was after a restart. Every accepted event is recorded in a keeper log, with the state and the context it led to. Nothing else holds the machine's state: a new process that opens the same log finds the machine where the last one left it.

## Interface

```
kept_machine(path, rules, who, name, initial, states, context?, rule, secret?)   → KeptMachine      secret: the asker's signing key; every event is then filed as a signed request (gate SPEC, "Signed requests", 13 Dec 2026). A text that is not a key is refused at making
  states: as the state-machine brick's
  rule:   a rule that needs no approval; each accepted event is recorded under it

m.state()                          → the state, read from the log
m.context()                        → the context, read from the log
m.can(event, payload?)             → boolean
m.send(event, payload?, key?, at?) → Ok(new state) or Err(reason)
m.events()                         → list of { id, n, event, payload, key, when, state, context }
```

## Built from

Imports, in the TypeScript code: [hash](090-hash.md) (level 0), [chain](091-chain.md) (level 1), [signature](092-signature.md) (level 1), [result](049-result.md) (level 2), [gate](094-gate.md) (level 3), [state-machine](061-state-machine.md) (level 3), [keeper](095-keeper.md) (level 4).

## Used by

No other brick imports it.

## Rules proved

18 theorems in `proofs/lean/Uncode/Level5.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `kept_last_record_is_where_the_machine_is`: The last record is where the machine is: reading the log gives exactly the state and context that running the events gives, and the start when nothing was recorded.
- `kept_refused_event_records_nothing`: A refused event records nothing.
- `kept_at_most_one_record_per_event`: At most one record per event sent.
- `kept_stopped_and_resumed_is_the_same_log`: Stopping anywhere and resuming gives the same log as not stopping: the records of two runs of events, the second begun where the first ended, are the records of the two runs joined.
- `kept_key_twice_is_once`: Asking twice with the same key records it once: the toolbox's rule, which the kept machine's keys rely on.
- `kept_roll_walk_back_finds_the_last_record`: Walking back through the files finds the last record of the whole log.
- `kept_roll_step_is_the_step_on_the_whole_log`: A step of the machine on a log in several files is the step on the whole log in one file: the same event is accepted or refused, and leads to the same state and context.
- `kept_roll_walk_stops_at_the_first_record`: The walk reads no further back than the first file that holds a record of the machine.
- `kept_roll_key_in_an_older_file_is_once`: An event recorded under a key in any file, however old, is not recorded again.
- `kept_roll_carry_finds_the_last_record`: Read through the carry record, the machine is where the last record of the whole log says: `older` are the older files, the carry record holds what they give, and `newest` is the file after it.
- `kept_roll_carry_step_is_the_step_on_the_whole_log`: So a step on a log in several files, read through the carry record, is the step on the whole log in one file.
- `kept_roll_carry_read_is_the_walk_back`: The reading is the walk back of the first form, without the walk.
- `kept_roll_carry_reads_one_older_file`: It reads at most one older file: the one the carry record names.
- `kept_roll_carry_counts_the_steps`: The number of the next step is read from the carry record and the newest file: the steps the carry record counts and those of the newest file are the steps of the whole log.
- `kept_roll_carry_knows_the_keys`: An event under a key: the keys the carry record holds are the keys of every older file, so a key is known from the carry record and the newest file exactly when it is in the whole log, and an event recorded under it in any file is not recorded again.
- `kept_roll_walk_back_gathers_what_the_carry_held`: What the walk gathers is what a carry record of the second form held: that of the newest record of the second form (`c`, after the files `old`), and then what each later file gave alone.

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

11 rows in `BUGS.md`: 7 failed the spec as it stood, 0 were choices where the spec was silent, 3 were missing parts, 1 were wrong statements in the spec. Rows 408, 678, 680, 682, 685, 687, 727, 730, 851 to 852, 855.

## Limits and open points

**What it does not do**

- **The context must be plain data,** and all of it is written to the log after every accepted
  event. Keep it small: a step counter, not a transcript.
- **Effects that act on the outside world do not belong in the table.** A guard, an action, an
  entry or an exit should only read and change the context. If the process dies after an effect
  acted and before the event was recorded, the event is not in the log and will be sent again.
  Things that must happen at most once go through the keeper's `act`, or the toolbox.
- **Three log entries per event.** A long-running machine makes a long log; see the keeper's
  note on long logs, and "A log in several files" below (Python, TypeScript and Go read one).

## Spec

`specs/level-5/kept-machine/SPEC.md`, `specs/level-5/kept-machine/SCENARIOS.md`
