# SPEC: gate

## Purpose
An action runs only when its rule allows it. A rule may demand an approval from someone other
than the requester ("four eyes"). Every request, approval, denial and completion is a level 2
record, so the log alone shows that each action was allowed when it ran.

## Interface (pseudocode)
```
request(rules, log, who, what, rule, when, data?)  → log    (the request's id is the head of this log)
approve(rules, log, who, id, when)                 → log
deny(rules, log, who, id, when)                    → log
done(rules, log, id, when)                         → log    (the requester carried the action out)
status(rules, log, id)                             → "allowed" | "waiting" | "denied" | "done" | "unknown"
audit(rules, log)                                  → { ok, at, reason }

Where:
  rules: { <rule id>: { approval: boolean, approvers: list of who } }
         approvers empty: anyone other than the requester may approve
  log:   a level 2 record log
  The records written carry, in detail:
    { kind: "request", data }   { kind: "approval", ref: id }   { kind: "denial", ref: id }   { kind: "done", ref: id }
```

## Behavior
- A request under a rule with `approval: false` is allowed at once. Under `approval: true` it waits.
- `approve` and `deny` are refused when: the request does not exist ("no such request"), its rule
  needs no approval ("no approval needed"), it was already approved or denied ("already decided"),
  the approver is the requester ("self approval"), or the rule lists approvers and this one is not
  among them ("not an approver").
- `done` is refused unless the request is allowed ("not allowed"). After `done` the request is
  done, so an action is recorded once.
- A denial is final.
- A request under a rule that is not in `rules` is refused ("unknown rule").
- Errors read "gate: " followed by the reason. Errors from the record below pass through
  (for example "record: time goes backwards").
- Every function replays the log first and refuses to build on one that does not pass `audit`
  ("gate: the log does not check out").
- `audit` runs the record check, then replays every entry through the same rules as above and
  reports the first entry that should not be there. It also reports "wrong actor" (a `done` not
  written by the requester) and "not a gate record" (an entry of no known kind). So an entry that
  went around the gate, straight into the record log, is found.
- `audit` takes the rules as an argument: replaying an old log against today's rules shows which
  past actions would not pass now.
- No function changes the log it is given.
- The same steps give the same request id and head in every language.

## What it does not do
- **It does not run the action.** `done` records that the requester says it ran. The caller must
  call the gate before acting; the next step up (agents) makes that automatic.
- **It does not prove who approved.** "person:ana" is a claim in a record. Proving it needs her
  signature (level −1, contract 12) on the record.
- **It does not version the rules.** The rules are an input. Keep them where the log's keeper
  cannot change them, or log each change of rules as a record.
- **One approval, not several.** A rule cannot ask for two approvers yet.

## Proofs
`proofs/lean/Uncode/Level3.lean`, on a model of one request and the events that name it:
`gate_done_needs_approval` (whatever events arrive, in whatever order, a request under a rule that
needs approval ends up done only if someone other than the requester, permitted to approve,
approved it), `gate_no_self_approval`, `gate_waiting_cannot_run`, `gate_final`,
`gate_free_rule_runs`, and the three lemmas they rest on.

## Why It Exists
A record says what happened. A gate decides what may happen, and leaves the proof in the same log.
