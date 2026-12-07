# 097 · toolbox

Level 5 (Organisms) · family: Audit trail · introduced 2026-11-25

## What it is

An agent's tools, reachable only through the gate. A toolbox holds a set of tools for one asker on one keeper log. Every use of a tool is a request in that log, and the tool runs only inside the keeper's `act`: only when the gate allows it, and at most once. On top of the keeper (level 4) it adds the things two outside users each had to write by hand.

## Interface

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

## Built from

Imports, in the TypeScript code: [hash](090-hash.md) (level 0), [chain](091-chain.md) (level 1), [gate](094-gate.md) (level 3), [keeper](095-keeper.md) (level 4).

## Used by

No other brick imports it.

## Rules proved

25 theorems in `proofs/lean/Uncode/Level5.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `toolbox_ask_twice_is_once`: Asking twice with one key is one request: the second ask leaves the log as it was.
- `toolbox_ask_files_the_key`: The key asked for is in the log afterwards, and what was there is still there, in place.
- `toolbox_keys_are_never_asked_twice`: No key is in the log twice, however often and in whatever order calls are asked.
- `toolbox_call_repeated_stays_within_the_tries`: A call repeated runs its tool no more often than the tool's tries allow: whatever is called, in whatever order and however often the process dies, the tool of one request is attempted at most `L` times in all.
- `toolbox_not_allowed_never_runs`: A call that is not allowed runs nothing: on a request that is waiting, started, done or failed, `act` changes neither the state nor the count, however often it is called.
- `toolbox_only_a_death_leaves_it_started`: Only a death leaves a call started: a call that comes back leaves its request done or failed.
- `toolbox_never_more_than_the_limit_at_once`: Running what is allowed a few at a time never has more than the limit running at once.
- `toolbox_again_only_after_a_death`: Only a call left started is asked again: a newest request that is waiting, allowed, done or failed is left exactly as it is, and so is a key never asked.
- `toolbox_again_closes_the_old_and_files_one`: Asking again closes the one left started and files exactly one new request, allowed to run.
- `toolbox_again_keeps_one_open`: At most one request of a key can still run, and it is the newest: asking again keeps that so.
- `toolbox_death_keeps_one_open`: A death changes only the newest request, so the older ones stay ended.
- `toolbox_again_after_any_number_of_deaths`: However many deaths, and however the calls fall between them: at most one request of the key can still run, and it is the newest.
- `toolbox_again_keeps_what_was_done`: A request that is done is never asked again and never changed: what was done stays done.
- `toolbox_refused_now_changes_nothing`: A tool refused now changes no request: whatever state it is in, it is in that state after.
- `toolbox_refused_now_runs_nothing`: A tool refused now runs nothing, and its request stays allowed with its tries unused, however often it is called: the approval is still good when the tool's time comes.
- `toolbox_allowed_now_changes_nothing`: When the tool's answer is yes, nothing is different from a tool with no `only_if`.
- `toolbox_call_keeps_one_open`: However the calls, approvals, denials, deaths and resolves fall, every request of a key but the newest is closed as failed: at most one request of a key is ever open, and it is the newest.
- `toolbox_call_one_request_per_key`: A tool that is not repeatable has at most one request per key, whatever happens.
- `toolbox_retry_only_after_a_failure`: Asking once more happens only after a real failure of a repeatable tool, adds exactly one request, allowed or waiting for an approval like any new one, and tries nothing.
- `toolbox_call_refused_now_tries_nothing`: A call when the tool may not be used now attempts nothing.
- `toolbox_call_waiting_tries_nothing`: A tool under an approval rule is never attempted while its newest request waits.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-5/toolbox` |
| Python | `implementations/python/level-5/toolbox` |
| Go | `implementations/go/level-5/toolbox` |
| Rust | `implementations/rust/level-5/src/toolbox.rs` |
| lunna | `implementations/lunna/level-5/toolbox.lunna` |
| Reasoning pattern | `implementations/reasoning/level-5/toolbox` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/toolbox_diff.py`, 300 cases.

## Faults found

3 rows in `BUGS.md`: 2 failed the spec as it stood, 1 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 202, 206, 408.

## Limits and open points

**What it does not do**

- **It does not keep a workflow.** Which step comes next is the caller's. The kept-machine brick
  keeps a workflow's state machine in the same log (see `examples/agent-harness/`).
- **It cannot stop code that holds a tool's function from calling it directly.** It never does
  so itself. Give the functions to the toolbox and to nothing else.
- **The whole result goes into the log.** A tool that returns a large value makes every later
  write slower; return a summary or a fingerprint.
- **At most once, not exactly once**, as in the keeper: a death in the middle needs a person.

## Spec

`specs/level-5/toolbox/SPEC.md`, `specs/level-5/toolbox/SCENARIOS.md`
