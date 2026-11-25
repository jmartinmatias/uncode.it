# SCENARIOS: toolbox

Rules: `free` needs no approval; `money` needs one signed approval from `person:ana`.
Tools: `note` (rule free) and `pay` (rule money); both give back `{did: args}`.

## S1: a free call runs at once
- box.call("note", {n: 1}, "a") → status "done", result {did: {n: 1}}

## S2: asking twice with one key is one request
- box.ask("note", {n: 1}, "a") twice → the same id; the log has one request

## S3: a key used for a different call is refused
- after S2: box.ask("note", {n: 2}, "a") → refused, "different call"

## S4: a call that needs approval waits, and does not run
- box.call("pay", {to: "bob"}, "p1") → status "waiting"; the tool did not run

## S5: approved, the next call runs it
- ana approves with her key; box.call("pay", {to: "bob"}, "p1") → status "done", approved_by ["person:ana"]

## S6: denied, it never runs
- ana denies; box.call(...) → status "denied", denied_by "person:ana"; the tool did not run

## S7: a call repeated runs the tool once
- box.call("note", {n: 1}, "a") four times → the tool ran once; four equal stories

## S8: the tool's tries
- a tool with attempts 3 that fails twice → status "done" after 3 attempts
- a tool with attempts 2 that always fails → status "failed", reason ends "(after 2 attempts)"

## S9: a death in the middle
- the process dies while the tool runs; after a restart box.call with the same key → status "started", the tool did not run again; box.stuck() lists it
- a person resolves it → status "done", resolved_by that person

## S10: run everything allowed, two at a time
- five free calls asked and one waiting money call; box.run_allowed(2) → five stories "done" in the order asked, never more than two at once; the money call still waits

## S11: history
- each story has: id, who, key, tool, args, status, asked_at, approved_by, denied_by, started_at, ended_at, result, reason, resolved_by
