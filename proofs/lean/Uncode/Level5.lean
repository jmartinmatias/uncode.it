import Uncode.Level4

/-!
# uncode.it level 5 in Lean, started

Level 5 is whole programs. Lean adds little here beyond the promises proved on the levels below:
what is proved is that a brick of this level keeps those promises when it puts the lower bricks
together.

Core Lean only, no Mathlib, no `sorry`.
-/

namespace Uncode.L5

open Uncode.L4

/-! ## toolbox: an agent's tools, reachable only through the gate

A toolbox files one request per key in a keeper's log and runs a tool only through the keeper's
`act`. Its rules are the keeper's and the worker's, put to use: the list of keys is the keeper's
list of slips, one call is one `act` with tries, and running what is allowed a few at a time is
the worker's limit. Nothing new is assumed.
-/

section toolbox

/-- Ask with a key: the keys in the log afterwards. A key already there adds nothing. -/
def tAsk (log : List Nat) (key : Nat) : List Nat := kIngest log [key]

/-- Asking twice with one key is one request: the second ask leaves the log as it was. -/
theorem toolbox_ask_twice_is_once (log : List Nat) (key : Nat) :
    tAsk (tAsk log key) key = tAsk log key :=
  keeper_ingest_again_changes_nothing log [key]

/-- The key asked for is in the log afterwards, and what was there is still there, in place. -/
theorem toolbox_ask_files_the_key (log : List Nat) (key : Nat) :
    key ∈ tAsk log key ∧ log <+: tAsk log key :=
  ⟨keeper_ingest_takes_every_slip log [key] key (by simp), keeper_ingest_only_appends log [key]⟩

/-- No key is in the log twice, however often and in whatever order calls are asked. -/
theorem toolbox_keys_are_never_asked_twice (log : List Nat) (keys : List Nat) (h : log.Nodup) :
    (keys.foldl tAsk log).Nodup := by
  induction keys generalizing log with
  | nil => exact h
  | cons k rest ih => exact ih _ (keeper_ingest_takes_no_slip_twice log [k] h)

/-- A call repeated runs its tool no more often than the tool's tries allow: whatever is called,
in whatever order and however often the process dies, the tool of one request is attempted at
most `L` times in all. -/
theorem toolbox_call_repeated_stays_within_the_tries (L : Nat) (hL : 1 ≤ L) (st : KState)
    (calls : List KTry) (h : ∀ e ∈ calls, kLimit e ≤ L) : (kRunTries (st, 0) calls).2 ≤ L :=
  keeper_tries_stay_within_the_limit L hL st calls h

/-- A call that is not allowed runs nothing: on a request that is waiting, started, done or
failed, `act` changes neither the state nor the count, however often it is called. -/
theorem toolbox_not_allowed_never_runs (st : KState) (n : Nat) (hst : st ≠ .allowed)
    (acts : List (Nat × (Nat → Except Unit Unit) × Bool)) :
    kRunTries (st, n) (acts.map (fun a => KTry.act a.1 a.2.1 a.2.2)) = (st, n) := by
  induction acts with
  | nil => rfl
  | cons a rest ih =>
      show kRunTries (kStepTry (st, n) (KTry.act a.1 a.2.1 a.2.2)) _ = (st, n)
      have : kStepTry (st, n) (KTry.act a.1 a.2.1 a.2.2) = (st, n) := by
        cases st <;> first | rfl | exact absurd rfl hst
      rw [this]; exact ih

/-- Only a death leaves a call started: a call that comes back leaves its request done or failed. -/
theorem toolbox_only_a_death_leaves_it_started (n limit : Nat) (outs : Nat → Except Unit Unit)
    (dies : Bool) : (kStepTry (.allowed, n) (.act limit outs dies)).1 = .started ↔ dies = true :=
  keeper_tries_only_a_death_leaves_it_started n limit outs dies

/-- Running what is allowed a few at a time never has more than the limit running at once. -/
theorem toolbox_never_more_than_the_limit_at_once (limit : Nat) (evs : List Uncode.L3.WEvent) :
    (Uncode.L3.wRun limit Uncode.L3.wNew evs).active ≤ limit :=
  Uncode.L3.worker_never_over_the_limit limit evs

/-- The requests filed under one key, oldest first, each with where it stands. A tool that is not
repeatable has one for ever; a repeatable tool may be asked again after a death. -/
abbrev TKey := List KState

/-- A request has ended: it is done or failed, and nothing will run under it again. -/
def tEnded : KState → Bool
  | .done => true
  | .failed => true
  | _ => false

/-- Calling a repeatable tool again with its key: if the newest request was left started, it is
closed as failed and one new request is filed. Otherwise nothing is written. -/
def tAgain (rs : TKey) : TKey :=
  match rs.getLast? with
  | some .started => rs.dropLast ++ [.failed, .allowed]
  | _ => rs

/-- Every request of the key but the newest has ended: at most one can still run, and it is the newest. -/
def tOneOpen (rs : TKey) : Prop := ∀ s ∈ rs.dropLast, tEnded s = true

/-- Only a call left started is asked again: a newest request that is waiting, allowed, done or
failed is left exactly as it is, and so is a key never asked. -/
theorem toolbox_again_only_after_a_death (rs : TKey) (h : rs.getLast? ≠ some .started) :
    tAgain rs = rs := by
  unfold tAgain
  split
  · next heq => exact absurd heq h
  · rfl

/-- Asking again closes the one left started and files exactly one new request, allowed to run. -/
theorem toolbox_again_closes_the_old_and_files_one (rs : TKey) (h : rs.getLast? = some .started) :
    tAgain rs = rs.dropLast ++ [.failed, .allowed] ∧ (tAgain rs).length = rs.length + 1 := by
  have hne : rs ≠ [] := by intro e; simp [e] at h
  have hlen : rs.length ≥ 1 := List.length_pos_iff.mpr hne
  refine ⟨by simp [tAgain, h], ?_⟩
  simp [tAgain, h]; omega

/-- At most one request of a key can still run, and it is the newest: asking again keeps that so. -/
theorem toolbox_again_keeps_one_open (rs : TKey) (h : tOneOpen rs) : tOneOpen (tAgain rs) := by
  unfold tAgain
  split
  · intro s hs
    have : (rs.dropLast ++ [KState.failed, KState.allowed]).dropLast = rs.dropLast ++ [KState.failed] := by
      rw [show rs.dropLast ++ [KState.failed, KState.allowed] = (rs.dropLast ++ [KState.failed]) ++ [KState.allowed] by simp]
      exact List.dropLast_concat
    rw [this] at hs
    rcases List.mem_append.mp hs with hs | hs
    · exact h s hs
    · simp at hs; subst hs; rfl
  · exact h

/-- The process dies while the newest request runs: it is left started. -/
def tDeath (rs : TKey) : TKey :=
  match rs.getLast? with
  | some .allowed => rs.dropLast ++ [.started]
  | _ => rs

/-- A death changes only the newest request, so the older ones stay ended. -/
theorem toolbox_death_keeps_one_open (rs : TKey) (h : tOneOpen rs) : tOneOpen (tDeath rs) := by
  unfold tDeath
  split
  · intro s hs
    rw [List.dropLast_concat] at hs
    exact h s hs
  · exact h

/-- Deaths and calls in any order, `true` a death and `false` a call that asks again. -/
def tLife (rs : TKey) (steps : List Bool) : TKey :=
  steps.foldl (fun r death => if death then tDeath r else tAgain r) rs

/-- However many deaths, and however the calls fall between them: at most one request of the key
can still run, and it is the newest. -/
theorem toolbox_again_after_any_number_of_deaths (steps : List Bool) (rs : TKey) (h : tOneOpen rs) :
    tOneOpen (tLife rs steps) := by
  induction steps generalizing rs with
  | nil => exact h
  | cons s rest ih =>
    cases s
    · exact ih _ (toolbox_again_keeps_one_open rs h)
    · exact ih _ (toolbox_death_keeps_one_open rs h)

/-- A request that is done is never asked again and never changed: what was done stays done. -/
theorem toolbox_again_keeps_what_was_done (rs : TKey) (i : Nat) (h : rs[i]? = some .done) :
    (tAgain rs)[i]? = some .done := by
  unfold tAgain
  split
  · next heq =>
    have hne : rs ≠ [] := by intro e; simp [e] at heq
    have hi : i < rs.length := by
      rcases Nat.lt_or_ge i rs.length with hlt | hge
      · exact hlt
      · rw [List.getElem?_eq_none hge] at h; cases h
    have hi' : i < rs.length - 1 := by
      rcases Nat.lt_or_ge i (rs.length - 1) with hlt | hge
      · exact hlt
      · have hieq : i = rs.length - 1 := by omega
        have : rs[i]? = some .started := by
          rw [hieq, ← List.getLast?_eq_getElem?, heq]
        rw [this] at h; cases h
    rw [List.getElem?_append_left (by simpa using hi')]
    rw [List.getElem?_dropLast]; simp [hi', h]
  · exact h

/-- Run a request of a tool that may be used only now and then (its `only_if`): when the answer
is no, the keeper's `act` is never called. Asking is not changed: the gate governs that. -/
def tRunIf (now : Bool) (s : KState × Nat) (e : KTry) : KState × Nat := if now then kStepTry s e else s

/-- A tool refused now changes no request: whatever state it is in, it is in that state after. -/
theorem toolbox_refused_now_changes_nothing (s : KState × Nat) (e : KTry) : tRunIf false s e = s := rfl

/-- A tool refused now runs nothing, and its request stays allowed with its tries unused, however
often it is called: the approval is still good when the tool's time comes. -/
theorem toolbox_refused_now_runs_nothing (n : Nat) (calls : List KTry) :
    calls.foldl (tRunIf false) (.allowed, n) = (.allowed, n) := by
  induction calls with
  | nil => rfl
  | cons c rest ih => exact ih

/-- When the tool's answer is yes, nothing is different from a tool with no `only_if`. -/
theorem toolbox_allowed_now_changes_nothing (s : KState × Nat) (e : KTry) :
    tRunIf true s e = kStepTry s e := rfl

end toolbox

/-! ## kept-machine: a state machine that is where it was after a restart

Every accepted event is recorded in the log, with the state and context it led to; a refused
event records nothing; where the machine is, is the last record. The model is the level 3
machine's own, with the log as the list of states reached. That a record, once written, is still
there is the keeper's and the file system's promise, not proved here.
-/

section keptMachine

open Uncode.L3

variable {σ ε κ : Type}

/-- The records a run of events leaves: one per accepted event, the state and context reached. -/
def kmLog (t : Table σ ε κ) : σ × κ → List ε → List (σ × κ)
  | _, [] => []
  | m, e :: es =>
      match mSend t m e with
      | none => kmLog t m es
      | some m' => m' :: kmLog t m' es

/-- The last record is where the machine is: reading the log gives exactly the state and context
that running the events gives, and the start when nothing was recorded. -/
theorem kept_last_record_is_where_the_machine_is (t : Table σ ε κ) (m : σ × κ) (es : List ε) :
    (kmLog t m es).getLastD m = mRun t m es := by
  induction es generalizing m with
  | nil => rfl
  | cons e rest ih =>
      show _ = mRun t (mAfter t m e) rest
      simp only [kmLog, mAfter]
      cases h : mSend t m e with
      | none => simpa using ih m
      | some m' =>
          simp only [Option.getD_some]
          rw [← ih m']
          cases kmLog t m' rest with
          | nil => rfl
          | cons x xs => simp [List.getLastD]

/-- A refused event records nothing. -/
theorem kept_refused_event_records_nothing (t : Table σ ε κ) (m : σ × κ) (e : ε) (es : List ε)
    (h : mSend t m e = none) : kmLog t m (e :: es) = kmLog t m es := by
  simp [kmLog, h]

/-- At most one record per event sent. -/
theorem kept_at_most_one_record_per_event (t : Table σ ε κ) (m : σ × κ) (es : List ε) :
    (kmLog t m es).length ≤ es.length := by
  induction es generalizing m with
  | nil => exact Nat.le_refl _
  | cons e rest ih =>
      simp only [kmLog]
      cases mSend t m e with
      | none => exact Nat.le_trans (ih m) (Nat.le_succ _)
      | some m' => simpa using ih m'

/-- Stopping anywhere and resuming gives the same log as not stopping: the records of two runs
of events, the second begun where the first ended, are the records of the two runs joined. -/
theorem kept_stopped_and_resumed_is_the_same_log (t : Table σ ε κ) (m : σ × κ) (first second : List ε) :
    kmLog t m (first ++ second) = kmLog t m first ++ kmLog t (mRun t m first) second := by
  induction first generalizing m with
  | nil => rfl
  | cons e rest ih =>
      show _ = _ ++ kmLog t (mRun t (mAfter t m e) rest) second
      simp only [List.cons_append, kmLog, mAfter]
      cases h : mSend t m e with
      | none => simpa using ih m
      | some m' => simpa using ih m'

/-- An event sent again with its key is recorded once: the keys recorded are the toolbox's. -/
theorem kept_key_twice_is_once (log : List Nat) (key : Nat) :
    tAsk (tAsk log key) key = tAsk log key :=
  toolbox_ask_twice_is_once log key

end keptMachine

end Uncode.L5
