# SPEC: keeper

## Purpose
Keep a gate's log in a file, so that programs and people can share one gate across runs and
machines. The gate (level 3) decides; the keeper remembers, lets one writer in at a time, supplies
the clock and the key, and carries the pattern for acting on the outside world at most once.

## Interface (pseudocode)
```
init(path, limit?)                                     creates an empty log; refused when the file exists
open_log(path, limit?)             → created?          makes sure a log is there: creates an empty one if missing, never replaces one
set_limit(path, limit)                                 after how many records the log goes on in a new file (see "A log in several files")
parts(path)                        → list of logs      every file of the log, oldest first
lock_owner(path)                   → { pid, host, at, alive } or nothing     who holds the lock
clear_dead_lock(path)              → cleared?          removes a lock left by a process on this machine that is gone
load(path)                         → log               checks the log against its recorded head
save(path, log)
update(path, change, rules?)       → log               load, change, save, one writer at a time; with the rules it may roll the log over
now(log, at?)                      → text              UTC time for the next record, never before the last one

request(path, rules, who, what, rule, data?, at?, secret?) → request id      signed by the asker when a secret key is given (gate SPEC, "Signed requests")
answer(path, rules, kind, id, who, secret?, at?, until?) → request           kind: "approve" or "deny"; signed when a secret key is given; until: the last time an approval is good
check(path, rules, id, who, run, secret?, at?)          → request            run(request) returns (passed, evidence); recorded, signed when a key is given
act(path, rules, id, effect, at?, tries?)               → { ok, result } or { ok, reason }       tries: { attempts, wait }, one attempt when left out
resolve(path, rules, id, who, done: found | failed: why, at?)  → request     exactly one of the two, given by name; both, or neither, is refused

submit(inbox, who, what, rule, data?, at?)               → slip id            writes one small file; does not touch the log
slips(inbox)                                            → the slips waiting
ingest(path, rules, inbox, accept?, at?)                → { taken, refused, known }   the keeper takes the slips into the log

requests(path, rules)              → list of requests  (as level 3 gate `requests`)
pending(path, rules, at?)          → those waiting, allowed or started, as they stand now: one whose approval has run out waits again
find(path, rules, id prefix)       → the one request whose id starts with it (at least 6 characters)
audit(path, rules)                 → { ok, at, reason }

Where:
  the file is JSON: { "log": [ { "entry", "prev", "seal" }, ... ], "head": "<64 hex>" }
  it may name a limit, and a file that goes on from another has "goes_on" where this has "log": see "A log in several files"
  rules are level 3 gate rules; as a file: { "<rule>": { "approval", "approvers", "needs", "keys",
    "check", "checkers", "askers", "stamped", "log" } }, each field as the gate SPEC names it
```

## Behavior
- **The file is the same in every language.** A log written by one implementation is loaded,
  audited and continued by the others, and the same steps at the same times give the same head.
- `load` refuses a file that is not a log, and one whose head does not match its links ("the log
  was cut or its head changed"). No function writes to such a file.
- `save` writes a new file and renames it over the old one, so the file is the old log or the new
  one, never half of each. The four steps, and what they give, are the storage contract
  (`specs/level-neg2/STORAGE.md`).
- `update` takes a lock file beside the log (`<path>.lock`). A second writer waits, by default up
  to 5 seconds, then gives up with a message that names the lock. A lock left by a dead process is
  reported, never broken automatically. The lock file says who took it (`{"pid", "host", "at", "ns",
  "start", "token"}`, the same in the three languages; `ns` and `token` since 6 Dec 2026, see the
  section of that day; `start` since 24 Dec 2026). A lock whose owner was a process on this machine that is no
  longer running is reported at once, without the wait, and `clear_dead_lock(path)` removes exactly
  such a lock and no other: the program, or a person, decides to call it. The log is safe either
  way: a writer that died before its save changed nothing.
- `init` and `open_log` make the log appear whole or not at all, and never replace a log that is
  there, however many programs start at the same moment. A program that may be the first to run
  calls `open_log(path)` once before anything else; the other calls refuse a path with no log.
  A program killed in the instant it creates the log can leave a `<path>.new.<numbers>` file beside
  it (seen in 2 of 56 kills of the release bot example). It is never read and can be deleted. When `change` fails nothing is saved and the lock is released.
- `now` is the clock, but never earlier than the last record, so a machine whose clock jumps back
  cannot make the log refuse its own next record.
- `act` is the at-most-once pattern:
  1. refused unless the request is allowed; a request already started is refused with "it will not be run again";
  2. "start" is written and saved;
  3. `effect` runs, outside the lock, and gets the request;
  4. its result is saved as "done", or its error as "fail".
  If the process dies in step 3, the request stays started. A person finds out what happened and
  calls `resolve`, which records done (with who resolved it) or failed.
- **Slips: asking from somewhere else.** The lock orders writers on one disk. A party on another
  machine, or on another branch of a repository, does not write the log at all: it writes a slip
  with `submit`. A slip is a JSON file {who, what, rule, data, asked_at} named after the first 16
  characters of the level 0 hash of its content. So two parties never write the same file, the
  same slip written twice is one file, and copies of a folder of slips merge without conflict.
  Only the keeper of the log calls `ingest`: each slip becomes one request whose data is
  {slip, asked_at, payload}, dated when it was taken in, and its file is removed. A slip already
  in the log is not taken twice: it is dropped before `accept` is asked, so a slip that comes
  round again after a merge is not reported as a refusal. A slip is refused when it is not a slip,
  when its name no longer matches its content (it was edited), when the gate refuses it (unknown
  rule), or when `accept` returns a reason. A refused slip is removed, and a note
  `<name>.refused.json` with the reason stands in its place. When the gate or `accept` refused it,
  the note also holds the slip. When it is not a slip, was edited, is larger than 1 MB or holds a
  value no log may hold, the note says `"slip": null`: what the file said is not kept. `ingest` stops
  without touching the inbox when the log itself cannot be read or was cut, and (6 Dec 2026) when
  the lock cannot be taken or the log cannot be saved: a slip is refused only for what is wrong
  with the slip.
- `check` runs `run` outside the lock, then records what it returned as a gate check by `who`.
  Python also has `run_command(command, cwd?, timeout?)`: it runs a shell command and returns
  (exit code is 0, evidence), the evidence being the command, the exit code, the SHA-256 of all it
  printed and the last 400 characters. A command that does not end in time fails with exit −1.
- `answer` with a secret key signs the approval message of the gate; the gate checks it against
  the public key in the rules. With `until` the approval has an end (gate SPEC, "An approval may have
  an end"; 27 Dec 2026). Refused before anything is written: an `until` on a no, one that is not a
  time, one that is over already. Go has `ApproveUntil` for it. `requests`, `pending`, `find` and the
  request an action is run for tell where each request stands now, not at the last record.
- Errors from the gate and the record pass through with their reason.

## What the pseudocode leaves open (added after the first outside use, 24 Nov 2026)
- **`act` raises when it refuses.** `{ ok: false, reason }` means the effect itself failed and that was recorded. A request that is waiting, denied, already started, done or failed makes `act` raise (Python and TypeScript) or return an error (Go).
- **Tries belong to the keeper, never around `act`.** A recorded failure is final: the gate never starts that request again, so a second `act` is refused. Ask `act` for several tries instead (below).
- **`act` blocks** while it holds the lock, saves and runs the effect. Under asyncio, run it in a thread.
- **`ingest` returns** `taken`: a list of `{slip, id}` (the slip's id and the new request's id); `refused`: a list of `{file, reason}`; `known`: a number. Since 6 Dec 2026 also `skipped`: a list of `{file, reason}`, there only when a slip had to be left where it is: because the note of its refusal could not be written, or (7 Dec 2026) because the slip is in the log and the folder of the log could not be synced.
- **`audit`'s `at`** is the position in the log of the first entry that should not be there, or −1 when the log is sound.
- **A slip's id is not the request's id.** The request made from a slip carries it as `data.slip`.
- **Two identical slips in the same second are one slip**, because the name comes from the content and the content holds the time to the second. To ask for the same thing twice, make `data` differ.
- **`ingest` takes slips in name order**, not in the order they were asked; `data.asked_at` keeps when each was asked.
- **Keys.** `keygen(keyfile)` makes a signing key, writes the secret to the file (readable by its owner only) and returns the public key; `read_key(keyfile)` reads the secret. The public key goes into the rules as `keys: { "<who>": "<public key>" }` (Python; the other languages take the key as text).

`examples/errand-runner/` is a whole program in Python that uses all of this.

## Several tries (added 24 Nov 2026, after the first outside use)
`act` takes an optional number of attempts and a wait between them: Python `act(..., attempts=3, wait_ms=10)`, TypeScript `act(..., at, { attempts: 3, waitMs: 10 })`, Go `ActWith(..., Tries{Attempts: 3, Wait: ...}, at...)`.
- "Start" is written once. When the effect fails it is tried again, up to `attempts` times in all, with the wait in between. The first success ends the tries and is recorded as done.
- When every try failed, the last error is recorded as the failure, with "(after N attempts)" added, and the request is final as before.
- The outcome then also says how many attempts were made.
- **Asking for more than one try is the caller's promise that a failed attempt leaves the outside world as it was.** The keeper cannot check it. "At most once" becomes "at most `attempts` times, in one go".
- A process that dies during the tries leaves the request started. It is not tried again; a person resolves it.
- An attempts value that is not a whole number of at least 1 means one attempt. With one attempt the log is the same, to the last stamp, as without the option.
- The same tries at the same times give the same log in the three languages.

## The Python names
```python
from uncode import keeper                       # raises keeper.KeeperError, always with a sentence
keeper.open_log(path, limit=None) -> bool       # call once at start; True when this call created the log
keeper.init(path, limit=None)                   # as open_log, but refuses a path that exists
keeper.read_rules(path) -> rules                # the rules in a JSON file; refuses one that gives a name twice
keeper.set_limit(path, limit)                   # a whole number of at least 2, 0 for never, None to take it away
keeper.parts(path) -> [log, ...]                # every file of a log in several files, oldest first
keeper.load(path, rolled=False) -> log          # rolled=True: also the newest file of a log in several files
keeper.update(path, change, wait=5.0, rules=None) -> log   # with rules: may be handed the newest file alone, and may roll over
keeper.request(path, rules, who, what, rule, data=None, at=None, secret=None) -> str   # secret: the asker's key; the request is signed for the head it is added to
keeper.sign_request(log, who, what, rule, when, data, secret, rules=None) -> signature   # the same signature, for a caller that adds the record itself; with the rules, the stamp of a stamped rule is signed too
keeper.answer(path, rules, kind, prefix, who, secret=None, at=None, until=None) -> dict   # kind: "approve" | "deny"; until: the last time a yes is good
keeper.act(path, rules, prefix, effect, at=None, attempts=1, wait_ms=0) -> dict   # {"ok": True, "result"} | {"ok": False, "reason"}
keeper.resolve(path, rules, prefix, who, *, done=None, failed=None, at=None) -> dict
keeper.requests(path, rules) / pending(path, rules) / find(path, rules, prefix) / audit(path, rules)
keeper.lock_owner(path) -> dict | None ; keeper.clear_dead_lock(path) -> bool
keeper.running(path, prefix, rules=None) -> True | False | None   # is a live process carrying the request out now?
keeper.submit(inbox, who, what, rule, data=None, at=None) -> slip id        # on another machine; never touches the log
keeper.slips(inbox) -> [{"id", "file", "slip"}] or [{"file", "problem"}]
keeper.ingest(path, rules, inbox, accept=None, at=None) -> {"taken": [{"slip", "id"}], "refused": [{"file", "reason"}], "known": n}
#   accept(slip) is given the slip {"who", "what", "rule", "data", "asked_at"} and returns None to take it,
#   or a reason (text) to refuse it. It is called one slip at a time, so it may read the log and see the
#   slips taken earlier in the same ingest. A slip taken becomes a request with data {"slip", "asked_at", "payload"}.
keeper.keygen(keyfile) -> public key ; keeper.read_key(keyfile) -> secret key
```

The command `pending` is what an approver reads. It shows the whole text of each request and, on a
line of its own, its data: for a call of the toolbox that is the tool's arguments. Control characters
and format characters nobody can see (all but the two joiners that some scripts and emoji need) come
out as `\u` escapes. `requests` still cuts a text at 70 characters, and says so. (25 Dec 2026)

`rules` is a plain dict, the gate's: read a rules file with `read_rules`. `prefix` is a request id or the start of one.

`read_rules(path)` (TypeScript `readRules`, Go `ReadRules`) gives the rules in a JSON file and refuses a
file that cannot be read, that holds no object, or that gives a name twice in one object, at any depth.
A JSON reader keeps the last of two and says nothing, so under a file whose first rule `pay` asks for
two people and whose second asks nobody, everything was paid at once. The keeper's own command and the
three checkers of `verify/` read their rules this way. Whether each rule makes sense is asked where it
is used, by the gate; Go, where a rule is typed, asks it here. (Until 27 Dec 2026 this line said to
read the file with `json.load`.)

## Where it exists
| Language | |
|---|---|
| Python | the brick, and a command: `init`, `request`, `submit`, `ingest`, `pending`, `requests`, `check`, `approve`, `deny`, `start`, `done`, `fail`, `resolve`, `audit`, `keygen`. From a checkout: `python3 implementations/python/level-4/keeper/__init__.py`; with the package installed: `python -m uncode.keeper`. `start`, `done` and `fail` are written under the asker's name and refuse another name after `--as`; a person who says how a request left started ended uses `resolve` |
| TypeScript, Go | the brick (`openLog`, `readRules`, `lockOwner`, `clearDeadLock`; `OpenLog`, `ReadRules`, `LockOwner`, `ClearDeadLock`) |
| Rust | the keeper is not written: the standard library has no JSON, and this workspace takes no dependencies. The five models its rules are proved on are (`level-4/src/keeper.rs`) |
| lunna | the keeper is not written: lunna cannot read or write files, by design. The five models are (`level-4/keeper.lunna`) |

The `ingest` command prints one line for each slip taken, refused or skipped, and counts each in its last line; the skipped ones are named since 7 Dec 2026 (row 663).

## What it does not do
- **One keeper.** The lock orders writers on one disk, and slips let any number of others ask. But
  the log itself is written in one place. Two keepers writing two copies of the same log is not
  supported: one of them must become an asker.
- **A slip is not signed.** It says who asks; nothing proves it. What needs proof (a check, an
  approval) is signed at the keeper's end. Under a rule that lists `askers` (13 Dec 2026) a
  request must be signed for its place in the log, which a slip cannot know, so `ingest` refuses
  such a slip with "gate: bad signature". An asker under such a rule calls `request` with its key
  (Python: `secret=`, or `--key <key file>` on the command line; TypeScript: the last argument;
  Go: `RequestSigned`).
- **It is not built for a long log, unless the log is given a limit** (7 Dec 2026: see "A log in
  several files" below; in Python, TypeScript and Go, and also for a log a toolbox or a kept machine uses).
  What follows is a log in one file. Every write reads the whole file, checks every link and writes the whole file again; that check is what "no function writes to a cut log" rests on. Measured in Python: 0.002 s for a request and its act on an empty log, 0.03 s at 100 calls, 0.13 s at 400. Kept as it is (25 Nov 2026): an agent's tool calls take longer than that, and a faster format would change the one file three languages and three checkers share.
  Measured again on 29 Nov 2026, one write (a request) on a log already holding that many records,
  in each language, on this machine:

  | records | file | Python | TypeScript | Go |
  |---|---|---|---|---|
  | 1,000 | 0.4 MB | 23 ms | 32 ms | 19 ms |
  | 5,000 | 1.9 MB | 129 ms | 91 ms | 69 ms |
  | 20,000 | 7.5 MB | 591 ms | 290 ms | 292 ms |
  | 50,000 | 18.7 MB | 1,573 ms | 640 ms | 755 ms |

  It grows in a straight line with the log, about 30 µs (Python) or 15 µs (TypeScript, Go) per
  record per write. A tool call is three records (request, start, done), so an agent making one
  call a second reaches 50,000 records in under five hours, and a write then takes most of a
  second, during which every other writer waits. Set a limit well before that: at a few thousand
  records for a busy agent.
- **It does not protect the file.** Whoever can write the file can cut the log and the head
  together. Keep a copy of the head elsewhere (a git history that is pushed does this). How, and
  the check of a log against stamps kept earlier: `verify/README.md`, "A stamp kept earlier".
- **`run_command` runs what it is given**, in a shell, with the permissions of whoever runs the
  keeper. Read a command someone else proposed before running it.
- **At most once, not exactly once**, as in the gate.
- **No proof of the file system.** Its own rules are proved on models (see "Rules proved" below). Atomic rename and file locks are promises of the operating system, not
  theorems. What the keeper adds to the gate is tested, including four writers at once and a log
  passed between three languages. The rule it relies on, at most one start, is proved at level 3.

## A log in several files (7 Dec 2026)

Every call loads, checks and rewrites the whole file, so a call costs time that grows with the
log (`reports/measurements/2026-12-07.md`: 0.38 s for one request at 10 000 records in Python).
The owner decided on 7 Dec 2026 that a keeper goes on in a new file once its log is long. This
section is that design. It is in the keepers, gates and checkers of Python, TypeScript and Go
(all three since 7 Dec 2026). Rust and lunna have the gate and a model of the keeper that touches
no file.

### The limit, and where it is kept
A log rolls over when its file names a limit and holds that many records. The limit is a third
name in the file of the log, beside `log` and `head`: `{"log": [...], "head": "...", "limit": 1000}`.

- `init(path, limit)` and `open_log(path, limit)` give it to a log they create; `set_limit(path, limit)`
  sets it on a log that exists (`None` takes it away). The command: `init --limit <records>`.
- A limit is a whole number of at least 2, or 0 for "never". Any other value is refused, and a
  file that names one is not read ("cannot read a log from ...").
- Every save of this keeper keeps the limit, and a roll-over gives it to the new file.
- Why there: it is the one place that every keeper and every checker already reads, it travels
  with the log when the log is copied, and it needs no second file to keep in step. The rules file
  was not used because its names are the names of rules. The first record was not used because a
  log would then start with a record no older keeper knows.
- The limit is outside the stamps. It says when a writer rolls over and nothing else: a checker
  does not read it, and files of any length check out. Whoever can change it can change the log.
- A keeper from before 7 Dec 2026 that saves the log writes `log` and `head` and drops the limit.
  The log then stops rolling over until the limit is set again; nothing else follows.

**The default is not switched on.** The owner's default is 1 000 records. A log whose file names
no limit never rolls over (`DEFAULT_LIMIT = None` in the Python keeper, 0 in TypeScript and Go).
The first reason is gone: the toolbox and the kept machine of level 5 read the whole history
from the one file, and since 7 Dec 2026 they read a log in several files in Python, TypeScript
and Go (their SPECs, "A log in several files"). What is left is the owner's word: switching the
default on changes every log that names no limit, and that has not been decided. The plain
`load` and `update` still refuse a rolled log, so that code written for one file stops with an
error on such a log and does not misread it.

### The files
The newest file has the name of the log. The older files stand beside it: `<log>.1` is the
first, `<log>.2` the second, and so on. An older file is never written again and never removed.

- The first file is what it always was: `{"log": [...], "head"}`.
- A file that goes on from another is `{"goes_on": [...], "head"}`: the same list of links under
  another name, because of older keepers (see below). Its first record is a carry record. A file
  written from 7 to 25 Dec 2026 has `rolled` for `goes_on`, and its carry record is of the second form.
- Each file is a whole chain of its own: its first link starts from the fixed starting value,
  and its `head` is its last stamp. Each is saved whole, by the four steps of every save.

### The carry record
The first record of a file that goes on from another. It is a level 2 record: who `keeper`,
what `carry`, rule `carry`, and the time of the last record of the file before it, so time does
not run backwards across files. Its detail:

```
{ "kind": "carry",
  "file": 2,                      the number of the file before this one: <log>.2
  "from": "<64 hex>",             the last stamp of that file: the link
  "first": "<64 hex>",            the stamp of the first record of that file: the way back
  "records": 2000,                how many records the files before this one hold, carry records included
  "open": [ { id, who, what, rule, when, data, status, approvals, checked, stamp?, until? }, ... ],
  "ended": [ { id, who, rule, how, key?, machine?, slip? }, ... ] }
```

`open` is every request that is waiting, allowed or started, in full. `ended` is one row for each
request that ended (done, failed or denied) in the file before this one, and in no older file. One whole
example, the carry record of the third file of a log where `agent:a` called a tool twice with a
key, the second time in file 2, and made two steps of the machine `run` in file 2:

```
{"kind":"carry","file":2,"from":"<64 hex>","first":"<64 hex>","records":14,"open":[],
 "ended":[{"id":"<id>","who":"agent:a","rule":"notes","how":"done","key":"k2"},
          {"id":"<id>","who":"agent:a","rule":"notes","how":"done","machine":"run"},
          {"id":"<id>","who":"agent:a","rule":"notes","how":"done","machine":"run"}]}
```

This is the third form (26 Dec 2026). The first and the second are below ("The keys and the machines"),
and why there is a third is in "The third form".

What it holds was settled by listing everything a call reads from the log:

| What a call reads from the log | Who reads it | In the carry records |
|---|---|---|
| of each request: who asked, its rule, its status, who approved, the last check | the gate, for every record it judges | `open`, in full, for a request that is waiting, allowed or started |
| of each request: what, when, data | `find`, `requests`, `pending`; the request handed to the effect of `act` and to the check of `check` | `open`, in full |
| of a finished request (done, failed, denied): that it exists, its rule, how it ended | the gate, to refuse a record that names it, with the reason | `ended`, of the carry record after the file it ended in: `id`, `rule`, `how` |
| the time of the last record | `now`, and the record brick ("time goes backwards") | the time of the carry record |
| the last stamp | every new stamp; the id of a request | `from`, sealed into the first stamp of the new file |
| that the first record of an older file is the one that was written | whoever goes back through the carry records | `first`, sealed with the rest |
| which slips were taken | `ingest`, so that a slip that comes round again is not taken twice | `slip` of its row in `ended`; a slip whose request is open is in `open` |
| how many records there are | the `audit` command | `records` |
| which finished requests were asked with a key, and where each ended | the toolbox and the kept machine of level 5, for a call or an event that names a key | `who` and `key` of its row in `ended`; the file is the `file` of that carry record. The result itself stays in that file |
| the last step of a machine, and how many steps it made | the kept machine of level 5 | `who` and `machine` of the rows in `ended` that are done: the last of them in the newest carry record that has one, and how many there are in all. The state and the context stay in that file |

The carry record is a function of the rules and of the file before it, and of nothing else: the
same file and rules give the same carry record, to the stamp. That is what lets a checker
compute it again.

How `ended` is computed, in the three languages, from the rules and the file before (`old`): the requests
of `old` are taken as `gate.requests(rules, old)` gives them, those carried open into `old` first, in the
order of its carry record, then those asked in `old`, in the order they were asked. Each that is finished
gives a row, in that order: `id`, `who`, `rule`, and `how` it ended. When its `data` is an object, the row
has `key` when `data.key` is a text, `machine` when `data.machine` is a text, and `slip` when the request
was made of a slip (`ingest`).

It is well formed only when: `ended` is a list of rows with exactly these names; `first`, `id` and `slip` are 64
hex characters; `who` and `rule` are texts that are not empty, `key` and `machine` texts; `how` is `done`,
`failed` or `denied`; no id stands twice, in `ended` or in `open`; and it has none of the fields of the
second form. A file whose carry record is not well formed, or whose records stand under the name of the
other form, is not read: "keeper: <path> does not hold a log".

### The keys and the machines (7 Dec 2026, Python, Go and TypeScript)
**This is the second form.** Keepers wrote it from 7 to 25 Dec 2026, no release did, and every keeper and
checker still reads it, in files whose records stand under `rolled`. In place of `ended` it has four
fields that name every finished request of all the files before:

```
  "finished": { "<rule>": { "done": [ids], "failed": [ids], "denied": [ids] } },
  "slips": [ids],
  "keys": { "<who>": { "<key>": [ ["<id>", 1], ["<id>", 2] ] } },
  "machines": { "<who>": { "<machine>": { "last": "<id>", "file": 2, "steps": 2 } } }
```

`finished` holds the ids in text order, under the rule and the ending; `slips` the ids of the slips whose
requests are finished, in text order. The rest of this section was written for that form, and what it
says is still so of the files that have it.

Until this change the toolbox and the kept machine of level 5 read every older file once in each
process, to find the calls of a key and the steps of a machine. With these two fields the first
call of a process reads the newest file and at most the older file a field names (see their
specs for the counts).

How they are computed, in the three languages, from the rules and the file before (`old`):

1. The number of the file before: `number` = the `file` of the carry record of `old`, plus 1; 1
   when `old` has no carry record.
2. `keys` and `machines` start as copies of those of the carry record of `old`; both empty when
   it has none.
3. The requests of `old` are taken as `gate.requests(rules, old)` gives them: those carried open
   into `old` first, in the order of its carry record, then those asked in `old`, in the order
   they were asked. For each that is finished (done, failed or denied) and whose `data` is an
   object:
   - when `data.key` is a text: `[id, number]` is added at the end of `keys[who][data.key]`;
   - when the request is done and `data.machine` is a text: `machines[who][data.machine]`
     becomes `{last: id, file: number, steps: steps before + 1}`.
4. A request that is still open is in neither: it is in `open`, in full, and enters the fields
   of the carry record after the file it ends in. An asker or a key with nothing under it is not
   written: both fields are `{}` on a log that never used a key or a machine.

The keeper knows nothing of tools or machines: it reads two names of `data`, as it reads the
data of a slip. A request with a text `key` is under `keys` whoever wrote it.

A carry record is well formed only when: `keys` is an object; no asker is the empty text; each
asker holds an object that is not empty; each key holds a list that is not empty of pairs
`[id, file]`, the id 64 hex characters, the file a whole number written without a fraction, from
1 to the `file` of the carry record, and the files of one key never go down. `machines` is an
object; each asker holds an object that is not empty; each machine holds exactly `last`, `file`
and `steps`: an id, a file as above, and a whole number of at least 1. A file whose carry record
is not well formed is not read: "keeper: <path> does not hold a log".

**Choices made where the task was silent** (class B):
- The pairs of one key are in the order the requests ended: by file, and inside one file in the
  order of step 3. That is the order they were asked in, except when a later request of a key
  ended in an earlier file than an earlier one. The toolbox never writes that: it asks again
  under a key only when the request before has ended.
- The last step of a machine is the last one done in the order of step 3, of the newest file
  that has one. On a log in one file the kept machine takes the last step in the order asked.
  The two differ only when a step asked in one file is done in a later one after a step asked
  later was done; the kept machine cannot write that, since a step is three records written
  together.
- A step that failed, or was denied, is not a step: it is under `keys` when it has a key, and
  not counted in `machines`.
- **The first form is refused.** A log rolled over on the morning of 7 Dec 2026 has carry
  records without `keys` and `machines`. No release wrote that form. This keeper does not read
  it and does not convert it: "keeper: <path> starts with a carry record of the first form,
  without "keys" and "machines": no released keeper wrote that form, and this keeper does not
  read it". Python, Go and TypeScript say the same words. A carry record with one of the two fields and not
  the other is not well formed ("does not hold a log").

**Rust and lunna (7 Dec 2026).** Neither has a file keeper, so neither writes a carry record or
computes the two fields. What reads a log there is the gate, and their gates do what the Python
keeper does when it reads a file. A carry record with neither `keys` nor `machines` is refused
by name, before anything else is asked of it: `audit` gives record 0 and the reason "starts with
a carry record of the first form, without "keys" and "machines": no released keeper wrote that
form, and this keeper does not read it", the words of Python and Go without the path. A carry
record whose `file` is not a whole number of at least 1, or whose `keys` or `machines` are not
well formed by the rules above, or that has one of the two fields and not the other, is "carry
record is not well formed". A call on either log is "gate: the log does not check out". A
carry record of the second form is read as before: the gate takes nothing from the two fields.
Tested against these rules, in `implementations/rust/level-3/src/gate.rs` (28 ways a carry
record is not well formed in `keys`, `machines` or `file`) and
`implementations/lunna/level-3/gate.lunna` (35 ways).

Two things differ, and both are choices (class B). The Python and Go gates do not look at the
two fields, their keepers do: a carry record of the first form handed straight to the Python
gate, with no file, is still read by it. And in Rust a number is one kind of value, so a file
written `2.0` is the file 2 there; lunna tells the two apart and refuses it, as Python and Go do.

What it costs, measured (7 Dec 2026, the machine of the measurements, by hand with the method
of `scripts/measure.py`: 2 warm-ups, the median of 7, smallest and largest; each run a new
process; the time taken inside it, from making the toolbox to the answer). A log of 10 012
records in 11 files, limit 1 000, written by 3 334 tool calls of `agent:a`, each with a key of
its own. The first call of a new process:

| The call | Before (the morning's form) | After (with `keys` and `machines`) |
|---|---|---|
| a key whose call finished in the first file | 120 ms (111 to 154); 15 reads, of all 11 files | 163 ms (157 to 173); 5 reads, of the newest file and `<log>.1` |
| a key whose call finished in the fifth file | 146 ms (117 to 186); 15 reads, of all 11 files | 236 ms (181 to 287); 5 reads, of the newest file and `<log>.5` |
| a new key (the call asks, starts and ends: three writes) | 231 ms (198 to 261); 17 reads, of all 11 files | 430 ms (389 to 600); 6 reads, of the newest file alone |

**So the files and the records read are bounded, and the time is not better: on this log it is
worse**, by a third for an old key and by nearly double for a new one. The reason was measured
with a profile: a call reads the newest file 4 to 6 times, and each read checks its stamps,
which hashes the whole carry record again: checking the newest file is five sixths of the time
of a call, and the hashing alone more than half. Every
finished call with a key of its own adds 81 characters to the carry record as it is hashed (135
in the file, which is written with line breaks), on top of the 68 it had: the carry record of
this log went from 0.22 MB to 0.49 MB as hashed, the newest file from 0.26 MB to 0.71 MB. Reading
ten older files once, which the morning's form did without checking their stamps, cost less than
that. Nothing measured here says the new form becomes faster on a longer log of this kind: both
grow with the history, the morning's form by one more file to read for each 1 000 records, the
new form by a larger carry record. It should cost less where keys are few or used again, and for a machine, whose entry does not grow with
its steps; that was not measured. What would make it faster was not built: checking
the newest file once in a call and not at each read, which changes how the keeper and the
toolbox read and was not in this task; or a carry record that does not hold every finished
request of the whole history, which is another format than the one asked for.

### The third form (26 Dec 2026)
A carry record of the second form names every finished request there ever was, so it is as long as the
history, and the files together grow with its square. On a log of 20 000 calls (61 files) the carry
records were 122 of the 158 MB, and the first action of a process, which checks every file, took over
4 s (`BUGS.md`, rows 848 and 849). The third form names only what ended in the file before it. The same
log is 31 MB, and what a first action costs grows in step with the history and no faster.

**Walking back.** What the newest carry record does not name, an older one does. So whoever needs a
finished request goes from the newest file to the carry record of the file before it, and so on, down to
the first file. A carry record of the second form names everything before it, and there the way ends.
(The names are all there. The way to a file goes on: "Past a record of the second form", below.)

- Who walks: the toolbox and the kept machine, for a key, for the last step of a machine and for how many
  steps it made; `ingest`, for a slip; `find`, unless it is given the whole id of a request in the newest file; and a
  `start`, a `done`, an answer or a `resolve` on such a request, to say why it is refused. A plain
  `request`, an answer to an open request and `pending` read the newest file alone.
- Of each older file only the start, with its first record, and the last 200 bytes, with its last stamp, are
  read. Both stamps must be the ones the carry record after it names, `first` and `from`, and the first record
  must have its own seal: otherwise `keeper: <log>.<n>: broken link at its first record: the carry record was
  changed`, or `does not start with the record the file after it names: it was changed, cut or replaced`. A file that
  is laid out in another way than keepers write it is read whole. What was read is held for that one call.
- **The newest file vouches for the way back.** It is checked whole by the gate before anything is believed,
  its first record names the first record of the file before it, that one the next, and so on. So one row
  taken out of an older `ended` is found also when that record is sealed again. The first draft of this form
  had no `first`: each older carry record was believed for its own seal, and a second reader showed that a
  call with a key could then run twice, a slip be taken twice and a machine step from the wrong state, with
  a good audit after the file was put back. It was found before the form was in any `main`.
- **A file whose records are used is read whole and every seal of it checked** (what a key was asked with, the
  last step of a machine): otherwise `keeper: <log>.<n>: broken link at record <i>: the file was changed`.
  Before, its last stamp alone was compared (`BUGS.md`, row 851).
  Of a carry record of the second form found on the way the shape of `finished` is asked too, which for the
  newest file the gate asks: otherwise "does not hold a log".
- **Past a record of the second form** (27 Dec 2026). Such a record gives the number of the file a request ended
  in. It does not give that file's last stamp, nor the stamp of the first record of the file before it. So
  whoever needs a file further back reads each file whole, from there down to it. A file that ends at the stamp
  the one after it names, and has every seal, is the one the log goes on from, and so the stamp its own first
  record names is right too. That there is only one such way back is `keeper_roll_the_newest_carry_pins_every_carry`,
  read for whole files, each naming the last stamp of the one before it. A process keeps those stamps, two for
  each file, and takes them from the check before an action when there was one. Until then a file so far back had
  only its own word: written anew, every seal of it, it was believed (`BUGS.md`, row 855).
- **An older file that is missing now stops a call with a key**, an `ingest`, and a `find` that has to go
  past it, also when the file has nothing to do with the key; with the second form the newest file told, and
  since 27 Dec 2026 a missing file stops whoever needs one further back.
  `act` has refused it since 25 Dec 2026.
- The words of a refusal are those of a log in one file: the gate is asked with the carry record that names
  the request, as a log of its own. A program that hands the gate the newest file alone, without the
  keeper, is told "no such request" of one that ended more than one file back. It is refused either way.

**The name `goes_on`.** A keeper that knows only the second form finds none of the names it reads and
refuses the file whole ("cannot read a log from ..."), as the keeper of 0.1 refused `rolled`. It writes
nothing. So change every program that writes, acts on or checks a log before one of them rolls it over.

**Logs that have the second form go on.** Their files are never written again, and are read and checked as
before, each carry record computed in the form it has. A roll-over always writes the third form, so
such a log has the second form up to a file and the third after it, never the other way round: a carry record of
the second form cannot be computed from a file of the third ("the carry record names every finished
request, and the one of the file before it does not"). The files it already has cost what they did.

What it costs, one `act`, limit 1 000, logs of finished calls that each have a key; the median, with the
smallest and the largest in brackets, of 5 processes (3 on the longest log):

| The log | | Python | TypeScript | Go |
|---|---|---|---|---|
| 5 000 calls: 16 files, 7 MB | the first of a process | 0.31 s (0.29 to 0.33) | 0.19 s (0.18 to 0.21) | 0.19 s (0.19 to 0.19) |
| | each later one | 0.03 s | 0.02 s | 0.03 s |
| 20 000 calls: 61 files, 31 MB | the first of a process | 1.3 s (1.2 to 1.3) | 0.61 s (0.59 to 0.63) | 0.70 s (0.70 to 0.72) |
| | each later one | 0.08 s | 0.07 s | 0.07 s |
| 60 000 calls: 182 files, 94 MB | the first of a process | 3.8 s (3.4 to 3.9) | 1.6 s (1.6 to 1.7) | 2.1 s (2.1 to 2.1) |
| | each later one | 0.12 s | 0.11 s | 0.13 s |

In the second form (the table under "A carry record is worked out once") the log of 20 000 calls took 4.2
to 4.8 s for a first action and 0.7 to 1.0 s for a later one, that of 5 000 calls 0.5 to 0.6 s and 0.15 to
0.21 s. The memory in hand on the longest log is 29 MB in Python, 16 MB in Go and 182 MB in TypeScript.

The walk is what a call with a key now pays for. In Python on the log of 20 000 calls: asking with a new
key 0.14 s (0.42 s in the second form), a later whole call with a new key 0.22 s (1.6 s), a call whose key
finished in file 1 0.17 s (0.28 s), a step of a machine 0.17 s (0.68 s). On the log of 60 000 calls: 0.4,
0.5, 0.4 and 0.4 s. These grow with the number of files.

On a log whose files are all of the second form (20 000 calls, 61 files, 149 MB) the first look at something that
ended 60 files back takes 3.2 s in Python, 2.9 s in TypeScript and 4.6 s in Go since 27 Dec 2026, and 2.5 s in
Python for one 30 files back: that is what reading the files in between whole costs. It is paid once in a
process, and not by one that has carried out an action. The next look takes 0.1 to 0.4 s, as the first did.

**What is still so.** The first action of a process checks every file there is, so it still takes longer
as the log grows, in step with it. To make it independent of the length, something must be believed that
was not checked by this process: what an earlier process checked, kept on disk, or a stamp signed by
somebody. Neither is built.

**What was chosen** (class B): a row holds who asked, because a key and a machine belong to an asker; the
rows are in the order of the gate, so nothing is sorted; `records`, `from`, `file` and `open` stay as they
were; `first` is one stamp, not a list of the older ones, so a carry record does not grow with the number of
files; it is the keeper's own field, like `file`, `from` and `records`, and the gates do not judge it; the walk
is made anew by each call and nothing of it is kept between calls.

What it was tried on: 4 080 logs in several files of the third form, some begun in the second, damaged in up
to two places (a value changed and sealed again, a careful forgery, the other form or the other name put in
its place, files swapped, cut or gone). The three keepers took and refused the same logs, but for a few
with a name written twice in one object, which Go refuses and the other two read by the last one, as before.
In each language the check that remembers agreed with the full one, and every log that was taken was read
again by a program that shares no code with them: each `ended`, each `open`, each `first`, and all that the
walk back finds were what the records of the files say. In 4 260 more, only older files were damaged and the
newest left as it was, many with one record changed and sealed again: whatever a keeper then said of the
past was the truth, or it refused. The draft without `first` fails that comparison. The same
comparison found the fault of `find` (`BUGS.md`, row 854), which is older than this form.

Rust and lunna have no file keeper. Their gates read a carry record of either form and refuse one that is
not well formed. Their models of the keeper walk back as Lean's does.

### What one call reads (7 Dec 2026, evening; Python)
The first of those two was then built, as far as the keeper, the toolbox and the kept machine
reach. Nothing in a file changed: not one byte of the format.

**The rule.** Within one call, a file of the log is read from disk and checked once for each
locked operation of the call (one `update`: it reads the newest file once, under the lock),
and once more only for a look the call makes with nothing in hand. Nothing is read a second
time while the lock is held, and nothing is read a second time when the call itself wrote
nothing in between. Counted in the tests (`test_keeper_reads.py`, `test_toolbox_reads.py`,
`test_kept_machine_reads.py`), which fail when a read comes back:

| The call | Reads of the newest file | Before |
|---|---|---|
| `request`, `answer`, `resolve`, `pending`, `find`, `set_limit` | 1 | 1 |
| `act` | 2: the start, the outcome. On a log in several files also every file once, first, to check the whole log ("Before anything runs", below); an older file the process has checked before is only compared. A log that does not check out is read a second time, to say what is wrong | 2 |
| `check` | 2: the look that finds the request; then, after what it was handed has run outside the lock, the save | 2 |
| `audit`, `requests`, `parts` | every file, each once; `audit` of a log that does not check out reads them a second time, to say what is wrong | each once |
| toolbox `call` with a new key (asks, starts, ends) | 3, and the check of the whole log | 6, and 7 for a repeatable tool |
| toolbox `call` with a key whose call has ended | 1, and the older file it ended in once | 3, and the older file twice |
| toolbox `call` that waits for a person | 1 | 3 |
| toolbox `run_allowed` of n requests | 2n + 2, and n checks of the whole log | 4n + 1 |
| toolbox `story`, `stuck`, `retry` | 1, 1, 2 | 2, 1 and one for each call left started, 3 |
| kept machine `send`, `state`, `context`, `can` | 1, and an older file at most once | 1; 2 where `send` met a full file; an older file twice when the last step and the step under the key lie in it |

A `.1` beside a log in one file, which is not a part of it, costs `audit` one read more and `act` two.
Since 26 Dec 2026 a call that needs a finished request of an older file also reads the start and the last
lines of the older files, back to the one that names it, or of all of them when none does ("The third form").

**How, and what was chosen.**
- **No cache.** Nothing that was read is kept after the call, but for one thing: which older files
  checked out ("An older file is checked once", below). What one locked operation read
  or wrote is handed on to the rest of the same call, by hand, as a value.
- `act` hands its caller of level 5 the file as the save of the outcome left it (`_act`), and
  hands the effect the request it found under the lock, as started. Before, it found the
  request a second time in the log "start" had just been added to, which had the gate check
  every stamp of that log once more. The effect gets what `find` gives at that moment (tested).
- Inside a roll-over the change is handed the new file alone, and the full file before it
  still stands at the name of the log. A reader of level 5 that needs it (for what a key was
  asked with, for the last step of a machine) read it from disk a second time, under the same
  lock. Now it asks the keeper (`_rolling`), which gives the file `update` has just read and
  checked, to the thread that runs the change and for as long as the change runs; the reader
  still compares its last stamp with the one the carry record names.
- **A choice (the spec was silent): between its locked operations a call of the toolbox goes on
  from the file as its own last locked operation saw or left it**, where it read the file
  again. What another process wrote in between is seen at the next locked operation, which
  reads under the lock, as before; the keeper's `act` still asks under the lock whether the
  request is allowed. What a call has in hand is dropped when a locked operation fails, when a
  run is refused, and before any code of the caller runs (a tool, an `only_if`): what comes
  after reads again. One thing can differ: a tool's `only_if` may be asked for a request that
  another process took a moment ago, where before it was asked unless the other process was a
  few milliseconds faster. The answer of the call is the same: the run is refused under the
  lock and the story is read afresh (tested).
- **Not built: reusing a file read outside a lock when the file looks unchanged** (same device,
  inode, size and time of change). The time of change is coarse on many systems, and a file
  written twice within one tick with the same size would be taken for unchanged; under the lock
  that would drop records. Nothing here rests on it.
- **Not changed: `ingest` reads the newest file twice for each slip**, once before the lock
  (to drop a slip that came round again, quietly, before `accept` judges it) and once under
  it. Going on from the file of the slip before would widen the time in which `accept` can
  refuse, with a note, a slip another keeper has just taken. And `check` reads twice, as the
  table says: a command runs between the two.
- **Not changed: a locked operation on a full file works out the carry record before it knows
  whether anything will be written**, so a call that writes nothing (a key whose call has
  ended) costs two checks of the full file more while the newest file is full.

**What it costs now**, the same log, the same method, the three versions measured in turn in
one sitting (7 Dec 2026, evening; four rounds for the log with a limit, three for the log without; each cell gives the smallest and the largest of the medians of the rounds and, in brackets, the smallest and the largest single run; three other jobs ran tests on the machine, so the ranges are wide; a
second round gave medians within the ranges shown):

| The first call of a new process (limit 1 000, 11 files) | Before the fields | With the fields | With the fields, one read for each locked operation |
|---|---|---|---|
| toolbox call, a key whose call finished in the first file | 111 to 146 ms (107 to 172); 15 reads | 158 to 218 ms (148 to 249); 5 reads | 79 to 111 ms (77 to 153); 2 reads |
| toolbox call, a key whose call finished in the fifth file | 120 to 126 ms (109 to 179); 15 reads | 184 to 205 ms (168 to 284); 5 reads | 102 to 131 ms (90 to 162); 2 reads |
| toolbox call, a new key (asks, starts, ends) | 192 to 244 ms (162 to 284); 17 reads | 420 to 484 ms (393 to 613); 6 reads | 317 to 389 ms (284 to 473); 3 reads |
| plain keeper `request` | 18 to 25 ms (17 to 33); 1 read | 50 to 68 ms (48 to 84); 1 read | 54 to 68 ms (47 to 97); 1 read |
| kept machine, one step (a log of 3 000 tool calls and 333 steps) | not measured | 180 to 190 ms (169 to 257); 2 reads | 179 to 223 ms (171 to 265); 2 reads |
| kept machine, `state()` (the same log) | not measured | 49 to 54 ms (46 to 76); 2 reads | 49 to 65 ms (45 to 77); 2 reads |

The same history in one file with no limit (10 002 records; the log of the last two rows has
3 000 tool calls and 333 steps of one machine):

| The first call of a new process (no limit, one file) | With the fields | One read for each locked operation |
|---|---|---|
| toolbox call, a key of the first tenth of the log | 1 145 to 1 389 ms (1 027 to 1 612); 3 reads | 463 to 635 ms (395 to 699); 1 read |
| toolbox call, a key of the fifth tenth | 1 224 to 1 292 ms (1 055 to 1 531); 3 reads | 395 to 638 ms (363 to 784); 1 read |
| toolbox call, a new key (asks, starts, ends) | 3 643 to 4 593 ms (3 448 to 5 742); 6 reads | 3 054 to 4 334 ms (2 827 to 5 493); 3 reads |
| plain keeper `request` | 382 to 517 ms (347 to 581); 1 read | 382 to 524 ms (361 to 726); 1 read |
| kept machine, one step | 1 692 to 2 365 ms (1 634 to 2 947); 1 read | 1 879 to 2 462 ms (1 776 to 2 994); 1 read |
| kept machine, `state()` | 368 to 412 ms (314 to 509); 1 read | 380 to 551 ms (352 to 684); 1 read |

**So a call with a key whose call has ended now costs less than before the fields, and a call
with a new key costs about a fifth less than it did and still more than before the fields.**
The reason, with a profile of the call with a new key: the three reads from disk, the three writes and everything else are an eighth of its time; seven eighths (1.87 s of 2.13 s under the profiler) are the gate checking the newest file, 9 times where it was 12: once for the requests of the file as found, once as `request` adds the record, once for where the new request stands, once to find it under the lock, twice in `start`, twice in `done`, once for the story. Each check hashes the whole carry record (0.49 MB as hashed; 0.22 MB before the fields, which is why 12 checks then cost less than 9 now).
What would bring it under the time before the fields, and was not done because it is not in
the keeper, the toolbox or the kept machine: (1) the gate's `start`, `done` and `fail` checked
the log they are handed twice when this was measured, once to find who asked and once to add the
record; since later the same day they check it once, which leaves 7 checks (`BUGS.md`, row 681;
not measured again). (2) The gate checks every stamp of a log it has itself just checked, or just
extended by one record; a gate that is handed the state of the log it checked, or keeps it for
the very list in memory, would check each file once for each read from disk: 3 checks for
this call. (3) A carry record that does not hold every finished request, which is another
format. A plain request and a step of a kept machine were at one read already and cost what
they did: their time is the gate's checks (one for a request, six for a step).

Faults planted in this change and taken out again (the tests of the three bricks, and the
three comparison scripts with 60, 40 and 60 cases):
- keeper: the effect handed the request as it was before the start: caught by 1 test, a new one (no test from before reads the status the effect is handed); the new file offered as the full file of a roll-over: 4 of the counting tests; `_act` giving back the file as the start left it: 61 tests. The comparison scripts saw none of the three: they do not count reads and do not read stories.
- toolbox: what a call has in hand not dropped when a run begins: 1 test (the story after another process took the run); an older file given again for any number: 6 tests; the requests worked out before a write kept for the file after it: 74 tests and `toolbox_diff.py`; the story reading the newest file from disk again: 8 counting tests. A fifth, a failed locked operation that leaves what the call had in hand, was caught by nothing, and cannot be: every failed locked operation ends the call, so nothing reads what was left. The drop is kept as a guard.
- kept machine: an older file given again for any number: 2 tests; the full file of a roll-over read from disk again: 2 counting tests; the files a call has read not handed to the look under a key: 1 counting test; the full file of a roll-over taken for any file asked, its stamp not compared: 9 tests and `machine_diff.py`.

**A request that is asked again.** What the code gives today for a call on a finished request
is a refusal, not the recorded outcome: `act` raises "that request is done, not allowed" (or
failed, or denied), `resolve` "that request is done; only a started one ...", an approval "no
approval needed" or "already decided". None of them reads the result. So a finished request is
carried by its id, its rule and its ending, which is exactly what those refusals are made of,
and they are word for word what a log in one file gives. `find` gives the whole request as
before: for one that finished in an older file it goes back through the older files until it
finds it. The outcome itself stays in the older file, where `requests` and a reader of the files
find it.

### When the log rolls over
Inside `update`, under the lock, when the file names a limit and holds at least that many
records:

1. The carry record is computed from the file, and the change is tried on a new file that holds
   the carry record alone.
2. When the change is refused, or adds nothing, nothing is rolled: the files stay as they were,
   to the byte. So the last stamp changes only when a record is written, as before.
3. When the change adds a record: the old file gets its name `<log>.<n>` and that name is put on
   disk; then the new file, the carry record and the new record, is saved under the name of the
   log by the four steps of every save. Before the old file gets its name the writer looks whether the lock is
   still its own, and whether what it has just linked is the file it read (since 26 Dec 2026; `BUGS.md`, row
   850): a writer whose lock was deleted, while another rolled the log over, put the other's new file in the
   place of the full one.

The order of these steps, what a kill at each moment leaves, and why, is in
`specs/level-neg2/STORAGE.md`, "A log that goes on in a new file". In short: until the last
rename the log is not rolled and not one byte of it has changed; from that rename on it is rolled
and the old file is whole beside it.

A file may hold more records than its limit: when the limit was set after it grew, or a keeper
that does not roll wrote to it. It rolls over at the next record all the same.

### The stamp a user keeps
The head of a log in several files is the last stamp of its newest file, the file at the name of
the log. That is the stamp `request` returns and the one to keep. It stands for every file: the
first stamp of each file seals the carry record, the carry record holds the last stamp of the
file before it, and so on down to the first file. `verify.sh <log> <rules> --head <stamp>` takes
the newest file, finds the older ones beside it, and compares the stamp with the last stamp of
the newest, as before. A stamp kept earlier, of a record that is no longer the last, is refused
by `--head` as before ("records are missing or added"): `--head` says "the log ended here", in one
file or in several. Since 25 Dec 2026 `--kept <file>` takes stamps kept earlier: the log is refused
when one of them is not in it, in whichever of its files ("the log does not hold the stamp ... kept
earlier"). The keeper itself reads neither: it is the one being checked.

### Reading
- `pending` reads the newest file alone: every open request is in it.
- `requests` reads every file and gives every request, oldest first, each as it stands at the end.
- `find` reads the newest file, and an older one only for a request that finished in it, once that file is
  found to be the one the file after it names, with every seal (since 26 Dec 2026: before, a file cut short
  told that a request done long ago was still waiting; `BUGS.md`, row 854). To know which file, and
  that no other request starts with the same characters, it walks back through the carry records ("The third
  form"), unless it is given a whole id that the newest file holds.
- `audit` reads every file (see "Checking").
- `parts(path)` gives every file, oldest first, each as `load` gives a log.
- `load(path)` gives a log that is whole in one file, as it always did. It refuses a file that
  goes on from another ("goes on from an older file ... read every file with parts, or this one
  with load(path, rolled=True)"). `update(path, change)` refuses it too, and never rolls a log
  over, however long. A caller that knows a log may be in several files says so by giving the
  rules: `update(path, change, rules=rules)`. Its change may then be handed the newest file
  alone, with its carry record first, and may only add records to it.
- `save(path, log, limit?)` writes one file, and names a limit only when one is given.

### A keeper from before this change
A file that goes on from another has no `log`. The keeper of 0.1 asks the file for `log` and
`head`, finds no `log`, and refuses the file whole: "cannot read a log from ...". It writes
nothing and takes no slip. This is why the name was `rolled`, and is `goes_on` since 26 Dec 2026, so
that a keeper that knows the second form alone refuses the third in the same way: with the
links under `log`, an older keeper would have read the file, taken the carry record for a record
that is not the gate's, and its `ingest` would have refused every good slip for it, with a note.
The older files, and a log that names a limit and has not rolled over yet, are read by every
keeper as before. (The refusal was tested on 7 Dec 2026 with the TypeScript and Go keepers of that
morning; both read such a log since, so no test holds it now.)

### Checking
`audit`, and the checkers in `verify/`, which call it, for a log in several files:

- read every file, oldest first, and check each as a log of its own: every stamp, every record,
  every rule, every signature;
- refuse when a file is missing, when a file does not end at the stamp the carry record after
  it names, when the files are not numbered in their order;
- compute the carry record again from the file before, with the rules, and refuse when the one
  in the file is not that one, saying which: it claims a finished request the file before does
  not show, leaves one out, drops an open request, alters one, holds one nobody asked, names
  slips that were not taken, or counts the records wrongly;
- while the files are read, a fault is told as "keeper: " and these words, which name the file:

| What is wrong | The words |
|---|---|
| an older file is missing | `<log>.<n> is missing: the log goes on from it` |
| an older file cannot be read | `cannot read a log from <log>.<n>` |
| a file does not end at the stamp the carry record after it names | `<log>.<n> does not end at the stamp the file after it names: it was changed, cut or replaced` |
| (a walk back) the first record of a file is not the one the carry record after it names | `<log>.<n> does not start with the record the file after it names: it was changed, cut or replaced` |
| (a file whose records a call uses) a record does not have its seal | `<log>.<n>: broken link at record <i>: the file was changed` |
| the files are not numbered in their order | `<log>.<n> is not file <n> of the log` |

- then compare the carry record with the one computed, in the form the file has, and say what is
  wrong, in these words, the same in Python, Go and TypeScript, each followed by " (in <file>)". The
  rows on keys and machines are for the second form; in the third they are in the row of the request:

| What is wrong | The words |
|---|---|
| a carry record that is not first in its file | `not a gate record` |
| the count of the records before is wrong | `the carry record does not count the records before it rightly` |
| (third form) `first` is not the stamp of the first record of the file before | `the carry record does not name the first record of the file before it` |
| (third form) who asked, the key, the machine or the slip of a request in `ended` is not what the file before shows | `the carry record alters a finished request of the file before it (<id, 12 characters>)` |
| (third form) the rows of `ended` stand in another order | `the carry record does not hold the finished requests in their order` |
| a request named under a key that the files before do not show as finished with a key | `the carry record names under a key a request the files before it do not show (<id, 12 characters>)` |
| a finished request asked with a key is not named | `the carry record leaves out a request asked with a key (<id>)` |
| a request named with another file than the one it ended in | `the carry record names another file than the one a request ended in (<id>: <named> for <right>)` |
| the same requests and files, under another asker, another key or in another order | `the carry record does not hold the keys of the files before it` |
| a machine is not named | `the carry record leaves out a machine of the files before it (last step <id>)` |
| the last step named is not the last | `the carry record names a last step of a machine that is not its last (<named> for <right>)` |
| the last step is named with another file | `the carry record names another file than the one the last step of a machine is in (<id>: <named> for <right>)` |
| the steps are counted wrongly | `the carry record does not count the steps of a machine rightly (<id>: <named> for <right>)` |
| a machine is named that made no step | `the carry record holds a machine the files before it do not (last step <id>)` |

  The keys are compared first, then the machines, in the order of asker and name; the first
  fault found is the one told, the smallest id first. A request named twice under keys counts
  with its smallest file. These come after the faults of the list above, so a carry record
  with a wrong count of records is told for that.

The carry record is never believed: it is compared with what the file before it gives. A writer
does believe it, as a writer believes the file it loads once its stamps hold: checking the older
files at every call would bring back the cost this design removes. One thing is not a write: running
an action. Before that the whole log is checked.

### Before anything runs (25 Dec 2026)
The owner's decision. Until then `act` believed the carry record too, so whoever could write the
log file could write one by hand, without a key, with a request in it as allowed that nobody asked
for, and `act` ran it, also where no log was ever rolled over (`BUGS.md`, row 767).

- **`act` checks the whole log first, every file of it, as `audit` does.** When it does not check
  out nothing is run and nothing is written:
  `keeper: the log does not check out, and nothing was run: <what audit says>`. So does the command
  line's `start` (Python), and everything that runs through `act`: the toolbox's `call`,
  `run_allowed` and `retry`.
- **The files are read before the lock is taken**, so other writers wait for the start and not for
  the reading. Under the lock the gate judges the newest file again, and the keeper looks whether
  its carry record is still the one it checked. When another writer has rolled the log over in
  between, the whole log is checked again, under the lock. Should the file and what was checked still
  differ (a writer that goes around the lock): `keeper: the log was changed while it was checked, and
  nothing was run`.
- **A log in one file costs nothing more:** the gate checks every record of it at each `act` anyway.
- **A missing older file now stops every action**, where before it was found by `audit` alone. Move
  or pack the older files and `act` refuses until they are back. Requests, approvals and looks go on.
- **What it does not show:** that nobody wrote the whole log anew, every file of it. Signatures and
  a head kept elsewhere show that (`specs/level-3/gate/SPEC.md`). `find`, `pending` and `requests`
  still tell what the file says, and a program that writes `start` itself, through `update`, is not
  stopped.

What it costs, one `act` of a new process's first request (25 Dec 2026, the median of 7 after 2 not
counted, the smallest and the largest in brackets; limit 1 000):

| The log | Python, before | Python, now | TypeScript, before | TypeScript, now | Go, before | Go, now |
|---|---|---|---|---|---|---|
| 3 files, 2 004 records | 7 ms (6 to 9) | 180 ms (178 to 213) | 7 ms (7 to 8) | 91 ms (89 to 134) | 9 ms (8 to 12) | 69 ms (66 to 70) |
| 11 files, 10 412 records | 60 ms (49 to 80) | 1 022 ms (1 009 to 1 063) | 44 ms (43 to 56) | 518 ms (476 to 552) | 52 ms (50 to 58) | 403 ms (399 to 418) |

Signed answers cost more. On a log of 5 files and 4 013 records, 1 000 of them signed yeses, one action
takes 0.6 s in TypeScript and 0.3 s in Go. In Python the first action of a process takes 3.8 s and each
later one 0.4 s: a program remembers the signatures it has checked, up to 65 536 of them, since whether
one fits its message and its key never changes. The command line's `start` is a new process each time.

So the first action of a process costs what the whole history costs to check, while a request, an answer
or a look stays as cheap as before. The tables above were made before this and hold for everything that
does not run an action.

### An older file is checked once (25 Dec 2026, later the same day)
Every action checked every file again, and each file's stamps three times in the course of it. On the log
of an agent with 20 000 calls behind it one action took 34 s in Python, and it took them at every call
(`BUGS.md`, row 839).

- **What a file gives depends on two things:** the rules and its own bytes. A process that has checked a
  file keeps those two as fingerprints, with the seal of the carry record the file starts with and of the
  one it gives; no record is kept. At the next action every file is read again, and one whose two are the
  same is not checked again. Each file must start with the carry record the file before it gives, by its
  seal. (Until that evening the carry record of the file after it was a third thing, and the files were
  read from the newest back.)
- **The rules are told apart by their exact text**, not by the hash of level 0, which reads half a
  character as U+FFFD (and in TypeScript `2n` as `2`) where the gate does not. Under rules that are not
  plain data (an object of a class, a field that does not show) nothing is remembered, and every file is
  checked each time. In Python and Go the files are judged by a copy of the rules, the one the
  fingerprint is made of, so a table that another thread changes meanwhile is not remembered as what it
  was. In TypeScript nothing else runs during a check. A list that a table names many times over is
  written out as often.
- **So nothing is believed that was not read this time.** One byte changed in an older file, a file put in
  the place of another, a missing one, another carry record or another rule: the file is checked in full,
  and refused in the words of the table under "Checking". The times and the size of a file are not asked.
- **`audit` believes nothing:** it checks every file, each time. What it has checked, the next action of
  the same process need not check again.
- After the newest, the files are read from the oldest on, with one in hand at a time, and each is
  checked once.
- At most 65 536 files are remembered; then the memory is emptied and begins again. It is in the process
  and never on disk: a new process checks everything, and so does each `start` of the command line.
- Python, TypeScript and Go. Proved in Lean on a model: a check from the oldest file on that skips what
  it knows says yes exactly when the check of every file does, provided that each file it knows did check
  out (`keeper_roll_a_check_that_remembers_is_the_check`). Tested against the rules: files changed at
  random and sealed again, 120 times, each judged the same with the memory and without it.

### A carry record is worked out once (25 Dec 2026, evening)
The first action of a process still checked everything, and on a log of 20 000 calls that took 17 s in
Python (`BUGS.md`, row 848). A carry record names every request before it, so on a long log they are most
of what the files hold: 122 of the 158 MB. Each was sealed twice, once as read and once as worked out from
the file before, and looked through several times more.

- **Each carry record is worked out from the file before and sealed once.** The next file must start with
  that very record. The two are compared, and what is read from there on is the one worked out, not the
  one in the file. In the model that is the carry in hand, and the theorem above speaks of it.
- **What compares equal must also be a record the file may hold.** Python takes `true` and `1.0` for `1`,
  and a program that reads JSON may not see how a number was written: the numbers of the keeper's own
  fields must be whole numbers as written, as in the full check, and what was asked may be no deeper
  than a log holds. A record that says the same in other words (another order of the names, other
  spaces, a letter written as an escape) passes, as it does in the full check.
- **A record that is not the same is read in full,** as before, and the file is judged by itself; the log
  is then refused, because the file does not start with what the one before it gives. The words of the
  refusal come from the full check, which shares none of this and is made again from nothing.
- The stamps themselves are made faster: the hash of level 0 writes a value into one buffer, and the texts
  of a value are checked for half characters together (Python) or where they stand.
- What it was tried on: 5 388 logs in several files, damaged in one to two places (a value changed and
  sealed again, a careful forgery, numbers written in other ways, names twice, files swapped, cut or
  gone), each judged by the keeper before and after in the three languages: the same answer each time,
  with nothing remembered, with everything, and as `audit`. For the hash and the text check, random
  values: 630 000 in Python, 810 000 in TypeScript, 800 000 in Go.

One `act`, limit 1 000, on logs of finished calls that each have a key. The median of 7 processes, on
the longer log of 3, smallest and largest in brackets, the form before and this one in turn:

| The log | | Python | TypeScript | Go |
|---|---|---|---|---|
| 5 000 calls: 16 files, 15 MB | the first of a process, before | 1.46 s (1.42 to 2.09) | 1.07 s (1.01 to 1.10) | 1.10 s (1.07 to 1.16) |
| | the first of a process, now | 0.61 s (0.58 to 0.74) | 0.52 s (0.51 to 0.56) | 0.58 s (0.51 to 0.59) |
| | each later one, now | 0.16 s (0.15 to 0.19) | 0.15 s (0.13 to 0.16) | 0.21 s (0.19 to 0.23) |
| 20 000 calls: 61 files, 158 MB | the first of a process, before | 17.5 s (15.1 to 19.4) | 11.1 s (11.0 to 11.5) | 13.1 s (12.9 to 13.3) |
| | the first of a process, now | 4.3 s (4.2 to 4.5) | 4.2 s (4.2 to 4.3) | 4.8 s (4.8 to 4.8) |
| | each later one, before | 1.15 s (1.10 to 1.33) | 1.10 s (1.04 to 1.14) | 1.25 s (1.15 to 1.32) |
| | each later one, now | 0.79 s (0.75 to 0.81) | 0.73 s (0.72 to 0.75) | 0.95 s (0.92 to 0.99) |

Four more runs of the longer log took 4.1 to 5.0 s for the first action. Before the files were remembered
every action on a log of this size took 34 s in Python, 27 s in TypeScript and 18 s in Go. The memory in
hand on the longer log is 71 MB in Python and Go and 254 MB in TypeScript.

What is left of a first action grows with the bytes of the files, and those grow with the square of the
history, since every carry record names every finished request again. Only another form of the carry
record would change that: it has one since 26 Dec 2026, and these figures hold for files of the second
form ("The third form", above). What is left at a later one is mostly the newest
file, whose carry record is about 4 MB on the longer log: it is read three times, and checked four times
in Python and Go and five in TypeScript. The older files cost their reading and one SHA-256 over their
bytes.

### What it costs (Python, measured 7 Dec 2026 on the machine of the measurements)
One request on a log of 10 000 records, by the method of `scripts/measure.py` (the file copied
back before each timed call, 2 warm-ups, the median of 7, smallest and largest in brackets). The
log holds 3 333 finished tool calls of three records each.

| The log | The file a request reads and writes | One request |
|---|---|---|
| in one file | 10 000 records, 4.3 MB | 456 ms (400 to 552) |
| limit 1 000, just after a roll-over | 10 records, 0.26 MB, of which the carry record 0.23 MB | 13 ms (12 to 31) |
| limit 1 000, the file nearly full | 999 records, 0.66 MB | 55 ms (53 to 66) |
| limit 1 000, the request that rolls the full file over | reads 1 000, writes 2 | 179 ms (166 to 209), 5 runs |

The one-file figure was 379 ms in `reports/measurements/2026-12-07.md`; it was 456 ms on the day
of this measurement, on the same machine, with the same method. So with the limit a request at
10 000 records costs between a thirty-fifth and an eighth of what it costs in one file, and one
request in a thousand, the one that rolls, costs about four tenths. Writing all 10 000 records
through the keeper with the limit took 41 ms a record on average. `audit` reads every file and
computes ten carry records again: 1.3 s for the eleven files, against 0.33 s for the one file.

### What it does not do
- **It is not on by default** (above).
- **A call with a key still grows with the history**, by the start and the last lines of each older file
  ("The third form"). Until 26 Dec 2026 the carry record itself grew: it named every finished request,
  and a walk back was not built, because every refusal of an unknown id would read every file. It is
  built now, and such a refusal does read the start of every file: a few thousandths of a second each.
- **The first action of a process checks every file** ("The third form", "What is still so").
- **The older files are trusted by a writer** once the newest file holds, but for two things since 26 Dec
  2026: the first record of each on the way back must be the one the file after it names, and a file whose
  records are used must have its seals and be the one the log goes on from (since 27 Dec 2026 also past a carry
  record of the second form). Neither says that a carry record is right. `audit` reads them all, and
  `act` before it runs anything ("Before anything runs", above). So a request, an answer or a
  `resolve` on a log with a carry record written by hand is written, and `find` and `pending` tell
  what that record says. A missing older file is found by `requests`, `find` (for a request in it),
  `audit` and `act`, not by the other writes.
- **Nothing removes or packs older files.** They are needed to check the log.
- **One limit per log**, counted in records, not bytes.

### TypeScript (phase 2, 7 Dec 2026)
The TypeScript keeper, the TypeScript gate and the TypeScript checker (`verify/verify.ts`) have
this section since phase 2. Go has it too (`rolled.go`).

- The names: `init(path, limit?)`, `openLog(path, limit?)`, `setLimit(path, limit)` (`null` takes
  it away), `parts(path)`, `load(path, rolled = false)`, `save(path, log, limit?)`,
  `update(path, change, waitMs?, rules?)`, `count(log)`; in the gate `carried(log)` and
  `carryState(rules, log, rows?)`. `DEFAULT_LIMIT` is `null`: not switched on, as in Python.
- The same steps at the same times give the same files in Python and TypeScript, byte for byte,
  and each keeper goes on from a log the other rolled. Tested by letting the two take turns on one
  log, three calls each, and comparing every file with the files one keeper alone writes
  (`implementations/typescript/level-4/keeper/rollover.cases.ts`).
- The TypeScript checker, like the Python and the Go one, follows the links, computes every carry record again, and refuses what
  the Python checker refuses, in the same words; `verify/selftest.py` holds both to that.
- **The second form of the carry record** (the same day, after Python and Go): the TypeScript
  keeper writes `keys` and `machines` as "The keys and the machines" says, refuses a carry
  record whose two fields are not well formed, refuses the first form by name, and its `audit`
  computes both fields again and names what is wrong in the words of the table under
  "Checking". A machine is written with its names in the order Python writes them (`steps`,
  `last`, `file`), so the files stay the same to the byte. The cases of the cross-language test
  now ask every request with a key and as a step of a machine, and `verify/selftest.py` forges
  the two fields in 16 ways and wants the TypeScript and Python checkers to refuse alike, with
  the words asked for. An asker, a key or a machine named `__proto__`, `constructor` or
  `toString` is a name like any other (tested: a plain JavaScript assignment under `__proto__`
  writes nothing).
- **A count is a whole number as written.** The limit of a file, and `file` and `records` of a
  carry record, and since the second form the file of a pair under `keys`, and `file` and
  `steps` of a machine, are taken only when written as whole numbers: `2`, not `2.0` or `2e0`, though
  both seal alike. Python refuses the other spellings by the kind of the number. JavaScript has
  one kind of number, so the TypeScript keeper asks the text of the file (`parse` and `whole` in
  the keeper; the checker uses them too): "does not hold a log" for the carry record, "cannot
  read a log from" for the limit, as in Python. The same numbers anywhere else, in `data` also
  under these names, are read as they always were. Passed to `init` or `setLimit` in a program,
  2.0 is 2 in JavaScript and is taken.
- Two things differ, both from the language and neither chosen:
  1. A JavaScript object gives names that look like whole numbers first. A rule named `"7"`
     stands first under `finished` in a file TypeScript writes, and where it first came in one
     Python writes. The stamps are the same and each keeper reads and checks the other's file;
     the order of those names in the file differs. The same was already true of such names in `data`.
     In the second form it is also true of an asker, a key or a machine named so (in the third
     they are values, not names, and the files are the same to the byte): of the keys
     `"b"` and `"7"`, asked in that order, Python writes `b` first and TypeScript `7` (tested:
     the files differ in that order alone, the stamps are the same, both checkers accept both).
  2. The sentence of the refusal names the call of the language: `load(path, true)`.
- The TypeScript toolbox and kept machine (level 5) read and write a log in several files since
  the second form (their SPECs, "TypeScript" under "A log in several files"). For them the
  keeper now also gives `real(path)`, the file a log path stands for; it was there before and
  was not given out. Since 26 Dec 2026 it gives `Past`, the walk back of one call; so does Go (`NewPast`).
- Not ported: the command (`init --limit`), which only Python has.

### Rules proved (7 Dec 2026; for the third form 26 Dec 2026)
Proved in Lean on a model (`keeper_roll_*` in `proofs/lean/Uncode/Level4.lean`); the code is
tested against these rules, not proved. The model: requests are numbers; the gate keeps for each
who asked, how many approvals its rule wants, its status and who approved; a carry record is
that state with who asked and who approved forgotten for each finished request, and in the third form
without the requests that had ended before the file began (`rKeep`). A keeper is the newest file's state and
the carry records of the log, and it walks back through them (`rSees`). The model has no
checks, no signatures, no lists of approvers, no slips and no disk, and its approvals have no end
(27 Dec 2026: those are compared, by `verify/forge.py`, and tested).

- **What is read from a carry record and the file after it is what is read from the whole
  history**: the same refusal at the same record with the same reason, or the same state, as far
  as any call reads it (`keeper_roll_carry_reads_as_the_whole_history`).
- **At most once across files**: the old history and the new file together hold at most one
  start of any request (`keeper_roll_starts_at_most_once`). And files that check out one at a time hold,
  all together, at most one, whatever the form of their carry records
  (`keeper_roll_checked_files_start_at_most_once`): leaving the requests that ended earlier out of a
  carry record lets no effect go a second time.
- **The walk back sees the whole history** (26 Dec 2026). What a keeper sees of a log that checks out,
  the newest file and then the carry records from the newest back, is the state of the whole history, as
  far as any call reads it: for logs of the second form, of the third, and of the one and then the other
  (`keeper_roll_walk_back_sees_the_whole_history`). So a keeper that opens such a log and goes on, at any
  limit, answers every call as one that holds the whole history in one file
  (`keeper_roll_an_opened_log_answers_as_the_whole_history`).
- **What a carry record of the third form names** (26 Dec 2026) is exactly what the file before it ended
  (`keeper_roll_carry_names_what_ended_in_the_file_before`): as many requests as that file ended, however
  long the history. And what the walk gathers, file by file, is the very list a carry record of the second
  form held (`keeper_roll_walk_back_gathers_the_same_list`), so what is proved of that list is proved of it.
- **The newest file stands for the way back** (26 Dec 2026). First records, the newest first, each naming the
  stamp of the next: from one and the same newest record there is one way back
  (`keeper_roll_the_newest_carry_pins_every_carry`). So an older carry record that was changed and sealed
  again, alone, is not on it, and that is known without reading an older file whole. Assumed: among the first
  records at hand two different ones have different stamps.
- One thing is assumed of a log with a carry record of the third form: no two records of the whole
  history ask for a request of the same number. In the code the number is the seal of the record, so two
  would be a collision. A carry record of the third form does not name the older requests, so a check of the
  files one at a time would not see it.
- **Checking file by file is checking the whole history.** Reading each file from its own carry
  record, with each carry record the one the file before gives, accepts exactly the files that
  tell one true history: each carry record what the whole history up to there gives, and the
  whole history accepted from nothing (`keeper_roll_files_check_iff_the_history_is_true`,
  `keeper_roll_checked_files_are_one_accepted_history`).
- **A check that remembers says what the check says** (25 Dec 2026). It goes from the oldest file on with
  the carry record the file before gives in hand, compares it with the one the next file starts with,
  reads the file from the one in hand, and asks nothing again of a file it knows. It accepts exactly the
  files the full check accepts, provided that each file it knows did check out under the same number and
  gave that carry record (`keeper_roll_a_check_that_remembers_is_the_check`). The model has one table of
  rules and compares whole files and whole carry records. That the code tells two tables apart is tested, not
  proved, and that two files with one SHA-256 are the same file is assumed. Not in the Rust and lunna
  models below.
- **The last stamp of the newest file stands for every file** (25 Dec 2026). Two logs in several
  files that both check out and end at the same stamp are the same log, file for file: no other
  older file, no file fewer and no file more (`keeper_roll_the_newest_stamp_pins_every_file`).
  Assumed: among the files at hand, two different ones have different last stamps, so another
  older file takes a collision.
- **Nothing in a history ran unapproved** (25 Dec 2026). Whatever records a history of many
  requests holds, one it shows as allowed, started, done or failed was approved in it by as many
  different people as its rule asks for, none of them the asker
  (`keeper_nothing_in_a_history_runs_unapproved`). So a log in several files, shown for a stamp
  that was kept, is the log that was kept, and what ran in it was approved in it, in whichever
  file (`keeper_roll_a_log_shown_for_a_kept_stamp`).
- **Rolling changes no answer.** Whatever the limit, a keeper that rolls answers every call of a
  run as a keeper with the whole history in one file: written, or refused with the same reason
  (`keeper_roll_changes_no_answer`).
- **A refused call rolls nothing** (`keeper_roll_refused_call_changes_no_file`), and with a
  limit of at least 2 **a file stays within its limit** (`keeper_roll_file_stays_within_the_limit`).
- **The finished ids are needed for the answers**: without them a call on a finished request
  would be told "no such request" where it is told "not allowed" (`keeper_roll_needs_the_finished_keys`).
  That is why a keeper walks back for them.

The model is also written in Rust and in lunna (7 Dec 2026; `implementations/rust/level-4/src/keeper.rs`
and `implementations/lunna/level-4/keeper.lunna`), name for name with Lean: the gate on numbers
(`r_step`, `r_replay`), what a carry holds (`r_forget`), the limit and the roll (`r_rolled`,
`r_write`, `r_writes`), the files of a log as a value, and the two readings of them (`r_checks`,
which reads each file from its own carry computed again from the file before, and `r_true`,
which replays the whole history). Each has one test or law for every theorem above of that day, citing its
name, tested against the rules; carry records forged in seven ways are refused by both
readings. They touch no file, so the hard link, the folder sync and the kill moments are not in
them, nor are checks, signatures and slips. `scripts/keeper_diff.py` runs their `r_write` on the
rolled cases beside Lean's `rWrite`. Both have the third form and the walk back since 26 Dec 2026
(`r_keep`, `r_back`, `r_sees`), and their tests and laws read logs of either form and of both.

Both models have the facts of the second form too (7 Dec 2026), name for name with Lean: a
carry is the last stamp, the state and the facts; `r_facts` reads the facts from the first file
on, by any `step` from any start; `r_checks` and `r_true` take that step and that start, the
first computing the facts of a file from the facts of its own carry and its records, the second
from the whole history; `r_asks`, `r_ends` and `r_key_step` are the finished requests and the
files they ended in. One test or law for each of the two new theorems and for the two restated
ones, citing its name. The restated ones are also run with another kind of fact (the requests
done, by who did them, from a start that is not empty), because they are proved of any step.
Beside the seven ways above, a carry is forged in its facts and refused by both readings: a
request named that never ended, one left out, one named with another file, one named twice
(and, in Rust, two in another order).

**The keys (7 Dec 2026).** The model of a file gained the facts its carry holds, of any kind,
computed from the facts of the carry before and the records of the file. Two statements changed
for that, and say the same of a carry with facts as they said of one without:
`keeper_roll_files_check_iff_the_history_is_true` and
`keeper_roll_checked_files_are_one_accepted_history` (a carry is now the last stamp, the state
and the facts; the files check exactly when each carry holds the facts the files before imply).
For the keys themselves, where a fact is a request with the number of a file:
- **The carry record names exactly the requests that are finished in the whole history**
  (`keeper_roll_carry_names_the_finished_requests`): in the second form the one record, in the third all of
  them together, which is the same list.
- **The file it names is the file the request ended in**: a record of that file ends it
  (`keeper_roll_carry_names_the_file_it_ended_in`).

The model has no key texts and no askers: every request has a key. That a request is filed under
its own asker and key, the order inside a key, and the machines are tested, not proved here;
the machines have their own model at level 5.

`scripts/keeper_diff.py` runs the definition these are about (`Uncode.L4.rWrite`, through
`proofs/lean/diff/KeeperDiff.lean`) beside the Python keeper on real logs with limits of 2 to 7
records: 200 cases in the test suite, 4 278 records, 635 roll-overs, every answer, every count of
files and records and every final status the same. To see that the tests and the comparison can fail, 17 faults were planted one at a time in the
Python keeper, its checking and the Python gate, and taken out again: the carry record without
the finished ids, without who approved, without the slips; a roll-over one record late; the old
file not kept, or its name not put on disk; a file in the way replaced whatever it holds; plain
`load` handing out a rolled file; the carry record believed; the link between two files, a
missing file, or the older files' rules not checked; the gate not taking the finished ids, or
not refusing a start on one. 14 were caught at once, 6 of them by the comparison with the Lean
definition as well as by a test. Three went through every test: a change that adds nothing
rolled a full file over, the numbers of the files were not compared, and the gate took a carry
record that names a request twice. A test was added for each, and each is caught now.

**The third form against the definition (26 Dec 2026).** The comparison now asks the walk back of each
keeper, in Python, TypeScript and Go, for the requests of every key, for the last step of every machine and
for the count of its steps, and reads which requests the newest carry record itself names; the definition
says all of it (`Uncode.L4.rFacts rKeyStep`, `rSees`, `rKeep`), and so do the Rust and lunna models. 200
cases, 4 278 records, 635 roll-overs: all the same, in the five languages.

**The keys and the machines against the definition (7 Dec 2026).** In the cases of a log in
several files every request is now asked with a key and as a step of a machine, and the
comparison read (until 26 Dec 2026) the last carry record of the Python keeper and of the Go keeper: it had to name
under `keys` exactly the requests the definition says ended before the newest file, each with
the file the definition says (`Uncode.L4.rFacts rKeyStep`), and under `machines` the file of
the last request done and the count of those done, as counted from the records the definition
accepted. The id of the last step is checked on the spot, not against the definition (see the
choices above). 200 cases, 4 278 records, 635 roll-overs, Python and Go: all the same.

Fourteen faults were planted one at a time, eight in the Python keeper and six in the Go
keeper, and taken out again (the comparison run with 20 rolled cases): every key said to have
ended in file 1 (Python: 56 tests failed, 9 of 20 cases disagreed; Go: 5 tests, 9 cases); the
steps of a machine not added up (38 tests, 1 case; Go: 5 tests, 1 case); the keys of the carry
record before not taken over (73 tests, 9 cases); a failed or denied request not put under its
key (8 tests, 7 cases); the keys of a carry record believed by the Python checker (8 tests, 3
cases of `verify/selftest.py`); the count of steps believed by the Go checker (1 test, 1 case of
the selftest); the shape of `keys` and `machines` not checked (Python: 10 tests, 1 case of the
selftest; Go: 1 test, 1 case); the first form not refused by name (Python: 3 tests, 1 case of
the selftest; Go: 1 test, 1 case). One went through the tests of both languages: **a step that
failed counted as a step**. Only the comparison with the Lean definition saw it (7 of 20 cases,
in Python and in Go). A test was added in each language, and each catches it now.

The Rust and lunna models are compared on the same line (7 Dec 2026). The keys part is their own
definition, `r_facts` with `r_key_step` over the files before the newest, beside Lean's: the
same requests, each with the same file, in all 200 cases. The models have no key texts and no
askers under them, so that part says nothing of where a request is filed. The machines part is
no definition of a model, in Lean or in either language: the Lean driver counts it from the
records its `rWrite` accepted, and the Rust driver and the script (for lunna) count it in the
same way from the records their `r_write` accepted. For a model that part compares which records
were accepted and which file each fell in, and nothing about a carry record that holds machines.

Eighteen faults were planted one at a time in the Rust and lunna gates and models, and taken
out again; each was caught. In each gate: the first form not refused; the files of one key
allowed to go down; and two more each (Rust: a machine of no steps taken, a file the log does
not have yet taken under a key; lunna: a number with a fraction taken as a file, `machines` not
looked at). In each model: a failed (Rust) or denied (lunna) request not named by the carry
(tests, and 2 and 7 of 20 cases of the comparison); every request said to have ended in the
first file (tests, 9 of 20 cases each); the facts carried into a file dropped (tests, 9 of 20
cases each); `r_checks` believing the facts of a carry, and `r_true` believing them (tests).

**TypeScript (7 Dec 2026, later).** The TypeScript keeper writes the second form and its runner
of these cases (`scripts/keeper_diff_roll_ts.ts`) reports the keys and the machines of the last
carry record as the Python runner does: 200 cases, 4 278 records, 635 roll-overs, all the same
as the definition. Eleven faults were planted in the TypeScript keeper, one at a time, and its
tests caught each: a step that failed counted as a step (3 tests; this comparison, 7 of 33
cases); the keys of the carry record before not copied (38 tests; 9 of 33 cases; 14 cases of
`verify/selftest.py`); a file written `1.0` taken as a count (1 test; 2 cases of the selftest);
the machines of a carry record believed (6 tests; 5 cases of the selftest); the keys believed (8
tests; 5 cases); the first form read as a record without keys (1 test; 1 case); the names of a
machine written in another order than Python writes them (the 2 tests that compare the bytes);
the file of a key one too small (38 tests; 12 of 33 cases; 9 cases of the selftest); the key of
a request still open named (3 tests; 17 of 33 cases); the files of a key allowed to go down (1
test); a name such as `__proto__` set by plain assignment (1 test).

## Why It Exists
The first real use of the gate needed about 250 lines to store the log, find a request and handle
the key, and nolo had written the same things for itself. This is that code, once.

## Rules proved (24 Nov 2026)
Proved in Lean (`keeper_*` in `proofs/lean/Uncode/Level4.lean`) on small models, one for each thing the keeper adds to the gate. The code is tested against these rules, not proved. Assumed, not proved: a rename replaces a file whole, a lock file lets one writer in, and two different slips do not get the same name.

**The clock** (times are numbers)
- **The time given to a record is never before the last record,** whatever the clock says; when the clock has not gone back, it is the clock's.
- **The times in the log never go down.**

**Slips** (a slip is its name; the log is a list of them)
- **Taking slips in only adds to the end of the log.**
- **Every slip in the inbox is in the log afterwards, and nothing else is added.**
- **No slip is taken twice,** even when it is in the inbox many times.
- **Taking the same inbox in again changes nothing.**
- **Slips can arrive in pieces:** two inboxes one after the other is both together.

**Acting** (one request and a count of how often its effect ran)
- **The effect runs at most once,** whatever is called, in whatever order, however often and wherever the process dies: before "start" is on disk, between "start" and the effect, or once the effect has begun.
- **A request already started is not run again.** If the process dies while the effect runs, the request stays started and only a person's `resolve` moves it.
- **A request that is done or failed, on which no person was asked for a word, had its effect run exactly once;** one still allowed has not been run.
- **"Started" does not say whether the effect ran.** A process that dies between "start" and the effect leaves the same record as one that dies after the effect. Nor does the record a `resolve` leaves: it holds what the person said. So a person who resolves a started request looks at the outside world first. (Until 25 Dec 2026 this list said that a started request had its effect run exactly once. The model had only the later death; the two rules above are proved on one that has all three, `keeper_started_does_not_say_whether_the_effect_ran` and `keeper_done_or_failed_unresolved_ran_once`.)
- **Only a death leaves a request started.** An `act` that comes back, whether the effect succeeded or failed and whatever it handed back, leaves the request done or failed. So "started" always means the process died in the middle. (The fault this covers: a result that could not be written down left the request started.)
  In the code there are two other ways, both loud. One (since 6 Dec 2026): the effect ran and its outcome could not be saved, because another writer held the lock for the whole minute `act` keeps trying, or the log could not be written. `act` then does not come back with an outcome: it raises (Go: returns) an error that says "the effect ran and its outcome is not recorded", removes its running marker, and the request stays started for a person to resolve. The other (since 8 Dec 2026, "The save against the storage contract"): "start" is in the log and its folder could not be synced. `act` then raises an error that says "The effect was not run and the request stays started". The model has no lock and no disk, so the theorem stands as it is.
  (24 Dec 2026) Text that is not valid Unicode was one more way: no record takes it, so the outcome was not saved and the request stayed started. The keeper made such text itself when it cut a long reason in the middle of a character. Now a reason is never cut inside a character, and what is not valid in it is read as U+FFFD. A result that holds such text is recorded as done with `{result_not_recorded: "text that is not valid Unicode cannot be kept in a log"}`. An error that cannot be read as text is told by its type (Python), as `failed` (TypeScript), or as Go prints it.

**Several tries** (the level 1 retry inside one start)
- **The effect is attempted at most `L` times in all,** whatever is called and however often the process dies, when no call asks for more than `L`. With `L` = 1 this is "at most once".
- **One try is `act` as it was.**
- **The first success ends the tries.**
- **A request is recorded as failed only after every try allowed was made and failed.**

**The lock** (two writers who each load, add one record, and save)
- **With the lock no update is lost:** in whatever order the two take their steps, the file holds one record for each writer who finished. At most one writer is ever between loading and saving.
- **Without the lock an update is lost:** there is an order of steps after which both have finished and the file holds one record.

### The clock against the definition itself (29 Nov 2026)
The rules about the clock (a record is never dated before the last one, whatever the clock says;
when the clock runs forward its time is kept) are about `Uncode.L4.kStamps`.
`scripts/clock_diff.py` runs that definition (`proofs/lean/diff/ClockDiff.lean`) beside the keeper
in Python, TypeScript and Go, each filing requests on a real log while being told the clock goes
forward, stands still or goes back. In the test suite: 300 cases, 218 of them with the clock going
back; the times recorded agree in all three. A planted fault, the clock taken as it is, is caught
by the layer below: the record brick refuses a time that goes back, so the keeper fails loudly
rather than writing it.

### Slips against the definition itself, and across languages (29 Nov 2026)
Several machines share a log by slips: one keeps the log, the others write slips into a shared
folder. The rules about taking them in are proved about `Uncode.L4.kIngest`.
`scripts/slips_diff.py` runs that very definition, through Lean's interpreter
(`proofs/lean/diff/SlipsDiff.lean`), beside `submit` and `ingest` in Python, TypeScript and Go on
real folders and logs: up to twelve steps of writing one of six slips (the same slip may be
written again, before or after it was taken in) or taking the inbox in. After every ingest the log
must hold the same slips in the same order. In the test suite: 300 cases, about 2,000 steps, all
three agree; the three name each slip the same; and a mixed run, where each step is made by Python
or Go at random on one inbox and log, agrees on all 60 cases. Two faults planted in the Python
keeper were caught: a slip already in the log taken again (61 of 300 cases disagreed), slips taken
in the reverse order of their names (145).
What this does not cover: the lock across machines. The keeper's lock is a file in the folder of
the log and is meant for programs on one machine; on a folder shared over the network (NFS, SMB, a
synced folder) its guarantees are those of that file system, and were not tested here. That is
why other machines are meant to write slips, which need no lock, and not the log itself.

### Writers in three languages on one log (29 Nov 2026)
`scripts/mixed_writers.py` puts Python, TypeScript and Go writers on the same log at once, as a
real system would, and kills some of them at random moments. A long run: 9 writers, 12 waves, 36
writers killed (13 Go, 9 Python, 14 TypeScript), 3 of them while they held the lock; the others
cleared those locks and went on; 3,315 requests, every acknowledged one in the log, the log checks
out, nothing left beside it. In the test suite a short run: 6 writers, 6 waves.
It found a fault on the first long run: **a writer killed but not yet collected by its parent (a
zombie) counted as alive**, so its lock was never cleared and every other writer waited for ever.
All three keepers now read the process's state where Linux gives it (`/proc/<pid>/stat`): a
zombie runs nothing and holds nothing. On a system without `/proc` (a Mac) they ask `ps`, since
24 Dec 2026; before, the old answer stood there and the other writers still waited for ever. A
waiting writer asks `ps` once, at the end of its wait, so there such a lock is reported after the
wait and not at once.
A second, rarer gap, found when the release bot example failed once in about ten runs on a lock
that said nobody: the lock was created empty and its owner written after, so a writer killed in
between left a lock no program could clear; and the clearer's own file had no owner either. Both
are now written aside and linked into place, so they appear with their owner or not at all, and
what a killed writer leaves of its own file (`<log>.lock.<pid>.<hex>`) is swept by the next
clearing. The empty lock was not caught in the act (400 random kills left none); the fix closes the
gap by construction, and a test in each language covers the leftovers and a killed clearer.
The test also had a fault of its own at first: killing the TypeScript writer killed only `npx` in
front of it, and the writer went on. Each writer now runs in its own process group, and the kill
is sent to the group.

### The code against the definition itself (29 Nov 2026)
The rules about acting (at most once, tries within their limit, only a death leaves a request
started, a person's resolve) are proved about `Uncode.L4.kStepTry`. `scripts/keeper_diff.py` runs
that very definition, through Lean's interpreter (`proofs/lean/diff/KeeperDiff.lean`), and the
keeper in Python, TypeScript and Go on the same random cases, each on a real log file: a request
that is allowed or waiting, then up to eight acts (a limit of tries, which attempts succeed),
acts during which the process dies, and resolves as done or failed. Every event must leave the
request in the same state and make the same number of attempts. In the test suite: 600 cases,
about 2,700 events, all three languages agree on every one. Five faults planted in the Python
keeper: four were caught (one try too many: 231 cases disagreed; tries ignored: 164; a death
recorded as a failure: 117; resolving what was never started: 77). The fifth, running a started
request again, changed nothing: the gate underneath refuses a second start by itself, so that
fault cannot get through. How a death is made: in Python a real one (the effect raises
KeyboardInterrupt, which the keeper does not catch); in TypeScript and Go, which record every
throw or panic as a failure, by writing the start and nothing after it, which is what a death
leaves. Not part of it: the clock, slips, the lock, several requests in one log.

### Fixed (each was reproduced before the fix)
- **All three: two programs that each created the log if it was missing could crash or lose a record** (25 Nov 2026, found by the third outside user). `init` checked and then wrote, through the temporary file the writers use. Reproduced in Python: one of two starters crashed in every one of 300 rounds, and once an acknowledged request was missing from the log. TypeScript and Go had the same lines and were changed by reading.
- **Python: `resolve(path, rules, id, who, "failed")` recorded done.** The outcome must now be given by name.

### Choices made where this spec was silent
- **Whoever asked cannot resolve its own request** (25 Nov 2026, all three languages): `resolve` by the requester is refused as "self resolve", as the gate refuses self approval. Before, a program could call its own stuck request failed, or done, and move on. The name is not signed, so this stops a mistake, not an attack.
- **TypeScript and Python: two keepers working on one inbox tripped over each other.** The second found a slip already taken, tried to remove a file the first had removed, and crashed. A file that is already gone is now fine. In all three languages "taken" or "known" is now decided inside the lock, not by comparing lengths before and after (seen by reading; not reproduced).
- **All three: a result that is not plain data left the request "started".** The effect had run and succeeded. The log now says done, with `{result_not_recorded: ...}` in place of the result; the caller still gets the result. "Started" is kept for a process that died.
- **All three: a lock that cannot be taken for another reason says so, at once.** Before, a missing folder was reported as "locked by another writer" after five seconds (TypeScript, Go) or as a bare OSError (Python).
- **TypeScript: an effect that hands back a promise is waited for.** `act` then returns a promise of the outcome, and records done or failed when the effect ends. Before, the request was left started and a later failure was lost.
- **Python: an effect that hands back a coroutine is recorded as failed, "nothing was done".** `act` is not async and a coroutine handed back has not run. Before, the request was left started.
- **Go: an effect that panics is recorded as failed,** as an effect that throws is in the other two. Before, the panic took the program down and left the request started.

No existing test was changed.

### Links in the inbox (29 Nov 2026)
The inbox is written by whoever asks (agents), the log by its keeper alone. Until this day the keeper
wrote a refused slip's note, and `submit` wrote a slip, through whatever stood at that name: an
inbox writer who put a link there, to a file of the keeper's owner, had that file overwritten with
JSON (shown in Python; TypeScript and Go wrote the same way). Now both are written to a new file of
their own and renamed into place, which replaces a link instead of following it, and a link in the
inbox is not read as a slip. Python, TypeScript and Go alike; each has a test that fails on the old code.
The save of the log was the same (row 461): it went through a fixed `<log>.tmp`. Each save now writes
a new file of its own, `<log>.tmp.<pid>.<random>`, created exclusively, and renames it into place;
one left by a writer that died is swept by `clear_dead_lock` with the other leftovers.

### Faults found by a review and fixed (6 Dec 2026)
A reviewer reproduced each of these with a probe before it was fixed. Python, TypeScript and Go
behave alike afterwards, and each has tests that fail on the code of 0.1.0. What changed for a caller:

**What a log may hold.** Before anything is written, the three keepers refuse, with the same words:
a number that is NaN or infinite; a whole number beyond ±9007199254740991 (2^53 − 1), whether it
is given as an integer or as a float such as 1e300 (a number with a fraction is never that large);
and data nested more than 100 levels deep. This holds for the data of `request`, the evidence of
`check`, what `resolve` found, and the data of `submit`; a change handed to `update`, or a log
handed to `save`, that adds such a value is refused too. The result of an effect in `act` is the
one exception to "refuse": the effect has run, so the request is recorded done with
`{result_not_recorded: <the reason>}` in place of the result. A slip that holds such a value is
refused with the reason in its note (a slip with NaN is "not a slip": NaN is not JSON). Until then
Python wrote NaN, Infinity and large integers that TypeScript and Go could not read back, and
TypeScript and Go wrote nesting Python could not read: one such request made the log unreadable
for the others. `load` of a log that already holds such a value says so
("record N: a whole number beyond ...") and nothing writes to that log; before, the other
languages called it cut, or Python stopped with a RecursionError. A stored record may be up to
110 levels deep, because it wraps the caller's 100 in a few levels of its own.

**What is sealed is what the file will hold** (24 Dec 2026). The file is JSON, and JSON writes a few
values of TypeScript and Go as another value. In TypeScript a field that is `undefined` is left out,
and `undefined` in a list is `null`. In Go a nil slice and a nil map are `null`, and a float32 is the
number JSON writes for it (0.1 is then another number, 0.5 is not). The data of `request` and
`submit`, the evidence of `check`, what `resolve` found and the result of an effect are first read as
the file will hold them, and then sealed. A change handed to `update` that adds such a value itself
is refused. Until then the seal was made over the value as it was handed in: the call was answered
as done, and from the next call on the log did not check out. Go: `keeper.Plain`, TypeScript:
`keeper.plain`. In Python a whole number that has a name (a member of `class Level(int, Enum)`) did
the same: the seal was made over the name and the file held the number. The hash brick now writes
the number, so Python needs no such step.

**What is not a log file (24 Dec 2026).** The three keepers refuse, with "cannot read a log from
<path>", a file with bytes that are not UTF-8, one with NaN or Infinity anywhere in it, and one whose
`log` is not a list. A record with half of a surrogate pair written as an escape (`\ud800`) is refused
by all three: Go says "cannot read a log from <path>" when it reads the file, and in Python and
TypeScript `load` gives the log, `audit` says "not a record" and every call that writes refuses. Beside
the records such text is a remark and changes nothing. Until then Go read half a pair, and Go and
TypeScript read bytes that are not UTF-8, with U+FFFD in the place of what they could not read; Python
read `"log": {}` as a log of no records and passed over a NaN beside the log; and Go passed over
`"seal": null` after a `seal`.

**Who holds a lock.** The owner record is now `{"pid", "host", "at", "ns", "start", "token"}`. `ns` is the
pid namespace of the holder, where the system names it (Linux: the link `/proc/self/ns/pid`), else
empty. `token` is a random word of this holder for this one taking. Three rules follow.
- An owner in another pid namespace is treated like an owner on another host: `alive` is unknown
  and its lock is never cleared automatically. Before, two containers that shared a folder and had
  the same host name each took the other's live lock for a dead one. An owner record with no `ns`
  (written by 0.1.0, or on a system without namespaces) is judged by host name and pid, as before.
- A process is a zombie only when none of its threads is alive (`/proc/<pid>/task/*/stat`). Before,
  only the first thread's state was read, and a live process whose first thread had ended lost its lock.
- The holder reads the lock again just before it renames the new log into place. When the token is
  not its own (the lock was cleared or deleted while the writer was alive) it saves nothing and
  `update` fails with "the lock ... was taken from this writer before it saved". Since 26 Dec 2026 it reads
  it before a roll-over gives the full file its new name too. A release, of a
  lock, a clearer's file or a running marker, removes the file only when the token is its own.

**A pid that is used again** (24 Dec 2026). `start` says when the holder was started: field 22 of
`/proc/<pid>/stat` as text, or empty where the system does not say it (a Mac, for one). A holder counts
as alive only when its pid runs and, where both can be read, that process was started then. Before, a
container that was killed and started again looked at its own lock and saw a live holder: the same
host name, process 1 again, and mostly the same namespace number. The lock could not be cleared, and
`running` said that the call the dead program had left was being carried out, so `stuck()` did not
show it. An owner record with no `start` is judged as before. After a restart of the machine the count
begins again, so a process with the same pid that was started at the same hundredth of a second
still looks like the old one. The other way round, a live holder can be taken for a dead one where the
count it shows is not the one it wrote: when it is looked at from another Linux time namespace
(seen), and perhaps after it was restored from a checkpoint (not tried). A writer whose lock was
cleared then does not save: see the third rule above. The files a killed writer left of its own are
still judged by pid and tag.

**Clearing.** `clear_dead_lock` removes a dead clearer's file, and the dead lock itself, by renaming
it to a name of its own and looking at it again there: only the very file that was judged dead is
removed, and one found in its place is put back. Two clearers can no longer both pass "one clearer
at a time" over a dead clearer's file.

**A writer's own files.** They are now named `<log>.tmp.<pid>.<8 hex>.<tag>`, and the same under
`.lock.`, `.lock.clearing.`, `.running.<id>.` and `.new.`. The tag is the first 8 hex characters of
the SHA-256 of host name, a newline, and `ns`. The sweep in `clear_dead_lock` removes such a file
only when the tag is this keeper's own and the pid is gone; before, it judged by the pid alone and
deleted the temporary file of a live writer on another machine. `<log>.new.*` files left by a
killed `init` are swept like the others. A file named in the old way, without a tag, says nothing
of where it was made: it is left alone, is never read, and can be deleted by hand. Go only: a
stray file `<log>.running.<x>` no longer makes `ClearDeadLock` panic.

**Saving.** A save keeps the mode of the log (a log made 0600 stays 0600). A log path that is a
symbolic link is followed: the real file is locked and written, and the link stays a link. The
folder is synced after the rename, and slips and refused notes are synced when written. A disk
error during a save is a KeeperError ("cannot save ..."), the temporary file is removed and the
old log stays. TypeScript only: the save now writes every byte and checks the count; before, on a
full disk or at a file size limit, a cut-off file was renamed over the good log and the write was
acknowledged. Go only: `Load` refuses `"LOG"` and `"HEAD"` in the wrong case, as the others do.

**Acting.** When the outcome of an effect cannot be saved because another writer holds the lock,
`act` keeps trying for 60 seconds (Python `outcome_wait=60.0`, TypeScript `{ outcomeWaitMs }` in
the tries, Go `OutcomeWait`), then fails as described under "Only a death leaves a request started"
above. TypeScript only: for an effect that hands back a promise, saving the outcome stood inside
the handling of the effect's own failure, so a failed save ran the effect a second time or
recorded a success as failed; running the effect and recording its outcome are now apart.

**Slips.**
- Only a request that `ingest` itself made of a slip makes that slip "known": its data is exactly
  `{slip, asked_at, payload}` and, put back together with the request's who, what and rule, it has
  that very id. Before, any request whose data said `{"slip": <id>}` made that slip vanish.
- A slip file larger than 1 MB (1,048,576 bytes) is refused with a note, and `submit` refuses to
  write one.
- **What `accept` may answer**, the same rule in the three: a text that is not empty refuses the
  slip, with that text as the reason; `False`/`false` refuses it with the reason "refused by
  accept"; nothing (`None`, `null`, `undefined`) or an empty text takes it; any other answer is an
  error, and `ingest` stops. In Go `accept` gives a text, so only the first and third apply. Before,
  Python refused on an empty text and TypeScript took the slip on `false`.
- When the note of a refusal cannot be written (a folder stands at `<name>.refused.json`), the slip
  is left in place, listed under `skipped` with the reason, no temporary file is left, and `ingest`
  goes on to the next slip. Before, Python and TypeScript stopped with a raw error on every run and
  Go deleted the slip without a note.
- Go only: "taken" or "known" is decided inside the lock, as the section of 25 Nov says of all three.
  It was not: Go compared lengths with a copy read before the lock.

**Text that is not valid Unicode** (Python). The record brick now refuses such text when a record
is made; the keeper passes that refusal on as a KeeperError in the three languages, as it does a
TypeError from the bricks below (Python used to let that one through bare). The Python command
prints text its output cannot show as an escape instead of stopping, and `run_command` reads
output that is not UTF-8 with U+FFFD in place of each bad byte.

Three existing tests were changed. Python
`test_a_lock_never_appears_without_its_owner_and_leftovers_of_the_dead_are_swept` and
`test_a_save_does_not_write_through_a_link_and_a_dead_writers_file_is_swept`, and Go
`TestALockNeverAppearsWithoutItsOwnerAndLeftoversOfTheDeadAreSwept`, asserted that a leftover named
in the old way is swept by its pid alone, which was the fault; they now use the new names. Python
`test_a_lone_surrogate_is_kept_and_checks_out` asserted that such text is kept; the record brick now
refuses it, and the test (renamed) asserts the KeeperError.

What is still open: a lock from 0.1.0 (no `ns`) is judged by host name and pid; between the
holder's last look at the lock and its rename there is still an instant in which a lock can be
taken away, which no lock file can close; and the lock is still not meant for a folder shared over
a network (see "Slips against the definition itself").

### The save against the storage contract (8 Dec 2026)

The storage contract (`specs/level-neg2/STORAGE.md`) was written on 7 Dec 2026, and four places
near the save did not keep it. The owner decided to fix the four. Each fix has a test, in each
language it touches, that fails on the code before it.

**A folder sync that fails is an error.** After the rename the keeper syncs the folder. Until this
day every failure of that sync was dropped, and the save returned as done. Now:

- A failure is a KeeperError, "<what> is in place, but its folder could not be synced (<reason>):
  it is not known to survive a power cut". The file is at its name and readers see it.
- Only a system that cannot sync a folder at all is passed in silence. That is exactly: on
  Windows, the folder cannot be opened for reading or its sync is refused, with a permission error
  (Python `PermissionError` on the open; TypeScript `EPERM`, `EACCES` or `EISDIR` on the open and
  `EPERM` on the sync; Go an error that is `fs.ErrPermission`); on any system, the sync itself
  answers `EINVAL`, `EBADF`, `ENOTSUP` or `EOPNOTSUPP`. Everything else is a failure, also a
  folder that may be written and not read outside Windows. The Windows part was not run.
- `update` and what is built on it raise the error; the record is in the log and the lock is
  given back.
- `act` does not run the effect when the save of "start" ends in this error: the request stays
  started and a person resolves it. When the save of the outcome ends in it, the error says the
  effect ran and its outcome is in the log.
- `ingest` leaves the slip's file where it is. The next `ingest` finds the slip in the log; since
  7 Dec 2026 it syncs the folder of the log before it counts the slip as known and removes the
  file (see "What is read is not what is on disk" below). A refused slip whose note ends in this
  error is listed under `skipped` and its note is written again by the next `ingest`.
- `submit`, `init` and `open_log` raise the error; the slip, or the empty log, is at its name.

A choice made here, where the decision was silent: a folder that its user may write and not read
(mode 0300, or an inbox made 0733 so that askers cannot list it) cannot be opened, so it cannot be
synced. Outside Windows that is a failure, not silence: every save into such a folder now ends in
the error above, with the file in place.

**`keygen` writes the key file in the four steps** (Python; the TypeScript and Go keepers have no
`keygen`). The secret went straight into the key file and was not synced, so a power cut could
leave a key file that was empty or cut, and since a key file is never overwritten it stayed so.
Now the secret is written to a new file beside it (`<key file>.new.<pid>.<random>.<tag>`, made
0600), synced, linked to the name, and the folder is synced. The link fails when the name is
taken, so a key file that exists is never replaced, as before; the mode is 0600, as before. When
the folder sync fails (under the rule above) the new key file is removed and `keygen` raises
"cannot make a key at ...": nobody had seen the public key, so nothing is left half made.
Two things this changes: the folder of the key file must allow hard links, as the folder of a log
already must; and a `keygen` killed before it removed its own file leaves that file, holding the
secret with mode 0600, beside the key file or with no key file made. Since 7 Dec 2026 the next
`keygen` in that folder removes it (see "What a killed `keygen` leaves" below).

**A new inbox is put on disk.** `submit` makes the inbox when it is missing. It synced the inbox
after writing the slip and not the folder above the inbox, so a power cut could take the first
slip together with its inbox after `submit` had returned. Now the folder above each folder that
`submit` made is synced before the slip is written, under the rule above. When that sync fails
`submit` raises the error ("the new folder ... is in place, but ...") and writes no slip; the
empty inbox stays.

Three existing tests were changed, one in each language, for this fix alone: Python
`test_the_folder_is_synced_after_a_rename_and_slips_and_notes_are_synced`, TypeScript "K11 (i): the
folder is synced after a rename, and slips and notes are synced" and Go
`TestTheFolderIsSyncedAfterARenameAndSlipsAndNotesAreSynced`. Each counts the syncs of a `submit`
into an inbox that does not exist yet and expected "file, folder". It now expects "folder, file,
folder": the folder above the new inbox, the slip, the inbox.

### After the storage contract: two more (7 Dec 2026)

Both were found by the work of 8 Dec above and left open there. Each fix has a test, in each
language it touches, that fails on the code before it. No existing test was changed.

**What is read is not what is on disk** (Python, TypeScript, Go). After a save whose folder sync
failed, the error is raised once. The next `ingest` read the log, found the request of the slip in
it, counted the slip as known and removed its file, and nothing had ever synced the folder: a
power cut could take the request with the slip, its one other copy, already gone. Now, before
`ingest` removes a slip because its request is already in the log, it syncs the folder of the log,
after it read the log. When that sync fails, under the rule above, the slip stays and is listed
under `skipped` with the reason "the slip is in the log, but the folder of the log could not be
synced (<reason>): its request is not known to survive a power cut, so the slip was left in
place"; it is not counted under `known`, and `ingest` goes on to the next slip. On a system that
cannot sync a folder at all the slip is removed, as before. The model states the rule
(`storage_seen_then_sync_dir_kept`, `storage_drop_after_sync_dir_survives` in `LevelNeg2.lean`,
proved in Lean on a model). One sync of a folder is added for each slip that is already in the
log.

The other places that take "it is in the log" as a fact were read on the same day
(`specs/level-neg2/STORAGE.md` has the table). `act` holds: a request found started is not run,
and a request found allowed is run only after "start" was saved with a folder sync that
succeeded, which covers the approval too. The slip that another keeper took, found inside the
lock, holds: the `update` that found it saved and synced. One place is open and is not fixed
here: `submit` into an inbox that exists does not sync the folder above the inbox, so an inbox
left by a `submit` whose sync of the folder above failed is used by the next `submit` as if its
name were on disk.

**What a killed `keygen` leaves** (Python). The file of its own is named
`<key file>.new.<pid>.<8 hex>.<tag>`, 0600, as before. What an operator finds after a kill: before
the link, that file and no key file; after the link and before the file was removed, the key file
(whole) and that file, which is the same file under a second name; later, the key file alone. In
no case was the public key shown. Every `keygen` now begins, also when it then refuses because
the key file exists, by removing from the folder of its key file each regular file named
`<any name>.new.<pid>.<8 hex>.<tag>` whose tag is this host and pid namespace and whose process is
gone, by the rule of "Who holds a lock" (a pid that no process has, or a process of which no
thread is alive). nolo's `keygen` uses the same name and the same rule, so each removes what the
other left. No file is opened or read for this. Left alone: the file of a `keygen` that is
running, a file with another tag, a file whose pid is in use again by a live process, a file
nolo made before this day (no tag), and a folder or a link with such a name. What a killed `init`
left in that folder (`<log>.new.*`) has the same form and is removed too. The TypeScript and Go
keepers have no `keygen` and remove nothing.
