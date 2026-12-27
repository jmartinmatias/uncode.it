# verify: check a gate log again

A gate log says who asked for what, who approved, and what was done. This folder re-checks such a
log from nothing but two files, with three separate programs that must all agree, and a fourth in Lean
once you build it ("The Lean checker", below).

```bash
verify/verify.sh <log.json> <rules.json> --head <the last stamp you expect>
```

- `log.json`: the keeper's file, `{"log": [...], "head": "..."}`.
- `rules.json`: the gate rules in force, `{rule: {approval, approvers, needs, keys, check, checkers, askers, stamped, log}}` (`specs/level-3/gate/SPEC.md`). The public keys are in it, and where a rule says `log`, the name of the log it is for.
- `--head`: the last stamp, kept somewhere the log's keeper cannot reach. Optional, but see the limits.
- `--kept <stamps.txt>`: a file of stamps kept there earlier. Optional; see "A stamp kept earlier".

A stamp that was asked for and cannot be read (an empty text, a misspelled option, a file that is not
there) is "not verified", exit code 2 (25 Dec 2026; before, an empty stamp and an option misspelled
were passed over, and the log was "verified").

The TypeScript checker needs `npm ci` in this checkout first, and the Go one needs Go. A checker that
did not run is named, with the reason. With Python alone nothing can agree, and the answer is "not
verified"; `uncode verify` gives the word of that one checker.

| Exit code | It means |
|---|---|
| 0 | verified: every checker that ran agrees, and at least two did |
| 1 | refused: at least one checker found something wrong, and the last line says what |
| 2 | not verified: nothing was shown either way. Fewer than two checkers ran, one gave no verdict, or the command cannot be read |

Check a copy of a log that is still being written. The checkers read it one after the other: when a
record is added in between they disagree, and a good log is refused. And whoever writes the log could
change it between two reads. `keep.py`, below, makes the copy itself.

The last line says which log the rules name, or that they name none. Whether it is the log you were
promised is for you to see.

It needs no access to the machine that wrote the log, no secret key, and none of that machine's code.

## A log in several files

A keeper whose log was given a limit goes on in a new file when the log is long. `<log>` is then the
newest file, and `<log>.1`, `<log>.2`, ... stand beside it, oldest first.

- **Copy them all together** and name only `<log>`. If it is a link, the older files are those
  beside the file it leads to.
- **`--head` is the last stamp of the newest file.** It stands for all the files, because the first
  record of each file seals the last stamp of the file before.
- The checkers check every file as a log of its own, by the points below, and believe nothing
  between the files: what a file says about the ones before it is computed again and compared.
- The verdict counts the records of all files in `records` and adds `files`. It is "verified" only when
  all agree.

What the files hold, and every reason for a refusal in its exact words, is in
`specs/level-4/keeper/SPEC.md` ("The carry record" and "Checking").

## A stamp kept earlier

Whoever can write the log can throw it away and write another one, by the rules, in its place. The
new log checks out, and only a stamp of the old one, kept where that writer cannot reach, tells.

`--head` says "the log ends here". An honest log goes on, and then it no longer ends at the stamp you
kept an hour ago, so `--head` refuses it as it refuses a forged one. `--kept` (25 Dec 2026) asks the
other question: does the log still hold every stamp you kept?

```bash
verify/verify.sh <log.json> <rules.json> --kept <stamps.txt>
```

- `stamps.txt` holds one stamp a line, the oldest first or in any order. What follows a space is for
  you. A file with no stamp in it, or with a line that does not start with one, is refused.
- The checkers look for every stamp, in all files of the log, and must agree.
- A log that holds the stamp holds the records before it as they were when you kept it. Records after
  the last kept stamp may have been changed or cut off since. The verdict says so, and how many are there.
- The stamps belong to one log. When you start a new log yourself, start a new file of stamps.

### Keeping the stamps

```bash
python3 verify/keep.py <log.json> <rules.json> <stamps.txt> --new    # the first time, once
python3 verify/keep.py <log.json> <rules.json> <stamps.txt>          # every time after
```

It copies the log, checks the copy against the stamps kept so far, and only then adds the last one.
When the log is refused it adds nothing, says why on the error output and ends with exit code 1. When
`stamps.txt` is not there it stops: a file that went missing is not taken for a first time.

It protects you only when the agent cannot write three things: `stamps.txt`, your copy of the rules,
and this folder, which holds the programs that check. The agent sends nothing and holds no key for
it: the one who keeps the stamps comes and reads the log. A clock (cron) starts programs with a short
PATH: give it one that finds `python3`, `npx` and `go`, or "only 1 checker ran" and nothing is kept.
Where to run it, the fewest parts first:

| Who keeps the stamps | What it catches | What it does not |
|---|---|---|
| another user on the same machine, on a clock (cron) | every rewrite and every cut of what was kept, by a program that runs as the agent's user | a program that is root there; a change between two runs; the loss of the machine |
| another machine, which reads the log over the network | the same, also from root on the agent's machine | a change between two runs |
| a git remote that refuses forced pushes and deleted branches, when the log is committed and pushed there anyway | a rewrite of anything that was pushed, with no program to run (below) | records that were not pushed yet; whoever can change the settings of the remote |

Run it also before you sign an approval: you then sign on a log you have seen before.

What is not enough alone. A local git hook runs as the agent, which can skip it or rewrite the history.
A signed mail to yourself is a kept stamp when the agent cannot delete it: copy it into `stamps.txt`; it
needs a mail server and a key on the agent's side. A public timestamp shows that a stamp existed at a
time, not that it was the only one: two logs can both have one. It needs the receipts kept out of reach,
which is the same problem again, and it makes the stamp public.

The stamps out of the history of a git remote:

```bash
git fetch origin
git log --full-history --diff-filter=AM --format=%H origin/main -- log.json | while read -r c; do
  git show "$c:log.json" | python3 -c 'import json, sys; print(json.load(sys.stdin)["head"])'
done > stamps.txt
```

## Why three checkers

| Checker | Hashing | Signatures |
|---|---|---|
| Python | standard library | written out by hand in this repository |
| TypeScript | Node's built-in | Node's built-in |
| Go | standard library | standard library |

A fault in one, or in its libraries, would have to be matched by the same fault in the other two
for a bad log to pass. At least two must run; a single verdict is reported as "not verified".
A checker that is started and gives no verdict (it was killed, or cannot be built) is reported as "not
verified" too; one whose language is not on the machine is not started.

How independent they are, plainly:
- They are three implementations in three languages with different hashing and signature libraries.
- All three were written by one author from one specification, so a misreading of the spec would be shared.
- Each one calls the keeper and gate bricks of its own language. A log written by the Python keeper (as
  the XenHub tool does) is therefore re-checked in Python by the same code that wrote it. The TypeScript
  and Go verdicts are the ones that come from different code.
- The Lean checker shares no code with any keeper, nor with the other three, but it was written from the same specification.

## The Lean checker

`verify/lean/` (27 Dec 2026) is compiled from the Lean definitions that the gate's theorems are about.
The other checkers are tested against those rules. This one runs them.

```bash
curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --default-toolchain none
. ~/.elan/env && cd verify/lean && lake build
.lake/build/bin/uncode-verify <log.json> <rules.json> [<stamps.txt>]
```

The first build fetches Lean (3 GB on disk). It gives the line of JSON that `verify.py` gives, and from
then on `verify.sh` asks it too. What stands behind its "ok":

- **Proved** (`Verify/Proved.lean`), of the Lean function that decides, not of a model beside it. In a log it
  accepts, in one file or several: every stamp is the one worked out from its record and the stamp before
  it; every entry is a record, and within a file time does not go back; whatever is recorded as started, done or
  failed is recorded so by the one who asked for it, and the records before it hold the request and all
  its rule asks for (as many approvals as it wants, under different names and different keys, each
  permitted, none by the asker or under the asker's key, and the check), each signed where the rule
  has keys; and nothing is recorded as started twice.
- **Tested, not proved.** What those words stand for. No theorem says what a rule of the file or a record
  means, whose key a name has, or which words must be signed: get one of these wrong and the proofs still
  build. The same goes for SHA-256, Ed25519 and reading the JSON. Outside the theorems altogether: that the
  carry record is the one the file before it gives, that the head is the last stamp, the limits on numbers
  and depth (a number of more than 1000 characters is refused), finding the files, the kept stamps, the
  refusal of words that no stamp covers, and the reason it gives. `selftest.py` and `forge.py` compare it
  with the other three, and the official examples of SHA-256 and Ed25519 run at every build. Lean's compiler
  is trusted.
- **Not checked.** A file under `rolled`, as keepers wrote them from 7 to 25 Dec 2026 and no release did.
  It says "not checked", which is a refusal, so with it `verify.sh` does not verify such a log.

Of a carry record that is not right it says only that. On 27 Dec 2026, on 4 shared cores, a log of
100 000 unsigned records (50 MB) took it 2.5 to 2.8 s, and the other three 3.0 to 3.8 s. 2 000
signatures took it 5.8 to 6.9 s, as they took Python; TypeScript took 1.3 s and Go 0.3 s.

## What "verified" means, exactly

Every checker has established all of this, from the first record to the last:

1. **Nothing was changed, unless someone found two different records with the same SHA-256 stamp.** Each record carries the stamp of the one before it; the last stamp is the head. Nor does the file hold words that no stamp covers: a field beside the log or beside a sealed record, or a name given twice in one object, is refused (25 Dec 2026; until then a remark added that way left the head as it was and the log was "verified"). The keepers themselves still read past such words; only the checkers refuse them.
2. **Every record is well formed**, and time never runs backwards.
3. **Every step was allowed by the rules at that point**: a request names a known rule; an approval, denial or check refers to a request that exists and is still open.
4. **Approvals are real.** Each is by someone the rule lists, never by the requester, never twice by the same person, and, where the rule holds a key for them, carries a signature that matches that key and that exact request. Where the rule lists `askers` (13 Dec 2026), an approval, denial or check under the asker's own key is refused whatever name it carries.
5. **Enough people approved**: as many different ones as the rule asks for, before anything started. Where an approval says until when it is good (27 Dec 2026), it was still good at the time recorded for the start, and that end is part of what was signed. An approval that was taken back by a denial before the start started nothing.
6. **Where the rule wants a check**, someone other than the requester recorded a passing one, signed, before approval counted.
7. **No request is recorded as started twice, or as ended twice.** A start is recorded at most once, by the one who asked, and an end at most once. This is a statement about the records; what it says about the action itself is under "What it does not mean". (Until 8 Dec 2026 this point was headed "Nothing ran twice", which claimed more than a checker of records can know.)

Points 3 to 7 are the rules proved in Lean (`proofs/lean/Uncode/Level3.lean`); the checkers apply them, and the Lean checker runs them.

## What it does not mean

- **That the action was a good idea**, or that the evidence an approver read was true. It shows who decided, not whether they were right.
- **That the action happened once in the outside world, or at all.** The checkers read records, not the world. Three documented cases where the records and the world differ: a keeper asked for several tries may have attempted the effect up to that many times under one start (the outcome says how many); a tool declared repeatable may have been asked again as a new request after a kill, and run again; and a program that writes to the gate directly can record `done` on an allowed request with no `start` before it. What the keeper does by default: it records the start before the effect, tries once, and never acts again on a request it finds started, which a person then resolves. An effect on a system outside needs its own evidence there (a receipt, a reference) and its own rule for a second try.
- **That the log is complete**, unless you pass `--head`. A log with its newest records cut off, and the head moved back, is a valid shorter log. With `--kept` it is complete up to the last stamp you kept, and not known to be after it. Nor that this file is the only one: a copy of the start of a log is a valid shorter log. Rules that name their log (`log`, 25 Dec 2026) refuse it in a log of another name, where the request or its approval is signed. Under the same name only a stamp kept elsewhere tells, and only once the log has gone on: a copy that ends at the head you pinned has that same head and passes with `--head` too. So pin the head again after the start of the action is recorded.
- **That the rules file is the right one, unless the rules are stamped.** A log is checked against the rules you give. (A rules file that gives a name twice in one object is refused since 27 Dec 2026. Before, the last of the two counted: you could read a rule that asks for two people, and the log was verified under one below it that asks for none.) Under a rule that says `stamped` (24 Dec 2026) every request carries the stamp of the rule it was asked under, and every checker refuses the log when handed another rule; where the rule also lists `askers`, the asker's signature covers the stamp. Under any other rule, keep the rules, like the head, where the keeper cannot change them. Rules that name a log (`log`, 25 Dec 2026) say which log they are for. Read the name in the last line: it must be the log you were promised, and that you must know by another route than the one the rules came by. A copy of the start of a log, handed over with that log's own rules, is verified.
- **That a requester is who the name says, unless the rule lists `askers`.** Under such a rule every request carries the asker's signature for its place in the log, and every checker refuses a request without one, with a wrong one, or copied from another place (13 Dec 2026). A place is the records before it: the first records of a log, copied to begin another log, still check out there, the signed approvals among them too, unless the rule names its log and the other log has another name (25 Dec 2026). Under a rule without the list the requester is a typed name. The records of start and end are not signed under any rule, nor is their time: whoever writes the log can date a start back, as far as the record before it, to a moment when an approval was still good.
- **That the signature scheme or the hash is unbreakable.** The Lean theorems about an unchanged log assume a stamp under which no two different inputs ever give the same value (the hypothesis `hinj`). No real hash is like that: SHA-256 turns inputs of any length into 256 bits, so colliding inputs exist. What the industry relies on is weaker: that nobody can find a pair. So the theorems are not a proof about SHA-256. They prove that changing a log without detection takes a collision, and "unchanged" and "the true log" on this page mean: unless a SHA-256 collision was found. The same holds for signatures and forgery.

## Checking the checkers

```bash
python3 verify/selftest.py
python3 verify/forge.py        # or: verify/forge.py <first seed> <how many logs>
```

`forge.py` (24 Dec 2026) draws rules and logs at random, changes the records and seals them again, or
changes the rules, half the time signing again as one who holds every key (27 Dec 2026), and requires the checkers to say the same about each: the verdict, the reason,
the place, the head and the counts. That shows that they agree, not that they are right. `selftest.py`
holds the cases whose answer is known.

`selftest.py` takes the sample log and forges it the way a tamperer would (a changed amount, an altered or
borrowed signature, an approval moved before its request, a start recorded twice, time run
backwards, a different key, a stricter rule, records cut off) with every stamp recomputed, and
requires every checker to refuse each one. First 13 checks: the good log is accepted with its head and
without, ten forgeries are refused, and the known limit is shown: with the newest record cut off and no
`--head`, every checker accepts the log. Three more try a rule with a null or a misspelled name in it, six put words into the file that no stamp covers (25 Dec 2026), two give a name twice in the rules file, one is an approval that nobody signed under a key that fits every text, and five are a head that is not the last stamp, a second object after the log, a limit no keeper takes, a time with a figure more, and half a character under the stamp of another (27 Dec 2026). Then approvals that end, and a denial after an approval (27 Dec 2026): 14 logs in one file and 8 in two, among them a start in the last second and one a second later, an end moved, added or left out under the signature, an end that is no time, one of two approvals over, the same person again, and a start after the approval was taken back. Then a log with signed requests (13 Dec 2026): it is accepted, and nine forgeries of it are refused by every checker (the request's signature removed or altered, the amount or the name changed under it, the request copied or moved to another place, and rules that do not list the asker, give the asker the approver's key, or hold a list where the table should be). Then four short logs (27 Dec 2026): one key approves under two names, the asker approves under a second name, and a denial and a check are signed by nobody. Then a log under stamped rules (24 Dec 2026): it is accepted, also when another rule is changed or added, and seven forgeries are refused by every checker (the rule with an approver added, with one approval less, without its stamp flag or wanting approval where it did not; a stamp removed or altered; a signed request restamped for the changed rule). It also shows the known limit: an unsigned request restamped and sealed again is accepted unless the head is pinned. Then a log whose rule names it (25 Dec 2026): it is accepted, and fifteen forgeries are refused by every checker, each for the reason expected (the first request, alone or with its approval, copied into a new log of another name; the same for a log whose first record is an unsigned request; the whole log judged by the rules of another; the copied request restamped for the other log; the same rules without the name; one table of rules that names two logs; a name on a rule that is not stamped; an empty name; a name that is not valid text; the name of the field in other letters, on a rule with a name and on one without; the approved request written by hand into a carry record, with its own stamp and with the other one). It shows the known limit too: under the same name the copy is accepted, unless the head was pinned after the log went on. A log in several files whose carried request has a stamp is accepted, and refused against a changed rule or with the carried stamp removed or altered. For a log in several files the carry record is forged and the file sealed again, or an older file is changed or removed: each forgery is to be refused by the TypeScript and the Go checker in the words of the Python one. The same log is also handed over through a link (27 Dec 2026). Last, stamps kept earlier (25 Dec 2026): a log that went on since is accepted by every checker, a log written anew by the rules is refused by every checker in the same words, in one file and in several, and a stamp or a file of stamps that cannot be read is never passed over; and `keep.py` is run through a first time, a longer log, a log written anew and a pipe in its place.
