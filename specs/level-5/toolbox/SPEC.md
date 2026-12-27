# SPEC: toolbox

## Purpose
An agent's tools, reachable only through the gate. A toolbox holds a set of tools for one asker on
one keeper log. Every use of a tool is a request in that log, and the tool runs only inside the
keeper's `act`: only when the gate allows it, and at most once. On top of the keeper (level 4) it
adds the things two outside users each had to write by hand.

## Composed From (Level 4)
- `keeper` — the log in a file, the lock, at most once, several tries; through it the gate (level 3)

## Interface (pseudocode)
```
toolbox(path, rules, who, tools, secret?)   → Toolbox      secret: the asker's signing key; every request the toolbox files is then signed (gate SPEC, "Signed requests", 13 Dec 2026). A text that is not a key is refused at making
  tools: { name: { fn, rule, attempts?, wait?, repeatable?, only_if? } }      fn takes the args of a call and gives a result, or fails

box.ask(tool, args?, key?, at?)             → request id     one request per key
box.run(id, at?)                            → { ok, result } or { ok, reason }     refused unless allowed
box.call(tool, args?, key?, at?)            → story          ask, then run if allowed now
box.run_allowed(limit = 2, at?)             → list of stories
box.history()                               → list of stories, oldest first
box.retry(key, at?)                         → story          after a real failure of a repeatable tool: one new request under the key
box.story(key or id)                        → story          one call, by its key (the newest request with it) or its id; asks and runs nothing
box.stuck()                                 → the stories left started
history(path, rules, who?)                  → list of stories    for a reader who does not hold the tools
timeline(path, rules)                       → list of items      tool calls and kept machines' moves, in the order written

story: { id, who, key, tool, rule, args, status, asked_at, approved_by, denied_by, started_at, ended_at,
         result, reason, resolved_by }
status: as the gate's: waiting, allowed, denied, started, done, failed
```

## Behavior
- **One request per key.** `ask` with a key the asker already used gives the request that is
  already in the log and writes nothing. So a program that is stopped and started again can ask
  for the same step again without asking twice. Two askers may use the same key. A key used for a
  different tool or different args is refused. Without a key every `ask` is a new request.
- **A tool runs only through `act`.** `run` and `call` hand the tool's function to the keeper's
  `act` and never call it otherwise. So a tool whose rule needs an approval does not run before
  it is approved, a denied call never runs, and no call runs twice.
- **`call` is safe to repeat.** It asks, and runs the tool only if the request is allowed now.
  A call that is done, failed, denied, waiting or left started is not run; `call` gives its story.
  After an approval, the next `call` with the same key runs it. When the approval had an end and it
  is over, the call waits again; when a person has taken it back with a no, it is denied (27 Dec 2026).
- **A repeatable tool gets past a death by itself** (25 Nov 2026). `repeatable` is the tool
  author's promise that the tool may safely run more than once for one call, even at the same
  moment: reading, checking, sending something the receiver takes only once. When `call` with a
  key finds its request left started, and the tool is repeatable, it closes that request as
  failed ("left started with no outcome; the tool is repeatable, so the call was asked again")
  and files one new request under the same key, in one write; that one then goes through the
  gate like any other. So a tool under an approval rule needs a new approval. Without a key,
  or without `repeatable`, nothing changes: a call left started waits for a person.
  A process never asks again a call it is itself running. Two processes of the same asker using
  the same key at the same moment can: the one still running then finds its request closed
  when it reports. That is what `repeatable` allows; do not declare it for a tool that must run once.
- **A tool can be bound to a moment** (25 Nov 2026). `only_if` is a function of nothing that the
  toolbox asks before it runs the tool: yes, or no with a reason. On a no, `call` and `run` are
  refused with that reason and nothing is started: the request stays allowed, and an approval it
  holds is not used up. `run_allowed` skips it. Asking is not bound: a request may be filed, and
  approved, before the tool's moment, which is how an approval is collected one stage early; and
  `call` with the key of a call that is waiting, denied or ended gives its story whatever
  `only_if` says, which is what a restart needs.
  The kept-machine brick gives the common case: `machine.only_in("publishing")` is such a
  function, so a tool is bound to a stage of a workflow in one line.
  `only_if` must only read. The answer and the start are two steps: if the workflow moves between
  them, the tool still runs once. A tool that must never run without someone's word needs a rule.
  The first version also refused the asking; trying it on the third outside user's bot showed
  that wrong the same day: their bot asks for `publish` one stage before it may run.
- **Tries belong to the tool.** `attempts` and `wait` are handed to the keeper's `act`; they are
  the tool author's promise that a failed attempt leaves the outside world as it was.
- **`run_allowed`** runs every allowed request of this toolbox, in the order they were asked,
  at most `limit` at a time, and gives their stories.
- **`history`** tells the whole story of each call from the log: who approved, who denied, when
  it started and ended, the result or the reason, and who resolved it if a person had to.
- **`stuck`** lists the calls left started by a process that died while the tool ran. They are
  not run again. A person finds out what happened and calls the keeper's `resolve`.
- A toolbox sees only its own calls: requests by its asker that name one of its tools. The plain function `history` reads every tool call in the log, or one asker's, without needing the tools: for a report or a reviewer.
- Refused with a reason: a tool without a function, a tool whose rule the rules do not have, an
  unknown tool, an empty key, args that are not plain data, a request that is not this
  toolbox's, and whatever the keeper and the gate refuse.

## What it does not do
- **It does not keep a workflow.** Which step comes next is the caller's. The kept-machine brick
  keeps a workflow's state machine in the same log (see `examples/agent-harness/`).
- **It cannot stop code that holds a tool's function from calling it directly.** It never does
  so itself. Give the functions to the toolbox and to nothing else. To keep them from the agent
  altogether, run the toolbox in the broker (`broker/README.md`, 25 Dec 2026).
- **The whole result goes into the log.** A tool that returns a large value makes every later
  write slower; return a summary or a fingerprint.
- **At most once, not exactly once**, as in the keeper: a death in the middle needs a person.
- **On a log in several files, the first call of a process under a key reads one older file for each finished request of that key, and every call under a key reads the start of the older files** (since 26 Dec 2026; Python, TypeScript and Go): see "A log in several files". (Until 7 Dec 2026 this line said "reads every older file once": that was the morning's way of reading, replaced the same afternoon.)

## The Python names
```python
from uncode import keeper
from uncode.toolbox import toolbox, history, timeline, ToolboxError
keeper.open_log(path)                           # the log must be there first; the toolbox does not create it
box = toolbox(path, rules, who, {name: {"fn": f, "rule": "free", "attempts": 3, "wait_ms": 100}})
box.ask(tool, args=None, key=None, at=None) -> id      box.run(id, at=None) -> story
box.call(tool, args=None, key=None, at=None) -> story  box.run_allowed(limit=2, at=None) -> [story]
box.retry(key, at=None) -> story   box.story(key_or_id) -> story   box.history() -> [story]     box.stuck() -> [story]    history(path, rules, who=None) -> [story]
```
`timeline(path, rules)` (added 29 Nov 2026) gives everything in the log in the order it was written, tool calls and the moves of kept machines on one list: each item has `when`, `who`, `kind` and `id` (the request it is about), and by kind `asked` (tool, key, rule), `approved`, `denied`, `checked` (passed), `started`, `done` (result), `failed` (reason), `resolved` (done or failed: a person's word on a call left started), `moved` (machine, event, state) or `request` (what, rule: anything else, a slip taken in, say). Python, TypeScript (`timeline`) and Go (`Timeline`) give the same items for the same log (`fixture-timeline-log.json`, `fixture-timeline.json`). The second, third and fourth outside users each wrote this by hand.
A story's fields: `id`, `who`, `key` (text or None), `tool`, `rule`, `args`, `status`, `asked_at`, `approved_by` (a list: a rule may need several approvers), `denied_by` (one name or None: one denial is final), `started_at`, `ended_at`, `result`, `reason` (text or None), `resolved_by` (one name or None). Times are text like `2026-11-29T10:00:00Z`.
`stuck()` lists the calls left started by a process that is no longer running. A call that a live process on this machine is running right now is busy, not stuck, and is not listed (`keeper.running`); one started on another machine cannot be told and is listed. Until 29 Nov 2026 every started call was listed, and two programs on one log raised false alarms about each other's calls.
The note names a process, not a thread: a thread that ends while running a call, inside a process that goes on (a Node.js worker that calls `process.exit`, say), leaves a note that says busy until that process ends. Python threads cannot be ended that way; a Go goroutine that ends removes its note.
`only_if` is asked with no arguments: it cannot see which call it is asked about. A kept machine's `only_in` therefore binds a tool to one machine, so a program with one workflow per ticket uses one toolbox per ticket, and runs them at once itself (`run_allowed` only runs one toolbox's calls). Noted 29 Nov 2026 after the fourth outside user.
The tool options are exactly `fn`, `rule`, `attempts`, `wait_ms` (milliseconds; the `wait` of the interface above), `repeatable` (True or left out) and `only_if` (a function of nothing: None or True for yes, a text or False for no); any other is refused. `fn` takes the args of the call. Everything refused raises `ToolboxError` with a sentence; a failure of the keeper underneath arrives as a `ToolboxError` too. The workflow events of a kept-machine are in the same log but not in `history()`: read those with `machine.events()` or `keeper.requests`.

## Where it exists
| Language | |
|---|---|
| Python | the brick (`uncode.toolbox`); it reads a log in several files (7 Dec 2026), and so do TypeScript and Go |
| TypeScript | the brick (`level-5/toolbox/index`); `repeatable: true` and `onlyIf` on a tool. `run`, `call` and `runAllowed` give promises, since a tool may; the log is the same file, and the same steps at the same times give the same head as in Python (`fixture-head.txt`). It reads a log in several files (7 Dec 2026, see "TypeScript" under "A log in several files") |
| Go | the brick (`level-5/toolbox`): `New`, `Ask`, `Run`, `Call`, `RunAllowed`, `History`, `StoryOf`, `Stuck`; `Tool{Repeatable: true, OnlyIf: func() string}` ("" is yes). An empty key means no key. The same steps give the same head as in Python and TypeScript. It reads a log in several files (7 Dec 2026): "In Go" below |
| lunna | the model the rules are proved on |
| Rust | the model the rules are proved on (`level-5/src/toolbox.rs`), as lunna; not the brick, which reads and writes a file |

## Rules proved (25 Nov 2026)
Proved in Lean (`toolbox_*` in `proofs/lean/Uncode/Level5.lean`) on small models, mostly taken
from the rules of the keeper and the worker below it. The code is tested against these rules,
not proved.
- **Asking twice with one key is one request:** the log is as it was and the request is the same.
- **No key is in the log twice,** however often and in whatever order calls are asked.
- **A call repeated runs its tool no more often than the tool's tries allow,** and after a call
  has ended, calling again runs nothing.
- **A call that is not allowed runs nothing:** waiting and denied calls never run, however often
  they are called.
- **Only a death leaves a call started.**
- **Only a call left started is asked again** (a repeatable tool, added 25 Nov 2026): a newest
  request that is waiting, allowed, done or failed is left exactly as it is.
- **Asking again closes the one left started and files exactly one new request.**
- **At most one request of a key can still run, and it is the newest,** through any number of
  deaths and calls in any order.
- **What was done stays done:** asking again never changes a request that is done.
- **A tool refused now changes no request and runs nothing** (`only_if`, added 25 Nov 2026):
  an allowed request stays allowed with its tries unused, however often it is called.
- **When the answer is yes, nothing is different** from a tool with no `only_if`.
- **Asking once more (`retry`, added 29 Nov 2026) happens only after a real failure of a repeatable
  tool,** adds exactly one request under the key, which goes through the gate like any new one,
  and tries nothing by itself; at most one request of a key is still open after it, the newest.
  Until then a failed call was final for its key even for a repeatable tool, and a workflow waiting
  on it stayed where it was for ever (the fourth outside user's ticket in "notifying").
  `scripts/toolbox_diff.py` includes it: two faults planted in it were caught (16 of 300 cases each).
- Not in the model: that a process does not ask again what it is running itself, and what two
  processes do at the same moment. Tests cover the first in the three languages.
- **`run_allowed` never has more than the limit running at once.**

## A whole call, proved and checked against the code (29 Nov 2026)
The rules above take the toolbox apart. `tStep` in `proofs/lean/Uncode/Level5.lean` puts one whole
`call` together the way the code runs it: ask (a request is filed only if the key has none), ask
again if the tool is repeatable and the newest was left started (refused when `only_if` says no),
then run the newest if it is allowed and `only_if` says yes; and a person approving, denying or
resolving the newest request. Proved about it:
- **At most one request of a key is ever open, and it is the newest:** every older one is closed
  as failed, however calls, approvals, denials, deaths and resolves fall.
- **A tool that is not repeatable has at most one request per key.**
- **A call refused for its moment tries nothing,** and **a tool whose newest request waits for an
  approval tries nothing.**
- **A tool under an approval rule is attempted only on an approval** (25 Dec 2026,
  `toolbox_call_attempts_need_approvals`): however calls, approvals, denials, deaths, resolves and
  retries fall, the attempts under a key are at most the tries times the approvals. So with no
  approval there is none (`toolbox_call_without_an_approval_never_runs`), and a repeatable tool
  asked again after a death needs a new approval before it runs again.
- **A tool that is not repeatable runs once for a key** (25 Dec 2026,
  `toolbox_call_never_runs_a_key_twice`): in whatever order those same things fall, the attempts
  under the key are at most the tries of one call. With one try, that is at most once.

`scripts/toolbox_diff.py` runs that very definition, through Lean's interpreter
(`proofs/lean/diff/ToolboxDiff.lean`), beside the toolbox in Python, TypeScript and Go, each on a
real log file with a new toolbox for every event, as after a restart. Every event must leave the
key's requests with the same statuses, oldest first, and make the same number of attempts. In the
test suite: 300 cases, about 1,300 events, all three languages agree on every one. A death is a
real one in each language: Python, the tool raises KeyboardInterrupt; TypeScript, the call runs in
a child process that the tool ends with `process.exit` (a worker thread until 29 Nov 2026: see `stuck()` above); Go, in a goroutine that the tool ends with
`runtime.Goexit`. Four faults planted in the Python toolbox were caught: asking again a tool that
is not repeatable (13 of 300 cases disagreed), `only_if` ignored at the run (42), the old request
left open when asking again (10), asking again when `only_if` says no (3, the weakest). Not part
of it: several keys or tools at once, `run_allowed`, two processes at the same moment, signatures.

## A log in several files (7 Dec 2026, Python, TypeScript and Go)
A keeper's log may go on in a new file once it holds a set number of records
(`specs/level-4/keeper/SPEC.md`, "A log in several files"). Until 7 Dec 2026 the toolbox read the
whole history from the one file and refused a rolled log, because the newest file alone would
have misled it: its carry record holds of a finished request only the id, the rule and how it
ended, not the key it was asked under, so a finished call of the same key would have been asked
and run a second time. The Python toolbox now reads a log in several files, and so do the
TypeScript and the Go toolbox ("TypeScript" and "In Go" below).

### What the toolbox reads from the history, and where it now comes from
| What is read | Who reads it | Where it comes from on a rolled log |
|---|---|---|
| the requests an asker made with a key: their ids | `ask`, `call`, `retry`, `story(key)`: every call that has a key | the newest file and the carry records from it back: each names, with their keys, the requests that ended in the file before it (`specs/level-4/keeper/SPEC.md`, "The third form"); the newest one's `open` holds the open ones in full, and the newest file's own records the ones asked in it. In a log with carry records of the second form the walk ends at the newest of those, whose `keys` name every finished one with the file it ended in. Until the afternoon of 7 Dec 2026 every older file was read once by each process |
| of a request of the key that ended in an older file: the tool and the args it was asked with | `ask`, `call`, `retry`, to refuse a key used for another tool or other args, and to ask again | the one older file the carry record names for it, read once by each process, every seal of it checked, and kept by the id of the request; when the request was asked in a file before that one, the files back to it |
| where a request stands | `call`, `retry`, asking again | the newest file: an open request is carried in full. Of a finished one the carry record that names it says how it ended |
| this toolbox's requests that are waiting, allowed or started | `run_allowed`, `stuck`, `run` | the newest file alone: every open request is in it, in full |
| of one call: who approved, when it was asked, its args | the story `call` gives back | the request record, or the carried request |
| of one call: who denied it, when it started and ended, the result, the reason, who resolved it | the story `call` gives back, `story`, `stuck` | the file it ended in, which the carry record names under its key, and the files before that one back to its start (or to its request or its denial when it never started), and no others: one file unless the call stood open across a roll-over. A call that is waiting or allowed needs the newest file only. `story` by an id, with no key, goes back from the newest file |
| every call, every record | `history()`, `history(path, rules)`, `timeline`, `story` by the start of an id | every file, each time: these are readers of the whole history |
| the time of the last record, the last stamp | every write | the carry record (the keeper's business) |

So the first call of a new process reads whole only the newest file and at most the one older file its
key's call ended in, whatever the length of the history. Since 26 Dec 2026 it also reads the start and the
last lines of the older files, to look for the key in their carry records: of all of them for a new key.
Past a carry record of the second form, which names a file by its number alone, each file from there down to
that one is read whole, once in a process (27 Dec 2026): see "The third form" in the keeper's spec.
Counted (the files read whole) in the tests from a cold start
on a log of 20 files and more than 110 records, with a limit of 6: a call whose key finished in
the first file, and one whose key finished in the ninth, each read the newest file and that one
file, in at most 8 reads of at most 7 records; a call with a new key read the newest file alone
(and, when its own writes rolled the log over, the file it had just filled).

That is what a call needs to know its answer. Since 25 Dec 2026 a call that then runs its tool also
has the keeper check the whole log first, every file once (`specs/level-4/keeper/SPEC.md`, "Before
anything runs"): when it does not check out the call fails, the tool does not run and nothing is
written. A call that only gives an answer the log already holds reads what is said above and no more.

A key with several finished requests (a repeatable tool asked again, a retry) costs one older
file for each of them that ended in another file: the toolbox reads what each was asked with.

### What one call reads (7 Dec 2026, evening)
Within one call the newest file is read from disk and checked once for each locked operation
of the call, and once more only when the call has nothing in hand; an older file is read at
most once (`specs/level-4/keeper/SPEC.md`, "What one call reads", has the rule, the table and
the measurements). So: a call with a new key that asks, starts and ends reads the newest file
3 times (6 before); a call with a key whose call has ended reads it once, and the older file
it ended in once (3 and 2 before); `run_allowed` of n requests reads it 2n + 2 times (4n + 1).
Each run of a tool on a log in several files reads every file once more, first, to check it; an older
file the process has checked before is only compared (`specs/level-4/keeper/SPEC.md`, "An older file is
checked once").
The gate checks the newest file 7 times for a call that asks, starts and ends (12 before; 9 until the gate stopped checking twice for a start and an outcome),
once for each file read for a call that has ended. Counted in `test_toolbox_reads.py`, at every position in a
file and across roll-overs.

A call keeps what it has read in a value of its own (`_Seen`), handed down from step to step
and gone when the call returns; nothing is cached between calls. **A choice: between its
locked operations a call goes on from the file as its own last locked operation saw or left
it.** It is dropped when a locked operation fails, when a run is refused, and before a tool or
an `only_if` runs. `run_allowed` looks once for what is allowed and runs each request as that
look found it; whether it is still allowed is asked under the lock by the keeper's `act`, as
before, and the stories are told from one read after everything has run. An `only_if` may so be
asked for a request another process has just taken; the run is then refused under the lock, as
before, and the story is read afresh.

### What stays the same
- Every answer. A call, an approval, a denial, a resolve, a retry and asking again give on a
  rolled log what they give on the same history in one file: the same statuses, the same
  stories but for the ids (the stamps differ, since a rolled log holds carry records), the same
  refusals with the same words.
- **A call finished before a roll-over is not run again after it**, in the same process or in a
  new one; a call left started before a roll-over is still left for a person, or asked again
  once when its tool is repeatable; an approval given after a roll-over lets the call run once.
- A log in one file is read and written as before, to the byte. No test from before the
  morning's change had its expectation changed. The afternoon's change replaced one test of the
  morning, which said a new process reads each older file once: that was the fault.
- **A missing older file stops every call with a key** since 26 Dec 2026, and not only one that needs what
  is in it: the walk back cannot go past it. So does one whose first record is not the one the file after
  it names, and one whose records are used and have not their seals ("the file was changed"; `BUGS.md`, row 851).
- A carry record that names a wrong file for a key stops the call with the keeper's error, and
  a log rolled over in the first form of the carry record is refused by the keeper, by name.
- The limit is still off unless someone sets it (`keeper.init(path, limit)`, `keeper.set_limit`).

### Kills
A call writes three times (the request, the start, the outcome), and with a small limit each
write rolls the log over. A real kill (SIGKILL) at each of the 7 moments of each of the three
roll-overs of one call (`specs/level-neg2/STORAGE.md`, "A log that goes on in a new file"), 21
cases: the calls before it stay done and are not run again; the tool of the killed call ran
once or not at all; the next process finishes the call when the start was not on disk, and
leaves it started, for a person, when the start was on disk and the outcome was not. Also: 8
kills from outside at moments nobody chose, on a log that rolls at every write: no tool ran
twice, no key has two requests, and the log checks out after each.

During a roll-over the file before the new one still stands at the name of the log, and its
name `<log>.<n>` is not there yet. The toolbox reads the key from that file all the same (it
is handed the new file alone, and reads the file at the name of the log when that one ends at
the stamp the carry record names).

### What it does not do yet
- **A call with a key takes longer as the log grows,** by the start of each older file. In Python on a log
  of 20 000 calls in 61 files: 0.24 s for a later call with a new key, on one of 60 000 calls in 182 files
  0.5 s (26 Dec 2026; 1.6 s on the first of the two with the second form of the carry record).
- **With the second form of the carry record, a call with a new key is not faster than before it held the keys, measured.**
  The carry record is checked whole by the gate at every step of a call, and with the keys it
  is more than twice as large. On a log of 10 000 records with a limit of 1 000 and a key for
  each call, the first call of a new process took 163 ms for a key of the first file where it
  took 120 ms before, and 430 ms for a new key where it took 231 ms. Since the evening of
  7 Dec 2026 a call reads each file once for each locked operation ("What one call reads"):
  measured again in one sitting, a key whose call has ended costs 79 to 131 ms (111 to 146 before the fields, 158 to 218 with them), and a new key 317 to 389 ms (192 to 244 before the fields, 420 to 484 with them)
  (the keeper's spec, "What one call reads", has the table, the reason and what would help:
  the seven checks left are the gate's own).
- **A key with n finished requests in n files reads n older files** at the first call of a
  process (above).
- **The order of the requests of a key is the order they ended in**, file by file. It is the
  order they were asked in for every log the toolbox writes. A log written by hand through the
  keeper, where a later request of a key ended in an earlier file than an earlier one, is read
  in the order of ending: "the newest request of the key" may then differ from a log in one file.
- **`history()` and `timeline` read every file at every call.** They always read everything. `timeline` tells
  what the records say and checks no rule and no seal but the last of each file, as on a log in one file: ask
  `keeper.audit` first when the log may have been changed.
- **What a process keeps of the older files is never dropped** while the process lives.
- **The older files are not checked whole for an answer.** Each must start and end
  at the stamps the file after it names, and one whose records are used must have its seals (26 Dec 2026).
  A carry record of the second form gives the number of the file a request ended in and not its stamp, so
  until 27 Dec 2026 such a file had only its own word, and one written anew, every seal of it, was believed
  (`BUGS.md`, row 855). Tried on 960 logs made at random, one of the older files of each damaged in six ways
  (Python), and on 600 with carry records of the second form, a file cut or written anew: `story`,
  `history` and the state, context and events of a machine told the truth or refused. Before a tool runs the keeper's
  `act` checks all of them; `keeper.audit` does at any time.

### Rules proved (7 Dec 2026)
Proved in Lean on a model (`toolbox_roll_*` in `proofs/lean/Uncode/Level5.lean`); the code is
tested against these rules, not proved. The model is the keeper's model of a log in several
files (requests are numbers; a carry record forgets who asked and who approved a finished
request), with one thing added: the key of a request, as a function of its id. It has no tools,
no args, no results and no disk, and what a process keeps in memory is not in it.
- **What the toolbox reads for a key from a log in several files is what it reads from the
  whole history in one file**: the same requests in the same order, each standing where it
  stands (`toolbox_roll_reads_as_the_whole_history`). So **every event of a whole call is
  answered alike** (`toolbox_roll_call_answers_as_on_the_whole_history`, about `tStep`).
- **A call finished before a roll-over is not run again after it**: the newest file still says
  done and holds no start of that request (`toolbox_roll_finished_call_is_not_run_again`), and
  a call whose key's newest request is done, failed or denied asks nothing and tries nothing
  (`toolbox_call_on_a_finished_key_runs_nothing`).
- **Without the keys the older files are needed**: read from the newest file alone, with a
  carry record that names no keys, a key whose call is in an older file has no request, and a
  call would file a second one (`toolbox_roll_needs_the_older_files`).
- (afternoon) **The carry record finds the requests of a key**: a request of the key is named
  by the carry record or stands in the newest file exactly when it is a request of that key in
  the whole history (`toolbox_roll_carry_finds_the_requests_of_a_key`), and each stands where
  the whole history puts it (`toolbox_roll_carry_says_where_each_request_stands`). So **a call
  that finished in an older file is found in the carry record**, with the file it ended in
  (`toolbox_roll_finished_call_is_found_in_the_carry`). What is proved is which requests are
  found, not their order; the order is a choice (above) and is tested.
- (26 Dec 2026) **So does the walk back through carry records of the third form**: what it gathers for a key
  is what the whole history holds (`toolbox_roll_walk_back_finds_the_requests_of_a_key`), and each request
  stands where the whole history puts it, for a log of either form or of the second and then the third
  (`toolbox_roll_walk_back_says_where_each_request_stands`).

`scripts/toolbox_diff.py` runs a third as many cases again on a log that rolls over after 2 to
5 records, with another asker's finished call written between the events (the first of them
under the same key): 100 cases in the test suite, 450 events, 726 roll-overs, every answer the
one `tStep` gives and every log checking out. Six faults were planted one at a time in the Python toolbox and taken out again (the comparison run with 30 rolled cases): the requests of a key read from the newest file alone (10 tests failed, 21 of 30 cases disagreed); a retry that does not look where the newest request stands (2 tests, 2 cases); the file being rolled over not read while the roll-over is under way (33 tests; the comparison stopped with an error); a story that forgets what an older file said of it (4 tests; the comparison does not read stories and did not see it); how a request ended not read from the carry record (32 tests, 3 cases). The sixth went through every test and the comparison: asking again took a call that had ended in an older file for one left started. A test was added and it is caught now.

(afternoon) At the end of each rolled case the comparison now also reads the carry record (since 26 Dec 2026: walks back through them): under the asker and the key it must name exactly the calls of that key that ended before the newest file, each with a file that holds the record that ended it, and a toolbox loaded afresh must tell the same calls. Three faults were planted in the reading through the carry record and taken out again (the comparison run with 10 rolled cases): the keys of the carry record not read (the tests stopped at the first failure, a call run twice after a kill; 5 of 10 cases disagreed); a request carried open not found under its key (a test failed; the comparison stopped with an error); the story of a call read from the newest file when the carry record names an older one (3 tests failed; the comparison does not read stories and did not see it).

### In Go (7 Dec 2026)
The Go toolbox (`implementations/go/level-5/toolbox`, `rolled.go`) reads a log in several files as
the Python one does, from the same carry record: `Ask`, `Retry` and asking again call the
keeper's `UpdateWith` with the rules; the requests of a key, where a request stands, a story and
the file at the name of the log during a roll-over are read as the table above says; `History`
and `Timeline` read every file. Its tests are those of `test_toolbox_rollover.py` in Go
(`rollover_test.go`), with these differences:
- **No kill at a chosen moment of a roll-over.** The Python tests stop the writer at each of the
  7 moments by replacing the keeper's calls to the system; the Go keeper keeps those out of
  reach of another package (its own tests kill at each moment). Instead: the two tests where the
  tool ends its own process, on a log that rolls at every write; 8 kills from outside at moments
  nobody chose; and what a kill half way leaves, made by hand (the full file still at the name
  of the log, with `<log>.<n>` as a second name of it, or as an earlier length of it).
- **Which files a call reads is shown by moving the others away**, as well as counted: the count
  sees this package's reads and not the keeper's own.
- A test of both languages on one log: `scripts/rolled_cross_go` (a module of its own, since no
  brick depends on both the toolbox and the kept machine). A log with a limit of 4, with 9 keyed
  calls, 9 steps of a kept machine and 3 calls for money approved a round later, written in
  three rounds by Python, Go, Python, and again by Go, Python, Go: both languages read the same
  stories, steps, state, timeline and verdict from it, and each key called or sent once more by
  either runs and writes nothing.

`scripts/toolbox_diff.py` runs the rolled cases for Go too: 100 cases in the test
suite, 450 events, 726 roll-overs, every answer the one `tStep` gives, every log checking out
and every carry record naming the calls of the key. Seven faults were planted one at a time in
the Go toolbox and taken out again (the comparison run with 10 rolled cases); the tests caught
all seven: the keys of the carry record not read (18 tests failed; 5 of 10 cases disagreed); a
request carried open not found under its key (3 tests; 6 of 10 cases); how a request ended not
read from the carry record (10 tests; the comparison did not see it); the file being rolled over
not read while the roll-over is under way (5 tests; 2 of 10 cases); a story read from the newest
file when the carry record names an older one (3 tests; the comparison does not read stories);
the timeline read from the newest file alone (1 test; the comparison does not read it); a retry
that does not look where the newest request stands (2 tests; 3 of 10 cases).

Found on the way, on a log in one file too: **a key under which a kept machine of the same asker
had recorded a step was taken for a new key by the Go toolbox**, and the call was asked and run;
the Python toolbox refuses it ("was already used for a different call"), on one file and on
several. This spec did not say which is right. Go now refuses it as Python does, and a test
holds it. The TypeScript toolbox did as Go had, until its own change below.

### TypeScript (7 Dec 2026, later)
The TypeScript toolbox reads and writes a log in several files as the Python toolbox does: the
list under "What a port needs" below, each point. `forget()` drops what the process
keeps of the older files (for tests and for the comparison). What it keeps is kept by the id of
the request, in Python too: an id is a stamp and names one request.
- The tests of `test_toolbox_rollover.py` are in
  `implementations/typescript/level-5/toolbox/rollover.cases.ts`, run from `toolbox.test.ts`:
  47 tests. The calls killed are child processes killed by a signal, at seven moments of a
  roll-over and from outside. On the toolbox as it was, 45 of the 46 written first failed
  ("goes on from an older file").
- One test is not in Python: the file before the newest, cut by one record and made whole
  again, is refused at a call of a key that ended in it ("does not end at the stamp the file
  after it names"). It was added when a planted fault went through (below).
- **One thing changed on a log in one file.** A key the asker had used for a step of a kept
  machine was not seen by `call`: the TypeScript toolbox looked only at requests that are tool
  calls, and filed a second request under the key. Python refuses ("the key 'k' was already
  used for a different call"), and TypeScript now does too. Tested on one file and on several.
- `scripts/toolbox_diff.py` runs the TypeScript toolbox on the same rolled cases
  (`scripts/toolbox_diff_ts.ts`, a case with a `limit`): 100 cases, 450 events, 726 roll-overs,
  every answer the one `tStep` gives, every log checking out and every carry record naming the
  calls of the key.
- Five faults were planted one at a time and taken out again (the comparison run with 50
  rolled cases): the keys of the carry record not read (42 tests failed, 22 of 50 cases
  disagreed); a call carried open not counted under its key (26 tests, 19 cases); the file at
  the name of the log not read while a roll-over is under way (8 tests, 1 case); how a call
  ended in an older file not read from the carry record (35 tests, 2 cases). The fifth went
  through the tests and the comparison: the stamp of the file before the newest not checked. The
  test above was added and catches it now.

### What a port needs
Python, TypeScript and Go have this now (7 Dec 2026). For another language, once its keeper writes and reads the carry record and walks back
through them ("The third form" in the keeper's spec): `ask`,
`retry` and asking again call the keeper's update with the rules; the requests of a key are,
in this order, those the walk back finds under the asker and the key, oldest file first, each with the
file it ended in, then the
rows of its `open` whose data has that key, then the requests asked in the newest file with it;
what a request that ended in an older file was asked with is read from that
file, going back one file at a time while that file does not hold the request record, with
what was read of an older file kept by the id of the request, after every seal of the file was checked; where a request stands
read from the newest file and the carry record that names it; a story read from the file it ended in back
to the file that holds its start, its request or its denial; `history` and `timeline` over
every file; the file at the name of the log read
as the file before while a roll-over is under way; then the tests of
`test_toolbox_rollover.py` in their style and the rolled cases of `toolbox_diff.py`. The
models in Rust and lunna keep no file: they need `xIds`, `xNewest` and the two readings, to be
compared with Lean if wanted.

## Measured (25 Nov 2026)
The agent harness that prompted this brick was rewritten on it (`examples/agent-harness/`). The part of the harness that talks to the bricks went from 121 lines of code to 88, 27% less; the whole file from 187 to 153. The three pieces this brick was written for disappeared. What remained was keeping the workflow's state machine across a restart, which this brick does not do; the kept-machine brick does, and with both the same part is 77 lines, 36% less.

**Repeatable, measured on the third outside user's release bot** (25 Nov 2026). Their kill test (40 releases, up to three random kills each) was run again on a copy of their bot with the three harmless tools marked repeatable and the announcement made safe to send twice. Releases that ended failed: 15 of 40 before, 2 of 40 after; both remaining ones were kills inside `publish`, which is not repeatable and rightly waits for a person. Calls that needed a person: 24 before, 4 after, all `publish`. Nothing was published or announced twice. One thing went wrong, and it is the warning this option carries: I also marked the tool that sets the version, which appends a line to a counter file each time it runs, and after one kill that line was there twice. A tool that is not really safe to run twice must not be marked.

**The stage binding, tried on the same bot** (25 Nov 2026). The bot's own check inside each tool ("this tool is not for this stage") was replaced by `only_if: machine.only_in(...)`. Before, an approved `publish` called in the wrong stage was recorded as failed, for good: the approval was spent on nothing. Now it is refused with the reason and the request is still allowed, approved by the same person. The kill test (40 releases, 62 kills) ended with 39 done and 1 failed, the one a kill inside `publish` that a person found had not landed; nothing was published or announced twice. The bot is the same length: the binding replaced the hand-written check line for line. What it bought is the approval that is no longer lost.

## Why It Exists
On 24 and 25 Nov 2026 two developers who had never seen the library each built a program on the
keeper, and each wrote the same glue: a way to find their own requests again after a restart, a
loop to run what is allowed a few at a time, and a reader for the raw log to learn who denied a
call and what came back. This is that glue, once.
