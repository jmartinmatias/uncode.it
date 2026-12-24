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
  `{kind: "carry", file, from, records, open, finished, slips, keys, machines}`: the number of the
  file before, that file's last stamp, how many records came before, every open request in full,
  every finished request by its id under its rule and its ending, the ids of the slips taken, and
  (since the afternoon of 7 Dec 2026) `keys: {who: {key: [[id, file], ...]}}`, the finished requests
  asked with a text `data.key`, each with the number of the file it ended in, and
  `machines: {who: {machine: {last, file, steps}}}`, for the requests that are done and have a text
  `data.machine`: the id of the last, the number of its file, and how many there are.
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
| under a key: a request the files before do not show, one left out, one with another file than the one it ended in, the right ones under another asker or key or in another order | `the carry record names under a key a request the files before it do not show (<id>)`, `... leaves out a request asked with a key (<id>)`, `... names another file than the one a request ended in (<id>: <named> for <right>)`, `... does not hold the keys of the files before it` |
| a machine: left out, with a last step that is not its last, with another file for it, with a wrong count of steps, or one that made no step | `the carry record leaves out a machine of the files before it (last step <id>)`, `... names a last step of a machine that is not its last (<named> for <right>)`, `... names another file than the one the last step of a machine is in (<id>: <named> for <right>)`, `... does not count the steps of a machine rightly (<id>: <named> for <right>)`, `... holds a machine the files before it do not (last step <id>)` |
| a carry record without `keys` and `machines`: the form of the morning of 7 Dec 2026 | `<log> starts with a carry record of the first form, without "keys" and "machines": no released keeper wrote that form, and this keeper does not read it` |
| `keys` or `machines` not well formed: an empty asker, key or list, a file number that is not a whole number from 1 to the number of the file before, files of one key that go down, a machine with other names than `last`, `file`, `steps` | `<log> does not hold a log` |
| a carry record that is not first in its file | `not a gate record` |
| anything inside any file | as for a log in one file, with the file named |

Its verdict counts the records of all files in `records` and adds `files`.

The Go checker gives the same verdicts in the same words for `keys` and `machines`, the first
form and the shape: `verify/selftest.py` forges each of them in a log of three files, seals the
file again, and wants the Go checker and the Python checker to refuse alike (9 cases). Both
call the `audit` of their keeper, which computes the two fields again from the file before.

The TypeScript checker does the same (7 Dec 2026): it calls the `audit` of the TypeScript keeper,
which writes and reads the second form. `verify/selftest.py` forges the two fields in 16 ways,
with the first form, a field left out, and a file or a count of steps written `1.0`, and wants the
TypeScript and the Python checker to give the same verdict in the same words. So `verify.sh` on a
log in several files runs three checkers, and says "verified" only when the three agree.
(Until that day this paragraph said the TypeScript and Go checkers refuse such a log whole.)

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
requires every checker to refuse each one. 13 checks. Then a log with signed requests (13 Dec 2026): it is accepted, and nine forgeries of it are refused by every checker (the request's signature removed or altered, the amount or the name changed under it, the request copied or moved to another place, and rules that do not list the asker, give the asker the approver's key, or hold a list where the table should be). Then a log under stamped rules (24 Dec 2026): it is accepted, also when another rule is changed or added, and seven forgeries are refused by every checker (the rule with an approver added, with one approval less, without its stamp flag or wanting approval where it did not; a stamp removed or altered; a signed request restamped for the changed rule). It also shows the known limit: an unsigned request restamped and sealed again is accepted unless the head is pinned. A log in several files whose carried request has a stamp is accepted, and refused against a changed rule or with the carried stamp removed or altered.
