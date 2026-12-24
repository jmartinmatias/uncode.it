# verify: check a gate log again, with three programs

A gate log says who asked for what, who approved, and what was done. This folder re-checks such a
log from nothing but two files, with three separate programs that must all agree.

```bash
verify/verify.sh <log.json> <rules.json> --head <the last stamp you expect>
```

- `log.json`: the keeper's file, `{"log": [...], "head": "..."}`.
- `rules.json`: the gate rules in force, `{rule: {approval, approvers, needs, keys, check, checkers, askers, stamped}}`. The public keys are in it.
- `--head`: the last stamp, kept somewhere the log's keeper cannot reach. Optional, but see the limits.

It needs no access to the machine that wrote the log, no secret key, and none of that machine's code.

## A log in several files

A keeper whose log was given a limit goes on in a new file when the log is long. `<log>` is then the
newest file, and `<log>.1`, `<log>.2`, ... stand beside it, oldest first.

- **Copy them all together** and name only `<log>`.
- **`--head` is the last stamp of the newest file.** It stands for all the files, because the first
  record of each file seals the last stamp of the file before.
- All three checkers check every file as a log of its own, by the points below, and believe nothing
  between the files: what a file says about the ones before it is computed again and compared.
- The verdict counts the records of all files in `records` and adds `files`. It is "verified" only when
  the three agree.

What the files hold, and every reason for a refusal in its exact words, is in
`specs/level-4/keeper/SPEC.md` ("The carry record" and "Checking").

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

1. **Nothing was changed, unless someone found two different records with the same SHA-256 stamp.** Each record carries the stamp of the one before it; the last stamp is the head.
2. **Every record is well formed**, and time never runs backwards.
3. **Every step was allowed by the rules at that point**: a request names a known rule; an approval, denial or check refers to a request that exists and is still open.
4. **Approvals are real.** Each is by someone the rule lists, never by the requester, never twice by the same person, and, where the rule holds a key for them, carries a signature that matches that key and that exact request. Where the rule lists `askers` (13 Dec 2026), an approval, denial or check under the asker's own key is refused whatever name it carries.
5. **Enough people approved**: as many different ones as the rule asks for, before anything started.
6. **Where the rule wants a check**, someone other than the requester recorded a passing one, signed, before approval counted.
7. **No request is recorded as started twice, or as ended twice.** A start is recorded at most once, by the one who asked, and an end at most once. This is a statement about the records; what it says about the action itself is under "What it does not mean". (Until 8 Dec 2026 this point was headed "Nothing ran twice", which claimed more than a checker of records can know.)

Points 3 to 7 are the rules proved in Lean (`proofs/lean/Uncode/Level3.lean`); the checkers apply them.

## What it does not mean

- **That the action was a good idea**, or that the evidence an approver read was true. It shows who decided, not whether they were right.
- **That the action happened once in the outside world, or at all.** The checkers read records, not the world. Three documented cases where the records and the world differ: a keeper asked for several tries may have attempted the effect up to that many times under one start (the outcome says how many); a tool declared repeatable may have been asked again as a new request after a kill, and run again; and a program that writes to the gate directly can record `done` on an allowed request with no `start` before it. What the keeper does by default: it records the start before the effect, tries once, and never acts again on a request it finds started, which a person then resolves. An effect on a system outside needs its own evidence there (a receipt, a reference) and its own rule for a second try.
- **That the log is complete**, unless you pass `--head`. A log with its newest records cut off, and the head moved back, is a valid shorter log.
- **That the rules file is the right one, unless the rules are stamped.** A log is checked against the rules you give. Under a rule that says `stamped` (24 Dec 2026) every request carries the stamp of the rule it was asked under, and every checker refuses the log when handed another rule; where the rule also lists `askers`, the asker's signature covers the stamp. Under any other rule, keep the rules, like the head, where the keeper cannot change them.
- **That a requester is who the name says, unless the rule lists `askers`.** Under such a rule every request carries the asker's signature for its place in the log, and every checker refuses a request without one, with a wrong one, or copied from another place (13 Dec 2026). Under a rule without the list the requester is a typed name. The records of start and end are not signed under any rule.
- **That the signature scheme or the hash is unbreakable.** The Lean theorems about an unchanged log assume a stamp under which no two different inputs ever give the same value (the hypothesis `hinj`). No real hash is like that: SHA-256 turns inputs of any length into 256 bits, so colliding inputs exist. What the industry relies on is weaker: that nobody can find a pair. So the theorems are not a proof about SHA-256. They prove that changing a log without detection takes a collision, and "unchanged" and "the true log" on this page mean: unless a SHA-256 collision was found. The same holds for signatures and forgery.

## Checking the checkers

```bash
python3 verify/selftest.py
```

It takes the sample log and forges it the way a tamperer would (a changed amount, an altered or
borrowed signature, an approval moved before its request, a start recorded twice, time run
backwards, a different key, a stricter rule, records cut off) with every stamp recomputed, and
requires every checker to refuse each one. 13 checks. Then a log with signed requests (13 Dec 2026): it is accepted, and nine forgeries of it are refused by every checker (the request's signature removed or altered, the amount or the name changed under it, the request copied or moved to another place, and rules that do not list the asker, give the asker the approver's key, or hold a list where the table should be). Then a log under stamped rules (24 Dec 2026): it is accepted, also when another rule is changed or added, and seven forgeries are refused by every checker (the rule with an approver added, with one approval less, without its stamp flag or wanting approval where it did not; a stamp removed or altered; a signed request restamped for the changed rule). It also shows the known limit: an unsigned request restamped and sealed again is accepted unless the head is pinned. A log in several files whose carried request has a stamp is accepted, and refused against a changed rule or with the carried stamp removed or altered. For a log in several files the carry record is forged and the file sealed again, or an older file is changed or removed: each forgery is to be refused by the TypeScript and the Go checker in the words of the Python one.
