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
kept_machine(path, rules, who, name, initial, states, context?, rule, secret?)   → KeptMachine      secret: the asker's signing key; every event is then filed as a signed request (gate SPEC, "Signed requests", 13 Dec 2026). A text that is not a key is refused at making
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
  note on long logs, and "A log in several files" below (Python, TypeScript and Go read one).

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
| Python | the brick (`uncode.kept_machine`); it reads a log in several files (7 Dec 2026), and so do TypeScript and Go |
| TypeScript | the brick (`level-5/kept-machine/index`): `keptMachine(path, rules, who, name, config, rule)`. The log is the same file, and the same events at the same times give the same head as in Python (`fixture-head.txt`). It reads a log in several files (7 Dec 2026, see "TypeScript" under "A log in several files") |
| Go | the brick (`level-5/kept-machine`). States and events are text and the context is a map; inside a guard or action a number is always a float64, because the context is copied through JSON whenever the machine is read. Go's state machine gives guards and actions the context only: a payload is recorded but they do not see it. `Send` gives the state, whether it was accepted, why not, and a separate error for what is wrong with the call or the log. The same events, sent without a payload, give the same head as in Python (`fixture-head-plain.txt`). It reads a log in several files (7 Dec 2026): "In Go" below |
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

## A log in several files (7 Dec 2026, Python, TypeScript and Go)
A keeper's log may go on in a new file once it holds a set number of records
(`specs/level-4/keeper/SPEC.md`, "A log in several files"). Until 7 Dec 2026 the kept machine
read the whole history from the one file and refused a rolled log: a step of a machine is a
finished request, and the carry record a new file starts with holds of a finished request only
its id, its rule and how it ended, so the newest file alone does not say where a machine is.
The Python kept machine now reads a log in several files, and so do the TypeScript and the Go
kept machines ("TypeScript" and "In Go" below).

### What the kept machine reads from the history, and where it now comes from
| What is read | Who reads it | Where it comes from on a rolled log |
|---|---|---|
| the last step of the machine: the state and the context it led to | `state`, `context`, `can`, `only_in`, `send` | the last step done in the newest file; when there is none, the last one that the newest carry record naming a step of the machine names, going back from the newest file (`specs/level-4/keeper/SPEC.md`, "The third form"; one of the second form says it in `machines` for every file before it), read from the one older file it ended in. That file never changes, so each process reads it once, checks every seal of it, and keeps the step by the file's last stamp and the id. A machine no carry record names never moved |
| how many steps the machine made (the number `n` of the next) | `send` | the steps the carry records name, counted going back (one of the second form gives the count of all before it), plus the steps done in the newest file |
| whether an event was recorded under a key, and which | `send` with a key, `send_outcome` | the newest file; and for each request the carry records name under the asker and the key, the one older file it ended in. A request of that key that is a tool call, or a step of another machine of the same asker, is read and passed over |
| every step | `events()` | every file, each time |
| the time of the last record, the last stamp | every accepted event | the carry record (the keeper's business) |

So the first look and the first step of a new process read whole only the newest file and at most two
older files, whatever the length of the history: the file of the machine's last step, and for
a key used before the file of that key. Since 26 Dec 2026 a step also reads the start and the last lines of
every older file, to count the steps and look for the key in their carry records, and a look those back
to the last step. Past a carry record of the second form, which names a file by its number alone, each file from
there down to the one needed is read whole, once in a process (27 Dec 2026): see "The third form" in the
keeper's spec. Counted (the files read whole; for the third form) in the tests from a cold start on a log of 20
files and more than 110 records, with a limit of 6, each in at most 4 reads of at most 8
records: a look, a step with a new key and a refused event read the newest file and the file of
the last step; a look at a machine that never moved read the newest file alone; an event sent
again under a key of the first file read those two and the first file. Until the afternoon of
7 Dec 2026 the first step read every older file.

### What one call reads (7 Dec 2026, evening)
`send` is one locked operation and reads the newest file once; `state`, `context` and `can`
look once; an older file is read at most once in a call (`specs/level-4/keeper/SPEC.md`,
"What one call reads"). Two reads too many were found by counting at every position in a
file and taken out (`test_kept_machine_reads.py`): a `send` that met a full file read that
file a second time, at the name of the log, for the last step of the machine (it now takes
the file the keeper has just read and checked under the same lock, and still compares its
last stamp); and a `send` under a key read one older file twice when the last step and the
step under the key were two requests in it. The time of a step was not changed by this: it is
the gate's, which checks the log six times for the three records of a step (measured in the
keeper's spec).

### What stays the same
- Every answer: on a rolled log each event is accepted or refused, and leaves the state, the
  context and the list of steps, as on the same history in one file. A refused event writes
  nothing and rolls nothing. An event recorded under a key in an older file is not sent again.
- A step is three records written together, so all three are in one file. A file may then
  hold two records more than its limit.
- A log in one file is read and written as before. No test from before the morning's change
  had its expectation changed. The afternoon's change replaced one test of the morning, about
  how far back a new process reads.
- **A missing older file stops every step** since 26 Dec 2026: the walk back cannot go past it. So does one
  whose first record is not the one the file after it names, and one whose records are used and have not
  their seals ("the file was changed"); before, one word changed in the file of the last step was believed
  (`BUGS.md`, row 851).
- A carry record that names as the last step a request the file it names does not hold as a
  step of this machine stops the machine: "keeper: <log>.<n> does not hold the step <id> the
  carry record names as the last of a machine". A log rolled over in the first form of the
  carry record is refused by the keeper, by name.

### Kills
A real kill (SIGKILL) at each of the 7 moments of the roll-over a step makes: up to the rename
of the new file the step is not in the log and the machine is where it was; from it on the
step is in the log whole. Either way the next process sends the step again under its key and
it is in the log once. Also 8 kills from outside at moments nobody chose, on a log that rolls
at every step: every step counted once, and the log checks out after each.

### What it does not do yet
- **A key used by several requests of one asker reads one older file for each** that ended in
  another file: the carry record files a key under the asker, not under the machine, so the
  tool calls and the other machines of the asker that used the same key are read too.
- **A step asked for in one file and done in a later one** cannot be written by this brick. A
  log where the keeper was used by hand to write one is read all the same; the last step is
  then the last one done in the order the gate gives the requests of a file (those carried open
  first), and when two such steps share a key, which of them is "the first" may differ from a
  log in one file.
- **The older files are trusted**, as the keeper's writers trust them, once they start and end at the stamps
  the file after them names and have their seals ("The older files are trusted by a writer" in the keeper's spec).
  A step does not check the whole log, as the keeper's `act` does before it runs anything. Until 27 Dec 2026 the last
  step was believed from a file written anew, every seal of it, when a carry record of the second form named the
  file: the machine went on from a state it never was in (`BUGS.md`, row 855).
- **A step takes longer as the log grows,** by the start of each older file: 0.17 s in Python on a log of
  20 000 calls in 61 files, 0.4 s on one of 60 000 in 182 files (26 Dec 2026; 0.7 s on the first with the
  second form of the carry record).

### Rules proved (7 Dec 2026)
Proved in Lean on a model (`kept_roll_*` in `proofs/lean/Uncode/Level5.lean`); the code is
tested against these rules, not proved. The model: each file is the list of the states the
machine reached in it; no carry record, no keeper, no disk, no memory of files read.
- **Walking back through the files finds the last record of the whole log**
  (`kept_roll_walk_back_finds_the_last_record`), so **a step on a log in several files is the
  step on the whole log** (`kept_roll_step_is_the_step_on_the_whole_log`).
- **The walk reads no further back than the first file that holds a record of the machine**
  (`kept_roll_walk_stops_at_the_first_record`).
- **An event recorded under a key in any file is not recorded again**
  (`kept_roll_key_in_an_older_file_is_once`).
- (afternoon) The model gained the carry of each file: where the machine's last record is
  (the number of a file, or nothing) and how many records there are, computed from the carry
  before and the file. **Reading through the carry finds the last record of the whole log**
  (`kept_roll_carry_finds_the_last_record`), so **a step read through the carry is the step on
  the whole log** (`kept_roll_carry_step_is_the_step_on_the_whole_log`); it is what the walk
  back finds (`kept_roll_carry_read_is_the_walk_back`) and **it reads the newest file and at
  most one older file** (`kept_roll_carry_reads_one_older_file`). **The carry counts the steps
  of the whole log** (`kept_roll_carry_counts_the_steps`), and **an event recorded under a key
  is found through the keys the carry holds** (`kept_roll_carry_knows_the_keys`). No statement
  of the morning changed.
- (26 Dec 2026) **Walking back through carry records of the third form gathers what one of the second form
  held**, the last step and the count of steps (`kept_roll_walk_back_gathers_what_the_carry_held`), so the
  three results before hold of it too.

`scripts/machine_diff.py` runs a third as many event lists again on a log that rolls over after
2 to 6 records, with another writer's records between the events and every third event sent
twice under a key: 133 cases in the test suite, 851 events, 507 roll-overs, every answer and
every count of steps the one the Lean definition gives. Five faults were planted one at a time in the Python kept machine and taken out again (the comparison run with 30 rolled cases): the machine looked for in the newest file alone (18 tests failed, 24 of 30 cases disagreed); a key looked for in the newest file alone (10 tests, 10 cases); the number of a step counted from the newest file alone (13 tests; the comparison does not read the number and did not see it); the file being rolled over not read while the roll-over is under way (19 tests; the comparison stopped with an error); what was read of an older file kept under the name of the log and not under its stamp (the walk back then goes round for ever: the tests and the comparison did not end and were stopped by hand, which is a failure but not a clean one).

(afternoon) At the end of each rolled case the comparison now also reads the carry record (since 26 Dec 2026: walks back through them): the steps it counts for the machine, with those done in the newest file, must be the steps the definition accepted; its last step must be done in the file it names, with no step in a file after that one but the newest; and a kept machine loaded afresh must stand in the same state with the same context. Four faults were planted in the reading through the carry record and taken out again (the comparison run with 10 rolled cases): the last step looked for in the newest file alone (a test failed, 8 of 10 cases disagreed); a key looked for in the newest file alone (a test failed, 3 of 10 cases); the number of a step counted from the newest file alone (14 tests; the comparison does not read the number and did not see it); a key of a tool call or of another machine taken for this machine's (1 test; the comparison has one machine and no tool call and did not see it).

### In Go (7 Dec 2026)
The Go kept machine (`implementations/go/level-5/kept-machine`, `rolled.go`) reads a log in
several files as the Python one does, from the same carry record: `Send` calls the keeper's
`UpdateWith` with the rules; the last step, the number of the next step and a key are read as the
table above says; `Events` reads every file; the file at the name of the log is read as the file
before while a roll-over is under way. Its tests are those of `test_kept_machine_rollover.py`
in Go (`rollover_test.go`), with these differences:
- **No kill at a chosen moment of a roll-over**: the Go keeper keeps its calls to the system out
  of reach of another package (its own tests kill at each moment). Instead: 8 kills from outside
  at moments nobody chose, on a log that rolls at every step, and what a kill half way leaves,
  made by hand (the full file still at the name of the log, with `<log>.<n>` as a second name of
  it, or as an earlier length of it).
- **Which files a look or a step reads is shown by moving the others away**, as well as counted.
- One test more: **a failed step is not a step of the machine.** A request with the machine's
  data that failed is not its last step, is not counted in the number of the next step and
  leaves its key free, in the file it failed in and after a roll-over, as on a log in one file.
- A test of both languages on one log, with tool calls beside the steps: `scripts/rolled_cross_go`
  (the toolbox's spec, "In Go").

`scripts/machine_diff.py` runs the rolled cases for Go too (compared, as everywhere,
with the definition started after Go's entry step): 133 cases in the test suite, 851 events, 430
roll-overs, every answer and every count of steps the one the Lean definition gives, every log
checking out and every carry record counting the steps and naming the last. Seven faults were
planted one at a time in the Go kept machine and taken out again (the comparison run with 10
rolled cases); the tests caught all seven: the last step looked for in the newest file alone
(11 tests failed; 7 of 10 cases disagreed); a key looked for in the newest file alone (7 tests;
5 of 10 cases); the number of a step counted from the newest file alone (6 tests; the comparison
does not read the number and did not see it); a failed step counted as a step of the machine
(1 test, the one above; the comparison has no failed step); a key of a tool call or of another
machine taken for this machine's (1 test; the comparison has one machine and no tool call); the
file being rolled over not read while the roll-over is under way (7 tests; the comparison
stopped with an error); every step read from the newest file alone (8 tests; 7 of 10 cases).

### TypeScript (7 Dec 2026, later)
The TypeScript kept machine reads and writes a log in several files as the Python kept machine
does: the list under "What a port needs" below, each point. `forget()` drops what
the process keeps of the older files (for tests and for the comparison). What it keeps is kept
by the last stamp of the file and the id of the request, in Python and Go too. Until 26 Dec 2026 it was the
id alone: two logs that begin alike have the same first ids, and in one process the second machine was given
the context of the first (`BUGS.md`, row 852).
- The tests of `test_kept_machine_rollover.py` are in
  `implementations/typescript/level-5/kept-machine/rollover.cases.ts`, run from
  `kept-machine.test.ts`: 25 tests. The steps killed are child processes killed by a signal, at
  seven moments of a roll-over and from outside. On the kept machine as it was, 22 of the 24
  written first failed ("goes on from an older file").
- One test is not in Python: a carry record that names, as the last step of the machine, a done
  step of another machine of the same owner in the same file stops the machine ("does not hold
  the step ..."). It was added when a planted fault went through (below).
- `scripts/machine_diff.py` runs the TypeScript kept machine on the same rolled cases
  (`scripts/machine_diff_ts.ts`, given the limits): 133 cases, 851 events, 507 roll-overs,
  every answer and every count of steps the one the Lean definition gives, every log checking
  out and every carry record holding the machine.
- Six faults were planted one at a time and taken out again (the comparison run with 66 rolled
  cases): the steps of the carry record not counted in the number of a step (14 tests failed;
  the comparison does not read the number and did not see it); the keys of the carry record not
  read (10 tests, 11 of 66 cases disagreed); a key of a tool call or of another machine taken
  for this machine's (1 test; the comparison has one machine and no tool call); the file at the
  name of the log not read while a roll-over is under way (17 tests; the comparison stopped
  with an error); the last step of the newest file not taken before the one the carry record
  names (14 tests, 39 cases). The sixth went through the tests and the comparison: the last
  step the carry record names not checked to be a step of this machine. The test above was
  added and catches it now.

### What a port needs
Python, TypeScript and Go have this now (7 Dec 2026). For another language, once its keeper writes and reads the carry record and walks back
through them ("The third form" in the keeper's spec): `send` calls the keeper's update with the rules; the last step is the last one done
in the newest file, or else the last one the walk back finds, read from the file
it ended in (an error when that file does not hold it as a done step of this
machine); the number of the next step is the count the walk back gives plus the steps done in
the newest file; a key is looked for in the files the walk back finds it in, taking
the first that is a step of this machine, then in the newest file;
what was read of an older file kept by its last stamp and the id, after every seal of the file was checked; `events` over every file; the file at
the name of the log read as the file before while a roll-over is under way; then the tests of
`test_kept_machine_rollover.py` in their style and the rolled cases of `machine_diff.py`.
The models in Rust and lunna keep the log as a list in memory: they need `kmWalk` over a list
of lists if the rolled cases are to be compared for them.

## Measured (25 Nov 2026)
The agent harness (`examples/agent-harness/`) was rewritten first on the toolbox and then on this
brick as well. The part of the harness that talks to the bricks went from 121 lines of code to 88
with the toolbox, and to 77 with both: 36% less. Its own state file, and the care about which of
two files is the truth, are gone.

## Why It Exists
The second outside user's hardest problem was not a tool call. It was keeping a workflow's state
machine next to a log: two files that cannot be written together, so one had to be the truth and
the other rebuilt. Here there is one file.
