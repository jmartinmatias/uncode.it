import Uncode.Level3

/-!
# uncode.it level 4 in Lean, started

Level 4 is where bricks meet the outside world: files, clocks, other machines. Lean cannot prove
what an operating system does. What it can prove is that the keeper's own rules are right, given
that the system keeps its promises. Each assumption is named where it is used.

Core Lean only, no Mathlib, no `sorry`.
-/

namespace Uncode.L4

/-! ## keeper: one log in a file, shared without losing or repeating anything

The keeper keeps a gate's log in a file. Four of its rules are modelled here, each on its own
small model. The clock: the time given to the next record is the clock, but never before the last
record. Slips: requests written elsewhere as small files named after their content, taken into
the log by the keeper. Acting: the effect on the outside world runs at most once, even when the
process dies in the middle. The lock: two writers who each load, change and save.

Assumed, not proved: that a rename replaces a file whole, that a lock file lets one writer in,
and that two different slips do not get the same name (the hash does not collide).
-/

section keeper

/-! The clock. Times are numbers. -/

/-- The time for the next record: the clock, but never before the last record. -/
def kNow (last clock : Nat) : Nat := max last clock

/-- The times given to a run of records, each from what the clock said then. -/
def kStamps : Nat → List Nat → List Nat
  | _, [] => []
  | last, c :: cs => kNow last c :: kStamps (kNow last c) cs

/-- The time given is never before the last record, whatever the clock says. -/
theorem keeper_now_never_before_the_last_record (last clock : Nat) : last ≤ kNow last clock :=
  Nat.le_max_left _ _

/-- When the clock has not gone back, the time given is the clock's. -/
theorem keeper_now_is_the_clock_when_it_runs_forward (last clock : Nat) (h : last ≤ clock) :
    kNow last clock = clock := Nat.max_eq_right h

theorem kStamps_from (last : Nat) (cs : List Nat) : ∀ t ∈ kStamps last cs, last ≤ t := by
  induction cs generalizing last with
  | nil => intro t ht; cases ht
  | cons c cs ih =>
      intro t ht
      simp only [kStamps, List.mem_cons] at ht
      rcases ht with rfl | ht
      · exact keeper_now_never_before_the_last_record _ _
      · exact Nat.le_trans (keeper_now_never_before_the_last_record last c) (ih _ t ht)

/-- A clock that jumps back cannot put a record before an earlier one: the times in the log never
go down, whatever the clock did. -/
theorem keeper_times_never_go_back (last : Nat) (clocks : List Nat) :
    (kStamps last clocks).Pairwise (· ≤ ·) := by
  induction clocks generalizing last with
  | nil => exact List.Pairwise.nil
  | cons c cs ih =>
      simp only [kStamps]
      exact List.Pairwise.cons (kStamps_from _ cs) (ih _)

/-! Slips. A slip is named after its content, so a slip is its name: a number. The log is the list
of slips taken in so far. -/

/-- Take the slips of an inbox into the log: each one that is not there yet goes to the end. -/
def kIngest (log inbox : List Nat) : List Nat :=
  inbox.foldl (fun l s => if s ∈ l then l else l ++ [s]) log

theorem kIngest_cons (log : List Nat) (s : Nat) (rest : List Nat) :
    kIngest log (s :: rest) = kIngest (if s ∈ log then log else log ++ [s]) rest := rfl

/-- Taking slips in only adds to the end of the log: what was there is still there, in place. -/
theorem keeper_ingest_only_appends (log inbox : List Nat) : log <+: kIngest log inbox := by
  induction inbox generalizing log with
  | nil => exact List.prefix_refl _
  | cons s rest ih =>
      rw [kIngest_cons]
      split
      · exact ih log
      · exact List.IsPrefix.trans (List.prefix_append log [s]) (ih _)

/-- Every slip in the inbox is in the log afterwards. -/
theorem keeper_ingest_takes_every_slip (log inbox : List Nat) :
    ∀ s ∈ inbox, s ∈ kIngest log inbox := by
  induction inbox generalizing log with
  | nil => intro s hs; cases hs
  | cons x rest ih =>
      intro s hs
      rw [kIngest_cons]
      rcases List.mem_cons.mp hs with rfl | hs
      · apply (keeper_ingest_only_appends _ rest).subset
        split
        · assumption
        · simp
      · exact ih _ s hs

/-- Nothing gets into the log that was not already there or in the inbox. -/
theorem keeper_ingest_adds_nothing_else (log inbox : List Nat) :
    ∀ s ∈ kIngest log inbox, s ∈ log ∨ s ∈ inbox := by
  induction inbox generalizing log with
  | nil => intro s hs; exact Or.inl hs
  | cons x rest ih =>
      intro s hs
      rw [kIngest_cons] at hs
      rcases ih _ s hs with h | h
      · split at h
        · exact Or.inl h
        · rcases List.mem_append.mp h with h | h
          · exact Or.inl h
          · simp at h; exact Or.inr (by simp [h])
      · exact Or.inr (List.mem_cons_of_mem _ h)

/-- No slip is taken twice: a log without repeats stays without repeats, even when the same slip
is in the inbox many times. -/
theorem keeper_ingest_takes_no_slip_twice (log inbox : List Nat) (h : log.Nodup) :
    (kIngest log inbox).Nodup := by
  induction inbox generalizing log with
  | nil => exact h
  | cons x rest ih =>
      rw [kIngest_cons]
      split
      · exact ih log h
      · rename_i hx
        apply ih
        rw [List.nodup_append]
        exact ⟨h, by simp, by intro a ha b hb; simp at hb; subst hb; intro hab; subst hab; exact hx ha⟩

theorem kIngest_known (inbox log : List Nat) (h : ∀ s ∈ inbox, s ∈ log) : kIngest log inbox = log := by
  induction inbox with
  | nil => rfl
  | cons x rest ih =>
      rw [kIngest_cons, if_pos (h x (by simp))]
      exact ih (fun s hs => h s (List.mem_cons_of_mem _ hs))

/-- A slip that comes round again changes nothing: taking the same inbox in a second time leaves
the log as it was. -/
theorem keeper_ingest_again_changes_nothing (log inbox : List Nat) :
    kIngest (kIngest log inbox) inbox = kIngest log inbox :=
  kIngest_known inbox _ (keeper_ingest_takes_every_slip log inbox)

/-- Slips can arrive in pieces: taking in two inboxes one after the other is taking in both
together. Copies of a folder of slips merge without anyone deciding an order beforehand. -/
theorem keeper_ingest_in_pieces (log a b : List Nat) :
    kIngest log (a ++ b) = kIngest (kIngest log a) b := by
  simp [kIngest, List.foldl_append]

/-! Acting. One request, and how many times its effect has run. -/

/-- Where a request stands. -/
inductive KState where
  | waiting | allowed | started | done | failed
  deriving DecidableEq, Repr

/-- What can happen: someone calls `act` (the process may die while the effect runs, and the
effect may fail), or a person resolves a request that was left started. -/
inductive KEvent where
  | act (dies ok : Bool)
  | resolve (ok : Bool)

/-- One event on a request and its count of effect runs. `act` first writes "start", then runs
the effect, then writes how it ended; if the process dies in between, the request stays started. -/
def kStep : KState × Nat → KEvent → KState × Nat
  | (.allowed, n), .act dies ok => (if dies then .started else if ok then .done else .failed, n + 1)
  | (.started, n), .resolve ok => (if ok then .done else .failed, n)
  | s, _ => s

/-- A run of events. -/
def kRunEvents (s : KState × Nat) (evs : List KEvent) : KState × Nat := evs.foldl kStep s

theorem kRunEvents_keeps (P : KState × Nat → Prop) (h : ∀ s e, P s → P (kStep s e))
    (evs : List KEvent) (s : KState × Nat) (hs : P s) : P (kRunEvents s evs) := by
  induction evs generalizing s with
  | nil => exact hs
  | cons e rest ih => exact ih (kStep s e) (h s e hs)

/-- At most once: whatever is called, in whatever order, however often the process dies, the
effect of one request runs at most one time. -/
theorem keeper_effect_runs_at_most_once (st : KState) (evs : List KEvent) :
    (kRunEvents (st, 0) evs).2 ≤ 1 := by
  have h := kRunEvents_keeps (fun s => s.2 = 0 ∨ (s.2 = 1 ∧ s.1 ≠ .allowed)) ?_ evs (st, 0) (Or.inl rfl)
  · rcases h with h | h <;> omega
  · rintro ⟨s, n⟩ e h
    cases s <;> cases e <;> simp only [kStep] <;> try exact h
    · rename_i dies ok
      rcases h with h | h
      · right; simp only at h; subst h
        cases dies <;> cases ok <;> simp
      · exact absurd rfl h.2
    · rename_i ok
      rcases h with h | h
      · exact Or.inl h
      · right; exact ⟨h.1, by cases ok <;> simp⟩

/-- A request already started is not run again: `act` on it changes nothing. -/
theorem keeper_started_is_not_run_again (n : Nat) (dies ok : Bool) :
    kStep (.started, n) (.act dies ok) = (.started, n) := rfl

/-- If the process dies while the effect runs, the request stays started, and no further `act`
moves it: only a person's `resolve` does. -/
theorem keeper_a_death_leaves_it_started (n : Nat) (ok : Bool) (acts : List (Bool × Bool)) :
    kRunEvents (kStep (.allowed, n) (.act true ok)) (acts.map (fun a => .act a.1 a.2))
      = (.started, n + 1) := by
  show kRunEvents (.started, n + 1) _ = _
  induction acts with
  | nil => rfl
  | cons a rest ih => exact ih

/-- A request that began allowed and is now started, done or failed had its effect run exactly
once; one still allowed has not been run. -/
theorem keeper_done_means_the_effect_ran (evs : List KEvent) :
    let s := kRunEvents (.allowed, 0) evs
    (s.1 = .allowed ∧ s.2 = 0) ∨ ((s.1 = .started ∨ s.1 = .done ∨ s.1 = .failed) ∧ s.2 = 1) := by
  refine kRunEvents_keeps
    (fun s => (s.1 = .allowed ∧ s.2 = 0) ∨ ((s.1 = .started ∨ s.1 = .done ∨ s.1 = .failed) ∧ s.2 = 1))
    ?_ evs (.allowed, 0) (Or.inl ⟨rfl, rfl⟩)
  rintro ⟨s, n⟩ e h
  simp only at h
  cases s <;> cases e <;> simp only [kStep]
  all_goals first
    | exact h
    | (rename_i a b; cases a <;> cases b <;> simp_all)
    | (rename_i a; cases a <;> simp_all)

/-- Only a death leaves a request started: an `act` that comes back, whether the effect
succeeded or failed and whatever it handed back, leaves the request done or failed. "Started"
always means the process died in the middle, and so always needs a person. -/
theorem keeper_only_a_death_leaves_it_started (n : Nat) (dies ok : Bool) :
    (kStep (.allowed, n) (.act dies ok)).1 = .started ↔ dies = true := by
  cases dies <;> cases ok <;> simp [kStep]

/-! Acting with several tries. A caller may say that a failed attempt changed nothing, and ask
for the effect to be tried up to `limit` times inside the one "start". The tries are the level 1
`retry`. If the process dies during them the request stays started, as before. -/

/-- What can happen when tries are allowed: `act` with a limit, how each attempt would go, and
whether the process dies on the way; or a person resolves a request left started. -/
inductive KTry where
  | act (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool)
  | resolve (ok : Bool)

/-- The tries of one `act`: the outcome of the last attempt, and how many were made. -/
def kTries (limit : Nat) (outs : Nat → Except Unit Unit) : Except Unit Unit × Nat :=
  Uncode.L1.retryRun limit (fun _ _ => true) outs

/-- One event, counting attempts of the effect. -/
def kStepTry : KState × Nat → KTry → KState × Nat
  | (.allowed, n), .act limit outs dies =>
      (if dies then .started
       else match (kTries limit outs).1 with
            | .ok _ => .done
            | .error _ => .failed,
       n + (kTries limit outs).2)
  | (.started, n), .resolve ok => (if ok then .done else .failed, n)
  | s, _ => s

/-- A run of such events. -/
def kRunTries (s : KState × Nat) (evs : List KTry) : KState × Nat := evs.foldl kStepTry s

/-- The limit an event asks for (a resolve asks for none). -/
def kLimit : KTry → Nat
  | .act limit _ _ => limit
  | .resolve _ => 0

theorem kTries_bounds (limit : Nat) (outs : Nat → Except Unit Unit) (L : Nat) (hL : 1 ≤ L)
    (h : limit ≤ L) : 1 ≤ (kTries limit outs).2 ∧ (kTries limit outs).2 ≤ L := by
  have b := Uncode.L1.retry_attempts_bounds limit (fun _ _ => true) outs
  refine ⟨b.1, ?_⟩
  cases limit with
  | zero =>
      have z := Uncode.L1.retry_limit_zero_attempts (fun (_ : Unit) (_ : Nat) => true) outs
      show (Uncode.L1.retryRun 0 (fun _ _ => true) outs).2 ≤ L
      omega
  | succ k => exact Nat.le_trans (b.2 (by omega)) h

/-- With tries, the effect of one request is attempted at most `L` times in all, whatever is
called, in whatever order, however often the process dies, when no call asks for more than `L`.
With `L = 1` this is "at most once". -/
theorem keeper_tries_stay_within_the_limit (L : Nat) (hL : 1 ≤ L) (st : KState) (evs : List KTry)
    (h : ∀ e ∈ evs, kLimit e ≤ L) : (kRunTries (st, 0) evs).2 ≤ L := by
  have key : ∀ (evs : List KTry) (s : KState × Nat), (∀ e ∈ evs, kLimit e ≤ L) →
      (s.2 = 0 ∨ (s.2 ≤ L ∧ s.1 ≠ .allowed)) →
      ((kRunTries s evs).2 = 0 ∨ ((kRunTries s evs).2 ≤ L ∧ (kRunTries s evs).1 ≠ .allowed)) := by
    intro evs
    induction evs with
    | nil => intro s _ hs; exact hs
    | cons e rest ih =>
        intro s hl hs
        refine ih (kStepTry s e) (fun x hx => hl x (List.mem_cons_of_mem _ hx)) ?_
        have he := hl e (by simp)
        obtain ⟨st, n⟩ := s
        cases st <;> cases e <;> simp only [kStepTry] <;> try exact hs
        · rename_i limit outs dies
          rcases hs with hs | hs
          · right
            simp only at hs; subst hs
            have b := kTries_bounds limit outs L hL he
            refine ⟨by omega, ?_⟩
            cases dies
            · simp only [Bool.false_eq_true, if_false]
              split <;> simp
            · simp
          · exact absurd rfl hs.2
        · rename_i ok
          rcases hs with hs | hs
          · exact Or.inl hs
          · right; exact ⟨hs.1, by cases ok <;> simp⟩
  rcases key evs (st, 0) h (Or.inl rfl) with r | r
  · omega
  · exact r.1

/-- Asking for one try is `act` as it was: the same state and the same count. -/
theorem keeper_one_try_is_act (s : KState × Nat) (outs : Nat → Except Unit Unit) (dies : Bool) :
    kStepTry s (.act 1 outs dies)
      = kStep s (.act dies (match outs 1 with | .ok _ => true | .error _ => false)) := by
  obtain ⟨st, n⟩ := s
  have one : kTries 1 outs = (outs 1, 1) := (Uncode.L1.retry_limit_one (fun _ _ => true) outs).1
  cases st <;> simp only [kStepTry, kStep, one]
  cases dies <;> cases outs 1 <;> simp

/-- The first success ends the tries: an effect that succeeds at once is attempted once and the
request is done. -/
theorem keeper_first_success_ends_the_tries (limit n : Nat) (outs : Nat → Except Unit Unit)
    (h : outs 1 = .ok ()) : kStepTry (.allowed, n) (.act limit outs false) = (.done, n + 1) := by
  have r : kTries limit outs = (.ok (), 1) := Uncode.L1.retry_first_success limit (fun _ _ => true) outs () h
  simp [kStepTry, r]

/-- A request is recorded as failed only after every try allowed was made and failed. -/
theorem keeper_failed_means_every_try_failed (r n : Nat) (outs : Nat → Except Unit Unit)
    (h : (kStepTry (.allowed, n) (.act (r + 1) outs false)).1 = .failed) :
    (kStepTry (.allowed, n) (.act (r + 1) outs false)).2 = n + (r + 1)
      ∧ ∀ j, 1 ≤ j → j ≤ r + 1 → ∃ e, outs j = .error e := by
  have hd : Uncode.L3.qDone r (fun (_ : Unit) => outs) () = false := by
    simp only [kStepTry, Bool.false_eq_true, if_false] at h
    simp only [Uncode.L3.qDone, Uncode.L3.qOne]
    unfold kTries at h
    split at h
    · cases h
    · rename_i e he; simp [he]
  have dead := Uncode.L3.queue_dead_letter_was_tried_every_time r (fun (_ : Unit) => outs) () hd
  have cnt : (kTries (r + 1) outs).2 = r + 1 := dead.1
  refine ⟨by simp [kStepTry, cnt], ?_⟩
  intro j h1 hj
  by_cases hlast : j = r + 1
  · subst hlast; exact dead.2
  · have := Uncode.L1.retry_earlier_failed (r + 1) (fun _ _ => true) outs j h1
      (by have : (Uncode.L1.retryRun (r + 1) (fun _ _ => true) outs).2 = r + 1 := cnt
          omega)
    obtain ⟨e, he, _⟩ := this
    exact ⟨e, he⟩

/-- The same with several tries: only a death leaves the request started. -/
theorem keeper_tries_only_a_death_leaves_it_started (n limit : Nat) (outs : Nat → Except Unit Unit)
    (dies : Bool) : (kStepTry (.allowed, n) (.act limit outs dies)).1 = .started ↔ dies = true := by
  cases dies
  · simp only [kStepTry, Bool.false_eq_true, if_false, iff_false]
    split <;> simp
  · simp [kStepTry]

/-! The lock. Two writers, A and B. Each wants to add one record: take the lock, load the file,
save the file with one more record, release the lock. The file is counted by its length. -/

/-- How far a writer has got. -/
inductive KPc where
  | idle | locked | loaded | finished
  deriving DecidableEq, Repr

/-- The file, who holds the lock, and each writer's place and loaded copy. `true` is writer A. -/
structure KDisk where
  file : Nat
  lock : Option Bool
  pcA : KPc
  pcB : KPc
  copyA : Nat
  copyB : Nat

/-- Nobody has started. -/
def kDisk0 : KDisk := ⟨0, none, .idle, .idle, 0, 0⟩

/-- Writer A takes one step. A writer who finds the lock taken waits. -/
def kStepA (d : KDisk) : KDisk :=
  match d.pcA with
  | .idle => if d.lock = none then { d with lock := some true, pcA := .locked } else d
  | .locked => { d with copyA := d.file, pcA := .loaded }
  | .loaded => { d with file := d.copyA + 1, lock := none, pcA := .finished }
  | .finished => d

/-- Writer B takes one step. -/
def kStepB (d : KDisk) : KDisk :=
  match d.pcB with
  | .idle => if d.lock = none then { d with lock := some false, pcB := .locked } else d
  | .locked => { d with copyB := d.file, pcB := .loaded }
  | .loaded => { d with file := d.copyB + 1, lock := none, pcB := .finished }
  | .finished => d

/-- A schedule says whose turn it is, step by step. -/
def kSchedule (d : KDisk) (turns : List Bool) : KDisk :=
  turns.foldl (fun d a => if a then kStepA d else kStepB d) d

/-- How many writers have finished. -/
def kFinished (d : KDisk) : Nat :=
  (if d.pcA = .finished then 1 else 0) + (if d.pcB = .finished then 1 else 0)

/-- What stays true with the lock: at most one writer is inside, the one inside has a fresh
copy, and the file holds one record per writer who finished. -/
def kLockOk (d : KDisk) : Prop :=
  d.file = kFinished d ∧
  (d.lock = none → (d.pcA = .idle ∨ d.pcA = .finished) ∧ (d.pcB = .idle ∨ d.pcB = .finished)) ∧
  (d.lock = some true → (d.pcA = .locked ∨ (d.pcA = .loaded ∧ d.copyA = d.file))
      ∧ (d.pcB = .idle ∨ d.pcB = .finished)) ∧
  (d.lock = some false → (d.pcB = .locked ∨ (d.pcB = .loaded ∧ d.copyB = d.file))
      ∧ (d.pcA = .idle ∨ d.pcA = .finished))

theorem kLockOk_stepA (d : KDisk) (h : kLockOk d) : kLockOk (kStepA d) := by
  obtain ⟨file, lock, pcA, pcB, copyA, copyB⟩ := d
  rcases lock with _ | (_ | _) <;> cases pcA <;> cases pcB <;>
    simp_all [kLockOk, kStepA, kFinished]

theorem kLockOk_stepB (d : KDisk) (h : kLockOk d) : kLockOk (kStepB d) := by
  obtain ⟨file, lock, pcA, pcB, copyA, copyB⟩ := d
  rcases lock with _ | (_ | _) <;> cases pcA <;> cases pcB <;>
    simp_all [kLockOk, kStepB, kFinished]

/-- With the lock no update is lost: in whatever order the two writers take their steps, the
file holds exactly one record for each writer who has finished. -/
theorem keeper_lock_loses_no_update (turns : List Bool) :
    (kSchedule kDisk0 turns).file = kFinished (kSchedule kDisk0 turns) := by
  have h : ∀ (turns : List Bool) (d : KDisk), kLockOk d → kLockOk (kSchedule d turns) := by
    intro turns
    induction turns with
    | nil => intro d hd; exact hd
    | cons a rest ih =>
        intro d hd
        cases a
        · exact ih _ (kLockOk_stepB d hd)
        · exact ih _ (kLockOk_stepA d hd)
  exact (h turns kDisk0 (by simp [kLockOk, kDisk0, kFinished])).1

/-- With the lock at most one writer is between loading and saving. -/
theorem keeper_lock_lets_one_writer_in (turns : List Bool) :
    ¬ ((kSchedule kDisk0 turns).pcA = .loaded ∧ (kSchedule kDisk0 turns).pcB = .loaded) := by
  have h : ∀ (turns : List Bool) (d : KDisk), kLockOk d → kLockOk (kSchedule d turns) := by
    intro turns
    induction turns with
    | nil => intro d hd; exact hd
    | cons a rest ih =>
        intro d hd
        cases a
        · exact ih _ (kLockOk_stepB d hd)
        · exact ih _ (kLockOk_stepA d hd)
  have ok := h turns kDisk0 (by simp [kLockOk, kDisk0, kFinished])
  generalize kSchedule kDisk0 turns = d at ok
  obtain ⟨file, lock, pcA, pcB, copyA, copyB⟩ := d
  rcases lock with _ | (_ | _) <;> cases pcA <;> cases pcB <;> simp_all [kLockOk]

/-- The same two writers without a lock: load, then save. -/
def kNoLockA (d : KDisk) : KDisk :=
  match d.pcA with
  | .idle => { d with copyA := d.file, pcA := .loaded }
  | .loaded => { d with file := d.copyA + 1, pcA := .finished }
  | _ => d

def kNoLockB (d : KDisk) : KDisk :=
  match d.pcB with
  | .idle => { d with copyB := d.file, pcB := .loaded }
  | .loaded => { d with file := d.copyB + 1, pcB := .finished }
  | _ => d

/-- Without the lock an update is lost: there is an order of steps after which both writers have
finished and the file holds one record, not two. This is why the keeper takes a lock. -/
theorem keeper_without_the_lock_an_update_is_lost :
    ∃ turns : List Bool,
      let d := turns.foldl (fun d a => if a then kNoLockA d else kNoLockB d) kDisk0
      d.pcA = .finished ∧ d.pcB = .finished ∧ d.file = 1 :=
  ⟨[true, false, true, false], by decide⟩

end keeper

end Uncode.L4
