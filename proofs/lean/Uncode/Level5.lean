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

/-! ### A whole call, as the code does it

The definitions above take the toolbox apart: keys, tries, asking again, the stage. This one puts
one `call` together the way the code runs it, so that the code can be compared with it event by
event: the requests filed under one key (oldest first), and how many times the tool was attempted.
A tool may be repeatable, and may be under a rule that needs an approval (`gated`). -/

inductive TSt where
  | waiting | allowed | denied | started | done | failed
  deriving DecidableEq, Repr

structure TTool where
  rep : Bool
  gated : Bool

/-- What can happen to one key: a `call` (whether the tool's `only_if` says yes now, the tool's tries
and their outcomes, and whether the process dies while it runs), or a person approving, denying,
or resolving a request left started. -/
inductive TEv where
  | call (now : Bool) (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool)
  | approve
  | deny
  | resolve (ok : Bool)
  /-- Ask once more after a real failure (a repeatable tool only): a new request under the same key. -/
  | retry

/-- A new request: waiting for an approval, or allowed at once. -/
def tFresh (t : TTool) : TSt := if t.gated then .waiting else .allowed

/-- The newest request takes a new status. -/
def tSetLast (rs : List TSt) (s : TSt) : List TSt := rs.dropLast ++ [s]

/-- Run the newest request if it is allowed and the tool may be used now: the keeper's act with tries. -/
def tRun (now : Bool) (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool) (rs : List TSt) (n : Nat) :
    List TSt × Nat :=
  if rs.getLast? = some .allowed ∧ now = true then
    (tSetLast rs (if dies then .started else match (kTries limit outs).1 with | .ok _ => .done | .error _ => .failed),
     n + (kTries limit outs).2)
  else (rs, n)

/-- One `call` with the key: ask (a request is filed only if the key has none), ask again if the tool
is repeatable and the newest was left started (refused, writing nothing, when the tool may not be
used now), then run the newest if it is allowed. -/
def tAskKey (t : TTool) (rs : List TSt) : List TSt := if rs = [] then [tFresh t] else rs

/-- What a call does once the key has its request. -/
def tAfterAsk (t : TTool) (now : Bool) (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool) (rs1 : List TSt) (n : Nat) :
    List TSt × Nat :=
  if t.rep = true ∧ rs1.getLast? = some .started then
    if now = true then tRun now limit outs dies (rs1.dropLast ++ [.failed, tFresh t]) n else (rs1, n)
  else tRun now limit outs dies rs1 n

def tCall (t : TTool) (now : Bool) (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool) (rs : List TSt) (n : Nat) :
    List TSt × Nat :=
  tAfterAsk t now limit outs dies (tAskKey t rs) n

def tStep (t : TTool) : List TSt × Nat → TEv → List TSt × Nat
  | (rs, n), .call now limit outs dies => tCall t now limit outs dies rs n
  | (rs, n), .approve => if rs.getLast? = some .waiting then (tSetLast rs .allowed, n) else (rs, n)
  | (rs, n), .deny => if rs.getLast? = some .waiting then (tSetLast rs .denied, n) else (rs, n)
  | (rs, n), .resolve ok => if rs.getLast? = some .started then (tSetLast rs (if ok then .done else .failed), n) else (rs, n)
  | (rs, n), .retry => if t.rep = true ∧ rs.getLast? = some .failed then (rs ++ [tFresh t], n) else (rs, n)

def tLifeOf (t : TTool) (s : List TSt × Nat) (evs : List TEv) : List TSt × Nat := evs.foldl (tStep t) s

theorem tSetLast_dropLast (rs : List TSt) (s : TSt) : (tSetLast rs s).dropLast = rs.dropLast := by
  simp [tSetLast]

theorem tSetLast_length (rs : List TSt) (s : TSt) (h : rs ≠ []) : (tSetLast rs s).length = rs.length := by
  have : rs.length ≥ 1 := List.length_pos_iff.mpr h
  simp [tSetLast]; omega

/-- Every request of a key but the newest is closed as failed. -/
def tOlderFailed (rs : List TSt) : Prop := ∀ s ∈ rs.dropLast, s = .failed

theorem tRun_keeps_older (now : Bool) (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool) (rs : List TSt) (n : Nat) :
    (tRun now limit outs dies rs n).1.dropLast = rs.dropLast := by
  unfold tRun; split <;> simp [tSetLast_dropLast]

theorem tRun_length (now : Bool) (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool) (rs : List TSt) (n : Nat)
    (h : rs ≠ []) : (tRun now limit outs dies rs n).1.length = rs.length := by
  unfold tRun; split
  · exact tSetLast_length _ _ h
  · rfl

/-- However the calls, approvals, denials, deaths and resolves fall, every request of a key but the
newest is closed as failed: at most one request of a key is ever open, and it is the newest. -/
theorem toolbox_call_keeps_one_open (t : TTool) (evs : List TEv) (s : List TSt × Nat) (h : tOlderFailed s.1) :
    tOlderFailed (tLifeOf t s evs).1 := by
  induction evs generalizing s with
  | nil => exact h
  | cons e rest ih =>
    apply ih
    obtain ⟨rs, n⟩ := s
    cases e with
    | call now limit outs dies =>
      show tOlderFailed (tAfterAsk t now limit outs dies (tAskKey t rs) n).1
      have h1 : tOlderFailed (tAskKey t rs) := by
        unfold tAskKey; split
        · intro x hx; simp at hx
        · exact h
      generalize tAskKey t rs = rs1 at h1
      unfold tAfterAsk
      split
      · split
        · intro x hx
          rw [tRun_keeps_older] at hx
          rw [show rs1.dropLast ++ [TSt.failed, tFresh t] = (rs1.dropLast ++ [TSt.failed]) ++ [tFresh t] by simp,
              List.dropLast_concat] at hx
          rcases List.mem_append.mp hx with hx | hx
          · exact h1 x hx
          · simpa using hx
        · exact h1
      · intro x hx; rw [tRun_keeps_older] at hx; exact h1 x hx
    | approve => show tOlderFailed (tStep t (rs, n) .approve).1; simp only [tStep]; split
                 · intro x hx; rw [tSetLast_dropLast] at hx; exact h x hx
                 · exact h
    | deny => show tOlderFailed (tStep t (rs, n) .deny).1; simp only [tStep]; split
              · intro x hx; rw [tSetLast_dropLast] at hx; exact h x hx
              · exact h
    | resolve ok => show tOlderFailed (tStep t (rs, n) (.resolve ok)).1; simp only [tStep]; split
                    · intro x hx; rw [tSetLast_dropLast] at hx; exact h x hx
                    · exact h
    | retry => show tOlderFailed (tStep t (rs, n) .retry).1; simp only [tStep]; split
               · next hc =>
                 intro x hx
                 rw [List.dropLast_concat] at hx
                 have hne : rs ≠ [] := by intro e; simp [e] at hc
                 rw [← List.dropLast_concat_getLast hne] at hx
                 rcases List.mem_append.mp hx with hx | hx
                 · exact h x hx
                 · have hl : rs.getLast hne = .failed := by
                     have := hc.2; rw [List.getLast?_eq_some_getLast hne] at this; exact Option.some.inj this
                   simp at hx; rw [hx, hl]
               · exact h

/-- A tool that is not repeatable has at most one request per key, whatever happens. -/
theorem toolbox_call_one_request_per_key (t : TTool) (hr : t.rep = false) (evs : List TEv) (s : List TSt × Nat)
    (h : s.1.length ≤ 1) : (tLifeOf t s evs).1.length ≤ 1 := by
  induction evs generalizing s with
  | nil => exact h
  | cons e rest ih =>
    apply ih
    obtain ⟨rs, n⟩ := s
    have keep : ∀ x, rs ≠ [] → (tSetLast rs x).length ≤ 1 := fun x hne => by rw [tSetLast_length _ _ hne]; exact h
    cases e with
    | call now limit outs dies =>
      show (tAfterAsk t now limit outs dies (tAskKey t rs) n).1.length ≤ 1
      have hne : tAskKey t rs ≠ [] := by unfold tAskKey; split <;> simp_all
      have hl : (tAskKey t rs).length ≤ 1 := by unfold tAskKey; split <;> simp_all
      unfold tAfterAsk
      simp only [hr, Bool.false_eq_true, false_and, ↓reduceIte]
      rw [tRun_length _ _ _ _ _ _ hne]; exact hl
    | approve => show (tStep t (rs, n) .approve).1.length ≤ 1; simp only [tStep]; split
                 · next hw => exact keep _ (by intro e; simp [e] at hw)
                 · exact h
    | deny => show (tStep t (rs, n) .deny).1.length ≤ 1; simp only [tStep]; split
              · next hw => exact keep _ (by intro e; simp [e] at hw)
              · exact h
    | resolve ok => show (tStep t (rs, n) (.resolve ok)).1.length ≤ 1; simp only [tStep]; split
                    · next hw => exact keep _ (by intro e; simp [e] at hw)
                    · exact h
    | retry => show (tStep t (rs, n) .retry).1.length ≤ 1; simp only [tStep, hr]; simp [h]

/-- Asking once more happens only after a real failure of a repeatable tool, adds exactly one
request, allowed or waiting for an approval like any new one, and tries nothing. -/
theorem toolbox_retry_only_after_a_failure (t : TTool) (rs : List TSt) (n : Nat) :
    tStep t (rs, n) .retry = if t.rep = true ∧ rs.getLast? = some .failed then (rs ++ [tFresh t], n) else (rs, n) := rfl

/-- A call when the tool may not be used now attempts nothing. -/
theorem toolbox_call_refused_now_tries_nothing (t : TTool) (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool)
    (rs : List TSt) (n : Nat) : (tCall t false limit outs dies rs n).2 = n := by
  unfold tCall tAfterAsk tRun
  split
  · simp
  · simp

/-- A tool under an approval rule is never attempted while its newest request waits. -/
theorem toolbox_call_waiting_tries_nothing (t : TTool) (now : Bool) (limit : Nat) (outs : Nat → Except Unit Unit)
    (dies : Bool) (rs : List TSt) (n : Nat) (hw : rs.getLast? = some .waiting) :
    (tCall t now limit outs dies rs n).2 = n := by
  have hne : rs ≠ [] := by intro e; simp [e] at hw
  unfold tCall tAskKey tAfterAsk
  simp only [hne, ↓reduceIte, hw]
  unfold tRun; simp [hw]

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
