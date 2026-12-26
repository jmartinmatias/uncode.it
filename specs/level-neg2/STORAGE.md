# Level −2: storage and crash (the one hardware contract)

Level −2 is the machine under the language. uncode relies on one fact about it that reaches the
code without passing through level −1: what a disk keeps when the machine stops at any moment.
This file states that fact as a contract. Added 7 Dec 2026.

The model and its proofs: `proofs/lean/Uncode/LevelNeg2.lean` (33 theorems, names below).
The same model in Rust and lunna: `implementations/rust/level-neg2/src/lib.rs`,
`implementations/lunna/level-neg2/storage.lunna`.
The keeper tried against it: `test_keeper_storage.py` (Python), `storage_test.go` (Go), the two
tests named "storage:" in `keeper.test.ts` (TypeScript), each in the keeper's folder of
`implementations/<language>/level-4/keeper`.

## Who relies on it

| Code | What it saves | Where |
|---|---|---|
| keeper, the log | every change of the log | `_write` (Python), `write` (TypeScript, Go) |
| keeper, a new log | the empty log of `init` and `open_log` | `_create`, `create` |
| keeper (Python), a log that goes on in a new file | a second name for the old file, then the new file | `_keep_old`, then `_write` (see "A log that goes on in a new file") |
| keeper, slips and refused notes | one file each | `_write_new`, `writeNew` |
| keeper, a new inbox | the folder `submit` makes when it is missing | `_make_dirs`, `makeDirs` |
| nolo, the lock file | the frozen code of each intent | `save` in `implementations/nolo/nolo.py` |
| keeper (Python) and nolo, a new key file | the secret key of `keygen` | `keygen`, `cmd_keygen` |
| nolo, a source file | the text `format` and `edit` put back | `write_file` in `implementations/nolo/nolo.py` |

Each of these saves in four steps:

1. Write the new content to a new temporary file in the same folder.
2. Sync the temporary file.
3. Rename the temporary file to the name. (A new log and a new key file are linked to the name instead, which fails when the name is taken.)
4. Sync the folder.

A new inbox is a folder and not a file: it is made, and then the folder above it is synced, which
is step 4 alone (see "A folder made a moment ago").

## A folder sync that fails (the rule, 8 Dec 2026)

Step 4 can fail. Until 8 Dec 2026 the keeper and nolo dropped every failure of it, and the save
returned as done. The rule now, the same in the keeper (Python, TypeScript, Go) and in nolo:

1. A sync of the folder that fails is an error. The save does not return as done.
2. The one exception is a system that cannot sync a folder at all. There step 4 is passed in
   silence, and "a returned save survives" is not promised (see "What is not covered").
   "Cannot sync a folder at all" is exactly the outcomes of this table, and no other:

| Where | Outcome | Python (keeper, nolo) | TypeScript | Go |
|---|---|---|---|---|
| Windows only | the folder cannot be opened for reading | `os.open` raises `PermissionError` | `openSync` gives `EPERM`, `EACCES` or `EISDIR` | `os.Open` gives an error that is `fs.ErrPermission` |
| Windows only | the sync of the open folder is refused | not reached: the open fails | `fsyncSync` gives `EPERM` | `Sync` gives an error that is `fs.ErrPermission` |
| any system | the sync answers that this kind of file is not synced | `EINVAL`, `EBADF`, `ENOTSUP`, `EOPNOTSUPP` | the same four | the same four |

3. Every other outcome is a failure: `EIO`, `ENOSPC`, `EDQUOT`, `EROFS`, any other answer of the
   sync, and, outside Windows, any failure to open the folder (`EACCES` on a folder that may be
   written and not read, `EMFILE`, `ENOENT`).

The two Windows rows are written from what Python, Node and Go document for Windows. They were
not run: uncode has no Windows machine. The third row and rule 3 are tested in the three
languages and in nolo, by making the sync of a folder answer each of the codes named.

What the caller is told. When step 4 fails the rename is done: a reader sees the new content, and
a power cut may bring the old content back (`storage_failed_sync_dir_in_place`,
`storage_needs_sync_dir`). So the error says both:
"<what was saved> is in place, but its folder could not be synced (<the system's reason>): it is
not known to survive a power cut". What each caller does with it:

| Caller | On this error |
|---|---|
| keeper `update` (`request`, `answer`, `check`, `resolve`, the commands) | the error is raised; the record is in the log; the lock is given back; no temporary file is left |
| keeper `act`, saving "start" | the effect is not run; the request stays started, and a person resolves it. With "start" not known to be on disk, a power cut could bring "allowed" back and the effect would run twice |
| keeper `act`, saving the outcome | the error says the effect ran and its outcome is in the log |
| keeper `ingest`, taking a slip | the error is raised and the slip's file stays. The next `ingest` finds the slip in the log, syncs the folder of the log, and only when that sync succeeds counts the slip as known and removes the file (see "Reading is not knowing it is on disk") |
| keeper `ingest`, writing a refused note | the slip's file stays and is listed under `skipped`; the next `ingest` writes the note again |
| keeper `submit` | the error is raised; the slip is in the inbox |
| keeper `submit`, after making a missing inbox | the error is raised and no slip is written; the new inbox stays, empty |
| keeper and nolo `keygen` | the new key file is removed and the error says no key was made ("cannot make a key at ..."): nobody had seen its public key |
| keeper `init`, `open_log` | the error is raised; the empty log is at the name |
| nolo, saving "started" before a command of an effect | the command is not run; the lock file says started, and a person resolves it |
| nolo, saving the outcome of an effect | the error says the command ran and its outcome is in the lock file |
| nolo, every other save of the lock file | the error is printed and the command ends with code 1 |
| nolo `format`, `edit` | the error is printed and the command ends with code 1; the source holds the new text, and `edit` has not checked it against the laws |

In the model a save whose folder sync failed is a program that ran the first three steps and
stopped: it has not returned. One theorem says what the error says, and a second what can mend it.

| Rule | Lean |
|---|---|
| In place, not known to survive. A reader sees the new content; a crash leaves the old content or the new | `storage_failed_sync_dir_in_place` |
| A later sync of the same folder that succeeds completes the save: the new content then holds as after a save that returned | `storage_later_sync_dir_completes` |

## Reading is not knowing it is on disk (7 Dec 2026, after the rule above)

The error of a failed folder sync is raised once. A program that reads the file afterwards sees
the new content, and nothing tells it that the disk may not hold it. `ingest` did exactly that:
it read the log, found the request of a slip in it, counted the slip as known and removed its
file. After a save whose folder sync had failed, that removed the one other copy of a request
that a power cut could still take, and nothing had ever synced the folder.

The rule now, the same in the keeper in Python, TypeScript and Go: before `ingest` removes a slip
because its request is already in the log, it syncs the folder of the log, after it read the log.
When that sync fails (by the rule of "A folder sync that fails") the slip stays where it is and
is listed under `skipped` with the reason: "the slip is in the log, but the folder of the log
could not be synced (<the system's reason>): its request is not known to survive a power cut, so
the slip was left in place". It is not counted under `known`. The next `ingest` tries again. On a
system that cannot sync a folder at all the slip is removed, as a save there returns as done.

| Rule | Lean |
|---|---|
| What a reader sees at the name is on disk once the reader has synced the folder, when the file there is whole on disk. The reader needs to know nothing of how the file came to the name | `storage_seen_then_sync_dir_kept` |
| After a save whose folder sync failed, a reader that syncs the folder and then drops its own copy loses nothing: a crash leaves the new content. Without that sync the old content can come back (`storage_needs_sync_dir`) | `storage_drop_after_sync_dir_survives` |

The first rule asks that the file at the name is whole on disk. The keeper's saves give that: the
temporary file is synced before the rename (step 2 before step 3), by this writer or by any other.
The order matters: the log is read first and the folder synced after, so the sync covers the
rename that put there the file that was read, or a later one, whose file holds the same request.

The other places that read "it is in the log" or "it is there" were looked at on the same day:

| Place | What it does with what it reads | Verdict |
|---|---|---|
| `ingest`, the slip found in the log before the lock | removed the slip | the fault; fixed as above |
| `ingest`, the slip found in the log inside the lock (another keeper took it) | removes the slip after its own `update` returned | holds: every `update` saves and syncs the folder, also when it adds no record, so the removal comes after a sync that succeeded |
| `act`, a request found started | does not run the effect; a person resolves it | holds: nothing is run or removed on the strength of the read. `resolve` saves, and its sync covers "start" |
| `act`, a request found allowed (its approval may be in place only) | saves "start" before the effect | holds: the effect runs only after a save whose folder sync succeeded, and that sync covers the approval (S7) |
| `ingest`, a refused note in place only | leaves the slip, writes the note again next time | holds |
| `submit`, the same slip written again | writes and syncs again | holds |
| `submit`, an inbox that exists | does not sync the folder above it | open: see "What is not covered" |
| `init`, `open_log`, a log that exists | take it as the log | holds for records: the first save into it syncs the folder. An empty log that a power cut takes held nothing |
| `keygen`, a key file that exists | refuses to make a key | holds: nothing is removed |
| nolo, the lock file says started | does not run the command; a person resolves it | holds |
| nolo, the lock file says done or failed | reads the outcome and does not run the command again | holds: a power cut can bring "started" back, and then a person resolves it. The command is never run twice |

## What a killed `keygen` leaves (7 Dec 2026)

`keygen` (keeper in Python, nolo) writes the secret to a file of its own beside the key file,
named `<key file>.new.<pid>.<8 hex>.<tag>`, made with mode 0600. The tag is the keeper's: the
first 8 hex of SHA-256 of the host name, a newline and the pid namespace. A `keygen` that is
killed can leave that file. Until this day nothing removed it, and nolo's name had no tag.

What an operator finds after a kill, by the moment of the kill:

| Killed | Key file | The file of its own | Public key |
|---|---|---|---|
| before the link | none | there, 0600, holding the secret, part of it, or nothing | not shown: no key was made |
| after the link, before it removed its own file | there, whole, 0600 | there, the same file under a second name | not shown |
| after it removed its own file, before or after the folder sync | there, whole, 0600; before the sync it is not known to survive a power cut | gone | not shown |

In the last two rows the key file is a good key of which nobody was told the public key. It can
be deleted and a new one made.

Every `keygen`, before anything else and also when it then refuses because the key file exists,
removes from the folder of its key file each regular file named `<any name>.new.<pid>.<8 hex>.<tag>`
whose tag is this host and pid namespace and whose process is gone. "Gone" is the rule of the
keeper's lock: no process has that pid here, or the one that has it has ended and was not
collected yet. The keeper and nolo use the same name and the same rule, so each removes what the
other left. No file is opened or read for this. A new log has a file of the same form
(`<log>.new.*`), so what a killed `init` left in that folder goes too, as `clear_dead_lock` would
remove it.

What is left alone, and stays until someone deletes it by hand:

- the file of a `keygen` that is still running;
- a file whose tag is another host or pid namespace (a folder shared between machines or containers): this process cannot look there;
- a file whose pid is in use again by another live process: it is removed by the first `keygen` after that process ended;
- a file that nolo made before this day, `<key file>.new.<pid>.<8 hex>` with no tag;
- a folder, or a link, with such a name.

If no `keygen` is ever run in that folder again, the file stays. It can be deleted at any time: a
key file never depends on it.

## A folder made a moment ago (8 Dec 2026)

The model has one folder, and that folder is on the disk. A folder that was just made is a name
in the folder above it, and by S6 that name may be lost in a crash until the folder above is
synced. `submit` makes the inbox when it is missing, so it syncs the folder above each folder it
made before it writes the first slip.

| Rule | Lean |
|---|---|
| Without the sync of the folder above, a save into the new folder returns and a crash leaves nothing at the name, neither old nor new: the folder is gone | `storage_new_folder_needs_sync_above` |
| With the folder above synced, a crash leaves in the new folder what the model of one folder says | `storage_new_folder_synced_above` |
| So a save into a new folder that has returned survives, once the folder above was synced | `storage_new_folder_saved_survives` |

## A log that goes on in a new file (7 Dec 2026)

A log whose file names a limit goes on in a new file once the file holds that many records
(`specs/level-4/keeper/SPEC.md`, "A log in several files"; Python, TypeScript and Go). The storage
rules are not changed for this: each file is saved whole by the four steps, as before, and no
file is ever written in place. What is new is one more name. The old file must keep a name of
its own, `<log>.<n>`, and the new file takes the name `<log>`.

The steps of a roll-over, in the order of the code, under the lock:

1. Link the file of the log to a name of this writer's own, `<log>.tmp.<pid>.<8 hex>.<tag>`. Nothing is copied or written: it is a second name for the same file.
2. Rename that name to `<log>.<n>`.
3. Sync the folder.
4. Write the new file to a temporary file of this writer's own: the carry record and the one record the call adds.
5. Sync the temporary file.
6. Rename it to `<log>`.
7. Sync the folder.

Steps 4 to 7 are the four steps of every save. Two things are looked at on the way since 26 Dec 2026: before
step 1, whether the lock is still this writer's own, and before step 2, whether the file it has linked is
the one it read (it ends at the same stamp). A writer whose lock somebody deleted, while
another writer rolled the log over, linked the other's new file and renamed it over the full one: the
records of the full file were gone, and the call said that nothing was written (`BUGS.md`, row 850). What is
found after a kill, by the moment:

| Killed | `<log>` | `<log>.<n>` | The log is | Left behind |
|---|---|---|---|---|
| before step 1 | the old file | not there | not rolled | nothing |
| after step 1 | the old file | not there | not rolled | a second name of the log, `<log>.tmp.*`; `clear_dead_lock` removes it, and removing it changes nothing |
| after step 2 or 3 | the old file | the same file | not rolled: no file names `<log>.<n>` as the file before it, so nothing reads it | `<log>.<n>`, a second name of the log, which costs no space; the next roll-over finds it is this very file and goes on from step 3 |
| after step 4 or 5 | the old file | the same file | not rolled | the same, and the temporary file, which `clear_dead_lock` removes |
| after step 6 | the new file | the old file, whole | rolled; a power cut may still bring back the row above | nothing |
| after step 7 | the new file | the old file, whole | rolled, and it survives | nothing |

So at every moment the next call finds one of two states, and both are good: the log in the old
file alone, or the new file with the old file complete beside it. The call that was killed had
not returned, so nothing that was promised is lost in either.

Why this order, by the assumptions:

- The old file is whole on disk before anything starts: it was the temporary file of an earlier save, synced before it was renamed (S2). Steps 1 and 2 add a name and write no content.
- A reader sees the rename of step 6 only after the rename of step 2 (S1, and the order of the code), so a reader that finds the new file finds the old one.
- After a power cut the disk holds the folder as it was at some moment (S7). If it holds the new file at `<log>` it holds `<log>.<n>`, which was made earlier.
- Step 3 is not needed when S7 holds: step 7 would put both renames on disk. It is kept because the one state that would lose history is the new file on disk with no file before it, and with step 3 that state needs S3 and S7 both to fail. It costs one sync at each roll-over.
- When step 3 fails, by the rule of "A folder sync that fails", the call ends in an error that says nothing was written, and the log is not rolled. When step 7 fails, the error is the one of every save: the new file is in place and not known to survive.

Two things that follow from the second name:

- `<log>.<n>` left by a killed roll-over is the log itself under another name. A keeper that does not roll (TypeScript, Go, or `update` without the rules) may write to the log after such a kill; `<log>.<n>` then holds an earlier length of the log. The next roll-over checks exactly that (the file holds the first records of the log, stamp for stamp) before it replaces it. Any other file at that name stops the roll-over with an error, and nothing is written.
- The folder of the log must allow hard links, as it already must for the lock and for a new log.

This is not in the Lean model: the model has one name and no link (see "What is not covered").
It is tested: a real child process is killed at each of the seven moments above (before step 1,
and after each of steps 1, 2, 3, 5, 6 and 7), and ten more times at moments chosen from outside
while every save is a roll-over or next to one; after each kill the log is read, every file is
checked, the old file is compared byte for byte with the log as it stood, and the next writer
goes on (`test_keeper_rollover.py`). The sync of step 3 is made to fail and the log checked to be
untouched. As everywhere here, a killed process is not a power cut.

## What is assumed of the disk and the operating system

These are assumptions. Nothing in uncode proves or tests them. The theorems stand on them.

| # | Assumption | In the model |
|---|---|---|
| S1 | A rename inside one folder is one change: a reader, and the disk after a crash, see the name on the old file or on the new file, never on neither and never on a mix | `stRename` changes the folder in one step |
| S2 | When the sync of a file returns, the disk holds the content the file had at that moment | `stSyncFile` |
| S3 | When the sync of a folder returns, the disk holds the folder's names as they were at that moment | `stSyncDir` |
| S4 | What the disk holds stays as it is until it is written again | `stCrash` keeps `dur` and `disk` |
| S5 | A file that was written and not synced may hold anything after a crash: the new content, a part of it, nothing, or other bytes | `dur = torn` after `stWrite` |
| S6 | A change of a folder that was not synced may be lost in a crash, and may also survive: the system writes folders to disk when it chooses | `StMid.flush`, at any moment |
| S7 | Folder changes reach the disk in the order they were made: the disk never holds a later change without the earlier ones | `disk` is always a past or present value of `dir` |

S1, S2, S3 and S7 are what POSIX file systems with a journal (ext4, XFS, APFS, NTFS) are built to
give. S5 and S6 are the pessimistic side: the model lets the disk lose everything it was not asked
to keep.

## What follows

Start from a disk where the named file holds content A, synced, and no save is in progress.
Run the four steps to save content B. A crash may come before any step or after the last, and the
system may write the folder on its own between any two steps.

| Rule | Lean |
|---|---|
| Old or new. After a crash at any moment of the save, the named file reads as A or as B. Never a part, never a mix, never missing | `storage_crash_old_or_new` |
| The restart is a clean start. After that crash the disk is again one where the named file holds A or B, synced, with no save in progress. So the rule holds for the next save, and for every save after it | `storage_crash_settled` |
| A save that has returned holds. A reader sees B, and the disk holds B | `storage_saved_holds` |
| A save that has returned survives. A crash after the save returned leaves B | `storage_saved_survives` |
| A crash when no save is in progress changes nothing | `storage_crash_keeps` |
| A crash before the rename can leave the temporary file in the folder | `storage_crash_can_leave_temp` |
| A leftover temporary file changes nothing at the name, whether it is removed or left | `storage_leftover_inert` |
| No step of a save touches a file other than the named file and its own temporary file | `storage_step_leaves_others` |

## Each step is needed, and for which rule

Each line is a theorem that runs the save with one step left out or two steps swapped, from a
clean disk, and names a crash that breaks a rule.

| Change to the save | What a crash can leave | Rule broken | Lean |
|---|---|---|---|
| No temporary file: the content is written over the named file | anything | old or new | `storage_needs_temp` |
| No sync of the temporary file | anything, even after the save returned | both | `storage_needs_sync_temp` |
| Rename before the sync of the temporary file | anything, when the system writes the folder between the two | old or new | `storage_needs_sync_before_rename` |
| No rename | the old content, with or without a crash | survives | `storage_needs_rename` |
| No sync of the folder | the old content, after a reader saw the new one | survives | `storage_needs_sync_dir` |
| Sync of the folder before the rename | the same | survives | `storage_needs_rename_before_sync_dir` |

One step is not needed for one rule, and the model says so: without the sync of the folder, "old or
new" still holds (`storage_old_or_new_without_sync_dir`). The sync of the folder is there only so
that a save that has returned survives.

## What the tests show, and what they cannot

In each of the three languages a real child process saves to a log and is killed: at each of the
four moments between the steps (before the sync of the temporary file, after it, after the rename,
after the sync of the folder), on the first save of a writer and on a later one, and twelve more
times at moments chosen from outside while it saves without pause. After each kill the log is read
and checked: every seal holds, the content is the old one or the new one (the old one before the
rename, the new one after it), every save that had returned is there, removing the leftover
temporary file does not change one byte of the log, and the next writer goes on.

A killed process is not a power cut. The system keeps what the process wrote, synced or not. So
the tests try S1 as the running system shows it, and the order of the steps in the code. They do
not try S2 to S7. Trying those needs a machine that loses power or a file system built to drop
writes, and uncode has neither.

Since 8 Dec 2026 the same files also try the rule of the folder sync: the sync of a folder is
made to answer `EIO`, `ENOSPC`, `EDQUOT`, `EROFS` and `EACCES` (an error each time, with the file
in place) and `EINVAL`, `EBADF`, `ENOTSUP` and `EOPNOTSUPP` (silence each time), and what `act`,
`ingest` and `submit` then do is checked. They watch the syncs of `keygen` and of a `submit` into
an inbox that does not exist, and Python kills a `keygen` at each of its four moments. nolo's
checks are in `effects_selftest.py` (the lock file around an effect), `gate_selftest.py`
(`keygen`) and `parse_selftest.py` (`format`, `edit`). No error of a real disk was produced: the
answers are put in the place of the system's.

Since 7 Dec 2026, in each of the three languages one more test makes the folder sync fail while a
slip is taken, runs `ingest` twice more with the sync still failing (the slip stays, listed under
`skipped`), then lets the sync succeed and checks that the folder synced was the folder of the
log and that the slip was still there at that moment. And a real `keygen` is killed (Python: before
its file is synced, after it, and after the link; nolo: after its file is synced), files with
names that must be left alone are put beside what it left, and the next `keygen` is checked to
remove the one and keep the others. These tests look at names, sizes, modes and link counts; none
reads a key file.

## What is not covered

- A disk or a system that reports a sync as done when the data is not on the disk (a drive with a write cache that ignores flush, a virtual disk, a network share, `fsync` turned off). Then S2 and S3 are false and a returned save can be lost.
- A file system where rename is not one change on disk (FAT, some network file systems). Then S1 is false and a crash can leave the name missing.
- A folder that cannot be synced at all, as "A folder sync that fails" defines it. The keeper and nolo then pass step 4 without a word (`_sync_dir`, `syncDir`, `sync_dir`). On such a system "old or new" still holds and "a returned save survives" is not promised.
- What other programs do after a folder sync that failed. The error is raised once. A program that reads the file afterwards sees the new content with nothing to say it is not known to be on disk. The keeper's `ingest` syncs the folder before it removes a slip on the strength of such a read (see "Reading is not knowing it is on disk"); a program outside uncode that reads the log does not. A later save in the same folder whose sync succeeds puts the earlier rename on disk with its own (S7).
- A system that reports a failed sync once and answers the next sync of the same folder with success, without having written. Then S3 is false for that second sync. The rule of "Reading is not knowing it is on disk" stands on S3 like every other rule here.
- An inbox whose own name is not known to be on disk. When the sync of the folder above a new inbox fails, `submit` raises the error and the empty inbox stays. The next `submit` finds the inbox, does not sync the folder above it, writes the slip and returns: a power cut can then take the inbox with that slip. The same holds for an inbox made by hand and never synced. Found 7 Dec 2026 and left open: closing it means either a sync of the folder above on every `submit`, or removing the new inbox when its sync fails, and both change what tests of 8 Dec assert.
- Bytes that change on the disk by themselves (bit rot, a failing drive). S4 is assumed. The keeper's seals find such a change when the log is read; they do not undo it.
- A sync of the temporary file that fails. The keeper reports the save as failed. What the disk then holds for that temporary file is unknown, and the named file is untouched.
- The first save to a name that holds nothing. The model starts from a named file. The keeper makes a new log by link in place of rename, with the same four steps; the model does not include link.
- The second name a roll-over gives the old file. The model has one name. The order of the steps is argued from S1, S2, S3 and S7 in "A log that goes on in a new file" and tried by real kills; it is not a theorem.
- Two saves at once to the same name. The model has one writer. The keeper's lock keeps writers apart (`keeper_lock_*` in `Level4.lean`).
- A crash of the machine while a second machine reads the same folder.
- Who may write to the folder. A program that can write there can replace the named file whatever the keeper does.

## Fixed 8 Dec 2026

Four places near the save did not keep the contract. They stood under "What is not covered" until
this day.

- A folder sync that failed was dropped, and the save returned as done (keeper in the three languages, nolo). Now the rule of "A folder sync that fails".
- `keygen` wrote the secret key straight into the key file, with no sync (keeper in Python, nolo; the TypeScript and Go keepers make no key file). A power cut could leave a key file that was empty or cut, which no later `keygen` replaces. Now the four steps, with a link in place of the rename, so a key file that exists is still never replaced, and the new file is readable by its owner only from the moment it is made. When the folder sync fails the new key file is removed and no key is made: nobody had seen its public key.
- `nolo format` and `nolo edit` wrote over the source file itself. A crash while they wrote could leave the source cut. Now both write through `write_file`, the four steps. The new file gets the mode of the old one. A source path that is a symbolic link is followed, as before: the file it points to is replaced and the link stays. What changes: the source is a new file after each rewrite, so another hard link to the old one keeps the old text, and the file belongs to whoever ran nolo. When `edit` finds that its change breaks a law it puts the old text back through the same four steps.
- `submit` made a missing inbox and did not sync the folder above it (keeper in the three languages). A power cut could take a first slip together with its inbox, after `submit` had returned. Now, after making the inbox, the folder above each folder it made is synced, under the rule of "A folder sync that fails", before the slip is written. When that sync fails `submit` ends in the error and writes no slip; the new, empty inbox stays.

## Fixed 7 Dec 2026, after the four

- `ingest` removed a slip it found in the log without the folder of the log ever having been synced (keeper in the three languages). Now "Reading is not knowing it is on disk".
- Nothing removed the file a killed `keygen` left, which holds the secret (keeper in Python, nolo). Now "What a killed `keygen` leaves".

## The rest of level −2

Registers, arithmetic, addressing, branching and the clock stay named assumptions with no contract
of their own: what uncode needs of them reaches it through level −1 and is probed there
(`specs/level-neg1/SUBSTRATE.md`). I/O is the line this file makes a contract of, for storage only.
