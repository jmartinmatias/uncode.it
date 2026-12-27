# 097 · toolbox

Level 5 (Organisms) · family: Audit trail · introduced 2026-11-25

## What it is

An agent's tools, reachable only through the gate. A toolbox holds a set of tools for one asker on one keeper log. Every use of a tool is a request in that log, and the tool runs only inside the keeper's `act`: only when the gate allows it, and at most once. On top of the keeper (level 4) it adds the things two outside users each had to write by hand.

## Interface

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

## Built from

Imports, in the TypeScript code: [hash](090-hash.md) (level 0), [chain](091-chain.md) (level 1), [signature](092-signature.md) (level 1), [gate](094-gate.md) (level 3), [keeper](095-keeper.md) (level 4).

## Used by

No other brick imports it.

## Rules proved

47 theorems in `proofs/lean/Uncode/Level5.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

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
- `toolbox_again_keeps_what_was_done`: A request that is done stays done through another round of asking: it is not asked again and not changed.
- `toolbox_refused_now_changes_nothing`: A tool refused now changes no request: whatever state it is in, it is in that state after.
- `toolbox_refused_now_runs_nothing`: A tool refused now runs nothing, and its request stays allowed with its tries unused, however often it is called: the approval is still good when the tool's time comes.
- `toolbox_allowed_now_changes_nothing`: When the tool's answer is yes, nothing is different from a tool with no `only_if`.
- `toolbox_call_keeps_one_open`: However the calls, approvals, denials, deaths and resolves fall, every request of a key but the newest is closed as failed: at most one request of a key is ever open, and it is the newest.
- `toolbox_call_one_request_per_key`: A tool that is not repeatable has at most one request per key, whatever happens.
- `toolbox_retry_only_after_a_failure`: Asking once more happens only after a real failure of a repeatable tool, adds exactly one request, allowed or waiting for an approval like any new one, and tries nothing.
- `toolbox_call_refused_now_tries_nothing`: A call when the tool may not be used now attempts nothing.
- `toolbox_call_waiting_tries_nothing`: A tool under an approval rule is never attempted while its newest request waits.
- `tRun_spends`: Running the newest request makes at most the attempts it was owed, and leaves it owed none.
- `tStep_gated`: One event on a tool under an approval rule: attempts made and attempts owed grow by at most `L`, and only when the event is an approval.
- `toolbox_call_attempts_need_approvals`: A tool under a rule that needs an approval is attempted only on an approval.
- `toolbox_call_without_an_approval_never_runs`: So with no approval it never runs, however often it is called.
- `toolbox_call_never_runs_a_key_twice`: A tool that is not repeatable runs once for a key: whatever is called, approved, resolved or retried, in whatever order, and however often the process dies, the attempts under the key are at most `L` in all, when no call asks for more than `L`.
- `toolbox_roll_reads_as_the_whole_history`: What a toolbox reads for a key from a log in several files is what it reads from the whole history in one file: the same requests in the same order, each standing where it stands.
- `toolbox_roll_call_answers_as_on_the_whole_history`: A call, an approval, a denial, a resolve or a retry gives the same answer on a log in several files as on the whole history in one file.
- `toolbox_roll_finished_call_is_not_run_again`: A call finished before a roll-over is not run again after it.
- `toolbox_call_on_a_finished_key_runs_nothing`: And the toolbox, reading a key whose newest request is finished, asks nothing and tries nothing: the call gives back the requests as they were and the count of attempts unchanged.
- `toolbox_roll_needs_the_older_files`: The older files are needed, or what the carry record holds of them: read from the request records of the newest file alone, a key whose call is in an older file has no request, and a call with that key would file a second one.
- `toolbox_roll_carry_finds_the_requests_of_a_key`: What the toolbox finds for a key through the carry record is what it finds in the whole history: `files` are the older files and `S` what their whole history replays to; the newest file starts from the carry record, which holds what a carry holds of `S` and the finished requests the older files give, and goes on with `new`.
- `toolbox_roll_carry_says_where_each_request_stands`: And each request found stands, in the newest file, where it stands in the whole history: `t` is what the newest file replays to from the carry record.
- `toolbox_roll_finished_call_is_found_in_the_carry`: A call that finished in an older file is found through the carry record, with the number of the file it ended in, and that file holds the record that ended it.
- `toolbox_roll_walk_back_finds_the_requests_of_a_key`: What the toolbox finds for a key by walking back is what it finds in the whole history.
- `toolbox_roll_walk_back_says_where_each_request_stands`: And each request found stands where it stands in the whole history: read from the newest file, or for one that finished earlier from the carry record that names it.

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

19 rows in `BUGS.md`: 9 failed the spec as it stood, 3 were choices where the spec was silent, 3 were missing parts, 4 were wrong statements in the spec. Rows 202, 206, 408, 678, 680, 682 to 683, 685, 687, 690 to 691, 699, 727, 730, 851, 853, 855, 873 to 874.

## Limits and open points

**What it does not do**

- **It does not keep a workflow.** Which step comes next is the caller's. The kept-machine brick
  keeps a workflow's state machine in the same log (see `examples/agent-harness/`).
- **It cannot stop code that holds a tool's function from calling it directly.** It never does
  so itself. Give the functions to the toolbox and to nothing else. To keep them from the agent
  altogether, run the toolbox in the broker (`broker/README.md`, 25 Dec 2026).
- **The whole result goes into the log.** A tool that returns a large value makes every later
  write slower; return a summary or a fingerprint.
- **At most once, not exactly once**, as in the keeper: a death in the middle needs a person.
- **On a log in several files, the first call of a process under a key reads one older file for each finished request of that key, and every call under a key reads the start of the older files** (since 26 Dec 2026; Python, TypeScript and Go): see "A log in several files". (Until 7 Dec 2026 this line said "reads every older file once": that was the morning's way of reading, replaced the same afternoon.)

- Still open: Keeper, toolbox, gate, left at row 865: they are handed the rules as an object, and in an object the last of two rules of one name is all there is. A program that reads a rules file with a JSON reader of its own is not warned; one that uses `read_rules`, `readRules` or `ReadRules` is.

## Spec

`specs/level-5/toolbox/SPEC.md`, `specs/level-5/toolbox/SCENARIOS.md`
