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
toolbox(path, rules, who, tools)            → Toolbox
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
  After an approval, the next `call` with the same key runs it.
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
  so itself. Give the functions to the toolbox and to nothing else.
- **The whole result goes into the log.** A tool that returns a large value makes every later
  write slower; return a summary or a fingerprint.
- **At most once, not exactly once**, as in the keeper: a death in the middle needs a person.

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
| Python | the brick (`uncode.toolbox`) |
| TypeScript | the brick (`level-5/toolbox/index`); `repeatable: true` and `onlyIf` on a tool. `run`, `call` and `runAllowed` give promises, since a tool may; the log is the same file, and the same steps at the same times give the same head as in Python (`fixture-head.txt`) |
| Go | the brick (`level-5/toolbox`): `New`, `Ask`, `Run`, `Call`, `RunAllowed`, `History`, `StoryOf`, `Stuck`; `Tool{Repeatable: true, OnlyIf: func() string}` ("" is yes). An empty key means no key. The same steps give the same head as in Python and TypeScript |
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

## Measured (25 Nov 2026)
The agent harness that prompted this brick was rewritten on it (`examples/agent-harness/`). The part of the harness that talks to the bricks went from 121 lines of code to 88, 27% less; the whole file from 187 to 153. The three pieces this brick was written for disappeared. What remained was keeping the workflow's state machine across a restart, which this brick does not do; the kept-machine brick does, and with both the same part is 77 lines, 36% less.

**Repeatable, measured on the third outside user's release bot** (25 Nov 2026). Their kill test (40 releases, up to three random kills each) was run again on a copy of their bot with the three harmless tools marked repeatable and the announcement made safe to send twice. Releases that ended failed: 15 of 40 before, 2 of 40 after; both remaining ones were kills inside `publish`, which is not repeatable and rightly waits for a person. Calls that needed a person: 24 before, 4 after, all `publish`. Nothing was published or announced twice. One thing went wrong, and it is the warning this option carries: I also marked the tool that sets the version, which appends a line to a counter file each time it runs, and after one kill that line was there twice. A tool that is not really safe to run twice must not be marked.

**The stage binding, tried on the same bot** (25 Nov 2026). The bot's own check inside each tool ("this tool is not for this stage") was replaced by `only_if: machine.only_in(...)`. Before, an approved `publish` called in the wrong stage was recorded as failed, for good: the approval was spent on nothing. Now it is refused with the reason and the request is still allowed, approved by the same person. The kill test (40 releases, 62 kills) ended with 39 done and 1 failed, the one a kill inside `publish` that a person found had not landed; nothing was published or announced twice. The bot is the same length: the binding replaced the hand-written check line for line. What it bought is the approval that is no longer lost.

## Why It Exists
On 24 and 25 Nov 2026 two developers who had never seen the library each built a program on the
keeper, and each wrote the same glue: a way to find their own requests again after a restart, a
loop to run what is allowed a few at a time, and a reader for the raw log to learn who denied a
call and what came back. This is that glue, once.
