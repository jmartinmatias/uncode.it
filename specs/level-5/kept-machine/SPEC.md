# SPEC: kept-machine

## Purpose
A state machine that is where it was after a restart. Every accepted event is recorded in a
keeper log, with the state and the context it led to. Nothing else holds the machine's state: a
new process that opens the same log finds the machine where the last one left it.

## Composed From
- `keeper` (level 4) — the log in a file, one writer at a time
- `state-machine` (level 3) — the table of arrows, guards and actions

## Interface (pseudocode)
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

## Behavior
- **An accepted event is on disk before `send` returns.** It is one request of the gate, started
  and done in the same write, whose result is the state and the context reached.
- **A refused event writes nothing.** No arrow, a guard that says no, an effect that fails: the
  log is as it was and `send` gives the reason.
- **The log is the only memory.** `state`, `context` and `can` read the last recorded event, or
  the start if there is none. Two processes that open the same log see the same machine, and
  take turns writing through the keeper's lock.
- **One event per key.** With a key, an event already recorded under that key is not sent again:
  `send` gives Ok with the state the machine is in and writes nothing. So a program that reports
  the outcome of a tool call to its workflow can report it again after a restart without counting
  it twice. A key used for a different event is refused.
- A log holds any number of machines, told apart by owner and name, beside tool calls and
  anything else the gate records. The log's audit covers them all.
- The table can change between runs. The machine resumes at the recorded state; a recorded state
  the table no longer has is refused with a reason.
- Refused with a reason: a rule the rules do not have, a rule that waits for a person, a table
  the state-machine brick refuses, an empty name or key, a payload or context that is not plain
  data, and whatever the keeper refuses.

## What it does not do
- **The context must be plain data,** and all of it is written to the log after every accepted
  event. Keep it small: a step counter, not a transcript.
- **Effects that act on the outside world do not belong in the table.** A guard, an action, an
  entry or an exit should only read and change the context. If the process dies after an effect
  acted and before the event was recorded, the event is not in the log and will be sent again.
  Things that must happen at most once go through the keeper's `act`, or the toolbox.
- **Three log entries per event.** A long-running machine makes a long log; see the keeper's
  note on long logs.

## Binding a tool to a stage (25 Nov 2026)
`only_in(states...)` gives a function that says yes while the machine is in one of those states and otherwise gives the reason ("'release' is in 'preparing', not in 'publishing'"). It is what the toolbox's `only_if` asks, so a tool is bound to a stage of the workflow with `"only_if": machine.only_in("publishing")`. The state is read from the log each time, so the binding holds across restarts and for every process on the log. In TypeScript `onlyIn`, in Go `OnlyIn`. No rule of this brick is proved for it; the toolbox's rules say what a refused tool does.

## A tool's outcome moves the workflow (25 Nov 2026)
`send_outcome(story, events, payload?, at?)` sends the event that matches how a tool call stands. `story` is a call's story from the toolbox (anything with an id and a status); `events` maps a status to an event, for example `{"done": "PUBLISHED", "failed": "FAILED", "denied": "DENIED"}`. A status with no event sends nothing. The event is keyed by the call and its status, so the same outcome is sent once however often this is called: a program that died between the tool and the event calls the tool again after the restart (the toolbox gives the finished story and runs nothing), calls `send_outcome` again, and the workflow moves exactly once. Otherwise it is `send`: a refused event writes nothing and can be sent later.

No new rule is proved for it. It rests on two that are: the toolbox's "a call repeated runs its tool once" and this brick's "an event sent again with its key is recorded once". Tests in the three languages cover the death between the two. In TypeScript `sendOutcome(story, events, payload?, at?)`; in Go `SendOutcome(id, status, events, payload, at...)`.

**Measured on the third outside user's release bot** (a copy): the code that ties tools to workflow steps went from 44 lines to 30, 32% less, and the two hand-made keys per step ("one for the tool, one for the event, and the tool first") are gone: the pairing the newcomer said nothing enforced is now the brick's. Their kill test on the rewritten bot: 40 releases, 61 kills, nothing published or announced twice, and all four deaths placed exactly between a tool and its event recovered by themselves.

## The Python names
```python
from uncode import keeper
from uncode.kept_machine import kept_machine, KeptMachineError
keeper.open_log(path)                           # the log must be there first; the machine does not create it
m = kept_machine(path, rules, who, name, initial, states, context=None, rule="free")
m.state()   m.context()   m.can(event, payload=None) -> bool   m.events() -> list
m.only_in(*states) -> function   # for a toolbox tool's only_if: binds the tool to these stages
m.send_outcome(story, events, payload=None, at=None)   # None when the status has no event; else as send
m.send(event, payload=None, key=None, at=None)  # Ok(state) when accepted, Err(why) when the machine refuses the event
```
A refused event is an `Err` (falsy) and writes nothing. What is wrong with the call itself raises `KeptMachineError`: a rule that waits for a person, a key already used for a different event, a log that cannot be read.

## Where it exists
| Language | |
|---|---|
| Python | the brick (`uncode.kept_machine`) |
| TypeScript | the brick (`level-5/kept-machine/index`): `keptMachine(path, rules, who, name, config, rule)`. The log is the same file, and the same events at the same times give the same head as in Python (`fixture-head.txt`) |
| Go | the brick (`level-5/kept-machine`). States and events are text and the context is a map; inside a guard or action a number is always a float64, because the context is copied through JSON whenever the machine is read. Go's state machine gives guards and actions the context only: a payload is recorded but they do not see it. `Send` gives the state, whether it was accepted, why not, and a separate error for what is wrong with the call or the log. The same events, sent without a payload, give the same head as in Python (`fixture-head-plain.txt`) |
| Rust | the model the rules are proved on (`level-5/src/kept_machine.rs`), as lunna; not the brick, which reads and writes a file |
| lunna | the model the rules are proved on |

## Rules proved (25 Nov 2026)
Proved in Lean (`kept_*` in `proofs/lean/Uncode/Level5.lean`) on a model built on the
state-machine's own: the log is the list of states reached by the accepted events. The code is
tested against these rules, not proved.
- **The last record is where the machine is:** reading the log gives exactly the state and
  context that running the events gives.
- **A refused event records nothing.**
- **At most one record per event sent.**
- **Stopping anywhere and resuming gives the same log** as not stopping.
- **An event sent again with its key is recorded once.**

## The code against the definition itself (29 Nov 2026)
`scripts/machine_diff.py` (see the state machine's spec) also runs the kept machine in Python,
TypeScript and Go on a real log file, made again from the file before every event, as after a
restart. On 400 random event lists every event leaves the same state and context as the Lean
definition, and the log holds exactly one record per accepted event, as `kmLog` says. A planted
fault, a refused event still written to the log, first got through: state and context were right,
and the count of records was not compared yet. Now it is, and the fault is caught (381 of 400
cases disagreed).

## Measured (25 Nov 2026)
The agent harness (`examples/agent-harness/`) was rewritten first on the toolbox and then on this
brick as well. The part of the harness that talks to the bricks went from 121 lines of code to 88
with the toolbox, and to 77 with both: 36% less. Its own state file, and the care about which of
two files is the truth, are gone.

## Why It Exists
The second outside user's hardest problem was not a tool call. It was keeping a workflow's state
machine next to a log: two files that cannot be written together, so one had to be the truth and
the other rebuilt. Here there is one file.
