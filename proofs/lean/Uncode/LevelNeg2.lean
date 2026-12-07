/-!
# uncode.it, level −2: one hardware fact, storage and crash, checked in Lean 4

The contract is `specs/level-neg2/STORAGE.md`. The keeper (level 4) saves a file in four steps:
write the new content to a temporary file, sync that file, rename it over the named file, sync
the folder. It relies on two things: after a crash at any moment the named file holds the old
content or the new content, and once the save has returned the new content survives.

The model. A disk holds files and a folder. Each file has the content a running program reads
(`mem`) and the content that survives a crash (`dur`). The folder exists twice: as running
programs see it (`dir`) and as the disk holds it (`disk`). A file that was written and not synced
has `dur = torn`: after a crash it may hold anything. A folder change that was not synced is not
on the disk, but the system may write the folder on its own at any moment (`StMid.flush`), so an
unsynced change may also survive. A crash (`stCrash`) keeps `dur` and `disk` and nothing else.

What the model assumes of the disk and the system is in the definition of `stStep` and `stCrash`:
rename is one change of the folder, whole or not at all; a sync puts on disk what it was asked to;
what is on disk stays. None of this is proved here: it is what the theorems stand on.
-/

namespace Uncode.LNeg2

universe u
variable {α : Type u}

/-- What a file holds: a whole content, or anything at all (cut, mixed, empty). -/
inductive StData (α : Type u) where
  | whole (c : α)
  | torn
  deriving DecidableEq, Repr

/-- A file: what a running program reads, and what survives a crash. -/
structure StFile (α : Type u) where
  mem : StData α
  dur : StData α
  deriving DecidableEq, Repr

/-- A folder: which file stands at the name, which file is the temporary file of the save in
progress, and the temporary files left by saves that died. Files are named by their place in
`StDisk.files`. -/
structure StDir where
  named : Option Nat
  temp : Option Nat
  left : List Nat
  deriving DecidableEq, Repr

/-- The disk: every file made so far, the folder as programs see it, the folder as the disk holds it. -/
structure StDisk (α : Type u) where
  files : List (StFile α)
  dir : StDir
  disk : StDir

/-- One step of a program. The first four are the save. `writeNamed` writes over the named file
itself, with no temporary file: it is here to show why the temporary file is needed. -/
inductive StOp (α : Type u) where
  | write (c : α)
  | syncTemp
  | rename
  | syncDir
  | writeNamed (c : α)
  deriving DecidableEq, Repr

/-- Write the new content to a new temporary file. It can be read at once; it is not on disk. -/
def stWrite (c : α) (s : StDisk α) : StDisk α :=
  { s with files := s.files ++ [⟨.whole c, .torn⟩], dir := { s.dir with temp := some s.files.length } }

/-- Sync one file: what a program reads from it is now what survives. -/
def stSyncFile (i : Nat) (s : StDisk α) : StDisk α :=
  match s.files[i]? with
  | some f => { s with files := s.files.set i ⟨f.mem, f.mem⟩ }
  | none => s

/-- Sync the temporary file. -/
def stSyncTemp (s : StDisk α) : StDisk α :=
  match s.dir.temp with
  | some j => stSyncFile j s
  | none => s

/-- Rename the temporary file over the named file: one change of the folder as programs see it. -/
def stRename (s : StDisk α) : StDisk α :=
  match s.dir.temp with
  | some j => { s with dir := { s.dir with named := some j, temp := none } }
  | none => s

/-- Sync the folder: the disk now holds the folder as programs see it. The system may also do
this on its own at any moment. -/
def stSyncDir (s : StDisk α) : StDisk α := { s with disk := s.dir }

/-- Write over the named file in place. -/
def stWriteNamed (c : α) (s : StDisk α) : StDisk α :=
  match s.dir.named with
  | some i => { s with files := s.files.set i ⟨.whole c, .torn⟩ }
  | none => s

def stStep (s : StDisk α) : StOp α → StDisk α
  | .write c => stWrite c s
  | .syncTemp => stSyncTemp s
  | .rename => stRename s
  | .syncDir => stSyncDir s
  | .writeNamed c => stWriteNamed c s

/-- The save, as the keeper does it. -/
def stSave (b : α) : List (StOp α) := [.write b, .syncTemp, .rename, .syncDir]

/-- A crash and the restart after it: every file holds what was on disk, the folder is the one
on disk, and a temporary file that was in it is now a leftover. -/
def stCrash (s : StDisk α) : StDisk α :=
  let d : StDir := { named := s.disk.named, temp := none, left := s.disk.left ++ s.disk.temp.toList }
  { files := s.files.map (fun f => ⟨f.dur, f.dur⟩), dir := d, disk := d }

/-- Remove the leftovers. -/
def stSweep (s : StDisk α) : StDisk α :=
  { s with dir := { s.dir with left := [] }, disk := { s.disk with left := [] } }

/-- What a program reads at the name. -/
def stRead (s : StDisk α) : Option (StData α) :=
  match s.dir.named with
  | some i => (s.files[i]?).map (·.mem)
  | none => none

/-- `StMid s ops t`: while a program runs `ops` from `s`, `t` is a state a crash may find. The
crash may come before any step, and the system may write the folder on its own between steps. -/
inductive StMid : StDisk α → List (StOp α) → StDisk α → Prop where
  | here (s ops) : StMid s ops s
  | flush {s ops t} : StMid (stSyncDir s) ops t → StMid s ops t
  | step {s op rest t} : StMid (stStep s op) rest t → StMid s (op :: rest) t

/-- `StDone s ops t`: the program has run all of `ops` from `s` and returned; `t` is a state it
may have left. -/
inductive StDone : StDisk α → List (StOp α) → StDisk α → Prop where
  | done (s) : StDone s [] s
  | flush {s ops t} : StDone (stSyncDir s) ops t → StDone s ops t
  | step {s op rest t} : StDone (stStep s op) rest t → StDone s (op :: rest) t

/-- The named file holds `x`, read and on disk, and no save is in progress. -/
def StHolds (x : α) (s : StDisk α) : Prop :=
  ∃ i, s.dir.named = some i ∧ s.disk.named = some i ∧ s.files[i]? = some ⟨.whole x, .whole x⟩ ∧
    s.dir.temp = none

/-- The disk holds `x` at the name: what a crash now would leave there. -/
def StKept (x : α) (s : StDisk α) : Prop :=
  ∃ i f, s.disk.named = some i ∧ s.files[i]? = some f ∧ f.dur = .whole x

/-- A disk with one file, holding `a` at the name, and nothing else. -/
def stClean (a : α) : StDisk α :=
  { files := [⟨.whole a, .whole a⟩], dir := ⟨some 0, none, []⟩, disk := ⟨some 0, none, []⟩ }

/-! ## What a crash leaves -/

/-- What the disk holds at the name is what the restart finds there, with no save in progress. -/
theorem storage_crash_restores {x : α} {s : StDisk α} (h : StKept x s) : StHolds x (stCrash s) := by
  obtain ⟨i, f, hn, hf, hd⟩ := h
  refine ⟨i, hn, hn, ?_, rfl⟩
  simp [stCrash, hf, hd]

theorem storage_holds_kept {x : α} {s : StDisk α} (h : StHolds x s) : StKept x s := by
  obtain ⟨i, _, hd, hf, _⟩ := h
  exact ⟨i, _, hd, hf, rfl⟩

/-- A program reads `x` at the name. -/
theorem storage_holds_reads {x : α} {s : StDisk α} (h : StHolds x s) : stRead s = some (.whole x) := by
  obtain ⟨i, hn, _, hf, _⟩ := h
  simp [stRead, hn, hf]

/-- A crash when nothing is in progress changes nothing at the name. -/
theorem storage_crash_keeps {x : α} {s : StDisk α} (h : StHolds x s) : StHolds x (stCrash s) :=
  storage_crash_restores (storage_holds_kept h)

/-! ## The save, phase by phase -/

/-- After the write, before the rename: the old file stands at the name, read and on disk; the
temporary file holds the new content for readers, and on disk too once it is synced. -/
def StTemp (a b : α) (synced : Bool) (s : StDisk α) : Prop :=
  ∃ i j d, i ≠ j ∧ s.dir.named = some i ∧ s.disk.named = some i ∧
    s.files[i]? = some ⟨.whole a, .whole a⟩ ∧ s.dir.temp = some j ∧
    s.files[j]? = some ⟨.whole b, d⟩ ∧ (synced = true → d = .whole b)

/-- After the rename, before the folder is known to be on disk: readers see the new file; the
disk holds the old name or the new one, and both files are whole on disk. -/
def StRenamed (a b : α) (s : StDisk α) : Prop :=
  ∃ i j, s.dir.named = some j ∧ s.dir.temp = none ∧ s.files[j]? = some ⟨.whole b, .whole b⟩ ∧
    s.files[i]? = some ⟨.whole a, .whole a⟩ ∧ (s.disk.named = some i ∨ s.disk.named = some j)

/-- Where the save is, by the steps still to run. -/
def StInv (a b : α) (ops : List (StOp α)) (s : StDisk α) : Prop :=
  (ops = stSave b ∧ StHolds a s) ∨
  (ops = [.syncTemp, .rename, .syncDir] ∧ StTemp a b false s) ∨
  (ops = [.rename, .syncDir] ∧ StTemp a b true s) ∨
  (ops = [.syncDir] ∧ StRenamed a b s) ∨
  (ops = [] ∧ StHolds b s)

theorem storage_inv_flush {a b : α} {ops : List (StOp α)} {s : StDisk α} (h : StInv a b ops s) :
    StInv a b ops (stSyncDir s) := by
  rcases h with ⟨e, i, hn, _, hf, ht⟩ | ⟨e, i, j, d, hij, hn, _, hi, ht, hj, hd⟩ |
      ⟨e, i, j, d, hij, hn, _, hi, ht, hj, hd⟩ | ⟨e, i, j, hn, ht, hj, hi, _⟩ | ⟨e, i, hn, _, hf, ht⟩
  · exact .inl ⟨e, i, hn, hn, hf, ht⟩
  · exact .inr (.inl ⟨e, i, j, d, hij, hn, hn, hi, ht, hj, hd⟩)
  · exact .inr (.inr (.inl ⟨e, i, j, d, hij, hn, hn, hi, ht, hj, hd⟩))
  · exact .inr (.inr (.inr (.inl ⟨e, i, j, hn, ht, hj, hi, .inr hn⟩)))
  · exact .inr (.inr (.inr (.inr ⟨e, i, hn, hn, hf, ht⟩)))

theorem storage_inv_step {a b : α} {op : StOp α} {rest : List (StOp α)} {s : StDisk α}
    (h : StInv a b (op :: rest) s) : StInv a b rest (stStep s op) := by
  rcases h with ⟨e, i, hn, hd, hf, ht⟩ | ⟨e, i, j, d, hij, hn, hd, hi, ht, hj, hs⟩ |
      ⟨e, i, j, d, hij, hn, hd, hi, ht, hj, hs⟩ | ⟨e, i, j, hn, ht, hj, hi, hd⟩ | ⟨e, _⟩
  · -- the write
    obtain ⟨rfl, rfl⟩ := List.cons.inj e
    have hlt : i < s.files.length := (List.getElem?_eq_some_iff.mp hf).1
    refine .inr (.inl ⟨rfl, i, s.files.length, .torn, Nat.ne_of_lt hlt, hn, hd, ?_, rfl, ?_, ?_⟩)
    · simp [stStep, stWrite, List.getElem?_append_left hlt, hf]
    · simp [stStep, stWrite]
    · intro h; cases h
  · -- the sync of the temporary file
    obtain ⟨rfl, rfl⟩ := List.cons.inj e
    have hlt : j < s.files.length := (List.getElem?_eq_some_iff.mp hj).1
    have hstep : stStep s .syncTemp = { s with files := s.files.set j ⟨.whole b, .whole b⟩ } := by
      simp [stStep, stSyncTemp, stSyncFile, ht, hj]
    rw [hstep]
    exact .inr (.inr (.inl ⟨rfl, i, j, .whole b, hij, hn, hd,
      (List.getElem?_set_ne (Ne.symm hij)).trans hi, ht, List.getElem?_set_self hlt, fun _ => rfl⟩))
  · -- the rename
    obtain ⟨rfl, rfl⟩ := List.cons.inj e
    have hb : d = .whole b := hs rfl
    subst hb
    refine .inr (.inr (.inr (.inl ⟨rfl, i, j, ?_, ?_, ?_, ?_, .inl ?_⟩))) <;>
      simp [stStep, stRename, ht, hj, hi, hd]
  · -- the sync of the folder
    obtain ⟨rfl, rfl⟩ := List.cons.inj e
    exact .inr (.inr (.inr (.inr ⟨rfl, j, hn, hn, hj, ht⟩)))
  · cases e

/-- In every phase the disk holds the old content or the new content at the name. -/
theorem storage_inv_kept {a b : α} {ops : List (StOp α)} {s : StDisk α} (h : StInv a b ops s) :
    StKept a s ∨ StKept b s := by
  rcases h with ⟨_, h⟩ | ⟨_, i, j, d, _, _, hd, hi, _⟩ | ⟨_, i, j, d, _, _, hd, hi, _⟩ |
      ⟨_, i, j, _, _, hj, hi, hd | hd⟩ | ⟨_, h⟩
  · exact .inl (storage_holds_kept h)
  · exact .inl ⟨i, _, hd, hi, rfl⟩
  · exact .inl ⟨i, _, hd, hi, rfl⟩
  · exact .inl ⟨i, _, hd, hi, rfl⟩
  · exact .inr ⟨j, _, hd, hj, rfl⟩
  · exact .inr (storage_holds_kept h)

theorem storage_mid_inv {a b : α} {s t : StDisk α} {ops : List (StOp α)} (h : StMid s ops t) :
    StInv a b ops s → ∃ ops', StInv a b ops' t := by
  induction h with
  | here s ops => exact fun hi => ⟨ops, hi⟩
  | flush _ ih => exact fun hi => ih (storage_inv_flush hi)
  | step _ ih => exact fun hi => ih (storage_inv_step hi)

theorem storage_done_inv {a b : α} {s t : StDisk α} {ops : List (StOp α)} (h : StDone s ops t) :
    StInv a b ops s → StInv a b [] t := by
  induction h with
  | done s => exact id
  | flush _ ih => exact fun hi => ih (storage_inv_flush hi)
  | step _ ih => exact fun hi => ih (storage_inv_step hi)

/-! ## The two properties the keeper relies on -/

/-- Old or new, as states: after a crash at any moment of a save, the restart finds the named file
holding the old content or the new content, whole, with no save in progress. So the same holds
for the next save, and the one after. -/
theorem storage_crash_settled {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StMid s (stSave b) t) : StHolds a (stCrash t) ∨ StHolds b (stCrash t) := by
  obtain ⟨_, hi⟩ := storage_mid_inv h (.inl ⟨rfl, h0⟩)
  exact (storage_inv_kept hi).imp storage_crash_restores storage_crash_restores

/-- Old or new, as a reader sees it: after a crash at any moment of a save, the named file reads
as the old content or as the new content. Never anything else, never nothing. -/
theorem storage_crash_old_or_new {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StMid s (stSave b) t) :
    stRead (stCrash t) = some (.whole a) ∨ stRead (stCrash t) = some (.whole b) :=
  (storage_crash_settled h0 h).imp storage_holds_reads storage_holds_reads

/-- A save that has returned left the new content at the name, read and on disk. -/
theorem storage_saved_holds {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StDone s (stSave b) t) : StHolds b t := by
  rcases storage_done_inv h (.inl ⟨rfl, h0⟩) with ⟨e, _⟩ | ⟨e, _⟩ | ⟨e, _⟩ | ⟨e, _⟩ | ⟨_, hb⟩
  · cases e
  · cases e
  · cases e
  · cases e
  · exact hb

/-- Once the save has returned, a crash leaves the new content. -/
theorem storage_saved_survives {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StDone s (stSave b) t) : stRead (stCrash t) = some (.whole b) :=
  storage_holds_reads (storage_crash_keeps (storage_saved_holds h0 h))

/-- A crash moment of a shorter program is a crash moment of any program that begins with it. -/
theorem storage_mid_prefix {s t : StDisk α} {ops : List (StOp α)} (more : List (StOp α))
    (h : StMid s ops t) : StMid s (ops ++ more) t := by
  induction h with
  | here s ops => exact .here s _
  | flush _ ih => exact .flush ih
  | step _ ih => exact .step ih

/-! ## Each step is needed

Each theorem below runs the save with one step left out, or two steps in the other order, from a
clean disk holding `a`, and names a crash that breaks one of the two properties. -/

/-- Without the temporary file (the new content written over the named file itself): a crash
after the write finds the named file holding anything. -/
theorem storage_needs_temp (a b : α) :
    ∃ t, StMid (stClean a) [.writeNamed b] t ∧ stRead (stCrash t) = some .torn :=
  ⟨_, .step (.here _ _), rfl⟩

/-- Without the sync of the temporary file: the save returns, and a crash after it finds the
named file holding anything. Both properties fail. -/
theorem storage_needs_sync_temp (a b : α) :
    ∃ t, StDone (stClean a) [.write b, .rename, .syncDir] t ∧ stRead (stCrash t) = some .torn :=
  ⟨_, .step (.step (.step (.done _))), rfl⟩

/-- With the rename before the sync of the temporary file: when the system writes the folder on
its own between the two, a crash there finds the named file holding anything. -/
theorem storage_needs_sync_before_rename (a b : α) :
    ∃ t, StMid (stClean a) [.write b, .rename, .syncTemp, .syncDir] t ∧
      stRead (stCrash t) = some .torn :=
  ⟨_, .step (.step (.flush (.here _ _))), rfl⟩

/-- Without the rename: the save returns and the named file still holds the old content, with or
without a crash. -/
theorem storage_needs_rename (a b : α) :
    ∃ t, StDone (stClean a) [.write b, .syncTemp, .syncDir] t ∧
      stRead t = some (.whole a) ∧ stRead (stCrash t) = some (.whole a) :=
  ⟨_, .step (.step (.step (.done _))), rfl, rfl⟩

/-- Without the sync of the folder: the save returns, a reader sees the new content, and a crash
after it brings the old content back. A save that had returned is lost. -/
theorem storage_needs_sync_dir (a b : α) :
    ∃ t, StDone (stClean a) [.write b, .syncTemp, .rename] t ∧
      stRead t = some (.whole b) ∧ stRead (stCrash t) = some (.whole a) :=
  ⟨_, .step (.step (.step (.done _))), rfl, rfl⟩

/-- With the sync of the folder before the rename: the same loss. -/
theorem storage_needs_rename_before_sync_dir (a b : α) :
    ∃ t, StDone (stClean a) [.write b, .syncTemp, .syncDir, .rename] t ∧
      stRead t = some (.whole b) ∧ stRead (stCrash t) = some (.whole a) :=
  ⟨_, .step (.step (.step (.step (.done _)))), rfl, rfl⟩

/-- The sync of the folder is not needed for "old or new": without it, a crash at any moment
still leaves the old content or the new content. It is needed only so that a save that has
returned survives (`storage_needs_sync_dir`). -/
theorem storage_old_or_new_without_sync_dir {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StMid s [.write b, .syncTemp, .rename] t) :
    stRead (stCrash t) = some (.whole a) ∨ stRead (stCrash t) = some (.whole b) :=
  storage_crash_old_or_new h0 (storage_mid_prefix [.syncDir] h)

/-! ## A sync of the folder that fails (8 Dec 2026)

When the sync of the folder fails, the program has run the first three steps and stops there: the
save has not returned. The keeper then reports an error that says two things, and both are
proved here: the new content is in place, and it is not known to survive. -/

/-- A program that has run the first steps of a save and stopped is in the phase of the steps
still to run. `storage_done_inv` is the case with no step left. -/
theorem storage_done_inv_prefix {a b : α} {s t : StDisk α} {ops more : List (StOp α)}
    (h : StDone s ops t) : StInv a b (ops ++ more) s → StInv a b more t := by
  induction h with
  | done s => exact id
  | flush _ ih => exact fun hi => ih (storage_inv_flush hi)
  | step _ ih => exact fun hi => ih (storage_inv_step hi)

/-- After the write, the sync of the temporary file and the rename, with the sync of the folder
not done: the save is in its last phase. -/
theorem storage_unsynced_renamed {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StDone s [.write b, .syncTemp, .rename] t) : StRenamed a b t := by
  have hi : StInv a b [.syncDir] t :=
    storage_done_inv_prefix (more := [.syncDir]) h (.inl ⟨rfl, h0⟩)
  rcases hi with ⟨e, _⟩ | ⟨e, _⟩ | ⟨e, _⟩ | ⟨_, hr⟩ | ⟨e, _⟩
  · cases e
  · cases e
  · cases e
  · exact hr
  · cases e

/-- A save whose sync of the folder failed is in place and not known to survive: a reader sees
the new content, and a crash leaves the old content or the new. This is what the error of the
keeper says. That the old content can in fact come back is `storage_needs_sync_dir`. -/
theorem storage_failed_sync_dir_in_place {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StDone s [.write b, .syncTemp, .rename] t) :
    stRead t = some (.whole b) ∧
      (stRead (stCrash t) = some (.whole a) ∨ stRead (stCrash t) = some (.whole b)) := by
  obtain ⟨i, j, hn, _, hj, hi, hd⟩ := storage_unsynced_renamed h0 h
  refine ⟨by simp [stRead, hn, hj], ?_⟩
  rcases hd with hd | hd
  · exact .inl (storage_holds_reads (storage_crash_restores ⟨i, _, hd, hi, rfl⟩))
  · exact .inr (storage_holds_reads (storage_crash_restores ⟨j, _, hd, hj, rfl⟩))

/-- A later sync of the same folder that succeeds completes the save: the new content then holds
as after a save that returned. So a next save in that folder, when its own sync of the folder
succeeds, puts the earlier rename on disk as well. -/
theorem storage_later_sync_dir_completes {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StDone s [.write b, .syncTemp, .rename] t) : StHolds b (stSyncDir t) := by
  obtain ⟨_, j, hn, ht, hj, _, _⟩ := storage_unsynced_renamed h0 h
  exact ⟨j, hn, hn, hj, ht⟩

/-! ## Reading is not knowing it is on disk (7 Dec 2026, after the rule above)

After a sync of the folder that failed, the error is raised once. A program that reads the file
later sees the new content, with nothing to say whether the disk holds it. `ingest` read the log,
found the request of a slip in it, and removed the slip: the one other copy of the request. The
rule now: before it acts on what it read, the reader syncs the folder. -/

/-- What a reader sees at the name is on disk once the reader has synced the folder, when the
file there is whole on disk. The reader needs to know nothing of how the file came to the name,
and the system may write the folder on its own before or after. -/
theorem storage_seen_then_sync_dir_kept {x : α} {s : StDisk α} {i : Nat}
    (hn : s.dir.named = some i) (hf : s.files[i]? = some ⟨.whole x, .whole x⟩) :
    StKept x (stSyncDir s) :=
  ⟨i, _, hn, hf, rfl⟩

/-- A request that is dropped only after a sync of the folder that succeeded is not lost: after
a save whose own sync of the folder failed, a reader that syncs the folder and then drops its
copy leaves a disk where a crash finds the new content. Without that sync the old content can
come back (`storage_needs_sync_dir`), and the dropped copy is then the only one there was. -/
theorem storage_drop_after_sync_dir_survives {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StDone s [.write b, .syncTemp, .rename] t) :
    stRead (stCrash (stSyncDir t)) = some (.whole b) :=
  storage_holds_reads (storage_crash_keeps (storage_later_sync_dir_completes h0 h))

/-! ## A folder made a moment ago (8 Dec 2026)

The model above has one folder, and that folder is on the disk. A folder that was just made is
a name in the folder above it, and that name is a change of the folder above: until the folder
above is synced, the disk may not hold it. `submit` makes the inbox when it is missing, so it
syncs the folder above before it writes the first slip. -/

/-- A folder made a moment ago: the disk inside it, and whether the folder above it holds its
name on disk. -/
structure StNew (α : Type u) where
  inner : StDisk α
  linked : Bool

/-- Sync the folder above: the disk now holds the name of the new folder. The system may also do
this on its own at any moment. -/
def stSyncAbove (n : StNew α) : StNew α := { n with linked := true }

/-- A crash and the restart after it. When the disk does not hold the name of the new folder,
the folder is gone with all that was in it. -/
def stCrashNew (n : StNew α) : Option (StDisk α) :=
  if n.linked then some (stCrash n.inner) else none

/-- What a program reads at the name inside the new folder after the restart: nothing when the
folder is gone. -/
def stReadNew (o : Option (StDisk α)) : Option (StData α) := o.bind stRead

/-- Without the sync of the folder above: a save into the new folder returns, with all four of
its steps, and a crash leaves nothing at the name, neither the old content nor the new. The
folder is gone. -/
theorem storage_new_folder_needs_sync_above (a b : α) :
    ∃ t, StDone (stClean a) (stSave b) t ∧ stRead t = some (.whole b) ∧
      stReadNew (stCrashNew ⟨t, false⟩) = none :=
  ⟨_, .step (.step (.step (.step (.done _)))), rfl, rfl⟩

/-- With the folder above synced, a crash leaves in the new folder what the model of one folder
says: every theorem above holds inside it. -/
theorem storage_new_folder_synced_above (n : StNew α) :
    stCrashNew (stSyncAbove n) = some (stCrash n.inner) := rfl

/-- So a save into a new folder that has returned survives, once the folder above was synced. -/
theorem storage_new_folder_saved_survives {a b : α} {s t : StDisk α} (h0 : StHolds a s)
    (h : StDone s (stSave b) t) :
    stReadNew (stCrashNew (stSyncAbove ⟨t, false⟩)) = some (.whole b) :=
  storage_saved_survives h0 h

/-! ## Leftover temporary files -/

/-- A crash before the rename can leave the temporary file in the folder: here the system wrote
the folder on its own after the write. -/
theorem storage_crash_can_leave_temp (a b : α) :
    ∃ t, StMid (stClean a) (stSave b) t ∧ (stCrash t).dir.left = [1] ∧
      stRead (stCrash t) = some (.whole a) :=
  ⟨_, .step (.flush (.here _ _)), rfl, rfl⟩

/-- Leftovers change nothing at the name: with any leftovers in the folder, removed or not, the
named file reads the same and the disk holds the same there. -/
theorem storage_leftover_inert (x : α) (s : StDisk α) :
    stRead (stSweep s) = stRead s ∧ (StHolds x (stSweep s) ↔ StHolds x s) ∧
      (StKept x (stSweep s) ↔ StKept x s) :=
  ⟨rfl, Iff.rfl, Iff.rfl⟩

/-- No step of a save touches a file that is not its own temporary file: a file at place `k`
that is neither the named file nor the temporary file is the same after any step. Leftovers and
the save do not meet. -/
theorem storage_step_leaves_others (s : StDisk α) (op : StOp α) (k : Nat) (f : StFile α)
    (hk : s.files[k]? = some f) (hn : s.dir.named ≠ some k) (ht : s.dir.temp ≠ some k) :
    (stStep s op).files[k]? = some f := by
  have hlt : k < s.files.length := (List.getElem?_eq_some_iff.mp hk).1
  cases op with
  | write c => simp [stStep, stWrite, List.getElem?_append_left hlt, hk]
  | syncTemp =>
    cases hj : s.dir.temp with
    | none => simp [stStep, stSyncTemp, hj, hk]
    | some j =>
      have hjk : j ≠ k := fun e => ht (by rw [hj, e])
      cases hf : s.files[j]? <;> simp [stStep, stSyncTemp, stSyncFile, hj, hf, hk, hjk]
  | rename => cases hj : s.dir.temp <;> simp [stStep, stRename, hj, hk]
  | syncDir => simpa [stStep, stSyncDir] using hk
  | writeNamed c =>
    cases hi : s.dir.named with
    | none => simp [stStep, stWriteNamed, hi, hk]
    | some i =>
      have hik : i ≠ k := fun e => hn (by rw [hi, e])
      simp [stStep, stWriteNamed, hi, hk, hik]

end Uncode.LNeg2
