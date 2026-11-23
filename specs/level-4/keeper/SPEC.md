# SPEC: keeper

## Purpose
Keep a gate's log in a file, so that programs and people can share one gate across runs and
machines. The gate (level 3) decides; the keeper remembers, lets one writer in at a time, supplies
the clock and the key, and carries the pattern for acting on the outside world at most once.

## Interface (pseudocode)
```
init(path)                                             creates an empty log; refused when the file exists
load(path)                         → log               checks the log against its recorded head
save(path, log)
update(path, change)               → log               load, change, save, one writer at a time
now(log, at?)                      → text              UTC time for the next record, never before the last one

request(path, rules, who, what, rule, data?, at?)       → request id
answer(path, rules, kind, id, who, secret?, at?)        → request            kind: "approve" or "deny"; signed when a secret key is given
check(path, rules, id, who, run, secret?, at?)          → request            run(request) returns (passed, evidence); recorded, signed when a key is given
act(path, rules, id, effect, at?)                       → { ok, result } or { ok, reason }
resolve(path, rules, id, who, done or failed, at?)      → request

submit(inbox, who, what, rule, data?, at?)               → slip id            writes one small file; does not touch the log
slips(inbox)                                            → the slips waiting
ingest(path, rules, inbox, accept?, at?)                → { taken, refused, known }   the keeper takes the slips into the log

requests(path, rules)              → list of requests  (as level 3 gate `requests`)
pending(path, rules)               → those waiting, allowed or started
find(path, rules, id prefix)       → the one request whose id starts with it (at least 6 characters)
audit(path, rules)                 → { ok, at, reason }

Where:
  the file is JSON: { "log": [ { "entry", "prev", "seal" }, ... ], "head": "<64 hex>" }
  rules are level 3 gate rules; as a file: { "<rule>": { "approval", "approvers", "needs", "keys" } }
```

## Behavior
- **The file is the same in every language.** A log written by one implementation is loaded,
  audited and continued by the others, and the same steps at the same times give the same head.
- `load` refuses a file that is not a log, and one whose head does not match its links ("the log
  was cut or its head changed"). No function writes to such a file.
- `save` writes a new file and renames it over the old one, so the file is the old log or the new
  one, never half of each.
- `update` takes a lock file beside the log (`<path>.lock`). A second writer waits, by default up
  to 5 seconds, then gives up with a message that names the lock. A lock left by a dead process is
  reported, never broken automatically. When `change` fails nothing is saved and the lock is released.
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
  round again after a merge is not reported as a refusal. A slip is refused, renamed `<name>.refused.json` with the reason
  inside, when it is not a slip, when its name no longer matches its content (it was edited),
  when the gate refuses it (unknown rule), or when `accept` returns a reason. `ingest` stops
  without touching the inbox when the log itself cannot be read or was cut.
- `check` runs `run` outside the lock, then records what it returned as a gate check by `who`.
  Python also has `run_command(command, cwd?, timeout?)`: it runs a shell command and returns
  (exit code is 0, evidence), the evidence being the command, the exit code, the SHA-256 of all it
  printed and the last 400 characters. A command that does not end in time fails with exit −1.
- `answer` with a secret key signs the approval message of the gate; the gate checks it against
  the public key in the rules.
- Errors from the gate and the record pass through with their reason.

## Where it exists
| Language | |
|---|---|
| Python | the brick, and a command: `init`, `request`, `submit`, `ingest`, `pending`, `requests`, `check`, `approve`, `deny`, `start`, `done`, `fail`, `audit`, `keygen` |
| TypeScript, Go | the brick |
| Rust | not written: the standard library has no JSON, and this workspace takes no dependencies |
| lunna | not written: lunna cannot read or write files, by design |

## What it does not do
- **One keeper.** The lock orders writers on one disk, and slips let any number of others ask. But
  the log itself is written in one place. Two keepers writing two copies of the same log is not
  supported: one of them must become an asker.
- **A slip is not signed.** It says who asks; nothing proves it. What needs proof (a check, an
  approval) is signed at the keeper's end.
- **It does not protect the file.** Whoever can write the file can cut the log and the head
  together. Keep a copy of the head elsewhere (a git history that is pushed does this).
- **`run_command` runs what it is given**, in a shell, with the permissions of whoever runs the
  keeper. Read a command someone else proposed before running it.
- **At most once, not exactly once**, as in the gate.
- **No proof in Lean.** Atomic rename and file locks are promises of the operating system, not
  theorems. What the keeper adds to the gate is tested, including four writers at once and a log
  passed between three languages. The rule it relies on, at most one start, is proved at level 3.

## Why It Exists
The first real use of the gate needed about 250 lines to store the log, find a request and handle
the key, and nolo had written the same things for itself. This is that code, once.
