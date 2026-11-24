# verify: check a gate log again, with three programs

A gate log says who asked for what, who approved, and what was done. This folder re-checks such a
log from nothing but two files, with three separate programs that must all agree.

```bash
verify/verify.sh <log.json> <rules.json> --head <the last stamp you expect>
```

- `log.json`: the keeper's file, `{"log": [...], "head": "..."}`.
- `rules.json`: the gate rules in force, `{rule: {approval, approvers, needs, keys, check, checkers}}`. The public keys are in it.
- `--head`: the last stamp, kept somewhere the log's keeper cannot reach. Optional, but see the limits.

It needs no access to the machine that wrote the log, no secret key, and none of that machine's code.

## Why three checkers

| Checker | Hashing | Signatures |
|---|---|---|
| Python | standard library | written out by hand in this repository |
| TypeScript | Node's built-in | Node's built-in |
| Go | standard library | standard library |

A fault in one, or in its libraries, would have to be matched by the same fault in the other two
for a bad log to pass. At least two must run; a single verdict is reported as "not verified".

How independent they are, plainly:
- They are three implementations in three languages with different hashing and signature libraries.
- All three were written by one author from one specification, so a misreading of the spec would be shared.
- Each one calls the keeper and gate bricks of its own language. A log written by the Python keeper (as
  the XenHub tool does) is therefore re-checked in Python by the same code that wrote it. The TypeScript
  and Go verdicts are the ones that come from different code.
- A checker that shares no code with any keeper is step 5 in `LEAN-FOR-AGENTS.md`.

## What "verified" means, exactly

Every checker has established all of this, from the first record to the last:

1. **Nothing was changed.** Each record carries the stamp of the one before it; the last stamp is the head.
2. **Every record is well formed**, and time never runs backwards.
3. **Every step was allowed by the rules at that point**: a request names a known rule; an approval, denial or check refers to a request that exists and is still open.
4. **Approvals are real.** Each is by someone the rule lists, never by the requester, never twice by the same person, and, where the rule holds a key for them, carries a signature that matches that key and that exact request.
5. **Enough people approved**: as many different ones as the rule asks for, before anything started.
6. **Where the rule wants a check**, someone other than the requester recorded a passing one, signed, before approval counted.
7. **Nothing ran twice.** An action starts at most once, by the one who asked, and ends at most once.

Points 3 to 7 are the rules proved in Lean (`proofs/lean/Uncode/Level3.lean`); the checkers apply them.

## What it does not mean

- **That the action was a good idea**, or that the evidence an approver read was true. It shows who decided, not whether they were right.
- **That the log is complete**, unless you pass `--head`. A log with its newest records cut off, and the head moved back, is a valid shorter log.
- **That the rules file is the right one.** A log is checked against the rules you give. Keep the rules, like the head, where the keeper cannot change them.
- **That a requester is who the name says.** Approvers and checkers are tied to keys; requesters are not yet.
- **That the signature scheme or the hash is unbreakable.** That rests on the same mathematics as the rest of the industry.

## Checking the checkers

```bash
python3 verify/selftest.py
```

It takes the sample log and forges it the way a tamperer would (a changed amount, an altered or
borrowed signature, an approval moved before its request, a start recorded twice, time run
backwards, a different key, a stricter rule, records cut off) with every stamp recomputed, and
requires every checker to refuse each one. 13 checks.
