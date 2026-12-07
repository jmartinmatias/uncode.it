# Level −2: storage and crash (the one hardware contract)

Level −2 is the machine under the language. uncode relies on one fact about it that reaches the
code without passing through level −1: what a disk keeps when the machine stops at any moment.
This file states that fact as a contract. Added 7 Dec 2026.

The model and its proofs: `proofs/lean/Uncode/LevelNeg2.lean` (24 theorems, names below).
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
| keeper, slips and refused notes | one file each | `_write_new`, `writeNew` |
| nolo, the lock file | the frozen code of each intent | `save` in `implementations/nolo/nolo.py` |

Each of these saves in four steps:

1. Write the new content to a new temporary file in the same folder.
2. Sync the temporary file.
3. Rename the temporary file to the name. (A new log is linked to the name instead, which fails when the name is taken.)
4. Sync the folder.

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

## What is not covered

- A disk or a system that reports a sync as done when the data is not on the disk (a drive with a write cache that ignores flush, a virtual disk, a network share, `fsync` turned off). Then S2 and S3 are false and a returned save can be lost.
- A file system where rename is not one change on disk (FAT, some network file systems). Then S1 is false and a crash can leave the name missing.
- A folder that cannot be synced. The keeper and nolo then skip step 4 without a word (`_sync_dir`, `syncDir`). On such a system "old or new" still holds and "a returned save survives" is not promised.
- Bytes that change on the disk by themselves (bit rot, a failing drive). S4 is assumed. The keeper's seals find such a change when the log is read; they do not undo it.
- A sync that fails. The keeper reports the save as failed. What the disk then holds for that temporary file is unknown, and the named file is untouched.
- The first save to a name that holds nothing. The model starts from a named file. The keeper makes a new log by link in place of rename, with the same four steps; the model does not include link.
- Two saves at once to the same name. The model has one writer. The keeper's lock keeps writers apart (`keeper_lock_*` in `Level4.lean`).
- A crash of the machine while a second machine reads the same folder.
- Who may write to the folder. A program that can write there can replace the named file whatever the keeper does.
- Files that are written with no temporary file. These are outside the contract, and a crash can cut them: the key file of `keygen` (keeper in Python, nolo), and the source file that `nolo format` and `nolo edit` rewrite.
- A new inbox folder. `submit` makes the inbox when it is missing and syncs the inbox, not the folder above it. A crash can lose a first slip together with its new inbox.

## The rest of level −2

Registers, arithmetic, addressing, branching and the clock stay named assumptions with no contract
of their own: what uncode needs of them reaches it through level −1 and is probed there
(`specs/level-neg1/SUBSTRATE.md`). I/O is the line this file makes a contract of, for storage only.
