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
together, in that order. Whether the order of the pieces matters is not stated here. -/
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
the effect, then writes how it ended; if the process dies in between, the request stays started.
Here a death comes once the effect has begun, and that run is counted; the deaths that come
sooner are in `kStepDie`, below. -/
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
moves it. -/
theorem keeper_a_death_leaves_it_started (n : Nat) (ok : Bool) (acts : List (Bool × Bool)) :
    kRunEvents (kStep (.allowed, n) (.act true ok)) (acts.map (fun a => .act a.1 a.2))
      = (.started, n + 1) := by
  show kRunEvents (.started, n + 1) _ = _
  induction acts with
  | nil => rfl
  | cons a rest ih => exact ih

/-- When every death comes once the effect has begun (the deaths of `kStep`), a request that began
allowed and is now started, done or failed had its effect run exactly once; one still allowed has
not been run. A death can come sooner, and then "started" says less: see
`keeper_started_does_not_say_whether_the_effect_ran`. -/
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

/-! Where the process dies. `kStep` has one death, after the effect has begun. In the code a
process can also die before "start" is on disk, and between "start" and the effect; and when
"start" is in the log but not known to be on disk, `act` stops there by itself, with the process
alive. These rules are about all of them. -/

/-- Where an `act` stops: before "start" is written, after it and before the effect begins, or
once the effect has begun and before its outcome is written. -/
inductive KStop where
  | beforeStart | beforeEffect | afterEffect
  deriving DecidableEq, Repr

/-- What can happen: `act`, which may stop at one of these places, or a person's word. -/
inductive KDie where
  | act (stops : Option KStop) (ok : Bool)
  | resolve (ok : Bool)

/-- One event on a request and its count of effect runs. -/
def kStepDie : KState × Nat → KDie → KState × Nat
  | (.allowed, n), .act none ok => (if ok then .done else .failed, n + 1)
  | (.allowed, n), .act (some .beforeStart) _ => (.allowed, n)
  | (.allowed, n), .act (some .beforeEffect) _ => (.started, n)
  | (.allowed, n), .act (some .afterEffect) _ => (.started, n + 1)
  | (.started, n), .resolve ok => (if ok then .done else .failed, n)
  | s, _ => s

/-- A run of such events. -/
def kRunDies (s : KState × Nat) (evs : List KDie) : KState × Nat := evs.foldl kStepDie s

/-- `kStep` is this with every death after the effect has begun. -/
theorem keeper_a_late_death_is_a_death (s : KState × Nat) (dies ok : Bool) :
    kStepDie s (.act (if dies then some .afterEffect else none) ok) = kStep s (.act dies ok) := by
  obtain ⟨st, n⟩ := s
  cases st <;> cases dies <;> rfl

theorem kRunDies_keeps (P : KState × Nat → Prop) (h : ∀ s e, P s → P (kStepDie s e))
    (evs : List KDie) (s : KState × Nat) (hs : P s) : P (kRunDies s evs) := by
  induction evs generalizing s with
  | nil => exact hs
  | cons e rest ih => exact ih (kStepDie s e) (h s e hs)

/-- At most once, wherever the process dies: whatever is called, in whatever order, the effect of
one request runs at most one time, and a request still allowed has not been run. -/
theorem keeper_at_most_once_wherever_it_dies (evs : List KDie) :
    (kRunDies (.allowed, 0) evs).2 ≤ 1 ∧
      ((kRunDies (.allowed, 0) evs).1 = .allowed → (kRunDies (.allowed, 0) evs).2 = 0) := by
  refine kRunDies_keeps (fun s => s.2 ≤ 1 ∧ (s.1 = .allowed → s.2 = 0)) ?_ evs (.allowed, 0) (by simp)
  rintro ⟨s, n⟩ e ⟨h1, h0⟩
  cases s <;> cases e with
  | act stops ok =>
    first
    | exact ⟨h1, h0⟩
    | (have hn : n = 0 := h0 rfl
       subst hn
       rcases stops with _ | (_ | _ | _) <;> cases ok <;> simp [kStepDie])
  | resolve ok => first | exact ⟨h1, h0⟩ | exact ⟨h1, by cases ok <;> simp [kStepDie]⟩

/-- "Started" does not say whether the effect ran: a request can be left started with its effect
run once, and with its effect never begun. Nor does a person's word on it: the same two requests,
resolved as done or as failed, still differ by one run. So whoever resolves a started request has
to look at the outside world, not at the log. -/
theorem keeper_started_does_not_say_whether_the_effect_ran :
    kRunDies (.allowed, 0) [.act (some .beforeEffect) true] = (.started, 0) ∧
    kRunDies (.allowed, 0) [.act (some .afterEffect) true] = (.started, 1) ∧
    ∀ ok : Bool,
      kRunDies (.allowed, 0) [.act (some .beforeEffect) true, .resolve ok] = (if ok then .done else .failed, 0) ∧
      kRunDies (.allowed, 0) [.act (some .afterEffect) true, .resolve ok] = (if ok then .done else .failed, 1) :=
  ⟨rfl, rfl, fun ok => by cases ok <;> exact ⟨rfl, rfl⟩⟩

/-- What the log does say: a request that is done or failed, on which no person was asked for a
word, had its effect run exactly once. -/
theorem keeper_done_or_failed_unresolved_ran_once (evs : List KDie) (h : ∀ ok, KDie.resolve ok ∉ evs)
    (hd : (kRunDies (.allowed, 0) evs).1 = .done ∨ (kRunDies (.allowed, 0) evs).1 = .failed) :
    (kRunDies (.allowed, 0) evs).2 = 1 := by
  have key : ∀ (evs : List KDie) (s : KState × Nat), (∀ ok, KDie.resolve ok ∉ evs) →
      (s.1 = .allowed → s.2 = 0) → (s.1 = .done ∨ s.1 = .failed → s.2 = 1) →
      ((kRunDies s evs).1 = .done ∨ (kRunDies s evs).1 = .failed → (kRunDies s evs).2 = 1) := by
    intro evs
    induction evs with
    | nil => intro s _ _ h1; exact h1
    | cons e rest ih =>
      intro s hr h0 h1
      have next : ((kStepDie s e).1 = .allowed → (kStepDie s e).2 = 0) ∧
          ((kStepDie s e).1 = .done ∨ (kStepDie s e).1 = .failed → (kStepDie s e).2 = 1) := by
        obtain ⟨st, n⟩ := s
        cases e with
        | resolve ok => exact absurd List.mem_cons_self (hr ok)
        | act stops ok =>
          cases st <;> first
            | exact ⟨h0, h1⟩
            | (have hn : n = 0 := h0 rfl
               subst hn
               rcases stops with _ | (_ | _ | _) <;> cases ok <;> simp [kStepDie])
      exact ih (kStepDie s e) (fun ok hm => hr ok (List.mem_cons_of_mem _ hm)) next.1 next.2
  exact key evs (.allowed, 0) h (fun _ => rfl) (by simp) hd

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

/-! A log in several files (7 Dec 2026). Once a file holds a set number of records the keeper
goes on in a new file. The first record of the new file is a carry record: it holds every open
request in full and, of each finished request, only its key, its rule and how it ended. The
model: a request is a number; the gate keeps, for each, who asked, how many approvals its rule
needs, where it stands and who approved. What a carry holds is that state with who asked and who
approved forgotten for every finished request (`rForget`). Checks, signatures and the texts of a
request are left out of the model.

Proved below, on this model: the state read from a carry and the records after it is the state
read from the whole history, for everything a call reads; an effect starts at most once across
any number of files; checking each file from its own carry, with each carry the one the file
before implies, is the same as replaying the whole history from nothing; and a keeper that rolls
gives every call the answer a keeper with one file gives.

Second form of the carry record (7 Dec 2026): it also names every finished request with the
number of the file it ended in, and holds what else a reader would look for in every older file.
Proved on this model: files check out one at a time, each carry with these facts, exactly when
each fact is what the whole history gives; the requests the carry record names are the finished
requests of the whole history; and the file it names for one is the file that request ended in.

Third form (26 Dec 2026): a carry record of the second form is as long as the history, so on a long
log the files were mostly carry records. The third form names, of the finished requests, only those
that ended in the file before. A request that ended earlier stands in an older carry record, and the
keeper walks back through them. Proved on this model, for logs of either form and for logs that begin
in the second and go on in the third: the files check out one at a time exactly when they tell one
true history; a keeper that opens such a log, walks back and goes on answers every call as one that
holds the whole history in one file; and what the walk gathers of the finished requests is the very
list a carry record of the second form held. -/

/-- Where a request stands at the gate. -/
inductive RStatus where
  | waiting | allowed | denied | started | done | failed
  deriving DecidableEq, Repr

/-- Why the gate refuses a record. -/
inductive RNo where
  | known | unknown | notAllowed | notStarted | wrongActor | noApprovalNeeded | alreadyDecided
  | selfApproval | twice
  deriving DecidableEq, Repr

/-- One request: who asked, how many approvals its rule needs (0: none), where it stands, who approved. -/
structure RReq where
  who : Nat
  needs : Nat
  status : RStatus
  approvals : List Nat
  deriving DecidableEq, Repr

/-- One record of the log: a request is asked, or someone answers, starts or ends the request named. -/
inductive RRec where
  | ask (id who needs : Nat)
  | approve (id a : Nat)
  | deny (id a : Nat)
  | start (id a : Nat)
  | done (id a : Nat)
  | fail (id a : Nat)
  deriving DecidableEq, Repr

/-- What the gate reads from a log: each request by its key. -/
abbrev RState := Nat → Option RReq

/-- The state of an empty log. -/
def rEmpty : RState := fun _ => none

def rPut (s : RState) (id : Nat) (q : RReq) : RState := fun j => if j = id then some q else s j

/-- The request a record names. -/
def rId : RRec → Nat
  | .ask id _ _ => id
  | .approve id _ => id
  | .deny id _ => id
  | .start id _ => id
  | .done id _ => id
  | .fail id _ => id

/-- One record on the request it names, in the order the gate asks its questions. -/
def rOn (q : RReq) : RRec → Except RNo RReq
  | .ask _ _ _ => .error .known
  | .approve _ a =>
    if q.needs = 0 then .error .noApprovalNeeded
    else if q.status ≠ .waiting then .error .alreadyDecided
    else if a = q.who then .error .selfApproval
    else if a ∈ q.approvals then .error .twice
    else .ok { q with approvals := q.approvals ++ [a],
                      status := if q.needs ≤ q.approvals.length + 1 then .allowed else .waiting }
  | .deny _ a =>
    if q.needs = 0 then .error .noApprovalNeeded
    else if q.status ≠ .waiting ∧ q.status ≠ .allowed then .error .alreadyDecided
    else if a = q.who then .error .selfApproval
    else .ok { q with status := .denied }
  | .start _ a =>
    if q.status ≠ .allowed then .error .notAllowed
    else if a ≠ q.who then .error .wrongActor
    else .ok { q with status := .started }
  | .done _ a =>
    if q.status ≠ .allowed ∧ q.status ≠ .started then .error .notAllowed
    else if a ≠ q.who then .error .wrongActor
    else .ok { q with status := .done }
  | .fail _ a =>
    if q.status ≠ .started then .error .notStarted
    else if a ≠ q.who then .error .wrongActor
    else .ok { q with status := .failed }

/-- A record that is not a new request, on the state. -/
def rEvent (s : RState) (r : RRec) : Except RNo RState :=
  match s (rId r) with
  | none => .error .unknown
  | some q =>
    match rOn q r with
    | .error e => .error e
    | .ok q' => .ok (rPut s (rId r) q')

/-- One record on the state. An error is the gate's refusal, with its reason. -/
def rStep (s : RState) : RRec → Except RNo RState
  | .ask id who needs =>
    match s id with
    | some _ => .error .known
    | none => .ok (rPut s id ⟨who, needs, if needs = 0 then .allowed else .waiting, []⟩)
  | .approve id a => rEvent s (.approve id a)
  | .deny id a => rEvent s (.deny id a)
  | .start id a => rEvent s (.start id a)
  | .done id a => rEvent s (.done id a)
  | .fail id a => rEvent s (.fail id a)

/-- A whole log, as the audit reads it: every record must be accepted. -/
def rReplay : RState → List RRec → Except RNo RState
  | s, [] => .ok s
  | s, r :: rs =>
    match rStep s r with
    | .error e => .error e
    | .ok t => rReplay t rs

/-- A request that will never change again. -/
def rFinal : RStatus → Bool
  | .denied | .done | .failed => true
  | _ => false

/-- What a carry record keeps of one request: all of an open one; of a finished one its key (its
place in the state), its rule and how it ended. -/
def rForgetReq (q : RReq) : RReq := if rFinal q.status then { q with who := 0, approvals := [] } else q

/-- What a carry record holds of a state. -/
def rForget (s : RState) : RState := fun j => (s j).map rForgetReq

/-- Whether a request is known and finished. -/
def rOver (s : RState) (j : Nat) : Bool := (s j).any (fun q => rFinal q.status)

/-- What a carry record keeps after a file that started from `s0` and ended at `s`. The second form
(`all`) keeps every request, the finished ones in short. The third form leaves out those that were
finished when the file began: they stand in an older carry record. -/
def rKeep (all : Bool) (s0 s : RState) : RState := fun j => if !all && rOver s0 j then none else rForget s j

/-- A result as far as a call can read it: the refusal with its reason, or the state as a carry holds it. -/
def rSeen : Except RNo RState → Except RNo RState
  | .ok s => .ok (rForget s)
  | .error e => .error e

theorem rForgetReq_idem (q : RReq) : rForgetReq (rForgetReq q) = rForgetReq q := by
  unfold rForgetReq
  by_cases h : rFinal q.status = true <;> simp [h]

theorem rForget_idem (s : RState) : rForget (rForget s) = rForget s := by
  funext j
  simp only [rForget]
  cases s j <;> simp [rForgetReq_idem]

theorem rForget_put (s : RState) (id : Nat) (q : RReq) :
    rForget (rPut s id q) = rPut (rForget s) id (rForgetReq q) := by
  funext j
  simp only [rForget, rPut]
  by_cases h : j = id <;> simp [h]

/-- A finished request refuses every record, with the same reason whether or not who asked and
who approved were forgotten. -/
theorem rOn_final (q : RReq) (r : RRec) (h : rFinal q.status = true) :
    ∃ e, rOn q r = .error e ∧ rOn (rForgetReq q) r = .error e := by
  obtain ⟨who, needs, st, ap⟩ := q
  cases st <;> simp [rFinal] at h <;> cases r <;>
    simp [rOn, rForgetReq, rFinal] <;> (try (by_cases hn : needs = 0 <;> simp [hn]))

theorem rEvent_forget (s : RState) (r : RRec) : rSeen (rEvent (rForget s) r) = rSeen (rEvent s r) := by
  simp only [rEvent, rForget]
  cases hq : s (rId r) with
  | none => simp
  | some q =>
    simp only [Option.map]
    by_cases hf : rFinal q.status = true
    · obtain ⟨e, h1, h2⟩ := rOn_final q r hf
      simp [h1, h2, rSeen]
    · have hk : rForgetReq q = q := by simp [rForgetReq, hf]
      rw [hk]
      cases rOn q r with
      | error e => simp [rSeen]
      | ok q' =>
        simp only [rSeen]
        congr 1
        show rForget (rPut (rForget s) (rId r) q') = _
        rw [rForget_put, rForget_put, rForget_idem]

/-- One record reads the same from a state and from what a carry holds of it: the same refusal
with the same reason, or the same state as far as a carry holds it. -/
theorem rStep_forget (s : RState) (r : RRec) : rSeen (rStep (rForget s) r) = rSeen (rStep s r) := by
  cases r with
  | ask id who needs =>
    simp only [rStep, rForget]
    cases hq : s id with
    | none =>
      simp only [Option.map, rSeen]
      congr 1
      show rForget (rPut (rForget s) id _) = rForget (rPut s id _)
      rw [rForget_put, rForget_put, rForget_idem]
    | some q => simp [rSeen]
  | approve id a => exact rEvent_forget s _
  | deny id a => exact rEvent_forget s _
  | start id a => exact rEvent_forget s _
  | done id a => exact rEvent_forget s _
  | fail id a => exact rEvent_forget s _

/-- Two states that a carry would hold alike answer one record alike. -/
theorem rStep_alike (s t : RState) (h : rForget s = rForget t) (r : RRec) :
    rSeen (rStep s r) = rSeen (rStep t r) := by
  rw [← rStep_forget s r, ← rStep_forget t r, h]

/-- And a whole log alike. -/
theorem rReplay_alike (rs : List RRec) : ∀ (s t : RState), rForget s = rForget t →
    rSeen (rReplay s rs) = rSeen (rReplay t rs) := by
  induction rs with
  | nil => intro s t h; simp [rReplay, rSeen, h]
  | cons r rs ih =>
    intro s t h
    have h1 := rStep_alike s t h r
    simp only [rReplay]
    cases hs : rStep s r with
    | error e =>
      cases ht : rStep t r with
      | error e' => rw [hs, ht] at h1; simpa [rSeen] using h1
      | ok t' => rw [hs, ht] at h1; simp [rSeen] at h1
    | ok s' =>
      cases ht : rStep t r with
      | error e' => rw [hs, ht] at h1; simp [rSeen] at h1
      | ok t' =>
        rw [hs, ht] at h1
        simp only [rSeen, Except.ok.injEq] at h1
        exact ih s' t' h1

theorem rReplay_append (a b : List RRec) : ∀ (s : RState),
    rReplay s (a ++ b) = match rReplay s a with
      | .error e => .error e
      | .ok t => rReplay t b := by
  induction a with
  | nil => intro s; rfl
  | cons r a ih =>
    intro s
    simp only [List.cons_append, rReplay]
    cases rStep s r with
    | error e => rfl
    | ok t => exact ih t

/-- (i) The state read from a carry and the new file is the state read from the whole history.
`old` is the history up to the roll-over and `s` what it replays to; the new file starts from
what the carry holds of `s`. Then the records of the new file are refused at the same place with
the same reason, or leave the same state, as far as any call can read it. -/
theorem keeper_roll_carry_reads_as_the_whole_history (old new : List RRec) (s : RState)
    (h : rReplay rEmpty old = .ok s) :
    rSeen (rReplay (rForget s) new) = rSeen (rReplay rEmpty (old ++ new)) := by
  rw [rReplay_append, h]
  exact rReplay_alike new _ _ (rForget_idem s)

/-! At most once, across files. -/

/-- A record that starts the request `id`. -/
def rIsStart (id : Nat) : RRec → Bool
  | .start j _ => j == id
  | _ => false

/-- How many records of a history start the request `id`. -/
def rStarts (id : Nat) (rs : List RRec) : Nat := (rs.filter (rIsStart id)).length

/-- Started, done or failed: the effect has been let go. -/
def rPast : RStatus → Bool
  | .started | .done | .failed => true
  | _ => false

theorem rOn_past (q q' : RReq) (r : RRec) (hp : rPast q.status = true) (h : rOn q r = .ok q') :
    rPast q'.status = true ∧ ∀ a, r ≠ .start (rId r) a := by
  obtain ⟨who, needs, st, ap⟩ := q
  cases st <;> simp [rPast] at hp <;> cases r <;> simp only [rOn] at h <;>
    (repeat (first | cases h | split at h)) <;> simp_all [rPast, rId]

theorem rStep_past (s t : RState) (r : RRec) (id : Nat) (q : RReq) (hq : s id = some q)
    (hp : rPast q.status = true) (h : rStep s r = .ok t) :
    (∃ q', t id = some q' ∧ rPast q'.status = true) ∧ rIsStart id r = false := by
  have ev : ∀ r : RRec, rEvent s r = .ok t →
      (∃ q', t id = some q' ∧ rPast q'.status = true) ∧ (∀ a, r = .start (rId r) a → rId r ≠ id) := by
    intro r h
    simp only [rEvent] at h
    cases hr : s (rId r) with
    | none => rw [hr] at h; cases h
    | some q0 =>
      rw [hr] at h
      dsimp only at h
      cases ho : rOn q0 r with
      | error e => rw [ho] at h; cases h
      | ok q1 =>
        rw [ho] at h
        cases h
        by_cases hid : rId r = id
        · rw [hid] at hr
          rw [hq] at hr
          cases hr
          obtain ⟨h1, h2⟩ := rOn_past q q1 r hp ho
          exact ⟨⟨q1, by simp [rPut, hid], h1⟩, fun a ha => absurd ha (h2 a)⟩
        · refine ⟨⟨q, ?_, hp⟩, fun _ _ => hid⟩
          simp [rPut, Ne.symm hid, hq]
  cases r with
  | ask j who needs =>
    simp only [rStep] at h
    cases hj : s j with
    | some _ => rw [hj] at h; cases h
    | none =>
      rw [hj] at h
      cases h
      have : id ≠ j := by intro e; rw [e, hj] at hq; cases hq
      exact ⟨⟨q, by simp [rPut, this, hq], hp⟩, rfl⟩
  | approve j a => exact ⟨(ev _ h).1, rfl⟩
  | deny j a => exact ⟨(ev _ h).1, rfl⟩
  | start j a =>
    obtain ⟨h1, h2⟩ := ev _ h
    refine ⟨h1, ?_⟩
    have := h2 a rfl
    simp [rIsStart, rId] at this ⊢
    exact this
  | done j a => exact ⟨(ev _ h).1, rfl⟩
  | fail j a => exact ⟨(ev _ h).1, rfl⟩

/-- Once a request is started, done or failed, no accepted history starts it again. -/
theorem rReplay_no_restart (rs : List RRec) : ∀ (s t : RState) (id : Nat) (q : RReq), s id = some q →
    rPast q.status = true → rReplay s rs = .ok t → rStarts id rs = 0 := by
  induction rs with
  | nil => intros; rfl
  | cons r rs ih =>
    intro s t id q hq hp h
    simp only [rReplay] at h
    cases hs : rStep s r with
    | error e => rw [hs] at h; cases h
    | ok s1 =>
      rw [hs] at h
      obtain ⟨⟨q1, hq1, hp1⟩, hr⟩ := rStep_past s s1 r id q hq hp hs
      have := ih s1 t id q1 hq1 hp1 h
      simp [rStarts, List.filter, hr] at this ⊢
      exact this

/-- An accepted start leaves the request started. -/
theorem rStep_start (s t : RState) (id a : Nat) (h : rStep s (.start id a) = .ok t) :
    ∃ q, t id = some q ∧ rPast q.status = true := by
  simp only [rStep, rEvent, rId] at h
  cases hq : s id with
  | none => rw [hq] at h; cases h
  | some q =>
    rw [hq] at h
    simp only [rOn] at h
    by_cases h1 : q.status ≠ .allowed
    · simp [h1] at h
    · by_cases h2 : a ≠ q.who
      · simp [h1, h2] at h
      · simp [h1, h2] at h
        cases h
        exact ⟨{ q with status := .started }, by simp [rPut], rfl⟩

/-- In one file: an accepted history starts each request at most once. -/
theorem rReplay_starts_at_most_once (rs : List RRec) : ∀ (s t : RState) (id : Nat),
    rReplay s rs = .ok t → rStarts id rs ≤ 1 := by
  induction rs with
  | nil => intros; exact Nat.zero_le 1
  | cons r rs ih =>
    intro s t id h
    simp only [rReplay] at h
    cases hs : rStep s r with
    | error e => rw [hs] at h; cases h
    | ok s1 =>
      rw [hs] at h
      by_cases hr : rIsStart id r = true
      · cases r with
        | start j a =>
          have hj : j = id := by simpa [rIsStart] using hr
          subst hj
          obtain ⟨q, hq, hp⟩ := rStep_start s s1 j a hs
          have h0 := rReplay_no_restart rs s1 t j q hq hp h
          simp [rStarts, List.filter, hr] at h0 ⊢
          omega
        | ask j w n => simp [rIsStart] at hr
        | approve j a => simp [rIsStart] at hr
        | deny j a => simp [rIsStart] at hr
        | done j a => simp [rIsStart] at hr
        | fail j a => simp [rIsStart] at hr
      · have := ih s1 t id h
        simp [rStarts, List.filter, hr] at this ⊢
        exact this

/-- (ii) At most once across a roll-over. `old` is the history up to the roll-over, `new` the
records of the file after it, accepted from what the carry holds. Then the two files together
hold at most one start of any request: an effect let go in an old file is not let go again in a
new one, and one let go in the new file was not let go before. -/
theorem keeper_roll_starts_at_most_once (old new : List RRec) (s t : RState) (id : Nat)
    (h : rReplay rEmpty old = .ok s) (hn : rReplay (rForget s) new = .ok t) :
    rStarts id (old ++ new) ≤ 1 := by
  have h1 := keeper_roll_carry_reads_as_the_whole_history old new s h
  rw [hn] at h1
  cases hw : rReplay rEmpty (old ++ new) with
  | error e => rw [hw] at h1; simp [rSeen] at h1
  | ok w => exact rReplay_starts_at_most_once _ _ w id hw

/-- The request a record asks for. -/
def rAsks : RRec → Option Nat
  | .ask id _ _ => some id
  | _ => none

/-- The request a record ends, when the gate accepts it: denied, done or failed. -/
def rEnds : RRec → Option Nat
  | .deny id _ => some id
  | .done id _ => some id
  | .fail id _ => some id
  | _ => none

/-! What may be left out of a state. A finished request refuses every record, so a gate that does not
know it refuses them too (with another reason), and nothing else changes: this is why a carry record of
the third form may leave out the requests that ended before the file it follows. -/

/-- A finished request stays as it ended, whatever is recorded after it. -/
theorem rStep_final (s t : RState) (r : RRec) (id : Nat) (q : RReq) (hq : s id = some q)
    (hf : rFinal q.status = true) (h : rStep s r = .ok t) : t id = some q := by
  have ev : ∀ r : RRec, rEvent s r = .ok t → t id = some q := by
    intro r h
    simp only [rEvent] at h
    cases hr : s (rId r) with
    | none => rw [hr] at h; cases h
    | some q0 =>
      rw [hr] at h
      dsimp only at h
      cases ho : rOn q0 r with
      | error e => rw [ho] at h; cases h
      | ok q1 =>
        rw [ho] at h
        cases h
        by_cases hid : rId r = id
        · rw [hid, hq] at hr
          cases hr
          obtain ⟨e, h1, _⟩ := rOn_final q r hf
          rw [h1] at ho
          cases ho
        · simp [rPut, Ne.symm hid, hq]
  cases r with
  | ask j who needs =>
    simp only [rStep] at h
    cases hj : s j with
    | some _ => rw [hj] at h; cases h
    | none =>
      rw [hj] at h
      cases h
      have : id ≠ j := by intro e; rw [e, hj] at hq; cases hq
      simp [rPut, this, hq]
  | approve j a => exact ev _ h
  | deny j a => exact ev _ h
  | start j a => exact ev _ h
  | done j a => exact ev _ h
  | fail j a => exact ev _ h

theorem rReplay_final (rs : List RRec) : ∀ (s t : RState) (id : Nat) (q : RReq), s id = some q →
    rFinal q.status = true → rReplay s rs = .ok t → t id = some q := by
  induction rs with
  | nil => intro s t id q hq _ h; simp only [rReplay, Except.ok.injEq] at h; rw [← h]; exact hq
  | cons r rs ih =>
    intro s t id q hq hf h
    simp only [rReplay] at h
    cases hs : rStep s r with
    | error e => rw [hs] at h; cases h
    | ok s1 =>
      rw [hs] at h
      exact ih s1 t id q (rStep_final s s1 r id q hq hf hs) hf h

theorem rOver_some (s : RState) (j : Nat) (h : rOver s j = true) : ∃ q, s j = some q ∧ rFinal q.status = true := by
  unfold rOver at h
  cases hq : s j with
  | none => rw [hq] at h; cases h
  | some q => rw [hq] at h; exact ⟨q, rfl, h⟩

theorem rForgetReq_status (q : RReq) : (rForgetReq q).status = q.status := by unfold rForgetReq; split <;> rfl

theorem rOver_alike (s t : RState) (j : Nat) (h : rForget s j = rForget t j) : rOver s j = rOver t j := by
  have key : ∀ u : RState, rOver u j = (rForget u j).any (fun q => rFinal q.status) := by
    intro u; unfold rOver rForget; cases u j <;> simp [rForgetReq_status]
  rw [key s, key t, h]

/-- The state `S` with the requests `D` left out. -/
def rHide (D : Nat → Bool) (S : RState) : RState := fun j => if D j then none else S j

/-- One record on a state with finished requests left out: accepted exactly when the whole state accepts
it, and then the same requests are left out of what follows. (The record does not ask for a request that
was left out: in the code the number of a request is the seal of its own record.) -/
theorem rStep_hide (D : Nat → Bool) (S : RState) (r : RRec) (hD : ∀ j, D j = true → rOver S j = true)
    (hr : ∀ id, rAsks r = some id → D id = false) :
    match rStep S r with
    | .ok T => rStep (rHide D S) r = .ok (rHide D T)
    | .error _ => ∃ e, rStep (rHide D S) r = .error e := by
  have put : ∀ i q, D i = false → rPut (rHide D S) i q = rHide D (rPut S i q) := by
    intro i q hi
    funext j
    by_cases hj : j = i <;> simp [rPut, rHide, hj, hi]
  have ev : ∀ r : RRec, match rEvent S r with
      | .ok T => rEvent (rHide D S) r = .ok (rHide D T)
      | .error _ => ∃ e, rEvent (rHide D S) r = .error e := by
    intro r
    simp only [rEvent]
    cases hd : D (rId r) with
    | true =>
      obtain ⟨q, hq, hf⟩ := rOver_some S _ (hD _ hd)
      obtain ⟨e, he, _⟩ := rOn_final q r hf
      simp [hq, he, rHide, hd]
    | false =>
      have same : rHide D S (rId r) = S (rId r) := by simp [rHide, hd]
      rw [same]
      cases hq : S (rId r) with
      | none => simp
      | some q =>
        cases ho : rOn q r with
        | error e => simp [ho]
        | ok q' => simp [ho, put _ _ hd]
  cases r with
  | ask id who needs =>
    have hd := hr id rfl
    have same : rHide D S id = S id := by simp [rHide, hd]
    simp only [rStep]
    rw [same]
    cases hq : S id with
    | some q => simp
    | none => simp [put _ _ hd]
  | approve id a => exact ev _
  | deny id a => exact ev _
  | start id a => exact ev _
  | done id a => exact ev _
  | fail id a => exact ev _

theorem rReplay_hide (D : Nat → Bool) (rs : List RRec) : ∀ (S : RState), (∀ j, D j = true → rOver S j = true) →
    (∀ id ∈ rs.filterMap rAsks, D id = false) →
    match rReplay S rs with
    | .ok T => rReplay (rHide D S) rs = .ok (rHide D T)
    | .error _ => ∃ e, rReplay (rHide D S) rs = .error e := by
  induction rs with
  | nil => intro S _ _; simp [rReplay]
  | cons r rs ih =>
    intro S hD hf
    have h1 := rStep_hide D S r hD (fun id h => hf id (by simp [h]))
    simp only [rReplay]
    cases hS : rStep S r with
    | error e =>
      rw [hS] at h1
      obtain ⟨e', h1⟩ := h1
      simp [h1]
    | ok T =>
      rw [hS] at h1
      dsimp only at h1
      rw [h1]
      refine ih T (fun j hj => ?_) (fun id h => hf id ?_)
      · obtain ⟨q, hq, hq'⟩ := rOver_some S j (hD j hj)
        simp [rOver, rStep_final S T r j q hq hq' hS, hq']
      · rw [List.filterMap_cons]; split <;> simp_all

/-- One accepted record: the requests the gate knows after it are those before it and the one it asks. -/
theorem rStep_asked (s t : RState) (r : RRec) (id : Nat) (h : rStep s r = .ok t) :
    (t id).isSome = true ↔ (s id).isSome = true ∨ rAsks r = some id := by
  have ev : ∀ r : RRec, rAsks r = none → rEvent s r = .ok t → ((t id).isSome = true ↔ (s id).isSome = true ∨ rAsks r = some id) := by
    intro r hn h
    simp only [rEvent] at h
    cases hr : s (rId r) with
    | none => rw [hr] at h; cases h
    | some q0 =>
      rw [hr] at h
      dsimp only at h
      cases ho : rOn q0 r with
      | error e => rw [ho] at h; cases h
      | ok q1 =>
        rw [ho] at h
        cases h
        by_cases hid : id = rId r
        · subst hid; simp [rPut, hr, hn]
        · simp [rPut, hid, hn]
  cases r with
  | ask j who needs =>
    simp only [rStep] at h
    cases hj : s j with
    | some _ => rw [hj] at h; cases h
    | none =>
      rw [hj] at h
      cases h
      by_cases hid : id = j
      · subst hid; simp [rPut, rAsks]
      · simp [rPut, hid, rAsks, Ne.symm hid]
  | approve j a => exact ev _ rfl h
  | deny j a => exact ev _ rfl h
  | start j a => exact ev _ rfl h
  | done j a => exact ev _ rfl h
  | fail j a => exact ev _ rfl h

/-- An accepted history: the requests the gate knows at its end are those it knew at its start
and those its records ask. -/
theorem rReplay_asked (rs : List RRec) : ∀ (s t : RState) (id : Nat), rReplay s rs = .ok t →
    ((t id).isSome = true ↔ (s id).isSome = true ∨ id ∈ rs.filterMap rAsks) := by
  induction rs with
  | nil => intro s t id h; simp only [rReplay, Except.ok.injEq] at h; subst h; simp
  | cons r rs ih =>
    intro s t id h
    simp only [rReplay] at h
    cases hs : rStep s r with
    | error e => rw [hs] at h; cases h
    | ok s1 =>
      rw [hs] at h
      rw [ih s1 t id h, rStep_asked s s1 r id hs]
      cases hr : rAsks r with
      | none => simp [hr]
      | some j => simp [hr, or_assoc, @eq_comm _ j id]

/-! The files of one log, and the two ways to check them.

(7 Dec 2026, second form of the carry record.) A carry record holds, beside the state, facts
that a reader would otherwise look for in every older file: under each key the finished requests
asked with it, each with the number of the file it ended in, and for each machine its last
step, the file that holds it and how many steps there were. Each such fact is a function of the
fact the file before carried, the number of that file and its records: `step`. The first file
starts from `init`. The check below is about any such `step`; `rKeyStep` further down is the one
for the finished requests and the files they ended in.

(26 Dec 2026, third form.) `all n` says of which form the carry record after the file `n` is: the second,
which names every finished request, or the third. A log may begin in the second form and go on in the
third, never the other way round: a carry record of the second form cannot be worked out from a file that
does not name every finished request. -/

/-- One file of a log: the carry it starts with (none in the first file) and its records. A
carry is the last stamp of the file before it, the state it carries and the facts it carries. -/
structure RFile (H F : Type) where
  carry : Option (H × RState × F)
  recs : List RRec

variable {H F : Type}

/-- The facts the files of a history give, read from the first file on: `k` is what was carried
into the file with the number `n`. -/
def rFacts (step : F → Nat → List RRec → F) : F → Nat → List (List RRec) → F
  | k, _, [] => k
  | k, n, f :: rest => rFacts step (step k n f) (n + 1) rest

theorem rFacts_append (step : F → Nat → List RRec → F) (f : List RRec) : ∀ (a : List (List RRec)) (k : F) (n : Nat),
    rFacts step k n (a ++ [f]) = step (rFacts step k n a) (n + a.length) f := by
  intro a
  induction a with
  | nil => intro k n; rfl
  | cons g a ih =>
    intro k n
    simp only [List.cons_append, rFacts, List.length_cons]
    rw [ih, show n + 1 + a.length = n + (a.length + 1) by omega]

/-- How a checker reads the files after the first: each from its own carry, never further back.
`p` is the file before, `n` its number, `s0` the state it started from and `s` the state at its end, as
that file gave them, and `k` the facts that file implies: computed from the facts of its own carry and
its records. The carry must hold the last stamp of `p`, exactly what its form keeps of `s` and exactly
`k`, and the records must be accepted from there. -/
def rChecksFrom (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) :
    RFile H F → Nat → RState → RState → F → List (RFile H F) → Prop
  | _, _, _, _, _, [] => True
  | p, n, s0, s, k, f :: rest =>
    f.carry = some (headOf p, rKeep (all n) s0 s, k) ∧
      ∃ t, rReplay (rKeep (all n) s0 s) f.recs = .ok t ∧
        rChecksFrom headOf step all f (n + 1) (rKeep (all n) s0 s) t (step k (n + 1) f.recs) rest

/-- The check of a log in several files, one file at a time. -/
def rChecks (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F) : List (RFile H F) → Prop
  | [] => False
  | f :: rest => f.carry = none ∧ ∃ s, rReplay rEmpty f.recs = .ok s ∧ rChecksFrom headOf step all f 1 rEmpty s (step init 1 f.recs) rest

/-- What the files must mean: `hist` is the records of every file up to `p`, oldest first, `S0` the
state the whole history before `p` replays to and `S` the one it replays to with `p`, with nothing
forgotten or left out. Each carry holds the last stamp of the file before it, what its form keeps of
the state of the whole history, and the facts the whole history gives; and the history goes on being
accepted. -/
def rTrueFrom (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F) :
    List (List RRec) → RFile H F → RState → RState → List (RFile H F) → Prop
  | _, _, _, _, [] => True
  | hist, p, S0, S, f :: rest =>
    f.carry = some (headOf p, rKeep (all hist.length) S0 S, rFacts step init 1 hist) ∧
      ∃ T, rReplay S f.recs = .ok T ∧ rTrueFrom headOf step all init (hist ++ [f.recs]) f S T rest

/-- The files tell one true history: replayed from nothing as one log, never reading a carry. -/
def rTrue (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F) : List (RFile H F) → Prop
  | [] => False
  | f :: rest => f.carry = none ∧ ∃ S, rReplay rEmpty f.recs = .ok S ∧ rTrueFrom headOf step all init [f.recs] f rEmpty S rest

/-- The whole history of the files, as one log. -/
def rWhole (fs : List (RFile H F)) : List RRec := fs.flatMap (·.recs)

theorem rKeep_like (a : Bool) (D : Nat → Bool) (s0 s S0 S : RState) (hD : ∀ j, D j = true → rOver S0 j = true)
    (ha : a = true → ∀ j, D j = false) (h0 : rForget s0 = rForget (rHide D S0)) (h : rForget s = rForget (rHide D S)) :
    rKeep a s0 s = rKeep a S0 S := by
  funext j
  have h0j := congrFun h0 j
  have hj := congrFun h j
  cases a with
  | true => simp only [rKeep, Bool.not_true, Bool.false_and, Bool.false_eq_true, ↓reduceIte, hj]; simp [rForget, rHide, ha rfl j]
  | false =>
    have over : rOver s0 j = rOver (rHide D S0) j := rOver_alike _ _ j h0j
    cases hd : D j with
    | true =>
      have n0 : rOver s0 j = false := by rw [over]; simp [rOver, rHide, hd]
      have n1 : rForget s j = none := by rw [hj]; simp [rForget, rHide, hd]
      simp [rKeep, n0, n1, hD j hd]
    | false =>
      have e0 : rOver s0 j = rOver S0 j := by rw [over]; simp [rOver, rHide, hd]
      have e1 : rForget s j = rForget S j := by rw [hj]; simp [rForget, rHide, hd]
      simp [rKeep, e0, e1]

theorem rKeep_hides (a : Bool) (S0 S : RState) :
    rForget (rKeep a S0 S) = rForget (rHide (fun j => !a && rOver S0 j) S) := by
  funext j
  by_cases h : (!a && rOver S0 j) = true
  · simp [rForget, rKeep, rHide, h]
  · have : rForget (rForget S) j = rForget S j := congrFun (rForget_idem S) j
    simpa [rForget, rKeep, rHide, h] using this

/-- The records of a file, read from what the carry keeps and from the state of the whole history:
accepted by both or by neither, and the two states go on alike but for what the carry left out. -/
theorem rReplay_kept (a : Bool) (S0 S : RState) (rs : List RRec) (ho : ∀ j, rOver S0 j = true → rOver S j = true)
    (hf : ∀ id ∈ rs.filterMap rAsks, (!a && rOver S0 id) = false) :
    match rReplay S rs with
    | .ok T => ∃ t, rReplay (rKeep a S0 S) rs = .ok t ∧ rForget t = rForget (rHide (fun j => !a && rOver S0 j) T)
    | .error _ => ∃ e, rReplay (rKeep a S0 S) rs = .error e := by
  have h1 := rReplay_alike rs _ _ (rKeep_hides a S0 S)
  have h2 := rReplay_hide (fun j => !a && rOver S0 j) rs S (fun j hj => ho j (by simp at hj; exact hj.2)) hf
  cases hS : rReplay S rs with
  | error e =>
    rw [hS] at h2
    obtain ⟨e', h2⟩ := h2
    rw [h2] at h1
    cases ht : rReplay (rKeep a S0 S) rs with
    | error e'' => exact ⟨e'', rfl⟩
    | ok t => rw [ht] at h1; simp [rSeen] at h1
  | ok T =>
    rw [hS] at h2
    dsimp only at h2
    rw [h2] at h1
    cases ht : rReplay (rKeep a S0 S) rs with
    | error e'' => rw [ht] at h1; simp [rSeen] at h1
    | ok t => rw [ht] at h1; exact ⟨t, rfl, by simpa [rSeen] using h1⟩

theorem rReplay_over (rs : List RRec) (S T : RState) (h : rReplay S rs = .ok T) (j : Nat) (hj : rOver S j = true) :
    rOver T j = true := by
  obtain ⟨q, hq, hf⟩ := rOver_some S j hj
  simp [rOver, rReplay_final rs S T j q hq hf h, hf]

/-- The state and the facts a file goes on from: those of its carry, or nothing in the first file. -/
def rStart (f : RFile H F) : RState := (f.carry.map (·.2.1)).getD rEmpty
def rFactsIn (init : F) (f : RFile H F) : F := (f.carry.map (·.2.2)).getD init

/-! What a keeper sees of a log whose carry records name only what ended in the file before (26 Dec
2026, third form). The state its gate reads from the newest file, and for a request that state does not
hold, the newest carry record that names it, walking back. -/

/-- The walk back: `cs` are the states the carry records hold, the newest first, each with its form. The
first that names the request tells. One of the second form (`true`) names every request, so the walk
goes no further back than that. -/
def rBack : List (Bool × RState) → RState
  | [], _ => none
  | (a, c) :: older, j =>
    match c j with
    | some q => some q
    | none => if a then none else rBack older j

/-- What the keeper sees of a request: the newest file first, then the carry records. -/
def rSees (s : RState) (cs : List (Bool × RState)) : RState := fun j =>
  match s j with
  | some q => some q
  | none => rBack cs j

/-- The carry records of a log, the newest first: `n` is the number of the file before `rest`. -/
def rCarries (all : Nat → Bool) : Nat → List (Bool × RState) → List (RFile H F) → List (Bool × RState)
  | _, cs, [] => cs
  | n, cs, f :: rest => rCarries all (n + 1) ((all n, rStart f) :: cs) rest

/-- What the reading of the files, each from its own carry, and the reading of the whole history have in
common at the end of the file `n`. The file started from `s0` and ended at `s`; the whole history stood
at `S0` and stands at `S`; `cs` are the carry records up to this file's own, `seen` the requests asked
for so far. The files know all but some requests `D` that had finished before the file began; the walk
back finds those, and every other request that had, as it stands in `S`. -/
structure RBoth (all : Nat → Bool) (n : Nat) (cs : List (Bool × RState)) (seen : List Nat) (s0 s S0 S : RState) : Prop where
  but : ∃ D : Nat → Bool, (∀ j, D j = true → rOver S0 j = true) ∧ (all n = true → ∀ j, D j = false) ∧
    rForget s0 = rForget (rHide D S0) ∧ rForget s = rForget (rHide D S)
  stays : ∀ j, rOver S0 j = true → rOver S j = true
  known : ∀ j, (S j).isSome = true → j ∈ seen
  back : ∀ j, rOver S0 j = true → rForget (rBack cs) j = rForget S j
  nothing : ∀ j, S j = none → rBack cs j = none
  began : (cs.head?.map (·.2)).getD rEmpty = s0
  held : ∀ j q, s0 j = some q → rFinal q.status = true → s j = some q

theorem RBoth.first (all : Nat → Bool) (n : Nat) (recs : List RRec) (s : RState) (h : rReplay rEmpty recs = .ok s) :
    RBoth all n [] (recs.filterMap rAsks) rEmpty s rEmpty s where
  but := ⟨fun _ => false, by simp, by simp, rfl, by funext j; simp [rForget, rHide]⟩
  stays := by simp [rOver, rEmpty]
  known := by intro j hj; rw [rReplay_asked _ _ _ j h] at hj; simpa [rEmpty] using hj
  back := by simp [rOver, rEmpty]
  nothing := by simp [rBack]
  began := rfl
  held := by simp [rEmpty]

theorem RBoth.keep {all : Nat → Bool} {n : Nat} {cs : List (Bool × RState)} {seen : List Nat} {s0 s S0 S : RState}
    (h : RBoth all n cs seen s0 s S0 S) : rKeep (all n) s0 s = rKeep (all n) S0 S := by
  obtain ⟨D, hD, ha, h0, h1⟩ := h.but
  exact rKeep_like (all n) D s0 s S0 S hD ha h0 h1

/-- The next file: its records are accepted from what the carry keeps exactly when the whole history
goes on being accepted with them, and then the two readings go on having the same in common. -/
theorem RBoth.next {all : Nat → Bool} {n : Nat} {cs : List (Bool × RState)} {seen : List Nat} {s0 s S0 S : RState}
    (h : RBoth all n cs seen s0 s S0 S) (hm : ∀ n, all (n + 1) = true → all n = true) (recs : List RRec)
    (hu : all n = false → (seen ++ recs.filterMap rAsks).Nodup) :
    match rReplay S recs with
    | .ok T => ∃ t, rReplay (rKeep (all n) s0 s) recs = .ok t ∧
        RBoth all (n + 1) ((all n, rKeep (all n) s0 s) :: cs) (seen ++ recs.filterMap rAsks) (rKeep (all n) s0 s) t S T
    | .error _ => ∃ e, rReplay (rKeep (all n) s0 s) recs = .error e := by
  have fresh : ∀ id ∈ recs.filterMap rAsks, (!(all n) && rOver S0 id) = false := by
    intro id hid
    cases hx : all n with
    | true => simp
    | false =>
      cases ho : rOver S0 id with
      | false => simp
      | true =>
        obtain ⟨q, hq, _⟩ := rOver_some S id (h.stays id ho)
        exact absurd rfl ((List.nodup_append.mp (hu hx)).2.2 id (h.known id (by simp [hq])) id hid)
  have kept := rReplay_kept (all n) S0 S recs h.stays fresh
  rw [h.keep]
  cases hT : rReplay S recs with
  | error e => rw [hT] at kept; exact kept
  | ok T =>
    rw [hT] at kept
    obtain ⟨t, ht, hf⟩ := kept
    have over : ∀ j, rOver S j = true → rForget T j = rForget S j := by
      intro j hj
      obtain ⟨q, hq, hq'⟩ := rOver_some S j hj
      simp [rForget, rReplay_final recs S T j q hq hq' hT, hq]
    refine ⟨t, ht, ⟨fun j => !(all n) && rOver S0 j, ?_, ?_, rKeep_hides _ S0 S, hf⟩, rReplay_over recs S T hT, ?_, ?_, ?_, rfl, ?_⟩
    · intro j hj; simp at hj; exact h.stays j hj.2
    · intro hx j; simp [hm _ hx]
    · intro j hj
      rw [rReplay_asked _ _ _ j hT] at hj
      rw [List.mem_append]
      exact hj.imp (h.known j) id
    · intro j hj
      rw [over j hj]
      by_cases hx : (!(all n) && rOver S0 j) = true
      · have ho : rOver S0 j = true := by simp at hx; exact hx.2
        have hn : all n = false := by simp at hx; exact hx.1
        rw [← h.back j ho]
        simp [rForget, rBack, rKeep, ho, hn]
      · obtain ⟨q, hq, _⟩ := rOver_some S j hj
        simp [rForget, rBack, rKeep, hx, hq, rForgetReq_idem]
    · intro j hj
      have hn : S j = none := by
        have := rReplay_asked _ _ _ j hT
        cases hs : S j with
        | none => rfl
        | some q => rw [hj, hs] at this; simp at this
      have hc : rKeep (all n) S0 S j = none := by simp [rKeep, rForget, hn]
      simp [rBack, hc, h.nothing j hn]
    · intro j q hq hq'
      exact rReplay_final recs _ t j q hq hq' ht

/-- The walk back finds what the files left out: what a keeper sees is the state of the whole history. -/
theorem RBoth.sees {all : Nat → Bool} {n : Nat} {cs : List (Bool × RState)} {seen : List Nat} {s0 s S0 S : RState}
    (h : RBoth all n cs seen s0 s S0 S) : rForget (rSees s cs) = rForget S := by
  obtain ⟨D, hD, _, _, h1⟩ := h.but
  funext j
  have hj := congrFun h1 j
  cases hs : s j with
  | some q =>
    cases hd : D j with
    | true => simp [rForget, rHide, hd, hs] at hj
    | false => simpa [rForget, rHide, hd, hs, rSees] using hj
  | none =>
    cases hd : D j with
    | true => have := h.back j (hD j hd); simpa [rForget, rSees, hs] using this
    | false =>
      have hn : S j = none := by simpa [rForget, rHide, hd, hs, eq_comm] using hj
      simp [rForget, rSees, hs, hn, h.nothing j hn]

/-- And a request the newest file does not know, but a carry record names, is finished. -/
theorem RBoth.past {all : Nat → Bool} {n : Nat} {cs : List (Bool × RState)} {seen : List Nat} {s0 s S0 S : RState}
    (h : RBoth all n cs seen s0 s S0 S) (j : Nat) (q : RReq) (hn : s j = none) (hq : rBack cs j = some q) :
    rFinal q.status = true := by
  obtain ⟨D, hD, _, _, h1⟩ := h.but
  have hj := congrFun h1 j
  cases hd : D j with
  | false =>
    have hn' : S j = none := by simpa [rForget, rHide, hd, hn, eq_comm] using hj
    rw [h.nothing j hn'] at hq; cases hq
  | true =>
    have ho := hD j hd
    have := rOver_alike _ _ j (h.back j ho)
    rw [h.stays j ho] at this
    simpa [rOver, hq] using this

theorem rChecksFrom_iff (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F)
    (hm : ∀ n, all (n + 1) = true → all n = true) (fs : List (RFile H F)) :
    ∀ (p : RFile H F) (hist : List (List RRec)) (s0 s S0 S : RState) (cs : List (Bool × RState)) (seen : List Nat),
      RBoth all hist.length cs seen s0 s S0 S →
      (∀ n, all n = false → (seen ++ (rWhole fs).filterMap rAsks).Nodup) →
      (rChecksFrom headOf step all p hist.length s0 s (rFacts step init 1 hist) fs ↔ rTrueFrom headOf step all init hist p S0 S fs) := by
  induction fs with
  | nil => intros; simp [rChecksFrom, rTrueFrom]
  | cons f rest ih =>
    intro p hist s0 s S0 S cs seen h hu
    have hw : (rWhole (f :: rest)).filterMap rAsks = f.recs.filterMap rAsks ++ (rWhole rest).filterMap rAsks := by simp [rWhole]
    rw [hw] at hu
    simp only [← List.append_assoc] at hu
    have kept := h.next hm f.recs (fun hx => (List.nodup_append.mp (hu _ hx)).1)
    have next : step (rFacts step init 1 hist) (hist.length + 1) f.recs = rFacts step init 1 (hist ++ [f.recs]) := by
      rw [rFacts_append, Nat.add_comm]
    have len : hist.length + 1 = (hist ++ [f.recs]).length := by simp
    simp only [rChecksFrom, rTrueFrom, next]
    rw [← h.keep]
    constructor
    · rintro ⟨hc, t, ht, hrest⟩
      refine ⟨hc, ?_⟩
      cases hT : rReplay S f.recs with
      | error e => rw [hT] at kept; obtain ⟨e', kept⟩ := kept; rw [ht] at kept; cases kept
      | ok T =>
        rw [hT] at kept
        obtain ⟨t', ht', kept⟩ := kept
        rw [ht] at ht'
        cases ht'
        rw [len] at kept hrest
        exact ⟨T, rfl, (ih f _ _ t S T _ _ kept hu).mp hrest⟩
    · rintro ⟨hc, T, hT, hrest⟩
      rw [hT] at kept
      obtain ⟨t, ht, kept⟩ := kept
      refine ⟨hc, t, ht, ?_⟩
      rw [len] at kept ⊢
      exact (ih f _ _ t S T _ _ kept hu).mpr hrest

/-- The files read one after the other, down to the newest: what the reading and the whole history have
in common there. -/
theorem rChecksFrom_opened (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool)
    (hm : ∀ n, all (n + 1) = true → all n = true) (f : RFile H F) (xs : List (RFile H F)) :
    ∀ (p : RFile H F) (n : Nat) (s0 s S0 S : RState) (k : F) (cs : List (Bool × RState)) (seen : List Nat),
      RBoth all n cs seen s0 s S0 S →
      (∀ m, all m = false → (seen ++ (rWhole (xs ++ [f])).filterMap rAsks).Nodup) →
      rChecksFrom headOf step all p n s0 s k (xs ++ [f]) →
      ∃ m t S' T seen', rReplay (rStart f) f.recs = .ok t ∧ rReplay S (rWhole (xs ++ [f])) = .ok T ∧
        RBoth all m (rCarries all n cs (xs ++ [f])) seen' (rStart f) t S' T := by
  induction xs with
  | nil =>
    intro p n s0 s S0 S k cs seen h hu hc
    obtain ⟨hc, t, ht, _⟩ := hc
    have hw : (rWhole ([] ++ [f])).filterMap rAsks = f.recs.filterMap rAsks := by simp [rWhole]
    rw [hw] at hu
    have kept := h.next hm f.recs (hu n)
    have hs : rStart f = rKeep (all n) s0 s := by simp [rStart, hc]
    cases hT : rReplay S f.recs with
    | error e => rw [hT] at kept; obtain ⟨e', kept⟩ := kept; rw [ht] at kept; cases kept
    | ok T =>
      rw [hT] at kept
      obtain ⟨t', ht', kept⟩ := kept
      refine ⟨n + 1, t', S, T, seen ++ f.recs.filterMap rAsks, by rw [hs]; exact ht', by simpa [rWhole] using hT, ?_⟩
      simpa [rCarries, hs] using kept
  | cons x xs ih =>
    intro p n s0 s S0 S k cs seen h hu hc
    obtain ⟨hc, t, ht, hrest⟩ := hc
    have hw : (rWhole (x :: xs ++ [f])).filterMap rAsks = x.recs.filterMap rAsks ++ (rWhole (xs ++ [f])).filterMap rAsks := by simp [rWhole]
    rw [hw] at hu
    simp only [← List.append_assoc] at hu
    have kept := h.next hm x.recs (fun hx => (List.nodup_append.mp (hu _ hx)).1)
    have hs : rStart x = rKeep (all n) s0 s := by simp [rStart, hc]
    cases hT : rReplay S x.recs with
    | error e => rw [hT] at kept; obtain ⟨e', kept⟩ := kept; rw [ht] at kept; cases kept
    | ok T =>
      rw [hT] at kept
      obtain ⟨t', ht', kept⟩ := kept
      rw [ht] at ht'
      cases ht'
      obtain ⟨m, u, S', U, seen', h1, h2, h3⟩ := ih x (n + 1) _ t S T _ _ _ kept hu hrest
      refine ⟨m, u, S', U, seen', h1, ?_, by simpa [rCarries, hs] using h3⟩
      have : rWhole (x :: xs ++ [f]) = x.recs ++ rWhole (xs ++ [f]) := by simp [rWhole]
      rw [this, rReplay_append, hT]
      exact h2

/-- (iii) A log in several files checks out, read one file at a time from its own carry, exactly
when the files tell one true history: the first file has no carry, every later carry holds the
last stamp of the file before it, what its form keeps of the state of the whole history up to there
and the facts the whole history up to there gives, and the whole history is accepted when replayed
from nothing. So a checker that recomputes each carry from the file before it has checked everything,
and a carry that claims a finished request the old file does not imply, leaves one out, drops or alters
an open request, or holds a fact the history does not give, is refused.
`all` says which carry records are of the second form. `hm`: a log may go on from the second form to the
third, not back. `hu`: when any record is of the third form, no request is asked for twice in the whole
history; in the code the number of a request is the seal of its own record, so this holds unless two
records have the same seal.
(Restated 7 Dec 2026 for the second form of the carry record, and 26 Dec 2026 for the third.) -/
theorem keeper_roll_files_check_iff_the_history_is_true (headOf : RFile H F → H) (step : F → Nat → List RRec → F)
    (all : Nat → Bool) (init : F) (fs : List (RFile H F)) (hm : ∀ n, all (n + 1) = true → all n = true)
    (hu : ∀ n, all n = false → ((rWhole fs).filterMap rAsks).Nodup) :
    rChecks headOf step all init fs ↔ rTrue headOf step all init fs := by
  cases fs with
  | nil => simp [rChecks, rTrue]
  | cons f rest =>
    simp only [rChecks, rTrue]
    have h : ∀ s, rReplay rEmpty f.recs = .ok s →
        (rChecksFrom headOf step all f 1 rEmpty s (step init 1 f.recs) rest ↔ rTrueFrom headOf step all init [f.recs] f rEmpty s rest) :=
      fun s hs => rChecksFrom_iff headOf step all init hm rest f [f.recs] rEmpty s rEmpty s [] _ (RBoth.first all 1 f.recs s hs)
        (fun n hn => by simpa [rWhole] using hu n hn)
    constructor
    · rintro ⟨hc, s, hs, hrest⟩
      exact ⟨hc, s, hs, (h s hs).mp hrest⟩
    · rintro ⟨hc, s, hs, hrest⟩
      exact ⟨hc, s, hs, (h s hs).mpr hrest⟩

theorem rTrueFrom_whole (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F) (fs : List (RFile H F)) :
    ∀ (hist : List (List RRec)) (p : RFile H F) (S0 S : RState),
      rTrueFrom headOf step all init hist p S0 S fs → ∃ T, rReplay S (rWhole fs) = .ok T := by
  induction fs with
  | nil => intro _ p _ S _; exact ⟨S, rfl⟩
  | cons f rest ih =>
    intro hist p S0 S h
    obtain ⟨_, T, hT, hrest⟩ := h
    obtain ⟨U, hU⟩ := ih _ f S T hrest
    refine ⟨U, ?_⟩
    simp only [rWhole, List.flatMap_cons] at hU ⊢
    rw [rReplay_append, hT]
    exact hU

/-- Files that check out one at a time hold, end to end, a history the gate accepts as one log.
(Restated 7 Dec 2026 for the second form of the carry record, and 26 Dec 2026 for the third.) -/
theorem keeper_roll_checked_files_are_one_accepted_history (headOf : RFile H F → H) (step : F → Nat → List RRec → F)
    (all : Nat → Bool) (init : F) (fs : List (RFile H F)) (hm : ∀ n, all (n + 1) = true → all n = true)
    (hu : ∀ n, all n = false → ((rWhole fs).filterMap rAsks).Nodup) (h : rChecks headOf step all init fs) :
    ∃ T, rReplay rEmpty (rWhole fs) = .ok T := by
  have ht := (keeper_roll_files_check_iff_the_history_is_true headOf step all init fs hm hu).mp h
  cases fs with
  | nil => exact absurd ht (by simp [rTrue])
  | cons f rest =>
    obtain ⟨_, S, hS, hrest⟩ := ht
    obtain ⟨U, hU⟩ := rTrueFrom_whole headOf step all init rest _ f rEmpty S hrest
    refine ⟨U, ?_⟩
    simp only [rWhole, List.flatMap_cons] at hU ⊢
    rw [rReplay_append, hS]
    exact hU

/-- At most once in the files of a log, whatever the form of its carry records: files that check out one
at a time hold, all together, at most one start of any request. So leaving the requests that ended
earlier out of a carry record lets no effect go a second time. -/
theorem keeper_roll_checked_files_start_at_most_once (headOf : RFile H F → H) (step : F → Nat → List RRec → F)
    (all : Nat → Bool) (init : F) (fs : List (RFile H F)) (hm : ∀ n, all (n + 1) = true → all n = true)
    (hu : ∀ n, all n = false → ((rWhole fs).filterMap rAsks).Nodup) (h : rChecks headOf step all init fs) (id : Nat) :
    rStarts id (rWhole fs) ≤ 1 := by
  obtain ⟨T, hT⟩ := keeper_roll_checked_files_are_one_accepted_history headOf step all init fs hm hu h
  exact rReplay_starts_at_most_once _ _ T id hT

/-! The finished requests and the files they ended in (7 Dec 2026). The carry record names, for
every finished request, the number of the file it ended in, oldest ending first. (In the code
they stand under who asked and the key they were asked with; the model keeps the list.) -/

/-- What the carry record after the file `n` holds: what was carried into that file, and the
requests its records end, each with the number `n`. -/
def rKeyStep (k : List (Nat × Nat)) (n : Nat) (recs : List RRec) : List (Nat × Nat) :=
  k ++ (recs.filterMap rEnds).map (fun id => (id, n))

theorem rOn_ended (q q' : RReq) (r : RRec) (h : rOn q r = .ok q') :
    rFinal q.status = false ∧ (rFinal q'.status = true ↔ rEnds r = some (rId r)) := by
  obtain ⟨who, needs, st, ap⟩ := q
  cases st <;> cases r <;> simp only [rOn] at h <;>
    (repeat (first | cases h | split at h)) <;> simp_all [rFinal, rEnds, rId] <;>
    (by_cases hx : needs ≤ ap.length + 1 <;> simp [hx])

theorem rEnds_id (r : RRec) (id : Nat) (h : rEnds r = some id) : rId r = id := by
  cases r <;> simp_all [rEnds, rId]

/-- One accepted record: the finished requests after it are those before it and the one it ends. -/
theorem rStep_ended (s t : RState) (r : RRec) (id : Nat) (h : rStep s r = .ok t) :
    (∃ q, t id = some q ∧ rFinal q.status = true) ↔ (∃ q, s id = some q ∧ rFinal q.status = true) ∨ rEnds r = some id := by
  have ev : ∀ r : RRec, rEvent s r = .ok t →
      ((∃ q, t id = some q ∧ rFinal q.status = true) ↔ (∃ q, s id = some q ∧ rFinal q.status = true) ∨ rEnds r = some id) := by
    intro r h
    simp only [rEvent] at h
    cases hr : s (rId r) with
    | none => rw [hr] at h; cases h
    | some q0 =>
      rw [hr] at h
      dsimp only at h
      cases ho : rOn q0 r with
      | error e => rw [ho] at h; cases h
      | ok q1 =>
        rw [ho] at h
        cases h
        obtain ⟨h0, h1⟩ := rOn_ended q0 q1 r ho
        by_cases hid : rId r = id
        · subst hid
          simp [rPut, hr, h1, h0]
        · have hne : rEnds r ≠ some id := fun e => hid (rEnds_id r id e)
          simp [rPut, Ne.symm hid, hne]
  cases r with
  | ask j who needs =>
    simp only [rStep] at h
    cases hj : s j with
    | some _ => rw [hj] at h; cases h
    | none =>
      rw [hj] at h
      cases h
      by_cases hid : id = j
      · subst hid
        simp only [rPut, if_true, hj, rEnds]
        split <;> simp [rFinal]
      · simp [rPut, hid, rEnds]
  | approve j a => exact ev _ h
  | deny j a => exact ev _ h
  | start j a => exact ev _ h
  | done j a => exact ev _ h
  | fail j a => exact ev _ h

/-- An accepted history: the finished requests at its end are those at its start and those its
records end. -/
theorem rReplay_ended (rs : List RRec) : ∀ (s t : RState) (id : Nat), rReplay s rs = .ok t →
    ((∃ q, t id = some q ∧ rFinal q.status = true) ↔
      (∃ q, s id = some q ∧ rFinal q.status = true) ∨ id ∈ rs.filterMap rEnds) := by
  induction rs with
  | nil => intro s t id h; simp only [rReplay, Except.ok.injEq] at h; subst h; simp
  | cons r rs ih =>
    intro s t id h
    simp only [rReplay] at h
    cases hs : rStep s r with
    | error e => rw [hs] at h; cases h
    | ok s1 =>
      rw [hs] at h
      rw [ih s1 t id h, rStep_ended s s1 r id hs]
      cases hr : rEnds r with
      | none => simp [hr]
      | some j => simp [hr, or_assoc, @eq_comm _ j id]

theorem rKeys_ids (files : List (List RRec)) : ∀ (k : List (Nat × Nat)) (n : Nat),
    (rFacts rKeyStep k n files).map (·.1) = k.map (·.1) ++ files.flatten.filterMap rEnds := by
  induction files with
  | nil => intro k n; simp [rFacts]
  | cons f rest ih =>
    intro k n
    simp [rFacts, ih, rKeyStep, List.map_append, List.map_map, List.flatten_cons, List.filterMap_append,
      List.append_assoc, Function.comp_def]

/-- What the carry record names is what the whole history holds: a request is named by the
facts the files give exactly when it stands finished at the end of the whole history, replayed
from nothing as one log. So a reader that looks for a finished request in the carry record
finds the ones a reader of every file finds, and no other. -/
theorem keeper_roll_carry_names_the_finished_requests (files : List (List RRec)) (S : RState) (id : Nat)
    (h : rReplay rEmpty files.flatten = .ok S) :
    id ∈ (rFacts rKeyStep [] 1 files).map (·.1) ↔ ∃ q, S id = some q ∧ rFinal q.status = true := by
  rw [rKeys_ids, rReplay_ended _ _ _ id h]
  simp [rEmpty]

theorem rKeys_file (files : List (List RRec)) : ∀ (k : List (Nat × Nat)) (m id n : Nat),
    (id, n) ∈ rFacts rKeyStep k m files →
      (id, n) ∈ k ∨ (m ≤ n ∧ ∃ f, files[n - m]? = some f ∧ id ∈ f.filterMap rEnds) := by
  induction files with
  | nil => intro k m id n h; exact Or.inl h
  | cons f rest ih =>
    intro k m id n h
    simp only [rFacts] at h
    rcases ih _ _ _ _ h with h1 | ⟨h1, g, hg, hid⟩
    · simp only [rKeyStep, List.mem_append, List.mem_map, Prod.mk.injEq] at h1
      rcases h1 with h1 | ⟨j, hj, rfl, rfl⟩
      · exact Or.inl h1
      · exact Or.inr ⟨Nat.le_refl _, f, by simp, hj⟩
    · refine Or.inr ⟨by omega, g, ?_, hid⟩
      rw [show n - m = (n - (m + 1)) + 1 by omega]
      simpa using hg

/-- And the file it names is a file the request ended in: a request the carry record names with
the number `n` is ended by a record of the file with that number. So the older file it names
holds what the carry record does not hold of a finished request. -/
theorem keeper_roll_carry_names_the_file_it_ended_in (files : List (List RRec)) (id n : Nat)
    (h : (id, n) ∈ rFacts rKeyStep [] 1 files) :
    1 ≤ n ∧ ∃ f, files[n - 1]? = some f ∧ id ∈ f.filterMap rEnds := by
  rcases rKeys_file files [] 1 id n h with h | h
  · cases h
  · exact h

/-! What a carry record of the third form names (26 Dec 2026): the requests its file before ended, each
with the number of that file. -/

theorem rReplay_ends_no_finished (rs : List RRec) (s t : RState) (id : Nat) (ho : rOver s id = true)
    (h : rReplay s rs = .ok t) : id ∉ rs.filterMap rEnds := by
  induction rs generalizing s with
  | nil => simp
  | cons r rs ih =>
    simp only [rReplay] at h
    cases hs : rStep s r with
    | error e => rw [hs] at h; cases h
    | ok s1 =>
      rw [hs] at h
      obtain ⟨q, hq, hf⟩ := rOver_some s id ho
      have rest := ih s1 (by simp [rOver, rStep_final s s1 r id q hq hf hs, hf]) h
      have first : rEnds r ≠ some id := by
        intro hr
        have hid := rEnds_id r id hr
        have ev : rEvent s r = .ok s1 := by cases r <;> simp_all [rStep, rEnds]
        obtain ⟨e, he, _⟩ := rOn_final q r hf
        simp [rEvent, hid, hq, he] at ev
      rw [List.filterMap_cons]
      split
      · exact rest
      · next j hj => rw [List.mem_cons, not_or]; exact ⟨fun e => first (by rw [hj, e]), rest⟩

/-- A carry record of the third form names a request as finished exactly when a record of the file before
it ended that request: as many as that file ended and no more, however long the history. `s0` is the
state that file started from, `recs` its records and `s` the state at its end. -/
theorem keeper_roll_carry_names_what_ended_in_the_file_before (s0 s : RState) (recs : List RRec) (id : Nat)
    (h : rReplay s0 recs = .ok s) : rOver (rKeep false s0 s) id = true ↔ id ∈ recs.filterMap rEnds := by
  have ended := rReplay_ended recs s0 s id h
  have eq : ∀ u : RState, rOver u id = true ↔ ∃ q, u id = some q ∧ rFinal q.status = true :=
    fun u => ⟨rOver_some u id, fun ⟨q, hq, hf⟩ => by simp [rOver, hq, hf]⟩
  by_cases ho : rOver s0 id = true
  · have := rReplay_ends_no_finished recs s0 s id ho h
    have none_ : rKeep false s0 s id = none := by simp [rKeep, ho]
    simp [rOver, none_, this]
  · have keep : rOver (rKeep false s0 s) id = rOver s id := by
      have ho' : rOver s0 id = false := by simpa using ho
      have : rKeep false s0 s id = rForget s id := by simp [rKeep, ho']
      have two : rOver (rForget s) id = rOver s id := rOver_alike _ _ id (congrFun (rForget_idem s) id)
      rw [← two]; simp [rOver, this]
    rw [keep, eq, ended, ← eq s0]
    simp [ho]

/-- What the walk back gathers of the finished requests is the very list a carry record of the second form
held: that of the newest carry record of the second form (`old` are the files before it; none, when no
record has that form), and then what each later file ended, with its number. So every result about that
list holds of what the walk gathers. -/
theorem keeper_roll_walk_back_gathers_the_same_list (old later : List (List RRec)) :
    rFacts rKeyStep [] 1 old ++ (later.zipIdx (old.length + 1)).flatMap (fun f => (f.1.filterMap rEnds).map (fun id => (id, f.2))) =
      rFacts rKeyStep [] 1 (old ++ later) := by
  have go : ∀ (later : List (List RRec)) (k : List (Nat × Nat)) (n : Nat),
      rFacts rKeyStep k n later = k ++ (later.zipIdx n).flatMap (fun f => (f.1.filterMap rEnds).map (fun id => (id, f.2))) := by
    intro later
    induction later with
    | nil => intro k n; simp [rFacts]
    | cons f rest ih => intro k n; simp [rFacts, ih, rKeyStep, List.zipIdx_cons, List.append_assoc]
  have split : ∀ (old : List (List RRec)) (k : List (Nat × Nat)) (n : Nat),
      rFacts rKeyStep k n (old ++ later) = rFacts rKeyStep (rFacts rKeyStep k n old) (n + old.length) later := by
    intro old
    induction old with
    | nil => intro k n; rfl
    | cons f rest ih => intro k n; simp only [List.cons_append, rFacts, ih, List.length_cons]; congr 1; omega
  rw [split, go later (rFacts rKeyStep [] 1 old), Nat.add_comm]

/-! One stamp for every file (25 Dec 2026). The stamp a user keeps of a log in several files is the
last stamp of its newest file. What is assumed: that no two of the files at hand have the same last
stamp unless they are the same file (that is, no collision among these). -/

theorem rChecksFrom_snoc (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (f : RFile H F) (xs : List (RFile H F)) :
    ∀ (p : RFile H F) (n : Nat) (s0 s : RState) (k : F), rChecksFrom headOf step all p n s0 s k (xs ++ [f]) →
      rChecksFrom headOf step all p n s0 s k xs ∧ ∃ t j, f.carry = some (headOf ((p :: xs).getLast (by simp)), t, j) := by
  induction xs with
  | nil => intro p n s0 s k h; exact ⟨trivial, _, _, h.1⟩
  | cons x xs ih =>
    intro p n s0 s k h
    obtain ⟨hc, t, ht, hrest⟩ := h
    obtain ⟨h1, t', j, h2⟩ := ih x (n + 1) _ t _ hrest
    exact ⟨⟨hc, t, ht, h1⟩, t', j, by simpa using h2⟩

/-- A log in several files that checks out also checks out without its newest file, and the newest
file names the last stamp of the one before it; a log in one file has no such name. -/
theorem rChecks_snoc (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F) (xs : List (RFile H F)) (f : RFile H F)
    (h : rChecks headOf step all init (xs ++ [f])) :
    (xs = [] ∧ f.carry = none) ∨
      (rChecks headOf step all init xs ∧ ∃ p t j, xs.getLast? = some p ∧ f.carry = some (headOf p, t, j)) := by
  cases xs with
  | nil => exact Or.inl ⟨rfl, h.1⟩
  | cons x xs =>
    obtain ⟨hc, s, hs, hrest⟩ := h
    obtain ⟨h1, t, j, h2⟩ := rChecksFrom_snoc headOf step all f xs x 1 rEmpty s _ hrest
    exact Or.inr ⟨⟨hc, s, hs, h1⟩, _, t, j, List.getLast?_eq_some_getLast (by simp), h2⟩

/-- The last stamp of the newest file stands for every file. Two logs in several files that both
check out and end at the same stamp are the same log, file for file: nobody can present another
older file, one file fewer or one more, for the stamp that was kept. This holds whatever the form of
the carry records (`all`, `all'`), and also when the two logs are said to be of different forms: the
stamp of a file covers its carry record. -/
theorem keeper_roll_the_newest_stamp_pins_every_file (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all all' : Nat → Bool) (init : F)
    (fs fs' : List (RFile H F)) (hinj : ∀ f ∈ fs, ∀ f' ∈ fs', headOf f = headOf f' → f = f')
    (h : rChecks headOf step all init fs) (h' : rChecks headOf step all' init fs')
    (hlast : fs.getLast?.map headOf = fs'.getLast?.map headOf) : fs = fs' := by
  have key : ∀ (n : Nat) (fs fs' : List (RFile H F)), fs.length = n →
      (∀ f ∈ fs, ∀ f' ∈ fs', headOf f = headOf f' → f = f') → rChecks headOf step all init fs → rChecks headOf step all' init fs' →
      fs.getLast?.map headOf = fs'.getLast?.map headOf → fs = fs' := by
    intro n
    induction n with
    | zero => intro fs fs' hn _ h; rw [List.length_eq_zero_iff.mp hn] at h; exact absurd h id
    | succ n ih =>
      intro fs fs' hn hinj h h' hlast
      rcases List.eq_nil_or_concat fs with rfl | ⟨xs, f, rfl⟩
      · exact absurd h id
      rcases List.eq_nil_or_concat fs' with rfl | ⟨ys, f', rfl⟩
      · exact absurd h' id
      simp only [List.concat_eq_append] at *
      have hf : f = f' := hinj f (by simp) f' (by simp) (by simpa using hlast)
      subst hf
      rcases rChecks_snoc headOf step all init xs f h with ⟨hx, hc⟩ | ⟨hx, p, t, j, hp, hc⟩ <;>
        rcases rChecks_snoc headOf step all' init ys f h' with ⟨hy, hd⟩ | ⟨hy, q, t', j', hq, hd⟩
      · rw [hx, hy]
      · rw [hc] at hd; cases hd
      · rw [hc] at hd; cases hd
      · rw [hc] at hd
        have hpq : headOf p = headOf q := congrArg Prod.fst (Option.some.inj hd)
        rw [ih xs ys (by simpa using hn) (fun a ha b hb => hinj a (by simp [ha]) b (by simp [hb])) hx hy (by simp [hp, hq, hpq])]
  exact key _ fs fs' rfl hinj h h' hlast

/-! The way back over the first records alone (26 Dec 2026). To look for a request that ended long ago the
keeper reads the first record of each older file and not the file. Each such record names the seal of the
first record of the file before it. What is assumed is, again, that no two of the records at hand have the
same seal unless they are the same record. -/

/-- First records, the newest first, each naming the seal of the one that follows. The last names none: it
starts the log, or it is of the second form, which names everything before it, and the way ends there. -/
def rWayBack {C : Type} (sealOf : C → H) (first : C → Option H) : List C → Prop
  | [] => True
  | [c] => first c = none
  | c :: d :: rest => first c = some (sealOf d) ∧ rWayBack sealOf first (d :: rest)

/-- The newest file stands for the way back. From one and the same newest first record there is one way
back: an older file whose first record was changed and sealed again, alone, is not on it. So what is
gathered on the way is what was written, or the way back is refused, with no older file read whole. -/
theorem keeper_roll_the_newest_carry_pins_every_carry {C : Type} (sealOf : C → H) (first : C → Option H) :
    ∀ (cs ds : List C), (∀ c ∈ cs, ∀ d ∈ ds, sealOf c = sealOf d → c = d) → rWayBack sealOf first cs → rWayBack sealOf first ds →
      cs.head? = ds.head? → cs = ds := by
  intro cs
  induction cs with
  | nil => intro ds _ _ _ hh; cases ds with
    | nil => rfl
    | cons d ds => simp at hh
  | cons c cs ih =>
    intro ds hinj h h' hh
    cases ds with
    | nil => simp at hh
    | cons d ds =>
      obtain rfl : c = d := by simpa using hh
      cases cs with
      | nil => cases ds with
        | nil => rfl
        | cons d' ds => have h1 : first c = none := h; rw [h'.1] at h1; cases h1
      | cons c' cs => cases ds with
        | nil => have h1 : first c = none := h'; rw [h.1] at h1; cases h1
        | cons d' ds =>
          have hs : sealOf c' = sealOf d' := Option.some.inj (h.1.symm.trans h'.1)
          have hc : c' = d' := hinj c' (by simp) d' (by simp) hs
          rw [ih (d' :: ds) (fun a ha b hb => hinj a (List.mem_cons_of_mem _ ha) b (List.mem_cons_of_mem _ hb)) h.2 h'.2 (by simp [hc])]

/-! The check from the newest file back, and what it may remember (25 Dec 2026). Before it runs
anything the keeper checks every file. It starts from the newest and asks of each older file: does
it check out, and does it give the carry record of the file after it? A file for which the answer
was yes is not asked again as long as that carry record and the file are the same. -/

/-- The file with the number `n` is accepted from its own carry and gives the carry `c`. -/
def rFits (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F) (n : Nat) (c : H × RState × F) (f : RFile H F) : Prop :=
  ∃ s, rReplay (rStart f) f.recs = .ok s ∧ c = (headOf f, rKeep (all n) (rStart f) s, step (rFactsIn init f) n f.recs)

/-- The files from the number `n` on, the oldest first. `given` is the carry the file before gives: worked
out, not read. A file must start with that very carry. What it gives in turn is `known`, or it is worked
out from the carry in hand and the records of the file: the one written in the file is not looked at
again. The newest file is the last, and gives nothing. -/
def rOnward (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F) (known : Nat → RFile H F → H × RState × F → Prop) :
    Nat → Option (H × RState × F) → RFile H F → List (RFile H F) → Prop
  | _, given, f, [] => f.carry = given ∧ ∃ t, rReplay (rStart ⟨given, f.recs⟩) f.recs = .ok t
  | n, given, f, g :: rest => f.carry = given ∧
      ∃ c, (known n f c ∨ rFits headOf step all init n c ⟨given, f.recs⟩) ∧ rOnward headOf step all init known (n + 1) (some c) g rest

theorem rOnward_iff (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F)
    (known : Nat → RFile H F → H × RState × F → Prop) (hk : ∀ n f c, known n f c → rFits headOf step all init n c f) (rest : List (RFile H F)) :
    ∀ (n : Nat) (given : Option (H × RState × F)) (f : RFile H F), rOnward headOf step all init known n given f rest ↔
      f.carry = given ∧ ∃ s, rReplay (rStart f) f.recs = .ok s ∧ rChecksFrom headOf step all f n (rStart f) s (step (rFactsIn init f) n f.recs) rest := by
  induction rest with
  | nil =>
    rintro n given f
    constructor
    · rintro ⟨rfl, t, ht⟩
      exact ⟨rfl, t, ht, trivial⟩
    · rintro ⟨rfl, t, ht, _⟩
      exact ⟨rfl, t, ht⟩
  | cons g rest ih =>
    rintro n given f
    simp only [rOnward, rChecksFrom, ih]
    constructor
    · rintro ⟨rfl, c, hc, hg, t, ht, hrest⟩
      obtain ⟨s, hs, rfl⟩ : rFits headOf step all init n c f := hc.elim (hk _ _ _) id
      exact ⟨rfl, s, hs, hg, t, by simpa [rStart, hg] using ht, by simpa [rFactsIn, rStart, hg] using hrest⟩
    · rintro ⟨rfl, s, hs, hg, t, ht, hrest⟩
      exact ⟨rfl, _, Or.inr ⟨s, hs, rfl⟩, hg, t, by simpa [rStart, hg] using ht, by simpa [rFactsIn, rStart, hg] using hrest⟩

/-- The check from the oldest file on that keeps in hand the carry the file before gives, compares it
with the one the next file starts with and reads the file from the one in hand, and that asks nothing
again of a file it knows, says yes exactly when the check of every file does: provided that each file it
knows did fit, under the same number. So a program may work out each carry record once, and remember
what each file it has checked itself gives, and is told the same. The model has one table of rules and
compares whole files and whole carries, not fingerprints of them: that a program keeps what it knows
under one table apart from another is not said here. (Restated 26 Dec 2026: for either form of the
carry record.) -/
theorem keeper_roll_a_check_that_remembers_is_the_check (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F)
    (known : Nat → RFile H F → H × RState × F → Prop) (hk : ∀ n f c, known n f c → rFits headOf step all init n c f)
    (f : RFile H F) (rest : List (RFile H F)) :
    rOnward headOf step all init known 1 none f rest ↔ rChecks headOf step all init (f :: rest) := by
  rw [rOnward_iff headOf step all init known hk]
  constructor
  · rintro ⟨hc, s, hs, hrest⟩
    exact ⟨hc, s, by simpa [rStart, hc] using hs, by simpa [rFactsIn, rStart, hc] using hrest⟩
  · rintro ⟨hc, s, hs, hrest⟩
    exact ⟨hc, s, by simpa [rStart, hc] using hs, by simpa [rFactsIn, rStart, hc] using hrest⟩

/-- What a history holds for each request the gate read from it: the record that asked for it, and
when its rule wants approvals and it got past waiting without being denied, that many of them, by
different people, none the asker, each a record of this history. -/
def rEarned (recs : List RRec) (id : Nat) (q : RReq) : Prop :=
  .ask id q.who q.needs ∈ recs ∧ q.approvals.Nodup ∧ (∀ a ∈ q.approvals, a ≠ q.who ∧ .approve id a ∈ recs) ∧
    (q.status ≠ .waiting → q.status ≠ .denied → q.needs ≤ q.approvals.length)

theorem rOn_earned (recs : List RRec) (q q' : RReq) (r : RRec) (h : rOn q r = .ok q') (he : rEarned recs (rId r) q) :
    rEarned (recs ++ [r]) (rId r) q' := by
  obtain ⟨h1, h2, h3, h4⟩ := he
  have keep : ∀ x, x ∈ recs → x ∈ recs ++ [r] := fun x hx => List.mem_append_left _ hx
  have old : ∀ a ∈ q.approvals, a ≠ q.who ∧ RRec.approve (rId r) a ∈ recs ++ [r] := fun a ha => ⟨(h3 a ha).1, keep _ (h3 a ha).2⟩
  cases r with
  | ask id who needs => cases h
  | approve id a =>
    simp only [rOn] at h
    repeat (split at h; · cases h)
    next hw hself htwice =>
    cases h
    refine ⟨keep _ h1, ?_, ?_, ?_⟩
    · rw [List.nodup_append]
      exact ⟨h2, by simp, fun x hx y hy hxy => htwice (by rw [List.mem_singleton] at hy; rw [← hy, ← hxy]; exact hx)⟩
    · intro b hb
      rcases List.mem_append.mp hb with hb | hb
      · exact old b hb
      · rw [List.mem_singleton] at hb; subst hb
        exact ⟨hself, by simp [rId]⟩
    · intro hn _
      simp only [List.length_append, List.length_singleton]
      by_cases hle : q.needs ≤ q.approvals.length + 1
      · exact hle
      · simp [hle] at hn
  | deny id a =>
    simp only [rOn] at h
    repeat (split at h; · cases h)
    cases h
    exact ⟨keep _ h1, h2, old, fun _ hd => absurd rfl hd⟩
  | start id a =>
    simp only [rOn] at h
    split at h
    · cases h
    · next hs =>
      split at h
      · cases h
      · cases h
        have hs : q.status = .allowed := Classical.byContradiction hs
        exact ⟨keep _ h1, h2, old, fun _ _ => h4 (by simp [hs]) (by simp [hs])⟩
  | done id a =>
    simp only [rOn] at h
    split at h
    · cases h
    · next hs =>
      split at h
      · cases h
      · cases h
        have hs : q.status = .allowed ∨ q.status = .started := by
          cases hq : q.status <;> simp_all
        exact ⟨keep _ h1, h2, old, fun _ _ => h4 (by rcases hs with hs | hs <;> simp [hs]) (by rcases hs with hs | hs <;> simp [hs])⟩
  | fail id a =>
    simp only [rOn] at h
    split at h
    · cases h
    · next hs =>
      split at h
      · cases h
      · cases h
        have hs : q.status = .started := Classical.byContradiction hs
        exact ⟨keep _ h1, h2, old, fun _ _ => h4 (by simp [hs]) (by simp [hs])⟩

theorem rStep_earned (recs : List RRec) (s t : RState) (r : RRec) (h : rStep s r = .ok t)
    (hs : ∀ id q, s id = some q → rEarned recs id q) : ∀ id q, t id = some q → rEarned (recs ++ [r]) id q := by
  have wider : ∀ id q, rEarned recs id q → rEarned (recs ++ [r]) id q := fun id q ⟨h1, h2, h3, h4⟩ =>
    ⟨List.mem_append_left _ h1, h2, fun a ha => ⟨(h3 a ha).1, List.mem_append_left _ (h3 a ha).2⟩, h4⟩
  have event : ∀ t, rEvent s r = .ok t → ∀ id q, t id = some q → rEarned (recs ++ [r]) id q := by
    intro t h id q hq
    simp only [rEvent] at h
    cases hr : s (rId r) with
    | none => simp [hr] at h
    | some p =>
      cases ho : rOn p r with
      | error e => simp [hr, ho] at h
      | ok p' =>
        simp only [hr, ho, Except.ok.injEq] at h
        subst h
        simp only [rPut] at hq
        split at hq
        · next hid => cases Option.some.inj hq; rw [hid]; exact rOn_earned recs p _ r ho (hs _ p hr)
        · exact wider id q (hs id q hq)
  cases r with
  | ask i who needs =>
    intro id q hq
    simp only [rStep] at h
    cases hi : s i with
    | some p => simp [hi] at h
    | none =>
      simp only [hi, Except.ok.injEq] at h
      subst h
      simp only [rPut] at hq
      split at hq
      · next hid =>
        cases Option.some.inj hq
        subst hid
        refine ⟨by simp, List.nodup_nil, fun a ha => absurd ha List.not_mem_nil, fun hw _ => ?_⟩
        by_cases h0 : needs = 0
        · simp [h0]
        · simp [h0] at hw
      · exact wider id q (hs id q hq)
  | _ => exact event t h

/-- Whatever a history holds, and however many requests are mixed in it: a request it shows as
allowed, started, done or failed was approved, in this history, by as many different people as its
rule asks for, none of them the asker. -/
theorem keeper_nothing_in_a_history_runs_unapproved (recs : List RRec) (S : RState) (h : rReplay rEmpty recs = .ok S) :
    ∀ id q, S id = some q → rEarned recs id q := by
  have key : ∀ (recs done_ : List RRec) (s : RState), (∀ id q, s id = some q → rEarned done_ id q) →
      rReplay s recs = .ok S → ∀ id q, S id = some q → rEarned (done_ ++ recs) id q := by
    intro recs
    induction recs with
    | nil => intro d s hs h; cases h; simpa using hs
    | cons r rest ih =>
      intro d s hs h
      simp only [rReplay] at h
      cases ht : rStep s r with
      | error e => simp [ht] at h
      | ok t =>
        simp only [ht] at h
        have := ih (d ++ [r]) t (rStep_earned d s t r ht hs) h
        simpa using this
  simpa using key recs [] rEmpty (by intro id q hq; cases hq) h

/-- The promise to whoever keeps one stamp of a log in several files. `kept` is the log as it was
when the stamp was kept, and `shown` is what is presented later: it checks out and ends at that
stamp. Then it is the same log, file for file, it is one history the gate accepts, and every
request that history shows as allowed, started, done or failed was approved in it. (Restated 26 Dec
2026: for either form of the carry record; `hm` and `hu` are those of
`keeper_roll_files_check_iff_the_history_is_true`.) -/
theorem keeper_roll_a_log_shown_for_a_kept_stamp (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all all' : Nat → Bool) (init : F)
    (kept shown : List (RFile H F)) (hinj : ∀ f ∈ shown, ∀ f' ∈ kept, headOf f = headOf f' → f = f')
    (hm : ∀ n, all (n + 1) = true → all n = true) (hu : ∀ n, all n = false → ((rWhole kept).filterMap rAsks).Nodup)
    (hk : rChecks headOf step all init kept) (hs : rChecks headOf step all' init shown)
    (hlast : shown.getLast?.map headOf = kept.getLast?.map headOf) :
    shown = kept ∧ ∃ T, rReplay rEmpty (rWhole kept) = .ok T ∧ ∀ id q, T id = some q → rEarned (rWhole kept) id q := by
  refine ⟨keeper_roll_the_newest_stamp_pins_every_file headOf step all' all init shown kept hinj hs hk hlast, ?_⟩
  obtain ⟨T, hT⟩ := keeper_roll_checked_files_are_one_accepted_history headOf step all init kept hm hu hk
  exact ⟨T, hT, keeper_nothing_in_a_history_runs_unapproved _ T hT⟩

/-! The keeper that rolls, call by call. -/

/-- What a call is told: nothing when its record was written, or the reason it was refused. -/
def rAnswer (s : RState) (r : RRec) : Option RNo :=
  match rStep s r with
  | .ok _ => none
  | .error e => some e

/-- A keeper with one file: a call that is refused writes nothing. -/
def rCall (s : RState) (r : RRec) : RState :=
  match rStep s r with
  | .ok t => t
  | .error _ => s

/-- The answers a keeper with one file gives to a run of calls. -/
def rCalls : RState → List RRec → List (Option RNo)
  | _, [] => []
  | s, r :: rs => rAnswer s r :: rCalls (rCall s r) rs

/-- A keeper that rolls: how many records its newest file holds, the state its gate reads from that
file, and the states its carry records hold, that of the newest file first, one for each older file. -/
structure RKeeper where
  count : Nat
  state : RState
  carries : List (Bool × RState)

/-- What the newest file started from: its own carry record, or nothing in the first file. -/
def rBegan (k : RKeeper) : RState := (k.carries.head?.map (·.2)).getD rEmpty

/-- The newest file as it would be after a roll-over: the carry record alone, of the third form
whatever the form of those before it. A limit of 0 means the log never rolls. -/
def rRolled (limit : Nat) (k : RKeeper) : RKeeper :=
  if 0 < limit ∧ limit ≤ k.count then ⟨1, rKeep false (rBegan k) k.state, (false, rKeep false (rBegan k) k.state) :: k.carries⟩ else k

/-- What a call on a keeper that rolls is told: judged by what the keeper sees after a roll-over. -/
def rTold (limit : Nat) (k : RKeeper) (r : RRec) : Option RNo := rAnswer (rSees (rRolled limit k).state (rRolled limit k).carries) r

/-- One call on a keeper that rolls. When the newest file is full the record is tried on what the
carry holds; only a record that is accepted is written, the carry with it. A call that is refused
leaves the files as they were: nothing rolls without a record. (That the gate, which reads the newest
file alone, takes every record the keeper lets through is proved below.) -/
def rWrite (limit : Nat) (k : RKeeper) (r : RRec) : RKeeper :=
  match rTold limit k r, rStep (rRolled limit k).state r with
  | none, .ok t => { rRolled limit k with count := (rRolled limit k).count + 1, state := t }
  | _, _ => k

/-- The answers a keeper that rolls gives to a run of calls. -/
def rWrites (limit : Nat) : RKeeper → List RRec → List (Option RNo)
  | _, [] => []
  | k, r :: rs => rTold limit k r :: rWrites limit (rWrite limit k r) rs

/-- What holds of every keeper that opened a log that checks out: a request that was finished when the
newest file began is known there as it ended, and one that only an older carry record names is finished. -/
def RWell (k : RKeeper) : Prop :=
  (∀ j q, rBegan k j = some q → rFinal q.status = true → k.state j = some q) ∧
    (∀ j q, k.state j = none → rBack k.carries j = some q → rFinal q.status = true)

theorem rStep_known (s t : RState) (r : RRec) (h : rStep s r = .ok t) (j : Nat) (hj : t j = none) : s j = none := by
  have := rStep_asked s t r j h
  cases hs : s j with
  | none => rfl
  | some q => rw [hj, hs] at this; simp at this

theorem rRolled_well (limit : Nat) (k : RKeeper) (h : RWell k) :
    RWell (rRolled limit k) ∧ rForget (rSees (rRolled limit k).state (rRolled limit k).carries) = rForget (rSees k.state k.carries) := by
  obtain ⟨w1, w2⟩ := h
  unfold rRolled
  by_cases hl : 0 < limit ∧ limit ≤ k.count
  · simp only [hl, and_self, ↓reduceIte]
    have began : ∀ j q, rBegan k j = some q → rBack k.carries j = some q := by
      intro j q hq
      unfold rBegan at hq
      cases hc : k.carries with
      | nil => rw [hc] at hq; simp [rEmpty] at hq
      | cons c older => rw [hc] at hq; simp at hq; simp [rBack, hq]
    refine ⟨⟨fun j q hq _ => by simpa [rBegan] using hq, fun j q hn hq => ?_⟩, ?_⟩
    · have hn : rKeep false (rBegan k) k.state j = none := hn
      simp only [rBack, hn, Bool.false_eq_true, ↓reduceIte] at hq
      by_cases ho : rOver (rBegan k) j = true
      · obtain ⟨q', hq', hf⟩ := rOver_some _ j ho
        rw [began j q' hq'] at hq
        cases hq
        exact hf
      · have : k.state j = none := by simpa [rKeep, ho, rForget] using hn
        exact w2 j q this hq
    · funext j
      by_cases ho : rOver (rBegan k) j = true
      · obtain ⟨q', hq', hf⟩ := rOver_some _ j ho
        simp [rForget, rSees, rKeep, ho, rBack, began j q' hq', w1 j q' hq' hf]
      · cases hs : k.state j with
        | none => simp [rForget, rSees, rKeep, ho, rBack, hs]
        | some q => simp [rForget, rSees, rKeep, ho, hs, rForgetReq_idem]
  · simp only [hl, ↓reduceIte]
    exact ⟨⟨w1, w2⟩, trivial⟩

/-- The gate takes every record the keeper lets through, and the keeper then sees what it would see of
the history with that record. -/
theorem rStep_sees (k : RKeeper) (h : RWell k) (r : RRec) (T : RState) (hT : rStep (rSees k.state k.carries) r = .ok T) :
    ∃ t, rStep k.state r = .ok t ∧ rSees t k.carries = T ∧ RWell { k with count := k.count + 1, state := t } := by
  obtain ⟨w1, w2⟩ := h
  let D : Nat → Bool := fun j => (k.state j).isNone && (rBack k.carries j).isSome
  have hD : ∀ j, D j = true → rOver (rSees k.state k.carries) j = true := by
    intro j hj
    simp only [D, Bool.and_eq_true, Option.isNone_iff_eq_none, Option.isSome_iff_exists] at hj
    obtain ⟨hn, q, hq⟩ := hj
    simp [rOver, rSees, hn, hq, w2 j q hn hq]
  have hide : rHide D (rSees k.state k.carries) = k.state := by
    funext j
    cases hs : k.state j with
    | some q => simp [rHide, D, rSees, hs]
    | none =>
      cases hb : rBack k.carries j with
      | none => simp [rHide, D, rSees, hs, hb]
      | some q => simp [rHide, D, hs, hb]
  have fresh : ∀ id, rAsks r = some id → D id = false := by
    intro id hid
    cases hd : D id with
    | false => rfl
    | true =>
      obtain ⟨q, hq, _⟩ := rOver_some _ id (hD id hd)
      cases r with
      | ask i w n =>
        simp only [rAsks, Option.some.injEq] at hid
        subst hid
        simp [rStep, hq] at hT
      | _ => cases hid
  have h1 := rStep_hide D _ r hD fresh
  rw [hT, hide] at h1
  refine ⟨_, h1, ?_, ?_, ?_⟩
  · funext j
    cases hd : D j with
    | true =>
      obtain ⟨q, hq, hf⟩ := rOver_some _ j (hD j hd)
      have hn : k.state j = none := by simp only [D, Bool.and_eq_true, Option.isNone_iff_eq_none] at hd; exact hd.1
      rw [rStep_final _ T r j q hq hf hT]
      simpa [rSees, rHide, hd, hn] using hq
    | false =>
      cases ht : T j with
      | some q => simp [rSees, rHide, hd, ht]
      | none =>
        have := rStep_known _ T r hT j ht
        cases hs : k.state j with
        | some q => simp [rSees, hs] at this
        | none => simp [rSees, hs] at this; simp [rSees, rHide, hd, ht, this]
  · intro j q hq hf
    exact rStep_final k.state _ r j q (w1 j q hq hf) hf h1
  · intro j q hn hq
    exact w2 j q (rStep_known k.state _ r h1 j hn) hq

/-- A call that is not refused is written: its record is one more in the newest file. -/
theorem keeper_roll_accepted_call_is_written (limit : Nat) (k : RKeeper) (hk : RWell k) (r : RRec) (h : rTold limit k r = none) :
    (rWrite limit k r).count = (rRolled limit k).count + 1 := by
  obtain ⟨hw, _⟩ := rRolled_well limit k hk
  have h' := h
  simp only [rTold, rAnswer] at h'
  cases hs : rStep (rSees (rRolled limit k).state (rRolled limit k).carries) r with
  | error e => rw [hs] at h'; cases h'
  | ok T =>
    obtain ⟨t, ht, _, _⟩ := rStep_sees _ hw r T hs
    simp [rWrite, h, ht]

theorem rAnswer_alike (s t : RState) (h : rForget s = rForget t) (r : RRec) : rAnswer s r = rAnswer t r := by
  have h1 := rStep_alike s t h r
  simp only [rAnswer]
  cases hs : rStep s r <;> cases ht : rStep t r <;> rw [hs, ht] at h1 <;> simp [rSeen] at h1 ⊢
  exact h1

theorem rWrite_alike (limit : Nat) (k : RKeeper) (S : RState) (hk : RWell k) (h : rForget (rSees k.state k.carries) = rForget S) (r : RRec) :
    RWell (rWrite limit k r) ∧ rForget (rSees (rWrite limit k r).state (rWrite limit k r).carries) = rForget (rCall S r) := by
  obtain ⟨hw, hs⟩ := rRolled_well limit k hk
  have h1 := rStep_alike _ _ (hs.trans h) r
  simp only [rWrite, rTold, rAnswer, rCall]
  cases ha : rStep (rSees (rRolled limit k).state (rRolled limit k).carries) r with
  | error e =>
    cases hb : rStep S r with
    | error e' => exact ⟨hk, h⟩
    | ok T' => rw [ha, hb] at h1; simp [rSeen] at h1
  | ok T =>
    cases hb : rStep S r with
    | error e' => rw [ha, hb] at h1; simp [rSeen] at h1
    | ok T' =>
      rw [ha, hb] at h1
      simp only [rSeen, Except.ok.injEq] at h1
      obtain ⟨t, ht, hsee, hwell⟩ := rStep_sees _ hw r T ha
      simp only [ht]
      exact ⟨hwell, by rw [← h1, ← hsee]⟩

/-- (iv) Rolling changes no answer. Whatever the limit, and wherever the files happen to roll,
a keeper that rolls answers every call of a run as a keeper that holds the whole history in one
file: written, or refused with the same reason. `h`: at the start the keeper sees what `S` holds.
(Restated 26 Dec 2026 for the third form of the carry record: the keeper now walks back.) -/
theorem keeper_roll_changes_no_answer (limit : Nat) (rs : List RRec) : ∀ (k : RKeeper) (S : RState), RWell k →
    rForget (rSees k.state k.carries) = rForget S → rWrites limit k rs = rCalls S rs := by
  induction rs with
  | nil => intros; rfl
  | cons r rs ih =>
    intro k S hk h
    obtain ⟨_, hs⟩ := rRolled_well limit k hk
    obtain ⟨hw, hn⟩ := rWrite_alike limit k S hk h r
    simp only [rWrites, rCalls, rTold]
    rw [rAnswer_alike _ S (hs.trans h) r, ih _ _ hw hn]

/-- A new keeper, with no file yet. -/
theorem keeper_roll_changes_no_answer_from_the_start (limit : Nat) (rs : List RRec) :
    rWrites limit ⟨0, rEmpty, []⟩ rs = rCalls rEmpty rs :=
  keeper_roll_changes_no_answer limit rs _ _ ⟨fun _ _ h => by simp [rBegan, rEmpty] at h, fun _ _ _ h => by simp [rBack] at h⟩ rfl

theorem rOpened (headOf : RFile H F → H) (step : F → Nat → List RRec → F) (all : Nat → Bool) (init : F) (older : List (RFile H F))
    (newest : RFile H F) (hm : ∀ n, all (n + 1) = true → all n = true)
    (hu : ∀ n, all n = false → ((rWhole (older ++ [newest])).filterMap rAsks).Nodup)
    (h : rChecks headOf step all init (older ++ [newest])) :
    ∃ m t S' T seen, rReplay (rStart newest) newest.recs = .ok t ∧ rReplay rEmpty (rWhole (older ++ [newest])) = .ok T ∧
      RBoth all m (rCarries all 1 [] (older ++ [newest]).tail) seen (rStart newest) t S' T := by
  cases older with
  | nil =>
    obtain ⟨hc, s, hs, _⟩ := h
    have hst : rStart newest = rEmpty := by simp [rStart, hc]
    exact ⟨1, s, rEmpty, s, _, by rw [hst]; exact hs, by simpa [rWhole] using hs, by rw [hst]; exact RBoth.first all 1 newest.recs s hs⟩
  | cons f rest =>
    obtain ⟨hc, s, hs, hrest⟩ := h
    have hw : rWhole (f :: rest ++ [newest]) = f.recs ++ rWhole (rest ++ [newest]) := by simp [rWhole]
    obtain ⟨m, t, S', T, seen', h1, h2, h3⟩ := rChecksFrom_opened headOf step all hm newest rest f 1 rEmpty s rEmpty s _ [] _
      (RBoth.first all 1 f.recs s hs) (fun n hn => by have := hu n hn; rwa [hw, List.filterMap_append] at this) hrest
    refine ⟨m, t, S', T, seen', h1, ?_, h3⟩
    rw [hw, rReplay_append, hs]
    exact h2

/-- What a keeper sees of a log that checks out, reading the newest file from its own carry record and
walking back through the carry records of the others, is the state of the whole history replayed from
nothing, as far as any call can read it. This holds for logs whose carry records are of the second form,
of the third, or first of the one and then of the other. `hm` and `hu` are those of
`keeper_roll_files_check_iff_the_history_is_true`. -/
theorem keeper_roll_walk_back_sees_the_whole_history (headOf : RFile H F → H) (step : F → Nat → List RRec → F)
    (all : Nat → Bool) (init : F) (older : List (RFile H F)) (newest : RFile H F) (hm : ∀ n, all (n + 1) = true → all n = true)
    (hu : ∀ n, all n = false → ((rWhole (older ++ [newest])).filterMap rAsks).Nodup)
    (h : rChecks headOf step all init (older ++ [newest])) :
    ∃ t T, rReplay (rStart newest) newest.recs = .ok t ∧ rReplay rEmpty (rWhole (older ++ [newest])) = .ok T ∧
      rForget (rSees t (rCarries all 1 [] (older ++ [newest]).tail)) = rForget T := by
  obtain ⟨_, t, _, T, _, h1, h2, h3⟩ := rOpened headOf step all init older newest hm hu h
  exact ⟨t, T, h1, h2, h3.sees⟩

/-- So a keeper that opens a log that checks out and goes on, rolling at any limit, answers every call
from then on as one that holds the whole history in one file. -/
theorem keeper_roll_an_opened_log_answers_as_the_whole_history (headOf : RFile H F → H) (step : F → Nat → List RRec → F)
    (all : Nat → Bool) (init : F) (older : List (RFile H F)) (newest : RFile H F) (hm : ∀ n, all (n + 1) = true → all n = true)
    (hu : ∀ n, all n = false → ((rWhole (older ++ [newest])).filterMap rAsks).Nodup)
    (h : rChecks headOf step all init (older ++ [newest])) :
    ∃ t T, rReplay (rStart newest) newest.recs = .ok t ∧ rReplay rEmpty (rWhole (older ++ [newest])) = .ok T ∧
      ∀ limit count rs, rWrites limit ⟨count, t, rCarries all 1 [] (older ++ [newest]).tail⟩ rs = rCalls T rs := by
  obtain ⟨_, t, _, T, _, h1, h2, h3⟩ := rOpened headOf step all init older newest hm hu h
  refine ⟨t, T, h1, h2, fun limit count rs => keeper_roll_changes_no_answer limit rs _ T ⟨?_, ?_⟩ h3.sees⟩
  · intro j q hq hf
    have : rBegan ⟨count, t, rCarries all 1 [] (older ++ [newest]).tail⟩ = rStart newest := h3.began
    rw [this] at hq
    exact h3.held j q hq hf
  · exact fun j q hn hq => h3.past j q hn hq

/-- A call that is refused rolls nothing and writes nothing. -/
theorem keeper_roll_refused_call_changes_no_file (limit : Nat) (k : RKeeper) (r : RRec) (e : RNo)
    (h : rTold limit k r = some e) : rWrite limit k r = k := by
  simp [rWrite, h]

/-- With a limit of at least 2, a file that is within the limit stays within it. -/
theorem keeper_roll_file_stays_within_the_limit (limit : Nat) (hl : 2 ≤ limit) (k : RKeeper) (r : RRec)
    (h : k.count ≤ limit) : (rWrite limit k r).count ≤ limit := by
  have hc : (rRolled limit k).count + 1 ≤ limit := by
    simp only [rRolled]
    by_cases hc : 0 < limit ∧ limit ≤ k.count
    · simp [hc]; omega
    · simp only [hc, ↓reduceIte]; omega
  simp only [rWrite]
  split
  · exact hc
  · exact h

/-- The finished requests are needed for the answers: a keeper that did not know one that finished
would change what a later call is told (from "not allowed" to "no such request"). Until 26 Dec 2026
every carry record named them all; since then a keeper finds the older ones by walking back. -/
theorem keeper_roll_needs_the_finished_keys :
    ∃ (s : RState) (r : RRec), rAnswer s r = some .notAllowed ∧ rAnswer rEmpty r = some .unknown :=
  ⟨rPut rEmpty 0 ⟨0, 0, .done, []⟩, .start 0 0, by decide, by decide⟩

end keeper

/-! ## task-engine: a workflow of steps that depend on each other, run in waves

A workflow is a list of steps numbered from 0; each names the steps it depends on and fails a given
number of times before it succeeds; each may be tried `retries + 1` times. It runs in waves: every
step not yet run whose dependencies have all completed runs, in order; once a step has failed no
other step starts, and the workflow fails. A workflow is accepted when, with no failures,
the waves run every step: so a dependency on a step that does not exist is refused, and so is a
cycle (proved here for two steps that depend on each other).
Human steps, pausing and cancelling are outside the model.
-/

section taskengine

structure TEStep where
  deps : List Nat
  fails : Nat

instance : Inhabited TEStep := ⟨⟨[], 0⟩⟩

inductive TESt where
  | pending | done | failed
  deriving DecidableEq, Repr

inductive TEMark where
  | start (i : Nat)
  | try_ (i : Nat)
  | done (i : Nat)
  | fail (i : Nat)
  deriving DecidableEq, Repr

inductive TEResult where
  | ok | failed | blocked
  deriving DecidableEq, Repr

abbrev TEState := Nat → TESt

def tSet (st : TEState) (i : Nat) (x : TESt) : TEState := fun k => if k = i then x else st k

/-- A step is ready when it has not run and every step it depends on has completed. -/
def tReady (st : TEState) (s : TEStep) (i : Nat) : Bool :=
  st i == .pending && s.deps.all (fun d => st d == .done)

def tWaveIdx (steps : List TEStep) (st : TEState) : List Nat :=
  (List.range steps.length).filter (fun i => tReady st steps[i]! i)

/-- One step: tried until it succeeds or the tries run out. -/
def tRunStep (r : Nat) (s : TEStep) (i : Nat) : List TEMark × TESt :=
  if s.fails ≤ r then (.start i :: List.replicate (s.fails + 1) (.try_ i) ++ [.done i], .done)
  else (.start i :: List.replicate (r + 1) (.try_ i) ++ [.fail i], .failed)

/-- Run the ready steps in order; once one has failed (`stop`), the rest do not start. -/
def tWaveGo (r : Nat) (steps : List TEStep) : List Nat → Bool → List TEMark × TEState → List TEMark × TEState
  | [], _, acc => acc
  | _ :: _, true, acc => acc
  | i :: is, false, (ms, st) =>
    let x := tRunStep r steps[i]! i
    tWaveGo r steps is (x.2 == .failed) (ms ++ x.1, tSet st i x.2)

def tWave (r : Nat) (steps : List TEStep) (st : TEState) : List TEMark × TEState :=
  tWaveGo r steps (tWaveIdx steps st) false ([], st)

def tAllDone (n : Nat) (st : TEState) : Bool := (List.range n).all (fun i => st i == .done)

def tAnyFailed (n : Nat) (st : TEState) : Bool := (List.range n).any (fun i => st i == .failed)

def tRun (r : Nat) (steps : List TEStep) : Nat → TEState → List TEMark × TEResult × TEState
  | 0, st => ([], if tAllDone steps.length st then .ok else .blocked, st)
  | fuel + 1, st =>
    if tWaveIdx steps st = [] then ([], if tAllDone steps.length st then .ok else .blocked, st)
    else
      let w := tWave r steps st
      if tAnyFailed steps.length w.2 then (w.1, .failed, w.2)
      else
        let rest := tRun r steps fuel w.2
        (w.1 ++ rest.1, rest.2.1, rest.2.2)

def tStart : TEState := fun _ => .pending

def tRunAll (r : Nat) (steps : List TEStep) : List TEMark × TEResult × TEState :=
  tRun r steps steps.length tStart

/-- Accepted: with no failures, the waves run every step. -/
def tAccepted (steps : List TEStep) : Bool :=
  (tRun 0 (steps.map fun s => { s with fails := 0 }) steps.length tStart).2.1 == .ok

/-- A step that starts has not run before, and every dependency has completed. -/
theorem task_ready_has_its_dependencies (steps : List TEStep) (st : TEState) (i : Nat)
    (h : i ∈ tWaveIdx steps st) : st i = .pending ∧ ∀ d ∈ steps[i]!.deps, st d = .done := by
  simp only [tWaveIdx, tReady, List.mem_filter, List.mem_range, Bool.and_eq_true, beq_iff_eq,
    List.all_eq_true] at h
  exact ⟨h.2.1, h.2.2⟩

/-- A step is tried until it succeeds, at most `retries + 1` times: it completes when it fails no
more than `retries` times, and fails otherwise. -/
theorem task_retries (r : Nat) (s : TEStep) (i : Nat) :
    (s.fails ≤ r → tRunStep r s i = (.start i :: List.replicate (s.fails + 1) (.try_ i) ++ [.done i], .done)) ∧
    (r < s.fails → tRunStep r s i = (.start i :: List.replicate (r + 1) (.try_ i) ++ [.fail i], .failed)) := by
  refine ⟨fun h => by simp [tRunStep, h], fun h => ?_⟩
  have : ¬ s.fails ≤ r := by omega
  simp [tRunStep, this]

/-- A wave only changes the steps it runs. -/
theorem tWaveGo_other (r : Nat) (steps : List TEStep) : ∀ (is : List Nat) (b : Bool) (ms : List TEMark) (st : TEState) (k : Nat),
    k ∉ is → (tWaveGo r steps is b (ms, st)).2 k = st k
  | [], _, _, _, _, _ => rfl
  | _ :: _, true, _, _, _, _ => rfl
  | i :: is, false, ms, st, k, hk => by
    simp only [List.mem_cons, not_or] at hk
    simp only [tWaveGo]
    rw [tWaveGo_other r steps is _ _ _ k hk.2]
    simp [tSet, hk.1]

/-- Once a step has failed, the steps after it in its wave do not start: no mark is added. -/
theorem task_nothing_starts_after_a_failure (r : Nat) (steps : List TEStep) (is : List Nat) (acc : List TEMark × TEState) :
    tWaveGo r steps is true acc = acc := by
  cases is <;> rfl

/-- When the waves fail, nothing more starts: the run ends with that wave. -/
theorem task_failure_stops (r : Nat) (steps : List TEStep) (fuel : Nat) (st : TEState)
    (hr : tWaveIdx steps st ≠ []) (hf : tAnyFailed steps.length (tWave r steps st).2 = true) :
    tRun r steps (fuel + 1) st = ((tWave r steps st).1, .failed, (tWave r steps st).2) := by
  simp [tRun, hr, hf]

/-- What every wave keeps true stays true through a whole run. -/
theorem tRun_inv (r : Nat) (steps : List TEStep) (Q : TEState → Prop)
    (hQ : ∀ st, Q st → Q (tWave r steps st).2) : ∀ (fuel : Nat) (st : TEState), Q st → Q (tRun r steps fuel st).2.2
  | 0, st, h => by simpa [tRun] using h
  | fuel + 1, st, h => by
    simp only [tRun]
    split
    · simpa using h
    · split
      · simpa using hQ st h
      · exact tRun_inv r steps Q hQ fuel _ (hQ st h)

theorem tAllDone_of (n : Nat) (st : TEState) (h : tAllDone n st = true) : ∀ i < n, st i = .done := by
  intro i hi; simp [tAllDone] at h; exact h i hi

theorem tRun_ok_all_done (r : Nat) (steps : List TEStep) :
    ∀ (fuel : Nat) (st : TEState), (tRun r steps fuel st).2.1 = .ok → tAllDone steps.length (tRun r steps fuel st).2.2 = true
  | 0, st, h => by
    simp only [tRun] at h ⊢; split at h <;> simp_all
  | fuel + 1, st, h => by
    simp only [tRun] at h ⊢
    split
    · rename_i e; simp only [e] at h; split at h <;> simp_all
    · rename_i e
      simp only [e] at h
      split
      · rename_i f; simp [f] at h
      · rename_i f; simp only [f] at h; exact tRun_ok_all_done r steps fuel _ h

/-- A workflow that succeeds ran every one of its steps to completion. -/
theorem task_ok_means_every_step_done (r : Nat) (steps : List TEStep) (h : (tRunAll r steps).2.1 = .ok) :
    ∀ i < steps.length, (tRunAll r steps).2.2 i = .done :=
  tAllDone_of _ _ (tRun_ok_all_done r steps _ _ h)

/-- Two steps that each wait for the other never run: from a state where both are pending, no wave
starts either. -/
theorem tWave_keeps_both (r : Nat) (steps : List TEStep) (i j : Nat)
    (hi : ∀ st : TEState, st j = .pending → i ∉ tWaveIdx steps st)
    (hj : ∀ st : TEState, st i = .pending → j ∉ tWaveIdx steps st) (st : TEState)
    (h : st i = .pending ∧ st j = .pending) :
    (tWave r steps st).2 i = .pending ∧ (tWave r steps st).2 j = .pending := by
  unfold tWave
  rw [tWaveGo_other _ _ _ _ _ _ _ (hi st h.2), tWaveGo_other _ _ _ _ _ _ _ (hj st h.1)]
  exact h

theorem not_ready_of_dep (steps : List TEStep) (i d : Nat) (hi : i < steps.length) (hd : d ∈ steps[i].deps)
    (st : TEState) (h : st d = .pending) : i ∉ tWaveIdx steps st := by
  intro hm
  have := (task_ready_has_its_dependencies steps st i hm).2 d (by simpa [hi] using hd)
  rw [h] at this; cases this

theorem tAccepted_false (steps : List TEStep) (i : Nat) (hi : i < steps.length)
    (h : (tRun 0 (steps.map fun s => { s with fails := 0 }) steps.length tStart).2.2 i = .pending) :
    tAccepted steps = false := by
  unfold tAccepted
  cases hr : (tRun 0 (steps.map fun s => { s with fails := 0 }) steps.length tStart).2.1 with
  | ok =>
    have := tAllDone_of _ _ (tRun_ok_all_done 0 _ _ _ hr) i (by simpa using hi)
    rw [h] at this; cases this
  | failed => rfl
  | blocked => rfl

/-- A step that depends on a step that does not exist never runs, so the workflow is refused. -/
theorem task_unknown_dependency_refused (steps : List TEStep) (i d : Nat) (hi : i < steps.length)
    (hd : d ∈ steps[i].deps) (hn : steps.length ≤ d) : tAccepted steps = false := by
  let zs := steps.map fun s => { s with fails := 0 }
  have hlen : zs.length = steps.length := by simp [zs]
  have hzi : i < zs.length := by omega
  have hzd : d ∈ zs[i].deps := by simpa [zs] using hd
  have hdn : ∀ st : TEState, d ∉ tWaveIdx zs st := by
    intro st hm; simp [tWaveIdx, hlen] at hm; omega
  have keep := tRun_inv 0 zs (fun st => st d = .pending ∧ st i = .pending) (by
    intro st ⟨h1, h2⟩
    unfold tWave
    rw [tWaveGo_other _ _ _ _ _ _ _ (hdn st), tWaveGo_other _ _ _ _ _ _ _ (not_ready_of_dep zs i d hzi hzd st h1)]
    exact ⟨h1, h2⟩) zs.length tStart ⟨rfl, rfl⟩
  exact tAccepted_false steps i hi (by simpa [hlen] using keep.2)

/-- Two steps that depend on each other never run, so the workflow is refused. -/
theorem task_cycle_refused (steps : List TEStep) (i j : Nat) (hi : i < steps.length) (hj : j < steps.length)
    (hij : j ∈ steps[i].deps) (hji : i ∈ steps[j].deps) : tAccepted steps = false := by
  let zs := steps.map fun s => { s with fails := 0 }
  have hlen : zs.length = steps.length := by simp [zs]
  have keep := tRun_inv 0 zs (fun st => st i = .pending ∧ st j = .pending) (by
    intro st h
    exact tWave_keeps_both 0 zs i j
      (not_ready_of_dep zs i j (by omega) (by simpa [zs] using hij))
      (not_ready_of_dep zs j i (by omega) (by simpa [zs] using hji)) st h) zs.length tStart ⟨rfl, rfl⟩
  exact tAccepted_false steps i hi (by simpa [hlen] using keep.1)

end taskengine

/-! ## event-bus: topics with wildcards, fan-out in order, retries and the dead letter

A topic is the list of its parts between dots: `user.created` is `user`, `created`. A pattern part is
a literal, `*` (exactly one part) or `**` (one part or more); a part a star stands for is never
empty; any other text, even with a star in it, is literal. Subscriptions are numbered; one may be for one event only. Each published
event goes to every subscription whose pattern matches it, in the order published; a one-event
subscription takes the first that matches and is gone. A handler that fails is tried again up to
`maxRetries` times; still failing, the event goes to the dead letter. How often a handler fails on an
event is given (`fails j i`: subscription `j`, event `i`).
-/

section eventbus

inductive PSeg where
  | lit (s : String)
  | one
  | many

def tMatch : List PSeg → List String → Bool
  | [], [] => true
  | .lit s :: ps, t :: ts => s == t && tMatch ps ts
  | .one :: ps, t :: ts => t != "" && tMatch ps ts
  | .many :: ps, t :: ts => t != "" && (tMatch ps ts || tMatch (.many :: ps) ts)
  | _, _ => false

/-- A pattern without wildcards matches its own topic and nothing else. -/
theorem bus_exact_matches_only_itself (p t : List String) : tMatch (p.map .lit) t = true ↔ t = p := by
  induction p generalizing t with
  | nil => cases t <;> simp [tMatch]
  | cons s p ih =>
    cases t with
    | nil => simp [tMatch]
    | cons x xs =>
      show (s == x && tMatch (p.map .lit) xs) = true ↔ x :: xs = s :: p
      rw [Bool.and_eq_true, ih, beq_iff_eq]
      constructor
      · rintro ⟨rfl, rfl⟩; rfl
      · intro h; cases h; exact ⟨rfl, rfl⟩

/-- `a.*` matches `a.x` for any part `x` that is not empty, and nothing else: not `a`, not `a.x.y`. -/
theorem bus_star_is_one_part (a : String) (t : List String) :
    tMatch [.lit a, .one] t = true ↔ ∃ x, x ≠ "" ∧ t = [a, x] := by
  match t with
  | [] => simp [tMatch]
  | [_] => simp [tMatch]
  | [y, x] =>
    show (a == y && (x != "" && tMatch [] [])) = true ↔ _
    simp only [tMatch, Bool.and_true, Bool.and_eq_true, beq_iff_eq, bne_iff_ne, ne_eq]
    constructor
    · rintro ⟨rfl, h⟩; exact ⟨x, h, rfl⟩
    · rintro ⟨x', h, he⟩; cases he; exact ⟨rfl, h⟩
  | _ :: _ :: _ :: _ => simp [tMatch]

theorem tMatch_many_nil : ∀ ts : List String, tMatch [.many] ts = true ↔ ts ≠ [] ∧ ∀ x ∈ ts, x ≠ ""
  | [] => by simp [tMatch]
  | [x] => by
    show (x != "" && (tMatch [] [] || tMatch [.many] [])) = true ↔ _
    simp [tMatch]
  | t :: u :: us => by
    rw [show tMatch [.many] (t :: u :: us) = (t != "" && (tMatch [] (u :: us) || tMatch [.many] (u :: us))) from rfl,
      Bool.and_eq_true, Bool.or_eq_true, tMatch_many_nil (u :: us)]
    simp [tMatch]

/-- `a.**` matches `a` followed by one part or more, none empty, and nothing else. -/
theorem bus_double_star_is_one_part_or_more (a : String) (t : List String) :
    tMatch [.lit a, .many] t = true ↔ ∃ rest, rest ≠ [] ∧ (∀ x ∈ rest, x ≠ "") ∧ t = a :: rest := by
  cases t with
  | nil => simp [tMatch]
  | cons x xs =>
    simp only [tMatch, Bool.and_eq_true, beq_iff_eq, tMatch_many_nil]
    constructor
    · rintro ⟨rfl, h1, h2⟩; exact ⟨xs, h1, h2, rfl⟩
    · rintro ⟨rest, h1, h2, he⟩; cases he; exact ⟨rfl, h1, h2⟩

structure BSub where
  pat : List PSeg
  once : Bool

/-- One handler on one event: delivered or dead-lettered, and the tries. -/
def bTry (r k : Nat) : Bool × Nat := if k ≤ r then (true, k + 1) else (false, r + 1)

/-- A handler that fails `k` times is delivered after `k + 1` tries when `k ≤ maxRetries`; else the
event goes to the dead letter after `maxRetries + 1` tries. -/
theorem bus_retry_then_dead_letter (r k : Nat) :
    (k ≤ r → bTry r k = (true, k + 1)) ∧ (r < k → bTry r k = (false, r + 1)) := by
  refine ⟨fun h => by simp [bTry, h], fun h => ?_⟩
  have : ¬ k ≤ r := by omega
  simp [bTry, this]

/-- A delivery: subscription, event, delivered (else dead letter), tries. -/
abbrev BRec := Nat × Nat × Bool × Nat

/-- One event `i` with topic `t` through the subscriptions numbered from `j`. -/
def bEvent (r : Nat) (fails : Nat → Nat → Nat) (i : Nat) (t : List String) :
    Nat → List BSub → (Nat → Bool) → List BRec × (Nat → Bool)
  | _, [], act => ([], act)
  | j, s :: ss, act =>
    let hit := act j && tMatch s.pat t
    let act' : Nat → Bool := fun k => if k = j && hit && s.once then false else act k
    let rest := bEvent r fails i t (j + 1) ss act'
    ((if hit then [(j, i, (bTry r (fails j i)).1, (bTry r (fails j i)).2)] else []) ++ rest.1, rest.2)

def bRun (r : Nat) (fails : Nat → Nat → Nat) (subs : List BSub) : Nat → List (List String) → (Nat → Bool) → List BRec
  | _, [], _ => []
  | i, t :: ts, act =>
    let e := bEvent r fails i t 0 subs act
    e.1 ++ bRun r fails subs (i + 1) ts e.2

/-- What subscription `s` should get: every event that matches, in order; the first only when it is
for one event. -/
def bExpect (s : BSub) : Nat → List (List String) → Bool → List Nat
  | _, [], _ => []
  | i, t :: ts, a =>
    if a && tMatch s.pat t then i :: bExpect s (i + 1) ts (!s.once) else bExpect s (i + 1) ts a

theorem bEvent_other (r : Nat) (fails : Nat → Nat → Nat) (i : Nat) (t : List String) :
    ∀ (ss : List BSub) (j1 : Nat) (act : Nat → Bool) (j : Nat), j < j1 →
      ((bEvent r fails i t j1 ss act).1.filter (·.1 = j)) = [] ∧ (bEvent r fails i t j1 ss act).2 j = act j
  | [], _, _, _, _ => by simp [bEvent]
  | u :: us, j1, act, j, hj => by
    simp only [bEvent]
    have := bEvent_other r fails i t us (j1 + 1) (fun k => if (k = j1 && (act j1 && tMatch u.pat t) && u.once) = true then false else act k) j (by omega)
    refine ⟨?_, ?_⟩
    · rw [List.filter_append, this.1]; split <;> simp <;> omega
    · rw [this.2]; have : j ≠ j1 := by omega
      simp [this]

theorem bEvent_proj (r : Nat) (fails : Nat → Nat → Nat) (i : Nat) (t : List String) :
    ∀ (ss : List BSub) (j0 : Nat) (act : Nat → Bool) (j : Nat) (s : BSub), ss[j - j0]? = some s → j0 ≤ j →
      ((bEvent r fails i t j0 ss act).1.filter (·.1 = j)).map (·.2.1) = (if act j && tMatch s.pat t then [i] else []) ∧
      (bEvent r fails i t j0 ss act).2 j = (if act j && tMatch s.pat t && s.once then false else act j)
  | [], j0, act, j, s, h, _ => by simp at h
  | s' :: ss, j0, act, j, s, h, hj => by
    simp only [bEvent]
    by_cases e : j = j0
    · subst e
      simp at h; subst h
      have o := bEvent_other r fails i t ss (j + 1) (fun k => if (k = j && (act j && tMatch s'.pat t) && s'.once) = true then false else act k) j (by omega)
      refine ⟨?_, ?_⟩
      · rw [List.filter_append, o.1]; split <;> simp_all
      · rw [o.2]; cases act j <;> cases tMatch s'.pat t <;> cases s'.once <;> simp
    · have hj' : j0 + 1 ≤ j := by omega
      have h' : ss[j - (j0 + 1)]? = some s := by
        have : j - j0 = (j - (j0 + 1)) + 1 := by omega
        rw [this] at h; simpa using h
      have ih := bEvent_proj r fails i t ss (j0 + 1) (fun k => if (k = j0 && (act j0 && tMatch s'.pat t) && s'.once) = true then false else act k) j s h' hj'
      have ne : (j0 = j) = False := by simp; omega
      refine ⟨?_, ?_⟩
      · rw [List.filter_append, List.map_append, ih.1]
        have : (if (act j0 && tMatch s'.pat t) then [((j0, i, (bTry r (fails j0 i)).1, (bTry r (fails j0 i)).2) : BRec)] else []).filter (·.1 = j) = [] := by
          split <;> simp; omega
        rw [this]; simp [e]
      · rw [ih.2]; simp [e]

/-- Fan-out in order: what a subscription receives is every published event that matches it, in
the order published (only the first, for a one-event subscription), whatever the others do. -/
theorem bus_fanout_in_order (r : Nat) (fails : Nat → Nat → Nat) (subs : List BSub) (j : Nat) (s : BSub)
    (hs : subs[j]? = some s) : ∀ (i : Nat) (ts : List (List String)) (act : Nat → Bool),
    ((bRun r fails subs i ts act).filter (·.1 = j)).map (·.2.1) = bExpect s i ts (act j)
  | _, [], _ => by simp [bRun, bExpect]
  | i, t :: ts, act => by
    simp only [bRun, List.filter_append, List.map_append]
    have p := bEvent_proj r fails i t subs 0 act j s (by simpa using hs) (by omega)
    rw [p.1, bus_fanout_in_order r fails subs j s hs (i + 1) ts _, p.2]
    simp only [bExpect]
    cases act j <;> cases tMatch s.pat t <;> cases s.once <;> simp

/-- A one-event subscription receives at most one event. -/
theorem bus_once_at_most_one (s : BSub) (h : s.once = true) : ∀ (i : Nat) (ts : List (List String)) (a : Bool),
    (bExpect s i ts a).length ≤ 1
  | _, [], _ => by simp [bExpect]
  | i, t :: ts, a => by
    simp only [bExpect]
    split
    · have none : ∀ i' ts', bExpect s i' ts' false = [] := by
        intro i' ts'
        induction ts' generalizing i' with
        | nil => simp [bExpect]
        | cons _ _ ih => simp [bExpect, ih]
      simp [h, none]
    · exact bus_once_at_most_one s h (i + 1) ts a

end eventbus

/-! ## auth-system: sessions that end for good, refusal by default, a lockout per user

Users log in at a time `t` with a right or a wrong password. A right one, when the user is not
locked out, opens a session with a new number, the user's roles and an end `t + ttl`. `max` wrong
ones in a row lock that user out until `t + lock`, and the count starts again; so does it after a
quiet period as long as the lockout. A session can be
revoked, or refreshed while it is open: that ends it and opens a new one. A session may act when it
is open (not revoked, not refreshed, `t ≤` its end) and one of its roles lists the action or `*`.
Signatures on tokens are outside the model: a token here is its session's number.
-/

section auth

structure ASess where
  user : Nat
  roles : List Nat
  ends : Nat
  open_ : Bool

structure ACfg where
  ttl : Nat
  max : Nat
  lock : Nat
  rolesOf : Nat → List Nat
  perms : Nat → List String

structure ASt where
  sess : List ASess
  fails : Nat → Nat
  lockedUntil : Nat → Nat
  lastFail : Nat → Nat

inductive AOp where
  | login (u : Nat) (good : Bool) (t : Nat)
  | revoke (id : Nat)
  | refresh (id : Nat) (t : Nat)

def aUpd (f : Nat → Nat) (u v : Nat) : Nat → Nat := fun k => if k = u then v else f k

def aKill (ss : List ASess) (id : Nat) : List ASess :=
  ss.mapIdx fun i s => if i = id then { s with open_ := false } else s

def aLive (st : ASt) (id t : Nat) : Bool :=
  match st.sess[id]? with
  | some s => s.open_ && decide (t ≤ s.ends)
  | none => false

/-- The wrong passwords still counted against a user at time `t`: none once a quiet period as long
as the lockout has passed since the last one (decided 30 Nov 2026, so that a count is not kept for
ever for a name tried once). -/
def aCount (c : ACfg) (st : ASt) (u t : Nat) : Nat :=
  if st.lastFail u + c.lock ≤ t then 0 else st.fails u

def aStep (c : ACfg) (st : ASt) : AOp → ASt
  | .login u good t =>
    if t < st.lockedUntil u then st
    else if good then
      { st with sess := st.sess ++ [⟨u, c.rolesOf u, t + c.ttl, true⟩], fails := aUpd st.fails u 0 }
    else if aCount c st u t + 1 ≥ c.max then
      { st with fails := aUpd st.fails u 0, lockedUntil := aUpd st.lockedUntil u (t + c.lock),
                lastFail := aUpd st.lastFail u t }
    else { st with fails := aUpd st.fails u (aCount c st u t + 1), lastFail := aUpd st.lastFail u t }
  | .revoke id => { st with sess := aKill st.sess id }
  | .refresh id t =>
    match st.sess[id]? with
    | some s =>
      if aLive st id t then { st with sess := aKill st.sess id ++ [⟨s.user, s.roles, t + c.ttl, true⟩] }
      else st
    | none => st

def aRun (c : ACfg) (st : ASt) : List AOp → ASt
  | [] => st
  | o :: os => aRun c (aStep c st o) os

def aPermits (c : ACfg) (roles : List Nat) (act : String) : Bool :=
  roles.any fun r => (c.perms r).contains act || (c.perms r).contains "*"

def aMay (c : ACfg) (st : ASt) (id : Nat) (act : String) (t : Nat) : Bool :=
  aLive st id t && match st.sess[id]? with
    | some s => aPermits c s.roles act
    | none => false

theorem aKill_length (ss : List ASess) (id : Nat) : (aKill ss id).length = ss.length := by
  simp [aKill]

theorem aKill_get (ss : List ASess) (id i : Nat) :
    (aKill ss id)[i]? = (ss[i]?).map fun s => if i = id then { s with open_ := false } else s := by
  simp [aKill, List.getElem?_mapIdx]

/-- A step never reopens a session: a closed one stays closed. -/
theorem aStep_keeps_closed (c : ACfg) (st : ASt) (o : AOp) (id : Nat) (s : ASess)
    (h : st.sess[id]? = some s) (hc : s.open_ = false) :
    ∃ s', (aStep c st o).sess[id]? = some s' ∧ s'.open_ = false := by
  have hid : id < st.sess.length := by
    rcases (List.getElem?_eq_some_iff.mp h) with ⟨hl, _⟩; exact hl
  cases o with
  | login u good t =>
    simp only [aStep]
    split
    · exact ⟨s, h, hc⟩
    · split
      · exact ⟨s, by simp [List.getElem?_append_left hid, h], hc⟩
      · split <;> exact ⟨s, h, hc⟩
  | revoke r =>
    simp only [aStep]
    refine ⟨if id = r then { s with open_ := false } else s, by simp [aKill_get, h], ?_⟩
    split <;> simp [hc]
  | refresh r t =>
    simp only [aStep]
    split
    · split
      · refine ⟨if id = r then { s with open_ := false } else s, ?_, ?_⟩
        · rw [List.getElem?_append_left (by simpa [aKill_length] using hid), aKill_get, h]; rfl
        · split <;> simp [hc]
      · exact ⟨s, h, hc⟩
    · exact ⟨s, h, hc⟩

/-- Revoked is for good: once a session is revoked, whatever happens afterwards, it may never act
again. -/
theorem auth_revoked_never_acts (c : ACfg) (st : ASt) (id : Nat) (hid : id < st.sess.length) (os : List AOp)
    (act : String) (t : Nat) : aMay c (aRun c (aStep c st (.revoke id)) os) id act t = false := by
  have closed : ∀ (os : List AOp) (st' : ASt) (s : ASess), st'.sess[id]? = some s → s.open_ = false →
      ∃ s', (aRun c st' os).sess[id]? = some s' ∧ s'.open_ = false := by
    intro os
    induction os with
    | nil => intro st' s h hc; exact ⟨s, h, hc⟩
    | cons o os ih =>
      intro st' s h hc
      obtain ⟨s', h', hc'⟩ := aStep_keeps_closed c st' o id s h hc
      exact ih _ s' h' hc'
  obtain ⟨s0, h0⟩ : ∃ s0, st.sess[id]? = some s0 := ⟨st.sess[id], by simp [hid]⟩
  have hr : (aStep c st (.revoke id)).sess[id]? = some { s0 with open_ := false } := by
    simp [aStep, aKill_get, h0]
  obtain ⟨s', h', hc'⟩ := closed os _ _ hr rfl
  simp [aMay, aLive, h', hc']

/-- A session past its end may not act. -/
theorem auth_expired_never_acts (c : ACfg) (st : ASt) (id : Nat) (s : ASess) (act : String) (t : Nat)
    (h : st.sess[id]? = some s) (ht : s.ends < t) : aMay c st id act t = false := by
  have : ¬ t ≤ s.ends := by omega
  simp [aMay, aLive, h, this]

/-- Refreshing ends the old session: right after it the old one is closed, and the new one has
the same user and roles and a new end. -/
theorem auth_refresh_ends_the_old (c : ACfg) (st : ASt) (id t : Nat) (s : ASess)
    (h : st.sess[id]? = some s) (hl : aLive st id t = true) :
    (aStep c st (.refresh id t)).sess[id]? = some { s with open_ := false } ∧
    (aStep c st (.refresh id t)).sess[st.sess.length]? = some ⟨s.user, s.roles, t + c.ttl, true⟩ := by
  have hid : id < st.sess.length := by
    rcases (List.getElem?_eq_some_iff.mp h) with ⟨hl', _⟩; exact hl'
  simp only [aStep, h, hl, if_true]
  refine ⟨?_, ?_⟩
  · rw [List.getElem?_append_left (by simpa [aKill_length] using hid), aKill_get, h]; simp
  · rw [List.getElem?_append_right (by simp [aKill_length])]; simp [aKill_length]

/-- Refusal by default: a role the permission table does not list may do nothing. -/
theorem auth_refuses_by_default (c : ACfg) (roles : List Nat) (act : String)
    (h : ∀ r ∈ roles, c.perms r = []) : aPermits c roles act = false := by
  simp only [aPermits, List.any_eq_false]
  intro r hr; simp [h r hr]

/-- A locked-out user cannot log in, even with the right password, until the lock ends; nothing is
opened and nothing changes. -/
theorem auth_locked_out_cannot_log_in (c : ACfg) (st : ASt) (u t : Nat) (good : Bool)
    (h : t < st.lockedUntil u) : aStep c st (.login u good t) = st := by
  simp [aStep, h]

/-- `max` wrong passwords in a row lock that user out, and only that user. -/
theorem auth_lockout_is_per_user (c : ACfg) (st : ASt) (u t : Nat)
    (hn : ¬ t < st.lockedUntil u) (hm : aCount c st u t + 1 ≥ c.max) (v : Nat) (hv : v ≠ u) :
    (aStep c st (.login u false t)).lockedUntil u = t + c.lock ∧
    (aStep c st (.login u false t)).lockedUntil v = st.lockedUntil v := by
  simp [aStep, hn, hm, aUpd, hv]

/-- After a quiet period as long as the lockout, earlier wrong passwords are forgotten: the next
wrong one counts as the first. -/
theorem auth_quiet_period_forgets (c : ACfg) (st : ASt) (u t : Nat)
    (hn : ¬ t < st.lockedUntil u) (hq : st.lastFail u + c.lock ≤ t) (hm : 1 < c.max) :
    (aStep c st (.login u false t)).fails u = 1 ∧
    (aStep c st (.login u false t)).lockedUntil u = st.lockedUntil u := by
  have h1 : ¬ (0 + 1 ≥ c.max) := by omega
  simp [aStep, hn, aCount, hq, h1, aUpd]

/-- While a name is still being tried (the last wrong password is more recent than the lockout is
long), every wrong password is counted: nothing is forgotten early. -/
theorem auth_counts_while_tried (c : ACfg) (st : ASt) (u t : Nat)
    (hn : ¬ t < st.lockedUntil u) (hq : t < st.lastFail u + c.lock) (hm : st.fails u + 1 < c.max) :
    (aStep c st (.login u false t)).fails u = st.fails u + 1 := by
  have h0 : ¬ (st.lastFail u + c.lock ≤ t) := by omega
  have h1 : ¬ (st.fails u + 1 ≥ c.max) := by omega
  simp [aStep, hn, aCount, h0, h1, aUpd]

end auth

/-! ## api-gateway: refused while stopped, a sliding window per client, auth before any answer, a cache per identity

A request comes at a time from a client, with a user or none, for a GET or not, on a path. The
gateway answers in this order: not running, 503; `/health` (path 0), its status; the client's
sliding window full (`max` requests already let through in the last `window`), 429; no user, 401
(and the request counts in the window: decided 6 Dec 2026, so that credentials cannot be tried at
any rate); a GET
with a fresh cached answer for the same method, path and user, that answer; no route, 404; else the
handler runs: a failure is a 500 with a fixed message, a success is the answer, and a GET success is
cached for `ttl`. Which paths have routes and which handlers fail is given.
-/

section gateway

structure GReq where
  t : Nat
  client : Nat
  user : Option Nat
  get : Bool
  path : Nat

structure GCfg where
  max : Nat
  window : Nat
  ttl : Nat
  routed : Nat → Bool
  fails : Nat → Bool

/-- The cache key: method, path and user. -/
abbrev GKey := Bool × Nat × Nat

structure GSt where
  running : Bool
  admitted : List (Nat × Nat)       -- (client, time) of each request let through the window
  cache : List (GKey × Nat)          -- (key, time stored)

inductive GOut where
  | unavailable | health | unauthorized | limited | cached | notFound | failed | fresh
  deriving DecidableEq, Repr

/-- How many of a client's requests were let through in the window ending at `t`. -/
def gInWindow (c : GCfg) (st : GSt) (client t : Nat) : Nat :=
  (st.admitted.filter fun p => p.1 = client && t < p.2 + c.window).length

def gFresh (c : GCfg) (st : GSt) (k : GKey) (t : Nat) : Bool :=
  st.cache.any fun e => e.1 = k && t < e.2 + c.ttl

/-- What a request let through the window gets, and whether its answer is cached. -/
def gServe (c : GCfg) (st : GSt) (r : GReq) (u : Nat) : GOut × Bool :=
  if r.get && gFresh c st (true, r.path, u) r.t then (.cached, false)
  else if !c.routed r.path then (.notFound, false)
  else if c.fails r.path then (.failed, false)
  else (.fresh, r.get)

def gStep (c : GCfg) (st : GSt) (r : GReq) : GOut × GSt :=
  if !st.running then (.unavailable, st)
  else if r.path = 0 then (.health, st)
  else if c.max ≤ gInWindow c st r.client r.t then (.limited, st)
  else match r.user with
    | none => (.unauthorized, { st with admitted := st.admitted ++ [(r.client, r.t)] })
    | some u =>
        let s := gServe c st r u
        (s.1, { st with admitted := st.admitted ++ [(r.client, r.t)],
                        cache := if s.2 then st.cache ++ [((true, r.path, u), r.t)] else st.cache })

/-- A gateway that is not running refuses every request, and nothing changes. -/
theorem gateway_stopped_refuses (c : GCfg) (st : GSt) (r : GReq) (h : st.running = false) :
    gStep c st r = (.unavailable, st) := by
  simp [gStep, h]

/-- A request with no user never reaches a cached answer or a handler: it is refused, as
unauthorized or, when its client's window is full, as limited, and the cache is as it was. -/
theorem gateway_auth_comes_first (c : GCfg) (st : GSt) (r : GReq) (hr : st.running = true)
    (hp : r.path ≠ 0) (hu : r.user = none) :
    ((gStep c st r).1 = .unauthorized ∨ (gStep c st r).1 = .limited) ∧ (gStep c st r).2.cache = st.cache := by
  by_cases hl : c.max ≤ gInWindow c st r.client r.t
  · simp [gStep, hr, hp, hl]
  · simp [gStep, hr, hp, hu, hl]

/-- Refused logins are limited too (decided 6 Dec 2026): a request with no user counts in its
client's window like any other, so once the window is full the next one is refused as limited
before any credential is looked at. Until then a client could try credentials at any rate. -/
theorem gateway_refused_logins_are_limited (c : GCfg) (st : GSt) (r : GReq) (hr : st.running = true)
    (hp : r.path ≠ 0) (hu : r.user = none) :
    (c.max ≤ gInWindow c st r.client r.t → gStep c st r = (.limited, st)) ∧
    (gInWindow c st r.client r.t < c.max →
      (gStep c st r).1 = .unauthorized ∧ (gStep c st r).2.admitted = st.admitted ++ [(r.client, r.t)]) := by
  constructor
  · intro hl; simp [gStep, hr, hp, hl]
  · intro hl
    have : ¬ c.max ≤ gInWindow c st r.client r.t := by omega
    simp [gStep, hr, hp, hu, this]

/-- The window: a request, with a user or without, is let through only while fewer than `max` of
the same client's were let through in the window, so after it there are at most `max`; a refused
one changes nothing. -/
theorem gateway_window_holds (c : GCfg) (st : GSt) (r : GReq) (hr : st.running = true)
    (hp : r.path ≠ 0) :
    ((gStep c st r).1 = .limited ∧ (gStep c st r).2 = st) ∨
      (gInWindow c st r.client r.t < c.max ∧ gInWindow c (gStep c st r).2 r.client r.t ≤ c.max) := by
  by_cases hl : c.max ≤ gInWindow c st r.client r.t
  · left; simp [gStep, hr, hp, hl]
  · right
    refine ⟨by omega, ?_⟩
    have one : ([(r.client, r.t)].filter fun p => p.1 = r.client && r.t < p.2 + c.window).length ≤ 1 := by
      simp only [List.filter_cons, List.filter_nil]; split <;> simp
    cases hu : r.user with
    | none =>
      simp only [gStep, hr, hp, hu, hl, Bool.not_true, Bool.false_eq_true, if_false]
      simp only [gInWindow, List.filter_append, List.length_append] at hl ⊢
      omega
    | some u =>
      simp only [gStep, hr, hp, hu, hl, Bool.not_true, Bool.false_eq_true, if_false]
      simp only [gInWindow, List.filter_append, List.length_append] at hl ⊢
      omega

theorem gStep_serve (c : GCfg) (st : GSt) (r : GReq) (out : GOut) (h : (gStep c st r).1 = out)
    (hn : out ≠ .unavailable) (hh : out ≠ .health) (ha : out ≠ .unauthorized) (hl : out ≠ .limited) :
    ∃ u, r.user = some u ∧ (gServe c st r u).1 = out ∧
      (gStep c st r).2.cache = if (gServe c st r u).2 then st.cache ++ [((true, r.path, u), r.t)] else st.cache := by
  cases h1 : st.running
  · simp [gStep, h1] at h; exact absurd h.symm hn
  by_cases h2 : r.path = 0
  · simp [gStep, h1, h2] at h; exact absurd h.symm hh
  by_cases h3 : c.max ≤ gInWindow c st r.client r.t
  · simp [gStep, h1, h2, h3] at h; exact absurd h.symm hl
  cases hu : r.user with
  | none => simp [gStep, h1, h2, h3, hu] at h; exact absurd h.symm ha
  | some u =>
    simp only [gStep, h1, h2, hu, h3, Bool.not_true, Bool.false_eq_true, if_false] at h ⊢
    exact ⟨u, rfl, h, rfl⟩

/-- A cached answer goes only to a GET for the same path from the same user: one stored for
another user, another path, or another method is never given. -/
theorem gateway_cache_is_per_identity (c : GCfg) (st : GSt) (r : GReq)
    (h : (gStep c st r).1 = .cached) :
    ∃ u, r.user = some u ∧ r.get = true ∧ ∃ e ∈ st.cache, e.1 = (true, r.path, u) ∧ r.t < e.2 + c.ttl := by
  obtain ⟨u, hu, hs, _⟩ := gStep_serve c st r .cached h (by decide) (by decide) (by decide) (by decide)
  refine ⟨u, hu, ?_⟩
  simp only [gServe] at hs
  split at hs
  · rename_i hg
    simp only [Bool.and_eq_true] at hg
    obtain ⟨hget, hf⟩ := hg
    simp only [gFresh, List.any_eq_true, Bool.and_eq_true, decide_eq_true_eq] at hf
    exact ⟨hget, hf⟩
  · split at hs <;> (try split at hs) <;> cases hs

/-- A handler that fails gives a 500 and is not cached: nothing is stored. -/
theorem gateway_failure_not_cached (c : GCfg) (st : GSt) (r : GReq) (h : (gStep c st r).1 = .failed) :
    (gStep c st r).2.cache = st.cache := by
  obtain ⟨u, _, hs, hc⟩ := gStep_serve c st r .failed h (by decide) (by decide) (by decide) (by decide)
  rw [hc]
  have : (gServe c st r u).2 = false := by
    simp only [gServe] at hs ⊢
    split at hs; · cases hs
    split at hs; · cases hs
    split at hs
    · split <;> rfl
    · cases hs
  simp [this]

end gateway

/-! ## notification-system: quiet hours delay and never lose, urgent goes now, cancelled never goes

Time is in minutes; the hour of a time is `(t / 60) % 24`. A user may have quiet hours `(s, e)`:
the hours from `s` up to `e`, across midnight when `s > e`, none when `s = e`. A message to a user
is urgent or not, and may name a channel. Sent at `t`, a message goes at once, unless it is not
urgent and `t` is in its user's quiet hours: then it is held until the end of them, the next time
the hour is `e`. Held and scheduled messages wait in a list, each due at a time; a tick at `T`
sends every one that is due, by the same rule at `T`. A scheduled one can be cancelled before it
goes. The channel is the one named, else the user's preferred one, else the default.
-/

section notification

structure NCfg where
  quiet : Nat → Option (Nat × Nat)
  pref : Nat → Option Nat
  dflt : Nat

structure NMsg where
  id : Nat
  user : Nat
  urgent : Bool
  channel : Option Nat

def nHour (t : Nat) : Nat := t / 60 % 24

def nQuiet (s e h : Nat) : Bool := if s ≤ e then decide (s ≤ h ∧ h < e) else decide (s ≤ h ∨ h < e)

/-- The next time, after `t`, at which the hour turns `e`. -/
def nNextEnd (e t : Nat) : Nat :=
  if t < t / 1440 * 1440 + e * 60 then t / 1440 * 1440 + e * 60 else t / 1440 * 1440 + e * 60 + 1440

def nHeld (c : NCfg) (m : NMsg) (t : Nat) : Bool :=
  !m.urgent && match c.quiet m.user with
    | some (s, e) => nQuiet s e (nHour t)
    | none => false

/-- When a message sent at `t` goes. -/
def nAt (c : NCfg) (m : NMsg) (t : Nat) : Nat :=
  if nHeld c m t then match c.quiet m.user with
    | some (_, e) => nNextEnd e t
    | none => t
  else t

def nChannel (c : NCfg) (m : NMsg) : Nat := m.channel.getD ((c.pref m.user).getD c.dflt)

/-- The channel is the one the message names, else the user's preferred one, else the default. -/
theorem notify_channel_order (c : NCfg) (m : NMsg) :
    (∀ ch, m.channel = some ch → nChannel c m = ch) ∧
    (m.channel = none → ∀ p, c.pref m.user = some p → nChannel c m = p) ∧
    (m.channel = none → c.pref m.user = none → nChannel c m = c.dflt) := by
  refine ⟨fun ch h => by simp [nChannel, h], fun h p hp => by simp [nChannel, h, hp], fun h hp => by simp [nChannel, h, hp]⟩

/-- An urgent message goes at once, quiet hours or not. -/
theorem notify_urgent_goes_now (c : NCfg) (m : NMsg) (t : Nat) (h : m.urgent = true) : nAt c m t = t := by
  simp [nAt, nHeld, h]

theorem nNextEnd_hour (e t : Nat) (he : e < 24) : nHour (nNextEnd e t) = e := by
  unfold nNextEnd nHour
  split <;> omega

theorem nNextEnd_after (e t : Nat) (he : e < 24) : t < nNextEnd e t ∧ nNextEnd e t ≤ t + 1440 := by
  unfold nNextEnd
  split <;> omega

/-- Quiet hours never take their own end hour. -/
theorem nQuiet_end (s e : Nat) : nQuiet s e e = false := by
  unfold nQuiet; split <;> simp <;> omega

/-- A message that is not urgent never goes inside its user's quiet hours, and is held at most a
day: it goes at `t`, or at the end of the quiet hours, within 24 hours. -/
theorem notify_never_in_quiet_hours (c : NCfg) (m : NMsg) (t : Nat) (s e : Nat) (hq : c.quiet m.user = some (s, e))
    (he : e < 24) (hu : m.urgent = false) :
    nQuiet s e (nHour (nAt c m t)) = false ∧ t ≤ nAt c m t ∧ nAt c m t ≤ t + 1440 := by
  unfold nAt
  by_cases hh : nHeld c m t = true
  · simp only [hh, if_true, hq]
    rw [nNextEnd_hour e t he, nQuiet_end]
    have := nNextEnd_after e t he
    exact ⟨rfl, by omega, this.2⟩
  · simp only [Bool.not_eq_true] at hh
    simp only [hh, Bool.false_eq_true, if_false]
    simp [nHeld, hu, hq] at hh
    exact ⟨hh, Nat.le_refl _, by omega⟩

/-- What waits: a message, the time it is due, and the id it was scheduled under (none for one held
by quiet hours). -/
structure NWait where
  m : NMsg
  due : Nat
  key : Option Nat

structure NSt where
  waiting : List NWait
  sent : List (Nat × Nat × Nat)   -- (message id, channel, time)

/-- Send `m` at `t`: at once, or held until the end of the quiet hours. -/
def nSend (c : NCfg) (st : NSt) (m : NMsg) (t : Nat) : NSt :=
  if nHeld c m t then { st with waiting := st.waiting ++ [⟨m, nAt c m t, none⟩] }
  else { st with sent := st.sent ++ [(m.id, nChannel c m, t)] }

/-- A tick at `T`: every waiting message that is due is sent by the same rule, the rest wait. -/
def nTick (c : NCfg) (st : NSt) (T : Nat) : NSt :=
  let due := st.waiting.filter (fun w => decide (w.due ≤ T))
  due.foldl (fun s w => nSend c s w.m T) { st with waiting := st.waiting.filter (fun w => !decide (w.due ≤ T)) }

def nCancel (st : NSt) (k : Nat) : NSt :=
  { st with waiting := st.waiting.filter (fun w => w.key != some k) }

/-- A message that is due at a tick, and is urgent or outside quiet hours then, is sent at that
tick: a held message is not lost. -/
theorem notify_due_is_sent (c : NCfg) (m : NMsg) (T : Nat) (h : nHeld c m T = false) :
    ∀ (ws : List NWait) (st : NSt), ∀ w ∈ ws, w.m = m → w.due ≤ T →
        (m.id, nChannel c m, T) ∈ (ws.foldl (fun s w => nSend c s w.m T) st).sent := by
  intro ws
  induction ws with
  | nil => intro _ w hw; simp at hw
  | cons x xs ih =>
    intro st w hw hm hd
    simp only [List.foldl_cons]
    have keep : ∀ (ys : List NWait) (s : NSt), (m.id, nChannel c m, T) ∈ s.sent →
        (m.id, nChannel c m, T) ∈ (ys.foldl (fun s w => nSend c s w.m T) s).sent := by
      intro ys
      induction ys with
      | nil => intro s hs; exact hs
      | cons y ys ihy =>
        intro s hs
        simp only [List.foldl_cons]
        apply ihy
        unfold nSend; split
        · exact hs
        · simp [hs]
    rcases List.mem_cons.mp hw with rfl | hw'
    · apply keep
      unfold nSend
      rw [hm, h]
      simp
    · exact ih _ w hw' hm hd

/-- A cancelled message waits no more: after `cancel k`, nothing scheduled under `k` is left to go. -/
theorem notify_cancelled_never_goes (st : NSt) (k : Nat) : ∀ w ∈ (nCancel st k).waiting, w.key ≠ some k := by
  intro w hw
  simp only [nCancel, List.mem_filter, bne_iff_ne, ne_eq] at hw
  exact hw.2

end notification


/-! ## data-pipeline: stages in order, every record accounted for, stop is final, no record twice

A record is a number. A stage adds a number, drops the record when it is a multiple of `m` (a
filter), or fails on a multiple of `m`. The stages run in order; the first that drops or fails ends
the record there. A record that came through all of them is loaded, and the load itself may fail.
On a failure the policy decides: `stop` ends the run (nothing after it is looked at), `skip` goes on,
`dead` goes on and keeps the record in the dead letter. With deduplication, a record that already
went in is skipped; it counts as gone in when it enters, whatever happens to it then. Records are
handled one at a time; parallel workers and buffering are outside the model.
-/

section datapipeline

inductive DStage where
  | add (k : Nat)
  | keep (m : Nat)
  | fail (m : Nat)

inductive DRes where
  | ok (v : Nat)
  | drop
  | fail
  deriving DecidableEq

def dStage : DStage → Nat → DRes
  | .add k, v => .ok (v + k)
  | .keep m, v => if v % m = 0 then .drop else .ok v
  | .fail m, v => if v % m = 0 then .fail else .ok v

def dRun : List DStage → Nat → DRes
  | [], v => .ok v
  | s :: ss, v => match dStage s v with
    | .ok w => dRun ss w
    | .drop => .drop
    | .fail => .fail

inductive DPolicy where
  | stop
  | skip
  | dead
  deriving DecidableEq

structure DCfg where
  stages : List DStage
  loadFails : Nat → Bool
  policy : DPolicy
  dedup : Bool

structure DSt where
  seen : List Nat
  loaded : List Nat
  dead : List Nat
  stopped : Bool
  processed : Nat
  failed : Nat
  skipped : Nat

def DSt.total (st : DSt) : Nat := st.processed + st.failed + st.skipped

def dFail (c : DCfg) (st : DSt) (r : Nat) : DSt :=
  { st with failed := st.failed + 1, stopped := st.stopped || c.policy == .stop,
            dead := if c.policy = .dead then st.dead ++ [r] else st.dead }

/-- A record that went in (and is marked as seen), through the stages and the load. -/
def dEnter (c : DCfg) (st : DSt) (r : Nat) : DSt :=
  match dRun c.stages r with
  | .drop => { st with seen := st.seen ++ [r], skipped := st.skipped + 1 }
  | .fail => dFail c { st with seen := st.seen ++ [r] } r
  | .ok v => if c.loadFails v then dFail c { st with seen := st.seen ++ [r] } r
             else { st with seen := st.seen ++ [r], loaded := st.loaded ++ [v], processed := st.processed + 1 }

def dStep (c : DCfg) (st : DSt) (r : Nat) : DSt :=
  if st.stopped then st
  else if c.dedup && st.seen.contains r then { st with skipped := st.skipped + 1 }
  else dEnter c st r

def dStart : DSt := ⟨[], [], [], false, 0, 0, 0⟩

/-- The stages run in order: running a row of stages after another is running the two rows. -/
theorem dp_stages_in_order (s t : List DStage) (v : Nat) :
    dRun (s ++ t) v = match dRun s v with
      | .ok w => dRun t w
      | .drop => .drop
      | .fail => .fail := by
  induction s generalizing v with
  | nil => simp [dRun]
  | cons x xs ih =>
    simp only [List.cons_append, dRun]
    cases dStage x v <;> simp [ih]

/-- A stopped run looks at nothing more. -/
theorem dp_stopped_is_final (c : DCfg) (st : DSt) (rs : List Nat) (h : st.stopped = true) :
    rs.foldl (dStep c) st = st := by
  induction rs with
  | nil => rfl
  | cons r rs ih => simp only [List.foldl_cons, dStep, h, if_true]; exact ih

theorem dp_enter_counts (c : DCfg) (st : DSt) (r : Nat) : (dEnter c st r).total = st.total + 1 := by
  unfold dEnter; split
  · simp [DSt.total]; omega
  · simp [dFail, DSt.total]; omega
  · split
    · simp [dFail, DSt.total]; omega
    · simp [DSt.total]; omega

/-- Every record is accounted for: until the run stops, each one adds exactly one to the total. -/
theorem dp_every_record_counted (c : DCfg) (st : DSt) (r : Nat) (h : st.stopped = false) :
    (dStep c st r).total = st.total + 1 := by
  unfold dStep; simp only [h, Bool.false_eq_true, if_false]
  split
  · simp [DSt.total]; omega
  · exact dp_enter_counts c st r

theorem dp_enter_keeps_going (c : DCfg) (st : DSt) (r : Nat) (hp : c.policy ≠ .stop) (h : st.stopped = false) :
    (dEnter c st r).stopped = false := by
  have : (c.policy == DPolicy.stop) = false := by simp [hp]
  unfold dEnter; split
  · simpa using h
  · simp [dFail, h, this]
  · split
    · simp [dFail, h, this]
    · simpa using h

/-- Under `skip` and `dead` the run never stops, so every record is counted. -/
theorem dp_skip_counts_all (c : DCfg) (hp : c.policy ≠ .stop) :
    ∀ (rs : List Nat) (st : DSt), st.stopped = false →
      (rs.foldl (dStep c) st).stopped = false ∧ (rs.foldl (dStep c) st).total = st.total + rs.length := by
  intro rs
  induction rs with
  | nil => intro st h; exact ⟨h, rfl⟩
  | cons r rs ih =>
    intro st h
    have hs : (dStep c st r).stopped = false := by
      unfold dStep; simp only [h, Bool.false_eq_true, if_false]
      split
      · simp
      · exact dp_enter_keeps_going c st r hp h
    obtain ⟨a, b⟩ := ih _ hs
    refine ⟨by simpa using a, ?_⟩
    simp only [List.foldl_cons, List.length_cons]
    rw [b, dp_every_record_counted c st r h]; omega

/-- Under `stop` a run fails at most once: the first failure ends it. -/
theorem dp_stop_fails_once (c : DCfg) (hp : c.policy = .stop) :
    ∀ (rs : List Nat) (st : DSt), (st.stopped = false → st.failed = 0) → st.failed ≤ 1 →
      (st.stopped = false → (rs.foldl (dStep c) st).failed ≤ 1) ∧ (rs.foldl (dStep c) st).failed ≤ 1 := by
  intro rs
  induction rs with
  | nil => intro st h0 h1; exact ⟨fun _ => h1, h1⟩
  | cons r rs ih =>
    intro st h0 h1
    simp only [List.foldl_cons]
    by_cases hs : st.stopped = true
    · rw [dp_stopped_is_final c (dStep c st r) rs (by simp [dStep, hs])]
      simp only [dStep, hs, if_true]
      exact ⟨fun h => by simp_all, h1⟩
    · simp only [Bool.not_eq_true] at hs
      have hf := h0 hs
      have step : ((dStep c st r).stopped = false → (dStep c st r).failed = 0) ∧ (dStep c st r).failed ≤ 1 := by
        unfold dStep; simp only [hs, Bool.false_eq_true, if_false]
        split
        · simp [hf]
        · unfold dEnter; split
          · simp [hf]
          · simp [dFail, hp, hf]
          · split
            · simp [dFail, hp, hf]
            · simp [hf]
      have := ih (dStep c st r) step.1 step.2
      exact ⟨fun _ => this.2, this.2⟩

/-- The dead letter counts the failures: under `dead` it has one entry per failure, under the
other policies none. Which records the entries are is not stated here. -/
theorem dp_dead_letter_is_the_failures (c : DCfg) :
    ∀ (rs : List Nat) (st : DSt),
      (c.policy = .dead → st.dead.length = st.failed) → (c.policy ≠ .dead → st.dead = []) →
      (c.policy = .dead → (rs.foldl (dStep c) st).dead.length = (rs.foldl (dStep c) st).failed) ∧
      (c.policy ≠ .dead → (rs.foldl (dStep c) st).dead = []) := by
  intro rs
  induction rs with
  | nil => intro st a b; exact ⟨a, b⟩
  | cons r rs ih =>
    intro st a b
    apply ih
    · intro hp
      have := a hp
      unfold dStep; split
      · exact this
      · split
        · simpa using this
        · unfold dEnter; split
          · simpa using this
          · simp [dFail, hp, this]
          · split
            · simp [dFail, hp, this]
            · simpa using this
    · intro hp
      have := b hp
      unfold dStep; split
      · exact this
      · split
        · simpa using this
        · unfold dEnter; split
          · simpa using this
          · simp [dFail, hp, this]
          · split
            · simp [dFail, hp, this]
            · simpa using this

theorem dp_enter_seen (c : DCfg) (st : DSt) (r : Nat) : (dEnter c st r).seen = st.seen ++ [r] := by
  unfold dEnter; split
  · rfl
  · simp [dFail]
  · split
    · simp [dFail]
    · rfl

/-- With deduplication no record goes in twice: the records that went in have no repeat. -/
theorem dp_no_record_twice (c : DCfg) (hd : c.dedup = true) :
    ∀ (rs : List Nat) (st : DSt), st.seen.Nodup → (rs.foldl (dStep c) st).seen.Nodup := by
  intro rs
  induction rs with
  | nil => intro st h; exact h
  | cons r rs ih =>
    intro st h
    apply ih
    unfold dStep; split
    · exact h
    · split
      · simpa using h
      · rename_i hc
        simp only [hd, Bool.true_and] at hc
        rw [dp_enter_seen, List.nodup_append]
        refine ⟨h, List.nodup_cons.mpr ⟨by simp, List.nodup_nil⟩, ?_⟩
        intro a ha b hb; simp at hb; subst hb
        intro e; subst e; simp_all

/-- A loaded value came out of the stages from one of the records, and its load did not fail. -/
theorem dp_loaded_came_through (c : DCfg) :
    ∀ (rs : List Nat) (st : DSt), ∀ v ∈ (rs.foldl (dStep c) st).loaded,
      v ∈ st.loaded ∨ ∃ r ∈ rs, dRun c.stages r = .ok v ∧ c.loadFails v = false := by
  intro rs
  induction rs with
  | nil => intro st v hv; exact Or.inl hv
  | cons r rs ih =>
    intro st v hv
    rcases ih (dStep c st r) v hv with h | ⟨q, hq, h⟩
    · have : v ∈ st.loaded ∨ (dRun c.stages r = .ok v ∧ c.loadFails v = false) := by
        unfold dStep at h; split at h
        · exact Or.inl h
        · split at h
          · exact Or.inl h
          · unfold dEnter at h
            split at h
            · exact Or.inl h
            · simp only [dFail] at h; exact Or.inl h
            · rename_i w hw
              split at h
              · simp only [dFail] at h; exact Or.inl h
              · rename_i hl
                simp only [List.mem_append, List.mem_singleton] at h
                rcases h with h | h
                · exact Or.inl h
                · subst h; exact Or.inr ⟨hw, by simpa using hl⟩
      rcases this with h' | h'
      · exact Or.inl h'
      · exact Or.inr ⟨r, List.mem_cons_self .., h'⟩
    · exact Or.inr ⟨q, List.mem_cons_of_mem _ hq, h⟩

/-- A record a stage drops is not loaded, and nothing is counted as failed for it. -/
theorem dp_dropped_not_loaded (c : DCfg) (st : DSt) (r : Nat) (h : dRun c.stages r = .drop) :
    (dStep c st r).loaded = st.loaded ∧ (dStep c st r).failed = st.failed := by
  unfold dStep; split
  · exact ⟨rfl, rfl⟩
  · split
    · exact ⟨rfl, rfl⟩
    · unfold dEnter; rw [h]; exact ⟨rfl, rfl⟩

end datapipeline


/-! ## bug-detector: alerts only on a met rule and never inside the cooldown, health follows the
active rules, the circuit opens after the failures and waits

A reading is the result of one probe: `none` when the probe failed, else the anomalies the rules
see in it (rule `i` sees one when bit `i` is set). A rule is plain (it triggers on an anomaly),
consecutive (on `n` anomalies in a row) or windowed (on `thr` anomalies among the last `size`
readings). A rule that triggers sends an alert, unless it sent one less than the cooldown ago; a
rule that stops triggering recovers. Health is `critical` while a critical rule is active, else
`degraded` while a warning rule is active, else `healthy` after `recover` clean readings in a row
(info rules do not change it). `threshold` failed probes in a row open the circuit: the health is
`dead`, no probe is made until `reset` has passed, and then one probe decides: a reading closes the
circuit, a failure waits again.

A check is two moments: it asks to probe (`bAsk`), and later the result of its probe lands
(`bLand`); other checks, from the loop or made by hand, may ask in between. On an open circuit the
first check to ask once the reset has passed is the trial, and until its result lands every other
check is refused, whoever makes it. A result that lands on an open circuit and is not the trial's
(its probe was started before the circuit opened) changes nothing. `bStep` is a check with nothing
in between. (7 Dec 2026: `bStep` was the whole definition, so it could not say what a second check
does while the trial's probe is still out, and the code let it probe too.)
-/

section bugdetector

inductive BSev where
  | info
  | warn
  | critical
  deriving DecidableEq

inductive BMode where
  | plain
  | consec (n : Nat)
  | window (size thr : Nat)

structure BRule where
  sev : BSev
  mode : BMode

structure BCfg where
  rules : List BRule
  cooldown : Nat
  threshold : Nat
  reset : Nat
  recover : Nat

inductive BHealth where
  | healthy
  | degraded
  | critical
  | dead
  deriving DecidableEq

structure BRuleSt where
  streak : Nat
  win : List Bool
  active : Bool
  last : Option Nat

structure BSt where
  rs : List BRuleSt
  errs : Nat
  isOpen : Bool
  reopenAt : Nat
  clean : Nat
  health : BHealth
  /-- The trial's probe is out: it was let through on the open circuit and has not landed yet. -/
  trying : Bool

def bStreak (s : BRuleSt) (a : Bool) : Nat := if a then s.streak + 1 else 0

def bWin (r : BRule) (s : BRuleSt) (a : Bool) : List Bool :=
  match r.mode with
  | .window size _ => (s.win ++ [a]).drop ((s.win ++ [a]).length - size)
  | _ => s.win

def bTriggered (r : BRule) (s : BRuleSt) (a : Bool) : Bool :=
  match r.mode with
  | .plain => a
  | .consec n => a && decide (n ≤ bStreak s a)
  | .window _ thr => decide (thr ≤ ((bWin r s a).filter id).length)

def bCool (c : BCfg) (s : BRuleSt) (t : Nat) : Bool :=
  match s.last with
  | none => true
  | some l => decide (l + c.cooldown ≤ t)

/-- Whether rule `r` alerts on anomaly `a` at time `t`. -/
def bAlerts (c : BCfg) (r : BRule) (s : BRuleSt) (a : Bool) (t : Nat) : Bool := bTriggered r s a && bCool c s t

def bRecovers (r : BRule) (s : BRuleSt) (a : Bool) : Bool := !bTriggered r s a && s.active

def bRuleNext (c : BCfg) (r : BRule) (s : BRuleSt) (a : Bool) (t : Nat) : BRuleSt :=
  ⟨bStreak s a, bWin r s a, bTriggered r s a, if bAlerts c r s a t then some t else s.last⟩

/-- Every rule on one reading: the new states, the rules that alert, the rules that recover. -/
def bRules (c : BCfg) (bits : List Bool) (t : Nat) : Nat → List BRule → List BRuleSt → List BRuleSt × List Nat × List Nat
  | i, r :: rs, s :: ss =>
    let rest := bRules c bits t (i + 1) rs ss
    (bRuleNext c r s (bits.getD i false) t :: rest.1,
     (if bAlerts c r s (bits.getD i false) t then [i] else []) ++ rest.2.1,
     (if bRecovers r s (bits.getD i false) then [i] else []) ++ rest.2.2)
  | _, _, _ => ([], [], [])

def bActive (sev : BSev) : List BRule → List BRuleSt → Bool
  | r :: rs, s :: ss => (r.sev == sev && s.active) || bActive sev rs ss
  | _, _ => false

def bHealth (c : BCfg) (rules : List BRule) (sts : List BRuleSt) (clean : Nat) (h : BHealth) : BHealth :=
  if bActive .critical rules sts then .critical
  else if bActive .warn rules sts then .degraded
  else if c.recover ≤ clean then .healthy else h

def bClean (rules : List BRule) (sts : List BRuleSt) (clean : Nat) : Nat :=
  if bActive .critical rules sts || bActive .warn rules sts then 0 else clean + 1

structure BOut where
  probed : Bool
  alerts : List Nat
  recovered : List Nat

/-- The rules on a reading, then the health. -/
def bEval (c : BCfg) (st : BSt) (bits : List Bool) (t : Nat) : BSt × BOut :=
  match bRules c bits t 0 c.rules st.rs with
  | (sts, al, rc) =>
    ({ st with rs := sts, clean := bClean c.rules sts st.clean,
               health := bHealth c c.rules sts (bClean c.rules sts st.clean) st.health },
     ⟨true, al, rc⟩)

/-- A check asks to probe at `t`: the new state, and whether it may. On a closed circuit it may.
On an open one it may only when the reset has passed and no trial is out, and then it is the trial. -/
def bAsk (st : BSt) (t : Nat) : BSt × Bool :=
  if st.isOpen then
    if st.trying || decide (t < st.reopenAt) then (st, false) else ({ st with trying := true }, true)
  else (st, true)

/-- The result of a probe lands. `trial`: the check was the trial. `t`: the time at which it asked. -/
def bLand (c : BCfg) (st : BSt) (trial : Bool) (t : Nat) (rd : Option (List Bool)) : BSt × BOut :=
  if st.isOpen then
    if trial then
      match rd with
      | none => ({ st with reopenAt := t + c.reset, trying := false }, ⟨true, [], []⟩)
      | some bits =>
        bEval c { st with isOpen := false, trying := false, errs := 0, health := .healthy, clean := 0 } bits t
    else (st, ⟨true, [], []⟩)
  else match rd with
    | none =>
      if c.threshold ≤ st.errs + 1 then
        ({ st with errs := st.errs + 1, isOpen := true, reopenAt := t + c.reset, health := .dead }, ⟨true, [], []⟩)
      else bEval c { st with errs := st.errs + 1 } [] t
    | some bits => bEval c { st with errs := 0 } bits t

/-- The trial ended with no result (its check was cancelled): the next check may be the trial. -/
def bDrop (st : BSt) : BSt := { st with trying := false }

/-- One whole check at `t` with nothing in between: it asks, and its result lands at once. -/
def bStep (c : BCfg) (st : BSt) (t : Nat) (rd : Option (List Bool)) : BSt × BOut :=
  match bAsk st t with
  | (st', true) => bLand c st' st.isOpen t rd
  | (st', false) => (st', ⟨false, [], []⟩)

def bStart (c : BCfg) : BSt := ⟨c.rules.map (fun _ => ⟨0, [], false, none⟩), 0, false, 0, 0, .healthy, false⟩

/-- An alert goes only from a rule whose condition is met: a plain rule on an anomaly, a
consecutive one on `n` anomalies in a row, a windowed one on `thr` anomalies in its window. -/
theorem bd_alert_needs_the_rule (c : BCfg) (r : BRule) (s : BRuleSt) (a : Bool) (t : Nat)
    (h : bAlerts c r s a t = true) :
    (r.mode = .plain → a = true) ∧
    (∀ n, r.mode = .consec n → a = true ∧ n ≤ s.streak + 1) ∧
    (∀ size thr, r.mode = .window size thr → thr ≤ ((bWin r s a).filter id).length ∧ (bWin r s a).length ≤ size) := by
  simp only [bAlerts, Bool.and_eq_true] at h
  obtain ⟨ht, _⟩ := h
  refine ⟨fun hm => by simpa [bTriggered, hm] using ht, fun n hm => ?_, fun size thr hm => ?_⟩
  · simp only [bTriggered, hm, Bool.and_eq_true, decide_eq_true_eq] at ht
    obtain ⟨ha, hn⟩ := ht
    simp [bStreak, ha] at hn
    exact ⟨ha, hn⟩
  · simp only [bTriggered, hm, decide_eq_true_eq] at ht
    refine ⟨ht, ?_⟩
    simp only [bWin, hm, List.length_drop]
    omega

/-- No alert inside the cooldown: a rule alerts only when it never did, or `cooldown` has passed
since its last alert; and an alert sets its last time. -/
theorem bd_cooldown_holds (c : BCfg) (r : BRule) (s : BRuleSt) (a : Bool) (t : Nat)
    (h : bAlerts c r s a t = true) :
    (s.last = none ∨ ∃ l, s.last = some l ∧ l + c.cooldown ≤ t) ∧ (bRuleNext c r s a t).last = some t := by
  refine ⟨?_, by simp [bRuleNext, h]⟩
  simp only [bAlerts, Bool.and_eq_true] at h
  obtain ⟨_, hc⟩ := h
  unfold bCool at hc
  split at hc
  · exact Or.inl (by assumption)
  · rename_i l hl; exact Or.inr ⟨l, hl, by simpa using hc⟩

/-- Only an alert moves the last alert time. -/
theorem bd_last_moves_only_on_alert (c : BCfg) (r : BRule) (s : BRuleSt) (a : Bool) (t : Nat)
    (h : bAlerts c r s a t = false) : (bRuleNext c r s a t).last = s.last := by
  simp [bRuleNext, h]

/-- A recovery comes only from a rule that was active and no longer triggers. -/
theorem bd_recovery_after_active (r : BRule) (s : BRuleSt) (a : Bool) (h : bRecovers r s a = true) :
    s.active = true ∧ bTriggered r s a = false := by
  simp only [bRecovers, Bool.and_eq_true, Bool.not_eq_true'] at h
  exact ⟨h.2, h.1⟩

/-- Health follows the active rules: critical while a critical rule is active, degraded while
only warning rules are, and never healthy while either is. -/
theorem bd_health_follows_rules (c : BCfg) (rules : List BRule) (sts : List BRuleSt) (n : Nat) (h : BHealth) :
    (bActive .critical rules sts = true → bHealth c rules sts n h = .critical) ∧
    (bActive .critical rules sts = false → bActive .warn rules sts = true → bHealth c rules sts n h = .degraded) ∧
    (bHealth c rules sts n h = .healthy → bActive .critical rules sts = false ∧ bActive .warn rules sts = false ∨ h = .healthy) := by
  refine ⟨fun hc => by simp [bHealth, hc], fun hc hw => by simp [bHealth, hc, hw], fun hh => ?_⟩
  unfold bHealth at hh
  by_cases hc : bActive .critical rules sts = true
  · simp [hc] at hh
  · by_cases hw : bActive .warn rules sts = true
    · simp [hc, hw] at hh
    · simp only [Bool.not_eq_true] at hc hw
      exact Or.inl ⟨hc, hw⟩

/-- While the circuit is open and the reset has not passed, nothing is probed and nothing changes. -/
theorem bd_open_circuit_waits (c : BCfg) (st : BSt) (t : Nat) (rd : Option (List Bool))
    (ho : st.isOpen = true) (ht : t < st.reopenAt) : bStep c st t rd = (st, ⟨false, [], []⟩) := by
  simp [bStep, bAsk, ho, ht]

/-- `threshold` failed probes in a row open the circuit: the health is dead, no alert goes, and
the next probe waits for the reset. -/
theorem bd_failures_open_the_circuit (c : BCfg) (st : BSt) (t : Nat) (ho : st.isOpen = false)
    (hn : c.threshold ≤ st.errs + 1) :
    (bStep c st t none).1.isOpen = true ∧ (bStep c st t none).1.health = .dead ∧
    (bStep c st t none).2.alerts = [] ∧ (bStep c st t none).1.reopenAt = t + c.reset := by
  simp [bStep, bAsk, bLand, ho, hn]

/-- A dead detector stays dead until a probe succeeds: a failed probe after the reset keeps the
circuit open and only moves the next try. -/
theorem bd_failed_retry_stays_dead (c : BCfg) (st : BSt) (t : Nat) (ho : st.isOpen = true)
    (hy : st.trying = false) (ht : st.reopenAt ≤ t) :
    bStep c st t none = ({ st with reopenAt := t + c.reset }, ⟨true, [], []⟩) := by
  cases st
  simp_all [bStep, bAsk, bLand, Nat.not_lt.mpr ht]

theorem bd_eval_not_dead (c : BCfg) (st : BSt) (bits : List Bool) (t : Nat) (hh : st.health ≠ .dead) :
    (bEval c st bits t).1.health ≠ .dead := by
  unfold bEval bHealth
  split
  simp only
  split
  · simp
  · split
    · simp
    · split
      · simp
      · exact hh

/-- Only the circuit makes the detector dead: a probe with the circuit closed that does not open
it leaves a detector that was not dead not dead. -/
theorem bd_dead_only_by_the_circuit (c : BCfg) (st : BSt) (t : Nat) (rd : Option (List Bool))
    (ho : st.isOpen = false) (hh : st.health ≠ .dead) (hs : (bStep c st t rd).1.isOpen = false) :
    (bStep c st t rd).1.health ≠ .dead := by
  unfold bStep bAsk bLand at hs ⊢
  simp only [ho, Bool.false_eq_true, if_false] at hs ⊢
  split
  · split
    · rename_i hn; simp [hn] at hs
    · exact bd_eval_not_dead c _ _ t hh
  · exact bd_eval_not_dead c _ _ t hh

theorem bd_eval_keeps_the_circuit (c : BCfg) (st : BSt) (bits : List Bool) (t : Nat) :
    (bEval c st bits t).1.isOpen = st.isOpen ∧ (bEval c st bits t).1.trying = st.trying := by
  unfold bEval
  split
  simp

/-- A check let through on an open circuit is the trial: the reset has passed and no trial was
out. -/
theorem bd_trial_needs_the_reset (st : BSt) (t : Nat) (ho : st.isOpen = true) (hg : (bAsk st t).2 = true) :
    st.reopenAt ≤ t ∧ st.trying = false ∧ (bAsk st t).1 = { st with trying := true } := by
  unfold bAsk at hg ⊢
  simp only [ho, if_true] at hg ⊢
  split at hg
  · simp at hg
  · rename_i h
    simp only [Bool.or_eq_true, decide_eq_true_eq, not_or, Bool.not_eq_true, Nat.not_lt] at h
    simp [h.1, h.2, Nat.not_lt.mpr h.2]

/-- While the trial is out no other check probes, at whatever time it asks and whoever makes it,
and asking changes nothing: one trial, not two. -/
theorem bd_no_second_trial (st : BSt) (t : Nat) (ho : st.isOpen = true) (hy : st.trying = true) :
    bAsk st t = (st, false) := by
  simp [bAsk, ho, hy]

/-- The same for any number of checks that ask while the trial is out. -/
theorem bd_no_second_trial_however_many (st : BSt) (ts : List Nat) (ho : st.isOpen = true)
    (hy : st.trying = true) :
    ts.foldl (fun s t => (bAsk s t).1) st = st ∧ ∀ t ∈ ts, (bAsk st t).2 = false := by
  induction ts with
  | nil => simp
  | cons t ts ih =>
    simp only [List.foldl_cons, bd_no_second_trial st t ho hy, List.mem_cons, forall_eq_or_imp, true_and]
    exact ih

/-- The trial decides, and then it is over: a failure keeps the circuit open and the next try
waits for the reset again; a reading closes the circuit. Either way no trial is out any more. -/
theorem bd_trial_decides (c : BCfg) (st : BSt) (t : Nat) (rd : Option (List Bool)) (ho : st.isOpen = true) :
    (bLand c st true t rd).1.trying = false ∧
    (rd = none → bLand c st true t rd = ({ st with reopenAt := t + c.reset, trying := false }, ⟨true, [], []⟩)) ∧
    (rd ≠ none → (bLand c st true t rd).1.isOpen = false) := by
  cases rd with
  | none => simp [bLand, ho]
  | some bits => simp [bLand, ho, bd_eval_keeps_the_circuit]

/-- A result that lands on an open circuit and is not the trial's changes nothing: its probe was
started before the circuit opened, and the circuit is decided by the trial alone. -/
theorem bd_late_result_changes_nothing (c : BCfg) (st : BSt) (t : Nat) (rd : Option (List Bool))
    (ho : st.isOpen = true) : bLand c st false t rd = (st, ⟨true, [], []⟩) := by
  simp [bLand, ho]

/-- A trial is out only while the circuit is open: asking and landing keep it so. -/
theorem bd_trial_only_while_open (c : BCfg) (st : BSt) (trial : Bool) (t : Nat) (rd : Option (List Bool))
    (hi : st.trying = true → st.isOpen = true) :
    ((bAsk st t).1.trying = true → (bAsk st t).1.isOpen = true) ∧
    ((bLand c st trial t rd).1.trying = true → (bLand c st trial t rd).1.isOpen = true) := by
  refine ⟨?_, ?_⟩
  · unfold bAsk
    split
    · rename_i ho
      split <;> simp [ho]
    · exact hi
  · unfold bLand
    split
    · rename_i ho
      split
      · split
        · simp
        · simp [bd_eval_keeps_the_circuit]
      · exact fun _ => ho
    · rename_i ho
      have hy : st.trying = false := by
        cases h : st.trying with
        | false => rfl
        | true => exact absurd (hi h) ho
      split
      · split
        · simp
        · simp [bd_eval_keeps_the_circuit, hy]
      · simp [bd_eval_keeps_the_circuit, hy]

/-- A trial that ended with no result does not hold the circuit: the next check after the reset is
the trial. -/
theorem bd_dropped_trial_frees_the_next (st : BSt) (t : Nat) (ho : st.isOpen = true) (ht : st.reopenAt ≤ t) :
    bAsk (bDrop st) t = ({ st with trying := true }, true) := by
  simp [bAsk, bDrop, ho, Nat.not_lt.mpr ht]

/-- A check with nothing in between never leaves a trial out. -/
theorem bd_whole_check_leaves_no_trial (c : BCfg) (st : BSt) (t : Nat) (rd : Option (List Bool))
    (hy : st.trying = false) : (bStep c st t rd).1.trying = false := by
  unfold bStep bAsk
  by_cases ho : st.isOpen = true
  · by_cases ht : t < st.reopenAt
    · simp [ho, hy, ht]
    · simp only [ho, hy, ht, if_true, Bool.false_or, decide_false, Bool.false_eq_true, if_false]
      exact (bd_trial_decides c _ t rd rfl).1
  · have ho' : st.isOpen = false := by simpa using ho
    simp only [ho', Bool.false_eq_true, if_false, bLand]
    split
    · split
      · simp [hy]
      · simp [bd_eval_keeps_the_circuit, hy]
    · simp [bd_eval_keeps_the_circuit, hy]

end bugdetector

end Uncode.L4
