# 095 · keeper

Level 4 (Systems) · family: Audit trail · introduced 2026-11-23

## What it is

Keep a gate's log in a file, so that programs and people can share one gate across runs and machines. The gate (level 3) decides; the keeper remembers, lets one writer in at a time, supplies the clock and the key, and carries the pattern for acting on the outside world at most once.

## Interface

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

## Built from

Imports, in the TypeScript code: [hash](090-hash.md) (level 0), [valid-text](098-valid-text.md) (level 0), [chain](091-chain.md) (level 1), [signature](092-signature.md) (level 1), [record](093-record.md) (level 2), [gate](094-gate.md) (level 3).

## Used by

[kept-machine](096-kept-machine.md) (level 5), [toolbox](097-toolbox.md) (level 5).

## Rules proved

110 theorems in `proofs/lean/Uncode/Level4.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `keeper_now_never_before_the_last_record`: The time given is never before the last record, whatever the clock says.
- `keeper_now_is_the_clock_when_it_runs_forward`: When the clock has not gone back, the time given is the clock's.
- `keeper_times_never_go_back`: A clock that jumps back cannot put a record before an earlier one: the times in the log never go down, whatever the clock did.
- `keeper_ingest_only_appends`: Taking slips in only adds to the end of the log: what was there is still there, in place.
- `keeper_ingest_takes_every_slip`: Every slip in the inbox is in the log afterwards.
- `keeper_ingest_adds_nothing_else`: Nothing gets into the log that was not already there or in the inbox.
- `keeper_ingest_takes_no_slip_twice`: No slip is taken twice: a log without repeats stays without repeats, even when the same slip is in the inbox many times.
- `keeper_ingest_again_changes_nothing`: A slip that comes round again changes nothing: taking the same inbox in a second time leaves the log as it was.
- `keeper_ingest_in_pieces`: Slips can arrive in pieces: taking in two inboxes one after the other is taking in both together, in that order.
- `keeper_effect_runs_at_most_once`: At most once: whatever is called, in whatever order, however often the process dies, the effect of one request runs at most one time.
- `keeper_started_is_not_run_again`: A request already started is not run again: `act` on it changes nothing.
- `keeper_a_death_leaves_it_started`: If the process dies while the effect runs, the request stays started, and no further `act` moves it.
- `keeper_done_means_the_effect_ran`: When every death comes once the effect has begun (the deaths of `kStep`), a request that began allowed and is now started, done or failed had its effect run exactly once; one still allowed has not been run.
- `keeper_only_a_death_leaves_it_started`: Only a death leaves a request started: an `act` that comes back, whether the effect succeeded or failed and whatever it handed back, leaves the request done or failed.
- `keeper_a_late_death_is_a_death`: `kStep` is this with every death after the effect has begun.
- `keeper_at_most_once_wherever_it_dies`: At most once, wherever the process dies: whatever is called, in whatever order, the effect of one request runs at most one time, and a request still allowed has not been run.
- `keeper_started_does_not_say_whether_the_effect_ran`: "Started" does not say whether the effect ran: a request can be left started with its effect run once, and with its effect never begun.
- `keeper_done_or_failed_unresolved_ran_once`: What the log does say: a request that is done or failed, on which no person was asked for a word, had its effect run exactly once.
- `keeper_tries_stay_within_the_limit`: With tries, the effect of one request is attempted at most `L` times in all, whatever is called, in whatever order, however often the process dies, when no call asks for more than `L`.
- `keeper_one_try_is_act`: Asking for one try is `act` as it was: the same state and the same count.
- `keeper_first_success_ends_the_tries`: The first success ends the tries: an effect that succeeds at once is attempted once and the request is done.
- `keeper_failed_means_every_try_failed`: A request is recorded as failed only after every try allowed was made and failed.
- `keeper_tries_only_a_death_leaves_it_started`: The same with several tries: only a death leaves the request started.
- `keeper_lock_loses_no_update`: With the lock no update is lost: in whatever order the two writers take their steps, the file holds exactly one record for each writer who has finished.
- `keeper_lock_lets_one_writer_in`: With the lock at most one writer is between loading and saving.
- `keeper_without_the_lock_an_update_is_lost`: Without the lock an update is lost: there is an order of steps after which both writers have finished and the file holds one record, not two.
- `rOn_final`: A finished request refuses every record, with the same reason whether or not who asked and who approved were forgotten.
- `rStep_forget`: One record reads the same from a state and from what a carry holds of it: the same refusal with the same reason, or the same state as far as a carry holds it.
- `rStep_alike`: Two states that a carry would hold alike answer one record alike.
- `rReplay_alike`: And a whole log alike.
- `keeper_roll_carry_reads_as_the_whole_history`: (i) The state read from a carry and the new file is the state read from the whole history.
- `rReplay_no_restart`: Once a request is started, done or failed, no accepted history starts it again.
- `rStep_start`: An accepted start leaves the request started.
- `rReplay_starts_at_most_once`: In one file: an accepted history starts each request at most once.
- `keeper_roll_starts_at_most_once`: (ii) At most once across a roll-over.
- `rStep_final`: A finished request stays as it ended, whatever is recorded after it.
- `rStep_hide`: One record on a state with finished requests left out: accepted exactly when the whole state accepts it, and then the same requests are left out of what follows.
- `rStep_asked`: One accepted record: the requests the gate knows after it are those before it and the one it asks.
- `rReplay_asked`: An accepted history: the requests the gate knows at its end are those it knew at its start and those its records ask.
- `rReplay_kept`: The records of a file, read from what the carry keeps and from the state of the whole history: accepted by both or by neither, and the two states go on alike but for what the carry left out.
- `RBoth.next`: The next file: its records are accepted from what the carry keeps exactly when the whole history goes on being accepted with them, and then the two readings go on having the same in common.
- `RBoth.sees`: The walk back finds what the files left out: what a keeper sees is the state of the whole history.
- `RBoth.past`: And a request the newest file does not know, but a carry record names, is finished.
- `rChecksFrom_opened`: The files read one after the other, down to the newest: what the reading and the whole history have in common there.
- `keeper_roll_files_check_iff_the_history_is_true`: (iii) A log in several files checks out, read one file at a time from its own carry, exactly when the files tell one true history: the first file has no carry, every later carry holds the last stamp of the file before it, what its form keeps of the state of the whole history up to there and the facts the whole history up to there gives, and the whole history is accepted when replayed from nothing.
- `keeper_roll_checked_files_are_one_accepted_history`: Files that check out one at a time hold, end to end, a history the gate accepts as one log.
- `keeper_roll_checked_files_start_at_most_once`: At most once in the files of a log, whatever the form of its carry records: files that check out one at a time hold, all together, at most one start of any request.
- `rStep_ended`: One accepted record: the finished requests after it are those before it and the one it ends.
- `rReplay_ended`: An accepted history: the finished requests at its end are those at its start and those its records end.
- `keeper_roll_carry_names_the_finished_requests`: What the carry record names is what the whole history holds: a request is named by the facts the files give exactly when it stands finished at the end of the whole history, replayed from nothing as one log.
- `keeper_roll_carry_names_the_file_it_ended_in`: And the file it names is a file the request ended in: a request the carry record names with the number `n` is ended by a record of the file with that number.
- `keeper_roll_carry_names_what_ended_in_the_file_before`: A carry record of the third form names a request as finished exactly when a record of the file before it ended that request: as many as that file ended and no more, however long the history.
- `keeper_roll_walk_back_gathers_the_same_list`: What the walk back gathers of the finished requests is the very list a carry record of the second form held: that of the newest carry record of the second form (`old` are the files before it; none, when no record has that form), and then what each later file ended, with its number.
- `rChecks_snoc`: A log in several files that checks out also checks out without its newest file, and the newest file names the last stamp of the one before it; a log in one file has no such name.
- `keeper_roll_the_newest_stamp_pins_every_file`: The last stamp of the newest file stands for every file.
- `keeper_roll_the_newest_carry_pins_every_carry`: The newest file stands for the way back.
- `keeper_roll_a_check_that_remembers_is_the_check`: The check from the oldest file on that keeps in hand the carry the file before gives, compares it with the one the next file starts with and reads the file from the one in hand, and that asks nothing again of a file it knows, says yes exactly when the check of every file does: provided that each file it knows did fit, under the same number.
- `keeper_nothing_in_a_history_runs_unapproved`: Whatever a history holds, and however many requests are mixed in it: a request it shows as allowed, started, done or failed was approved, in this history, by as many different people as its rule asks for, none of them the asker.
- `keeper_roll_a_log_shown_for_a_kept_stamp`: The promise to whoever keeps one stamp of a log in several files.
- `rStep_sees`: The gate takes every record the keeper lets through, and the keeper then sees what it would see of the history with that record.
- `keeper_roll_accepted_call_is_written`: A call that is not refused is written: its record is one more in the newest file.
- `keeper_roll_changes_no_answer`: (iv) Rolling changes no answer.
- `keeper_roll_changes_no_answer_from_the_start`: A new keeper, with no file yet.
- `keeper_roll_walk_back_sees_the_whole_history`: What a keeper sees of a log that checks out, reading the newest file from its own carry record and walking back through the carry records of the others, is the state of the whole history replayed from nothing, as far as any call can read it.
- `keeper_roll_an_opened_log_answers_as_the_whole_history`: So a keeper that opens a log that checks out and goes on, rolling at any limit, answers every call from then on as one that holds the whole history in one file.
- `keeper_roll_refused_call_changes_no_file`: A call that is refused rolls nothing and writes nothing.
- `keeper_roll_file_stays_within_the_limit`: With a limit of at least 2, a file that is within the limit stays within it.
- `keeper_roll_needs_the_finished_keys`: The finished requests are needed for the answers: a keeper that did not know one that finished would change what a later call is told (from "not allowed" to "no such request").

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-4/keeper` |
| Python | `implementations/python/level-4/keeper` |
| Go | `implementations/go/level-4/keeper` |
| Rust | `implementations/rust/level-4/src/keeper.rs` |
| lunna | `implementations/lunna/level-4/keeper.lunna` |
| Reasoning pattern | `implementations/reasoning/level-4/keeper` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/keeper_diff.py`, 600 cases; `scripts/slips_diff.py`, 300 cases; `scripts/lock_diff.py`, 500 cases; `scripts/clock_diff.py`, 300 cases.

## Faults found

64 rows in `BUGS.md`: 29 failed the spec as it stood, 19 were choices where the spec was silent, 10 were missing parts, 6 were wrong statements in the spec. Rows 193 to 197, 200 to 201, 203 to 205, 207, 408, 450, 460 to 461, 485, 515 to 521, 649 to 650, 652 to 654, 663, 665 to 666, 677, 679 to 680, 685 to 688, 690, 694, 699, 703, 709, 727 to 729, 731 to 734, 737, 752, 767, 839, 848 to 851, 854 to 855, 865 to 866, 873 to 874.

## Limits and open points

**What it does not do**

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

- Still open: Keeper, built on the word of the owner on 25 Dec 2026 (row 767): `act` checks every file of the log before it runs anything, so a carry record written by hand runs nothing, in Python, TypeScript and Go. Left: an action on a log in several files reads the whole history, and the first of a process checks it (rows 839, 848 and 849: on 20 000 calls 1.3 s in Python, 0.61 s in TypeScript and 0.70 s in Go, each later one under 0.1 s; with 1 000 signed yeses in the log the first action of a Python process takes 3.8 s), so the first one still grows in step with the log; in a log with files from before 26 Dec 2026 the first look at a call or a machine step many files back reads the files in between (row 855: 3 to 4.6 s for 60 files); `find`, `pending` and the other writes still take the carry record as it stands; a program that writes `start` itself through `update` is not stopped; a log written anew, every file of it, still checks out unless its requests are signed or its head is kept elsewhere.
- Still open: Keeper, toolbox, gate, left at row 865: they are handed the rules as an object, and in an object the last of two rules of one name is all there is. A program that reads a rules file with a JSON reader of its own is not warned; one that uses `read_rules`, `readRules` or `ReadRules` is.
- Still open: Keeper: lock files and leftover temporary files written by 0.1.0 are handled the old way and such leftovers are never swept; a number beyond ±(2^53-1), 1e300 included, is now refused where Python alone used to write it (row 517).

## Spec

`specs/level-4/keeper/SPEC.md`, `specs/level-4/keeper/SCENARIOS.md`
