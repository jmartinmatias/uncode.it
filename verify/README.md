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

## A log in several files (7 Dec 2026, the Python checker only)

A keeper whose log was given a limit goes on in a new file when the log is long
(`specs/level-4/keeper/SPEC.md`, "A log in several files"). What a checker is given then:

- `<log>` is the newest file: `{"rolled": [...], "head": "..."}`. The list is a chain of its own, as
  under `log`, and its first record is a carry record. A file may also name a `limit`; no checker reads it.
- `<log>.1`, `<log>.2`, ... stand beside it, oldest first. `<log>.1` is `{"log": [...], "head"}`; the
  others are `{"rolled": [...], "head"}`. Copy them all together; you name only `<log>`.
- A carry record is a record by `keeper`, what `carry`, rule `carry`, with in its detail
  `{kind: "carry", file, from, records, open, finished, slips}`: the number of the file before, that
  file's last stamp, how many records came before, every open request in full, every finished
  request by its id under its rule and its ending, and the ids of the slips taken.
- `--head` is the last stamp of the newest file. It stands for all the files, because each first
  stamp seals a carry record that holds the last stamp of the file before.

The Python checker checks every file as a log of its own, by the seven points below, and between
the files it believes nothing. It refuses:

| What is wrong | The reason it gives |
|---|---|
| an older file is missing | `<log>.<n> is missing: the log goes on from it` |
| an older file cannot be read, or does not end at its own head | `cannot read a log from <log>.<n>`, or the keeper's reason for that file |
| a file does not end at the stamp the carry record after it names | `<log>.<n> does not end at the stamp the file after it names: it was changed, cut or replaced` |
| the files are not numbered in their order | `<log>.<n> is not file <n> of the log` |
| the count of records before is wrong | `the carry record does not count the records before it rightly` |
| the carry record is not the one the file before gives, with the rules | `the carry record ...`: claims a finished request the file before does not show, leaves one out, drops an open request, alters one, holds one nobody asked, names slips that were not taken |
| a carry record that is not first in its file | `not a gate record` |
| anything inside any file | as for a log in one file, with the file named |

Its verdict counts the records of all files in `records` and adds `files`.

**The TypeScript and Go checkers do not read a log in several files yet.** They refuse the newest
file whole ("cannot read a log"), so `verify.sh` answers "refused by typescript, go" for such a log
and never "verified". Until they are changed, a log in several files has one checker,
`python3 verify/verify.py <log> <rules>`, and that is the same code that wrote the log: it is
weaker than the three-way check, and `verify.sh` says so by refusing. A log that names a limit and
has not rolled over yet is checked by all three as before.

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
