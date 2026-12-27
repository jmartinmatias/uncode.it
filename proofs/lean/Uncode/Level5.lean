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

/-- A request that is done stays done through another round of asking: it is not asked again and
not changed. -/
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
  | (rs, n), .deny => if rs.getLast? = some .waiting ∨ (t.gated = true ∧ rs.getLast? = some .allowed) then (tSetLast rs .denied, n) else (rs, n)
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

/-! The promise the toolbox is for, on the whole call (25 Dec 2026): a tool under a rule that needs an approval
is attempted only on an approval, and a tool that is not repeatable is attempted within its tries
once and for all. `n` counts the attempts, as `scripts/toolbox_diff.py` counts them in the code. -/

/-- The tries a call asks for; the other events ask for none. -/
def tLimit : TEv → Nat
  | .call _ limit _ _ => limit
  | _ => 0

/-- How many approvals a run of events holds. -/
def tApprovals : List TEv → Nat
  | [] => 0
  | .approve :: evs => tApprovals evs + 1
  | _ :: evs => tApprovals evs

theorem tApprovals_cons (e : TEv) (evs : List TEv) : tApprovals (e :: evs) = tApprovals [e] + tApprovals evs := by
  cases e <;> simp [tApprovals, Nat.add_comm]

/-- Attempts still open: a request that is allowed may take up to `L` more. -/
def tOwed (L : Nat) (rs : List TSt) : Nat := if rs.getLast? = some .allowed then L else 0

theorem tSetLast_last (rs : List TSt) (s : TSt) : (tSetLast rs s).getLast? = some s := by simp [tSetLast]

/-- Running the newest request makes at most the attempts it was owed, and leaves it owed none. -/
theorem tRun_spends (L : Nat) (hL : 1 ≤ L) (now : Bool) (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool)
    (rs : List TSt) (n : Nat) (hl : limit ≤ L) :
    (tRun now limit outs dies rs n).2 + tOwed L (tRun now limit outs dies rs n).1 ≤ n + tOwed L rs := by
  unfold tRun
  split
  · next h =>
    have b := (kTries_bounds limit outs L hL hl).2
    have e : tOwed L rs = L := by simp [tOwed, h.1]
    have z : ∀ s : TSt, s ≠ .allowed → tOwed L (tSetLast rs s) = 0 := fun s hs => by simp [tOwed, tSetLast_last, hs]
    simp only [e]
    rw [z]
    · omega
    · cases dies
      · simp only [Bool.false_eq_true, if_false]; split <;> simp
      · simp
  · exact Nat.le_refl _

/-- One event on a tool under an approval rule: attempts made and attempts owed grow by at most
`L`, and only when the event is an approval. -/
theorem tStep_gated (t : TTool) (hg : t.gated = true) (L : Nat) (hL : 1 ≤ L) (e : TEv) (he : tLimit e ≤ L)
    (rs : List TSt) (n : Nat) :
    (tStep t (rs, n) e).2 + tOwed L (tStep t (rs, n) e).1 ≤ n + tOwed L rs + L * tApprovals [e] := by
  have fresh : ∀ xs : List TSt, tOwed L (xs ++ [tFresh t]) = 0 := fun xs => by simp [tOwed, tFresh, hg]
  cases e with
  | call now limit outs dies =>
    show (tAfterAsk t now limit outs dies (tAskKey t rs) n).2 + tOwed L (tAfterAsk t now limit outs dies (tAskKey t rs) n).1 ≤ _
    have h1 : tOwed L (tAskKey t rs) ≤ tOwed L rs := by
      unfold tAskKey; split
      · have := fresh []; simp only [List.nil_append] at this; omega
      · exact Nat.le_refl _
    generalize tAskKey t rs = rs1 at h1
    simp only [tApprovals, Nat.mul_zero, Nat.add_zero]
    unfold tAfterAsk
    split
    · split
      · have h2 := tRun_spends L hL now limit outs dies (rs1.dropLast ++ [.failed, tFresh t]) n he
        have h3 := fresh (rs1.dropLast ++ [TSt.failed])
        simp only [List.append_assoc, List.cons_append, List.nil_append] at h3
        omega
      · simp only; omega
    · have h2 := tRun_spends L hL now limit outs dies rs1 n he
      omega
  | approve =>
    simp only [tStep, tApprovals]; split
    · simp [tOwed, tSetLast_last]
    · simp only; omega
  | deny => simp only [tStep, tApprovals]; split <;> simp [tOwed, tSetLast_last]
  | resolve ok => simp only [tStep, tApprovals]; split <;> cases ok <;> simp [tOwed, tSetLast_last]
  | retry =>
    simp only [tStep, tApprovals]; split
    · simp [fresh]
    · simp

/-- A tool under a rule that needs an approval is attempted only on an approval. Whatever is
called, approved, denied, resolved or retried under a key, in whatever order, and however often
the process dies: the attempts are at most `L` for each approval, when no call asks for more
than `L`. A repeatable tool asked again after a death needs a new approval like any other. -/
theorem toolbox_call_attempts_need_approvals (t : TTool) (hg : t.gated = true) (L : Nat) (hL : 1 ≤ L)
    (evs : List TEv) (h : ∀ e ∈ evs, tLimit e ≤ L) : (tLifeOf t ([], 0) evs).2 ≤ L * tApprovals evs := by
  have key : ∀ (evs : List TEv) (s : List TSt × Nat), (∀ e ∈ evs, tLimit e ≤ L) →
      (tLifeOf t s evs).2 + tOwed L (tLifeOf t s evs).1 ≤ s.2 + tOwed L s.1 + L * tApprovals evs := by
    intro evs
    induction evs with
    | nil => intro s _; simp [tLifeOf, tApprovals]
    | cons e rest ih =>
      intro s hl
      have h1 : (tStep t s e).2 + tOwed L (tStep t s e).1 ≤ s.2 + tOwed L s.1 + L * tApprovals [e] :=
        tStep_gated t hg L hL e (hl e (by simp)) s.1 s.2
      have h2 := ih (tStep t s e) (fun x hx => hl x (List.mem_cons_of_mem _ hx))
      rw [tApprovals_cons, Nat.mul_add]
      show (tLifeOf t (tStep t s e) rest).2 + tOwed L (tLifeOf t (tStep t s e) rest).1 ≤ _
      omega
  have := key evs ([], 0) h
  simp [tOwed] at this
  omega

/-- So with no approval it never runs, however often it is called. -/
theorem toolbox_call_without_an_approval_never_runs (t : TTool) (hg : t.gated = true) (evs : List TEv)
    (h : TEv.approve ∉ evs) : (tLifeOf t ([], 0) evs).2 = 0 := by
  have none : ∀ evs : List TEv, TEv.approve ∉ evs → tApprovals evs = 0 := by
    intro evs
    induction evs with
    | nil => intro _; rfl
    | cons e rest ih =>
      intro hn
      have hr := ih (fun hx => hn (List.mem_cons_of_mem _ hx))
      cases e <;> first | exact hr | exact absurd List.mem_cons_self hn
  have bound : ∀ evs : List TEv, ∀ e ∈ evs, tLimit e ≤ (evs.map tLimit).sum + 1 := by
    intro evs
    induction evs with
    | nil => intro e he; cases he
    | cons x rest ih =>
      intro e he
      simp only [List.map_cons, List.sum_cons]
      rcases List.mem_cons.mp he with rfl | he
      · omega
      · have := ih e he; omega
  have := toolbox_call_attempts_need_approvals t hg _ (Nat.le_add_left 1 _) evs (bound evs)
  rw [none evs h, Nat.mul_zero] at this
  exact Nat.le_zero.mp this

/-- A tool that is not repeatable runs once for a key: whatever is called, approved, resolved or
retried, in whatever order, and however often the process dies, the attempts under the key are at
most `L` in all, when no call asks for more than `L`. With one try, that is at most once. -/
theorem toolbox_call_never_runs_a_key_twice (t : TTool) (hr : t.rep = false) (L : Nat) (hL : 1 ≤ L)
    (evs : List TEv) (h : ∀ e ∈ evs, tLimit e ≤ L) : (tLifeOf t ([], 0) evs).2 ≤ L := by
  -- the key has one request; while it is waiting or allowed nothing was attempted
  let Ok : List TSt × Nat → Prop := fun s =>
    s.2 ≤ L ∧ (s.2 = 0 ∨ ∃ x, s.1 = [x] ∧ x ≠ .waiting ∧ x ≠ .allowed) ∧ s.1.length ≤ 1
  have run : ∀ (now : Bool) (limit : Nat) (outs : Nat → Except Unit Unit) (dies : Bool) (rs : List TSt) (n : Nat),
      limit ≤ L → Ok (rs, n) → Ok (tRun now limit outs dies rs n) := by
    intro now limit outs dies rs n hl ⟨h1, h2, h3⟩
    unfold tRun
    split
    · next hc =>
      have b := (kTries_bounds limit outs L hL hl).2
      have hn : n = 0 := by
        rcases h2 with h2 | ⟨x, hx, _, hx2⟩
        · exact h2
        · simp only at hx; rw [hx] at hc; simp at hc; exact absurd hc.1 hx2
      have hd : rs.dropLast = [] := by
        apply List.eq_nil_of_length_eq_zero
        simp only at h3
        rw [List.length_dropLast]; omega
      subst hn
      refine ⟨by simp only; omega, Or.inr ⟨_, by simp only [tSetLast, hd, List.nil_append]; rfl, ?_, ?_⟩, by simp [tSetLast, hd]⟩ <;>
        cases dies <;> simp <;> split <;> simp
    · exact ⟨h1, h2, h3⟩
  have set : ∀ (rs : List TSt) (n : Nat) (x y : TSt), Ok (rs, n) → rs.getLast? = some x →
      (n = 0 ∨ (y ≠ .waiting ∧ y ≠ .allowed)) → Ok (tSetLast rs y, n) := by
    intro rs n x y ⟨h1, _, h3⟩ hx hy
    have hd : rs.dropLast = [] := by
      apply List.eq_nil_of_length_eq_zero
      simp only at h3
      rw [List.length_dropLast]; omega
    refine ⟨h1, ?_, by simp [tSetLast, hd]⟩
    rcases hy with hy | ⟨ha, hb⟩
    · exact Or.inl hy
    · exact Or.inr ⟨y, by simp [tSetLast, hd], ha, hb⟩
  have waits : ∀ (rs : List TSt) (n : Nat), Ok (rs, n) → rs.getLast? = some .waiting → n = 0 := by
    intro rs n ⟨_, h2, _⟩ hw
    rcases h2 with h2 | ⟨x, hx, hx1, _⟩
    · exact h2
    · simp only at hx; rw [hx] at hw; simp at hw; exact absurd hw hx1
  have step : ∀ (e : TEv) (s : List TSt × Nat), tLimit e ≤ L → Ok s → Ok (tStep t s e) := by
    intro e s hl hs
    obtain ⟨rs, n⟩ := s
    cases e with
    | call now limit outs dies =>
      show Ok (tAfterAsk t now limit outs dies (tAskKey t rs) n)
      have h1 : Ok (tAskKey t rs, n) := by
        unfold tAskKey; split
        · next he =>
          obtain ⟨_, h2, _⟩ := hs
          have : n = 0 := by
            rcases h2 with h2 | ⟨x, hx, _⟩
            · exact h2
            · simp only at hx; rw [he] at hx; cases hx
          exact ⟨by simp only; omega, Or.inl this, by simp⟩
        · exact hs
      unfold tAfterAsk
      simp only [hr, Bool.false_eq_true, false_and, ↓reduceIte]
      exact run now limit outs dies _ n hl h1
    | approve => simp only [tStep]; split
                 · next hw => exact set rs n _ _ hs hw (Or.inl (waits rs n hs hw))
                 · exact hs
    | deny => simp only [tStep]; split
              · next hw => rcases hw with hw | ⟨_, hw⟩ <;> exact set rs n _ _ hs hw (Or.inr (by simp))
              · exact hs
    | resolve ok => simp only [tStep]; split
                    · next hw => exact set rs n _ _ hs hw (Or.inr (by cases ok <;> simp))
                    · exact hs
    | retry => simp only [tStep, hr]; simpa using hs
  have key : ∀ (evs : List TEv) (s : List TSt × Nat), (∀ e ∈ evs, tLimit e ≤ L) → Ok s → Ok (tLifeOf t s evs) := by
    intro evs
    induction evs with
    | nil => intro s _ hs; exact hs
    | cons e rest ih =>
      intro s hl hs
      exact ih _ (fun x hx => hl x (List.mem_cons_of_mem _ hx)) (step e s (hl e (by simp)) hs)
  exact (key evs ([], 0) h ⟨Nat.zero_le _, Or.inl rfl, by simp⟩).1

/-! ### On a log in several files (7 Dec 2026)

A keeper's log may go on in a new file (Level 4, `keeper_roll_*`). The new file starts from a
carry record, which holds every open request in full and of a finished one only its id, its
rule and how it ended: not the key it was asked under. So a toolbox that read the newest file
alone would not find a finished call of the same key, and would ask and run it a second time.

What the toolbox reads, on this model: the requests asked under a key are found in the request
records themselves, in whichever file each was written (`xIds`, file by file); where each one
stands is read from the newest file, which the carry record makes enough (`xStatus`). The key
of a request is part of the request and so of its id: `tag` is that reading. The gate's records
and state are those of Level 4 (`RRec`, `RState`). The model has no tools, no arguments, no
results and no disk. -/

/-- The requests asked under the key `k` in these records, oldest first. -/
def xIds (tag : Nat → Nat) (k : Nat) (recs : List RRec) : List Nat :=
  recs.filterMap fun r => match r with
    | .ask id _ _ => if tag id = k then some id else none
    | _ => none

/-- Where a request stands, as a state of the gate says it. -/
def xStatus (s : RState) (id : Nat) : Option RStatus := (s id).map (·.status)

/-- The state the gate reads at the end of the newest file: each file is read from what the
carry record holds of the state before it, never further back. -/
def xNewest : RState → List (List RRec) → Except RNo RState
  | s, [] => .ok s
  | s, f :: rest =>
    match rReplay (rForget s) f with
    | .error e => .error e
    | .ok t => xNewest t rest

/-- What a toolbox reads for a key from a log in one file: its requests, oldest first, and
where each stands. -/
def xReadWhole (tag : Nat → Nat) (k : Nat) (h : List RRec) (S : RState) : List (Option RStatus) :=
  (xIds tag k h).map (xStatus S)

/-- What it reads from a log in several files: the requests of the key from the request records
of every file, and where each stands from the newest file alone. -/
def xReadRolled (tag : Nat → Nat) (k : Nat) (files : List (List RRec)) (t : RState) : List (Option RStatus) :=
  (files.flatMap (xIds tag k)).map (xStatus t)

theorem xIds_files (tag : Nat → Nat) (k : Nat) (files : List (List RRec)) :
    files.flatMap (xIds tag k) = xIds tag k files.flatten := by
  induction files with
  | nil => rfl
  | cons f rest ih => simp [xIds, List.flatMap_cons, List.filterMap_append] at ih ⊢; rw [ih]

theorem xStatus_forget (s : RState) (id : Nat) : xStatus (rForget s) id = xStatus s id := by
  simp only [xStatus, rForget]
  cases s id with
  | none => rfl
  | some q => simp only [Option.map, rForgetReq]; split <;> rfl

theorem xStatus_alike (s t : RState) (h : rForget s = rForget t) (id : Nat) : xStatus s id = xStatus t id := by
  rw [← xStatus_forget s, ← xStatus_forget t, h]

theorem xNewest_seen (files : List (List RRec)) : ∀ (s S : RState), rForget s = rForget S →
    rSeen (xNewest s files) = rSeen (rReplay S files.flatten) := by
  induction files with
  | nil => intro s S h; simp [xNewest, rReplay, rSeen, h]
  | cons f rest ih =>
    intro s S h
    have a := rReplay_alike f (rForget s) S (by rw [rForget_idem, h])
    simp only [xNewest, List.flatten_cons]
    rw [rReplay_append]
    cases ht : rReplay (rForget s) f with
    | error e =>
      cases hT : rReplay S f with
      | error e' => rw [ht, hT] at a; simpa [rSeen] using a
      | ok T => rw [ht, hT] at a; simp [rSeen] at a
    | ok t =>
      cases hT : rReplay S f with
      | error e' => rw [ht, hT] at a; simp [rSeen] at a
      | ok T =>
        rw [ht, hT] at a
        simp only [rSeen, Except.ok.injEq] at a
        exact ih t T a

/-- What a toolbox reads for a key from a log in several files is what it reads from the whole
history in one file: the same requests in the same order, each standing where it stands. -/
theorem toolbox_roll_reads_as_the_whole_history (tag : Nat → Nat) (k : Nat) (files : List (List RRec))
    (t : RState) (h : xNewest rEmpty files = .ok t) :
    ∃ T, rReplay rEmpty files.flatten = .ok T ∧
      xReadRolled tag k files t = xReadWhole tag k files.flatten T := by
  have a := xNewest_seen files rEmpty rEmpty rfl
  rw [h] at a
  cases hT : rReplay rEmpty files.flatten with
  | error e => rw [hT] at a; simp [rSeen] at a
  | ok T =>
    rw [hT] at a
    simp only [rSeen, Except.ok.injEq] at a
    refine ⟨T, rfl, ?_⟩
    simp only [xReadRolled, xReadWhole, xIds_files]
    exact List.map_congr_left (fun id _ => xStatus_alike t T a id)

/-- A status of the gate as the toolbox's whole-call definition names it. -/
def xSt : RStatus → TSt
  | .waiting => .waiting | .allowed => .allowed | .denied => .denied
  | .started => .started | .done => .done | .failed => .failed

/-- The requests of a key as `tStep` takes them. -/
def xRs (read : List (Option RStatus)) : List TSt := read.filterMap (·.map xSt)

/-- A call, an approval, a denial, a resolve or a retry gives the same answer on a log in
several files as on the whole history in one file. -/
theorem toolbox_roll_call_answers_as_on_the_whole_history (tool : TTool) (tag : Nat → Nat) (k : Nat)
    (files : List (List RRec)) (t : RState) (h : xNewest rEmpty files = .ok t) (n : Nat) (ev : TEv) :
    ∃ T, rReplay rEmpty files.flatten = .ok T ∧
      tStep tool (xRs (xReadRolled tag k files t), n) ev = tStep tool (xRs (xReadWhole tag k files.flatten T), n) ev := by
  obtain ⟨T, hT, hr⟩ := toolbox_roll_reads_as_the_whole_history tag k files t h
  exact ⟨T, hT, by rw [hr]⟩

/-- A call finished before a roll-over is not run again after it. `s` is the state at the
roll-over, in which the request `id` ended as done; `new` is the file after it, accepted from
what the carry record holds. Then the newest file still says done, and holds no start of that
request. Any state will do, not only one read from an older history: until 10 Dec 2026 this
result also assumed `rReplay rEmpty old = .ok s`, and the proof never used it. -/
theorem toolbox_roll_finished_call_is_not_run_again (new : List RRec) (s t : RState) (id : Nat) (q : RReq)
    (hq : s id = some q) (hd : q.status = .done)
    (hn : rReplay (rForget s) new = .ok t) :
    xStatus t id = some .done ∧ rStarts id new = 0 := by
  have hc : (rForget s) id = some (rForgetReq q) := by simp [rForget, hq]
  have hs : (rForgetReq q).status = .done := by simp [rForgetReq, hd, rFinal]
  refine ⟨?_, rReplay_no_restart new (rForget s) t id (rForgetReq q) hc (by rw [hs]; rfl) hn⟩
  have := rReplay_final new (rForget s) t id (rForgetReq q) hc (by rw [hs]; rfl) hn
  simp [xStatus, this, hs]

/-- And the toolbox, reading a key whose newest request is finished, asks nothing and tries
nothing: the call gives back the requests as they were and the count of attempts unchanged. -/
theorem toolbox_call_on_a_finished_key_runs_nothing (tool : TTool) (now : Bool) (limit : Nat)
    (outs : Nat → Except Unit Unit) (dies : Bool) (rs : List TSt) (n : Nat)
    (h : rs.getLast? = some .done ∨ rs.getLast? = some .failed ∨ rs.getLast? = some .denied) :
    tCall tool now limit outs dies rs n = (rs, n) := by
  have hne : rs ≠ [] := by
    intro e
    rw [e] at h
    simp at h
  rcases h with h | h | h <;> simp [tCall, tAskKey, tAfterAsk, tRun, hne, h]

/-- The older files are needed, or what the carry record holds of them: read from the request
records of the newest file alone, a key whose call is in an older file has no request, and a
call with that key would file a second one. (A carry record of
the second form names that call, so with one the newest file is enough: see
`toolbox_roll_carry_finds_the_requests_of_a_key` below. Those of the third form name it together: see
`toolbox_roll_walk_back_finds_the_requests_of_a_key`.) -/
theorem toolbox_roll_needs_the_older_files (tool : TTool) :
    ∃ (old new : List RRec) (k : Nat), xIds id k (old ++ new) ≠ [] ∧ xIds id k new = [] ∧
      tAskKey tool ((xIds id k new).map (fun _ => TSt.done)) = [tFresh tool] :=
  ⟨[.ask 0 0 0], [], 0, by decide, rfl, rfl⟩

/-! The keys in the carry record (7 Dec 2026, second form of the carry record). The first call of
a process read every older file once to find the requests of a key. The carry record now names
every finished request with the number of the file it ended in (Level 4, `rKeyStep`; in the
code under who asked and the key), and it has always held every open request in full. So the
requests of a key are found in the newest file alone: those the carry record names, those it
carries open, and those asked in the newest file. -/

/-- A request found for the key `k` without reading an older file: one the carry record names
(`keys`: the finished ones), one it carries open (`s` is the state the carry record holds), or
one asked in the newest file `new`. -/
def xFound (tag : Nat → Nat) (k : Nat) (keys : List (Nat × Nat)) (s : RState) (new : List RRec) (id : Nat) : Prop :=
  tag id = k ∧ (id ∈ keys.map (·.1) ∨ (∃ q, s id = some q ∧ rFinal q.status = false) ∨ id ∈ new.filterMap rAsks)

theorem xIds_mem (tag : Nat → Nat) (k : Nat) (recs : List RRec) (id : Nat) :
    id ∈ xIds tag k recs ↔ tag id = k ∧ id ∈ recs.filterMap rAsks := by
  simp only [xIds, List.mem_filterMap]
  constructor
  · rintro ⟨r, hr, h⟩
    cases r with
    | ask j w n =>
      by_cases hj : tag j = k
      · simp only [hj, if_true, Option.some.injEq] at h
        subst h
        exact ⟨hj, _, hr, rfl⟩
      · simp [hj] at h
    | _ => cases h
  · rintro ⟨hk, r, hr, h⟩
    cases r with
    | ask j w n =>
      simp only [rAsks, Option.some.injEq] at h
      subst h
      exact ⟨_, hr, by simp [hk]⟩
    | _ => cases h

/-- What the toolbox finds for a key through the carry record is what it finds in the whole
history: `files` are the older files and `S` what their whole history replays to; the newest
file starts from the carry record, which holds what a carry holds of `S` and the finished
requests the older files give, and goes on with `new`. A request is found for the key through
the carry record exactly when it was asked under that key somewhere in the whole history. -/
theorem toolbox_roll_carry_finds_the_requests_of_a_key (tag : Nat → Nat) (k : Nat) (files : List (List RRec))
    (new : List RRec) (S : RState) (id : Nat) (h : rReplay rEmpty files.flatten = .ok S) :
    xFound tag k (rFacts rKeyStep [] 1 files) (rForget S) new id ↔ id ∈ xIds tag k (files.flatten ++ new) := by
  have asked := rReplay_asked _ _ _ id h
  have ended := keeper_roll_carry_names_the_finished_requests files S id h
  have known : ((∃ q, S id = some q ∧ rFinal q.status = true) ∨ (∃ q, (rForget S) id = some q ∧ rFinal q.status = false)) ↔
      (S id).isSome = true := by
    simp only [rForget]
    cases hq : S id with
    | none => simp
    | some q => by_cases hf : rFinal q.status = true <;> simp [rForgetReq, hf]
  rw [xIds_mem, List.filterMap_append, List.mem_append]
  simp only [xFound, ended]
  rw [← or_assoc, known, asked]
  simp [rEmpty]

/-- And each request found stands, in the newest file, where it stands in the whole history:
`t` is what the newest file replays to from the carry record. -/
theorem toolbox_roll_carry_says_where_each_request_stands (files : List (List RRec)) (new : List RRec) (S t : RState)
    (h : rReplay rEmpty files.flatten = .ok S) (hn : rReplay (rForget S) new = .ok t) :
    ∃ T, rReplay rEmpty (files.flatten ++ new) = .ok T ∧ ∀ id, xStatus t id = xStatus T id := by
  have a := keeper_roll_carry_reads_as_the_whole_history files.flatten new S h
  rw [hn] at a
  cases hT : rReplay rEmpty (files.flatten ++ new) with
  | error e => rw [hT] at a; simp [rSeen] at a
  | ok T =>
    rw [hT] at a
    simp only [rSeen, Except.ok.injEq] at a
    exact ⟨T, rfl, fun id => xStatus_alike t T a id⟩

/-- A call that finished in an older file is found through the carry record, with the number of
the file it ended in, and that file holds the record that ended it. -/
theorem toolbox_roll_finished_call_is_found_in_the_carry (files : List (List RRec)) (S : RState) (id : Nat) (q : RReq)
    (h : rReplay rEmpty files.flatten = .ok S) (hq : S id = some q) (hf : rFinal q.status = true) :
    ∃ n, (id, n) ∈ rFacts rKeyStep [] 1 files ∧ 1 ≤ n ∧ ∃ f, files[n - 1]? = some f ∧ id ∈ f.filterMap rEnds := by
  have := (keeper_roll_carry_names_the_finished_requests files S id h).mpr ⟨q, hq, hf⟩
  obtain ⟨⟨j, n⟩, hm, rfl⟩ := List.mem_map.mp this
  exact ⟨n, hm, keeper_roll_carry_names_the_file_it_ended_in files j n hm⟩

/-! The keys without the long carry record (26 Dec 2026, third form). A carry record now names what ended
in the file before it, so the requests of a key that finished earlier are gathered by walking back
through the carry records (Level 4, `keeper_roll_walk_back_gathers_the_same_list`). -/

/-- What the toolbox finds for a key by walking back is what it finds in the whole history. `before` are
the older files but the last, `last` that one, and the newest file starts from the carry record after it:
the open requests that record holds, and `new`. A request is found for the key exactly when it was asked
under that key somewhere in the whole history. -/
theorem toolbox_roll_walk_back_finds_the_requests_of_a_key (tag : Nat → Nat) (k : Nat) (before : List (List RRec))
    (last new : List RRec) (S0 S : RState) (id : Nat) (h0 : rReplay rEmpty before.flatten = .ok S0) (h : rReplay S0 last = .ok S) :
    xFound tag k (((before ++ [last]).zipIdx 1).flatMap (fun f => (f.1.filterMap rEnds).map (fun id => (id, f.2)))) (rKeep false S0 S) new id ↔
      id ∈ xIds tag k ((before ++ [last]).flatten ++ new) := by
  have hS : rReplay rEmpty (before ++ [last]).flatten = .ok S := by
    rw [List.flatten_append, rReplay_append, h0]; simpa using h
  have gathered := keeper_roll_walk_back_gathers_the_same_list [] (before ++ [last])
  simp only [rFacts, List.nil_append, List.length_nil, Nat.zero_add] at gathered
  have opened : (∃ q, rKeep false S0 S id = some q ∧ rFinal q.status = false) ↔ ∃ q, (rForget S) id = some q ∧ rFinal q.status = false := by
    by_cases ho : rOver S0 id = true
    · obtain ⟨q, hq, hf⟩ := rOver_some S0 id ho
      have := rReplay_final last S0 S id q hq hf h
      simp [rKeep, ho, rForget, this, rForgetReq_status, hf]
    · simp [rKeep, ho]
  rw [gathered, ← toolbox_roll_carry_finds_the_requests_of_a_key tag k (before ++ [last]) new S id hS]
  simp only [xFound, opened]

/-- And each request found stands where it stands in the whole history: read from the newest file, or for
one that finished earlier from the carry record that names it. -/
theorem toolbox_roll_walk_back_says_where_each_request_stands {H F : Type} (headOf : RFile H F → H) (step : F → Nat → List RRec → F)
    (all : Nat → Bool) (init : F) (older : List (RFile H F)) (newest : RFile H F) (hm : ∀ n, all (n + 1) = true → all n = true)
    (hu : ∀ n, all n = false → ((rWhole (older ++ [newest])).filterMap rAsks).Nodup)
    (h : rChecks headOf step all init (older ++ [newest])) :
    ∃ t T, rReplay (rStart newest) newest.recs = .ok t ∧ rReplay rEmpty (rWhole (older ++ [newest])) = .ok T ∧
      ∀ id, xStatus (rSees t (rCarries all 1 [] (older ++ [newest]).tail)) id = xStatus T id := by
  obtain ⟨t, T, h1, h2, h3⟩ := keeper_roll_walk_back_sees_the_whole_history headOf step all init older newest hm hu h
  exact ⟨t, T, h1, h2, fun id => xStatus_alike _ _ h3 id⟩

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

/-- Asking twice with the same key records it once: the toolbox's rule, which the kept machine's
keys rely on. -/
theorem kept_key_twice_is_once (log : List Nat) (key : Nat) :
    tAsk (tAsk log key) key = tAsk log key :=
  toolbox_ask_twice_is_once log key

/-! On a log in several files (7 Dec 2026). The records of a machine may be in any of the
files, and a carry record does not hold them. The machine is found by walking back: the newest
file first, then the one before it, and no further than the first file that holds a record of
this machine. (That was the reading of the first form of the carry record. Since the second
form the carry record names the file with the last step, and nothing walks: see `kmRead` below,
which is proved to give what the walk gives.) -/

/-- Where the machine is, read from the files newest first: the last record of the first file
that has one, or the start when no file has any. -/
def kmWalk (m : σ × κ) : List (List (σ × κ)) → σ × κ
  | [] => m
  | f :: older =>
    match f.getLast? with
    | some r => r
    | none => kmWalk m older

theorem kmWalk_newest_first (m : σ × κ) : ∀ (files : List (List (σ × κ))),
    kmWalk m files = files.reverse.flatten.getLastD m := by
  intro files
  induction files with
  | nil => rfl
  | cons f older ih =>
    simp only [kmWalk, List.reverse_cons, List.flatten_append, List.flatten_cons, List.flatten_nil,
      List.append_nil, List.getLastD_eq_getLast?, List.getLast?_append]
    cases f.getLast? with
    | none => simpa [List.getLastD_eq_getLast?] using ih
    | some r => rfl

/-- Walking back through the files finds the last record of the whole log. -/
theorem kept_roll_walk_back_finds_the_last_record (m : σ × κ) (files : List (List (σ × κ))) :
    kmWalk m files.reverse = files.flatten.getLastD m := by
  rw [kmWalk_newest_first, List.reverse_reverse]

/-- A step of the machine on a log in several files is the step on the whole log in one file:
the same event is accepted or refused, and leads to the same state and context. -/
theorem kept_roll_step_is_the_step_on_the_whole_log (t : Table σ ε κ) (m : σ × κ) (es : List ε)
    (files : List (List (σ × κ))) (h : files.flatten = kmLog t m es) (e : ε) :
    mSend t (kmWalk m files.reverse) e = mSend t (mRun t m es) e := by
  rw [kept_roll_walk_back_finds_the_last_record, h, kept_last_record_is_where_the_machine_is]

/-- The walk reads no further back than the first file that holds a record of the machine. -/
theorem kept_roll_walk_stops_at_the_first_record (m : σ × κ) (f : List (σ × κ)) (r : σ × κ)
    (h : f.getLast? = some r) (older older' : List (List (σ × κ))) :
    kmWalk m (f :: older) = r ∧ kmWalk m (f :: older) = kmWalk m (f :: older') := by
  simp [kmWalk, h]

/-- An event recorded under a key in any file, however old, is not recorded again. -/
theorem kept_roll_key_in_an_older_file_is_once (files : List (List Nat)) (key : Nat)
    (h : ∃ f ∈ files, key ∈ f) : tAsk files.flatten key = files.flatten := by
  refine kIngest_known [key] files.flatten ?_
  intro s hs
  simp only [List.mem_singleton] at hs
  subst hs
  exact List.mem_flatten.mpr h

/-! The machine in the carry record (7 Dec 2026, second form of the carry record). Walking back
reads every older file when the machine never moved, and the number of a step and the keys
were read from every file. The carry record now holds, for each machine, the number of the file
with its last step and how many steps there were; the keys of its steps are among the keys the
carry record holds (Level 4). So a machine is read from the newest file, and from at most the
one older file the carry record names. -/

/-- What the carry record after the file `n` holds of a machine: the number of the file with
its last step (none: it never moved) and how many steps it made. `c` is what was carried into
that file and `f` the steps recorded in it. -/
def kmCarry (c : Option Nat × Nat) (n : Nat) (f : List (σ × κ)) : Option Nat × Nat :=
  (if f.isEmpty then c.1 else some n, c.2 + f.length)

/-- What the files give, read from the first on: `c` was carried into the file with the number `n`. -/
def kmCarries : Option Nat × Nat → Nat → List (List (σ × κ)) → Option Nat × Nat
  | c, _, [] => c
  | c, n, f :: rest => kmCarries (kmCarry c n f) (n + 1) rest

/-- Where the machine is, read through the carry record: the last record of the newest file,
or else the last record of the one older file the carry record names, or the start. -/
def kmRead (m : σ × κ) (older : List (List (σ × κ))) (c : Option Nat × Nat) (newest : List (σ × κ)) : σ × κ :=
  match newest.getLast? with
  | some r => r
  | none =>
    match c.1 with
    | none => m
    | some n => ((older[n - 1]?).bind List.getLast?).getD m

theorem kmCarries_spec : ∀ (older : List (List (σ × κ))) (c : Option Nat × Nat) (n : Nat),
    (kmCarries c n older).2 = c.2 + older.flatten.length ∧
    (match (kmCarries c n older).1 with
     | none => c.1 = none ∧ older.flatten = []
     | some j => (c.1 = some j ∧ older.flatten = []) ∨
         (n ≤ j ∧ ∃ f, older[j - n]? = some f ∧ older.flatten.getLast? = f.getLast? ∧ f ≠ [])) := by
  intro older
  induction older with
  | nil => intro c n; cases hc : c.1 <;> simp [kmCarries, hc]
  | cons f0 rest ih =>
    intro c n
    obtain ⟨h1, h2⟩ := ih (kmCarry c n f0) (n + 1)
    simp only [kmCarries]
    refine ⟨by rw [h1]; simp [kmCarry]; omega, ?_⟩
    cases hk : (kmCarries (kmCarry c n f0) (n + 1) rest).1 with
    | none =>
      rw [hk] at h2
      obtain ⟨ha, hb⟩ := h2
      by_cases he : f0 = []
      · subst he; simp [kmCarry] at ha; simp [ha, hb]
      · simp [kmCarry, he] at ha
    | some j =>
      rw [hk] at h2
      rcases h2 with ⟨ha, hb⟩ | ⟨ha, g, hg, hl, hne⟩
      · by_cases he : f0 = []
        · subst he; simp [kmCarry] at ha; exact Or.inl ⟨ha, by simp [hb]⟩
        · simp [kmCarry, he] at ha
          subst ha
          exact Or.inr ⟨Nat.le_refl _, f0, by simp, by simp [hb], he⟩
      · refine Or.inr ⟨by omega, g, ?_, ?_, hne⟩
        · rw [show j - n = (j - (n + 1)) + 1 by omega]; simpa using hg
        · simp only [List.flatten_cons, List.getLast?_append, hl]
          cases hv : g.getLast? with
          | none => exact absurd (List.getLast?_eq_none_iff.mp hv) hne
          | some v => simp

/-- Read through the carry record, the machine is where the last record of the whole log says:
`older` are the older files, the carry record holds what they give, and `newest` is the file
after it. -/
theorem kept_roll_carry_finds_the_last_record (m : σ × κ) (older : List (List (σ × κ))) (newest : List (σ × κ)) :
    kmRead m older (kmCarries (none, 0) 1 older) newest = (older ++ [newest]).flatten.getLastD m := by
  obtain ⟨_, h2⟩ := kmCarries_spec older (none, 0) 1
  simp only [kmRead, List.flatten_append, List.flatten_cons, List.flatten_nil, List.append_nil,
    List.getLastD_eq_getLast?, List.getLast?_append]
  cases hn : newest.getLast? with
  | some r => simp
  | none =>
    cases hk : (kmCarries ((none : Option Nat), 0) 1 older).1 with
    | none =>
      rw [hk] at h2
      simp [h2.2]
    | some j =>
      rw [hk] at h2
      rcases h2 with ⟨ha, _⟩ | ⟨_, g, hg, hl, _⟩
      · cases ha
      · simp [hg, hl]

/-- So a step on a log in several files, read through the carry record, is the step on the
whole log in one file. -/
theorem kept_roll_carry_step_is_the_step_on_the_whole_log (t : Table σ ε κ) (m : σ × κ) (es : List ε)
    (older : List (List (σ × κ))) (newest : List (σ × κ)) (h : (older ++ [newest]).flatten = kmLog t m es) (e : ε) :
    mSend t (kmRead m older (kmCarries (none, 0) 1 older) newest) e = mSend t (mRun t m es) e := by
  rw [kept_roll_carry_finds_the_last_record, h, kept_last_record_is_where_the_machine_is]

/-- The reading is the walk back of the first form, without the walk. -/
theorem kept_roll_carry_read_is_the_walk_back (m : σ × κ) (older : List (List (σ × κ))) (newest : List (σ × κ)) :
    kmRead m older (kmCarries (none, 0) 1 older) newest = kmWalk m (older ++ [newest]).reverse := by
  rw [kept_roll_carry_finds_the_last_record, kept_roll_walk_back_finds_the_last_record]

/-- It reads at most one older file: the one the carry record names. Two logs that agree on the
newest file and on that one file give the same reading, whatever their other files hold. -/
theorem kept_roll_carry_reads_one_older_file (m : σ × κ) (older older' : List (List (σ × κ))) (n k : Nat)
    (newest : List (σ × κ)) (h : older[n - 1]? = older'[n - 1]?) :
    kmRead m older (some n, k) newest = kmRead m older' (some n, k) newest := by
  simp [kmRead, h]

/-- The number of the next step is read from the carry record and the newest file: the steps
the carry record counts and those of the newest file are the steps of the whole log. -/
theorem kept_roll_carry_counts_the_steps (older : List (List (σ × κ))) (newest : List (σ × κ)) :
    (kmCarries (none, 0) 1 older).2 + newest.length = (older ++ [newest]).flatten.length := by
  rw [(kmCarries_spec older (none, 0) 1).1]
  simp

/-- An event under a key: the keys the carry record holds are the keys of every older file, so
a key is known from the carry record and the newest file exactly when it is in the whole log,
and an event recorded under it in any file is not recorded again. -/
theorem kept_roll_carry_knows_the_keys (files : List (List Nat)) (carried newest : List Nat) (key : Nat)
    (hc : ∀ k, k ∈ carried ↔ ∃ f ∈ files, k ∈ f) :
    ((key ∈ carried ∨ key ∈ newest) ↔ key ∈ (files ++ [newest]).flatten) ∧
      ((key ∈ carried ∨ key ∈ newest) → tAsk (files ++ [newest]).flatten key = (files ++ [newest]).flatten) := by
  have hiff : (key ∈ carried ∨ key ∈ newest) ↔ key ∈ (files ++ [newest]).flatten := by
    rw [hc]
    simp [List.mem_flatten]
  refine ⟨hiff, fun h => kept_roll_key_in_an_older_file_is_once _ key ?_⟩
  exact List.mem_flatten.mp (hiff.mp h)

/-! The machine without the long carry record (26 Dec 2026, third form). A carry record now names what
ended in the file before it, the steps of a machine among them. Walking back through the carry records,
the first that names a step of the machine gives the file of its last step, and the steps they name are
counted. -/

/-- What the walk gathers, from the carry records given newest first, each with what its own file gave:
the first number of a file, and the sum of the steps. -/
def kmGather : List (Option Nat × Nat) → Option Nat × Nat
  | [] => (none, 0)
  | c :: older => (c.1.or (kmGather older).1, (kmGather older).2 + c.2)

/-- What the walk gathers is what a carry record of the second form held: that of the newest record of the
second form (`c`, after the files `old`), and then what each later file gave alone. So a machine read by
walking back is read as before: `kept_roll_carry_finds_the_last_record`,
`kept_roll_carry_step_is_the_step_on_the_whole_log` and `kept_roll_carry_counts_the_steps` hold of it. -/
theorem kept_roll_walk_back_gathers_what_the_carry_held (old later : List (List (σ × κ))) :
    kmGather (((later.zipIdx (old.length + 1)).map (fun f => kmCarry (none, 0) f.2 f.1)).reverse ++ [kmCarries (none, 0) 1 old]) =
      kmCarries (none, 0) 1 (old ++ later) := by
  have one : ∀ (c : Option Nat × Nat) (n : Nat) (f : List (σ × κ)),
      ((kmCarry (none, 0) n f).1.or c.1, c.2 + (kmCarry (none, 0) n f).2) = kmCarry c n f := by
    intro c n f; cases f <;> simp [kmCarry]
  have snoc : ∀ (xs : List (List (σ × κ))) (c : Option Nat × Nat) (n : Nat) (f : List (σ × κ)),
      kmCarries c n (xs ++ [f]) = kmCarry (kmCarries c n xs) (n + xs.length) f := by
    intro xs
    induction xs with
    | nil => intro c n f; rfl
    | cons x xs ih => intro c n f; simp only [List.cons_append, kmCarries, ih, List.length_cons]; congr 1; omega
  have go : ∀ (rev : List (List (σ × κ))),
      kmGather (((rev.reverse.zipIdx (old.length + 1)).map (fun f => kmCarry (none, 0) f.2 f.1)).reverse ++ [kmCarries (none, 0) 1 old]) =
        kmCarries (none, 0) 1 (old ++ rev.reverse) := by
    intro rev
    induction rev with
    | nil => simp [kmGather]
    | cons f rest ih =>
      rw [List.reverse_cons, List.zipIdx_append, List.map_append, List.reverse_append]
      simp only [List.zipIdx_singleton, List.map_cons, List.map_nil, List.reverse_singleton, List.cons_append, kmGather]
      rw [← List.append_assoc, snoc, one]
      congr 1
      simp only [List.length_append, List.length_reverse]
      omega
  have := go later.reverse
  rwa [List.reverse_reverse] at this

end keptMachine


/-! ## agent: a tool that is not allowed never runs, the budget and the step limit hold before every call

A plan is a list of tools, one per step, run in order. Before every call of a tool the agent asks:
is the tool allowed (the allowlist and the denylist together), would one more call pass the step
limit, would its cost pass the cost limit. A refused tool, a step past the limit or a cost past it
ends the run there, before the call. A call can fail; a step is tried up to `tries` times, and every
try is a call: it counts as a step and costs the tool's cost. Whether a call fails is given: it
depends on the tool and on how many calls of that tool came before. Planning, memory, events and
time are outside the model.
-/

section agent

structure AgCfg where
  allowed : Nat → Bool
  cost : Nat → Nat
  maxCost : Nat
  maxSteps : Nat
  tries : Nat
  fails : Nat → Nat → Bool

inductive AgEnd where
  | ok
  | denied (t : Nat)
  | overCost
  | overSteps
  | failed (t : Nat)
  deriving DecidableEq

structure AgSt where
  calls : List Nat
  spent : Nat

def agCalls (st : AgSt) (t : Nat) : Nat := (st.calls.filter (· == t)).length

def agCall (c : AgCfg) (st : AgSt) (t : Nat) : AgSt := ⟨st.calls ++ [t], st.spent + c.cost t⟩

/-- The tries of one step: `none` when a call succeeded, else why the run ends. -/
def agTry (c : AgCfg) : Nat → Nat → AgSt → AgSt × Option AgEnd
  | 0, t, st => (st, some (.failed t))
  | k + 1, t, st =>
    if c.maxSteps < st.calls.length + 1 then (st, some .overSteps)
    else if c.maxCost < st.spent + c.cost t then (st, some .overCost)
    else if c.fails t (agCalls st t) then agTry c k t (agCall c st t)
    else (agCall c st t, none)

def agRun (c : AgCfg) : List Nat → AgSt → AgSt × AgEnd
  | [], st => (st, .ok)
  | t :: ts, st =>
    if c.allowed t then
      match agTry c c.tries t st with
      | (st', none) => agRun c ts st'
      | (st', some e) => (st', e)
    else (st, .denied t)

def agStart : AgSt := ⟨[], 0⟩

theorem ag_try_calls_tool (c : AgCfg) : ∀ (k t : Nat) (st : AgSt),
    ∃ n, (agTry c k t st).1.calls = st.calls ++ List.replicate n t ∧ n ≤ k := by
  intro k
  induction k with
  | zero => intro t st; exact ⟨0, by simp [agTry], Nat.le_refl _⟩
  | succ k ih =>
    intro t st
    unfold agTry
    split
    · exact ⟨0, by simp, Nat.zero_le _⟩
    · split
      · exact ⟨0, by simp, Nat.zero_le _⟩
      · split
        · obtain ⟨n, h, hn⟩ := ih t (agCall c st t)
          refine ⟨n + 1, ?_, by omega⟩
          rw [h]; simp [agCall, List.replicate_succ]
        · exact ⟨1, by simp [agCall], by omega⟩

/-- A tool that is not allowed never runs: every call in a run is of an allowed tool. -/
theorem agent_denied_never_runs (c : AgCfg) : ∀ (ts : List Nat) (st : AgSt),
    (∀ t ∈ st.calls, c.allowed t = true) → ∀ t ∈ (agRun c ts st).1.calls, c.allowed t = true := by
  intro ts
  induction ts with
  | nil => intro st h; exact h
  | cons x xs ih =>
    intro st h
    unfold agRun
    split
    · rename_i hx
      obtain ⟨n, hc, _⟩ := ag_try_calls_tool c c.tries x st
      have h' : ∀ t ∈ (agTry c c.tries x st).1.calls, c.allowed t = true := by
        rw [hc]; intro t ht
        rcases List.mem_append.mp ht with ht | ht
        · exact h t ht
        · rw [List.eq_of_mem_replicate ht]; exact hx
      split
      · rename_i st' heq
        have : st' = (agTry c c.tries x st).1 := by rw [heq]
        subst this; exact ih _ h'
      · rename_i st' e heq
        have : st' = (agTry c c.tries x st).1 := by rw [heq]
        subst this; exact h'
    · exact h

theorem ag_try_budget (c : AgCfg) : ∀ (k t : Nat) (st : AgSt), st.spent ≤ c.maxCost → st.calls.length ≤ c.maxSteps →
    (agTry c k t st).1.spent ≤ c.maxCost ∧ (agTry c k t st).1.calls.length ≤ c.maxSteps := by
  intro k
  induction k with
  | zero => intro t st h1 h2; exact ⟨h1, h2⟩
  | succ k ih =>
    intro t st h1 h2
    unfold agTry
    split
    · exact ⟨h1, h2⟩
    · rename_i hs
      split
      · exact ⟨h1, h2⟩
      · rename_i hc
        have b1 : (agCall c st t).spent ≤ c.maxCost := by simp [agCall]; omega
        have b2 : (agCall c st t).calls.length ≤ c.maxSteps := by simp [agCall]; omega
        split
        · exact ih t _ b1 b2
        · exact ⟨b1, b2⟩

/-- The budget holds before every call: a run never spends more than the cost limit and never
makes more calls than the step limit. -/
theorem agent_within_budget (c : AgCfg) : ∀ (ts : List Nat) (st : AgSt), st.spent ≤ c.maxCost →
    st.calls.length ≤ c.maxSteps →
    (agRun c ts st).1.spent ≤ c.maxCost ∧ (agRun c ts st).1.calls.length ≤ c.maxSteps := by
  intro ts
  induction ts with
  | nil => intro st h1 h2; exact ⟨h1, h2⟩
  | cons x xs ih =>
    intro st h1 h2
    unfold agRun
    split
    · obtain ⟨b1, b2⟩ := ag_try_budget c c.tries x st h1 h2
      split
      · rename_i st' heq
        have : st' = (agTry c c.tries x st).1 := by rw [heq]
        subst this; exact ih _ b1 b2
      · rename_i st' e heq
        have : st' = (agTry c c.tries x st).1 := by rw [heq]
        subst this; exact ⟨b1, b2⟩
    · exact ⟨h1, h2⟩

theorem ag_try_spent (c : AgCfg) : ∀ (k t : Nat) (st : AgSt), st.spent = (st.calls.map c.cost).sum →
    (agTry c k t st).1.spent = ((agTry c k t st).1.calls.map c.cost).sum := by
  intro k
  induction k with
  | zero => intro t st h; simpa [agTry] using h
  | succ k ih =>
    intro t st h
    have hc : (agCall c st t).spent = ((agCall c st t).calls.map c.cost).sum := by simp [agCall, h]
    unfold agTry
    split
    · exact h
    · split
      · exact h
      · split
        · exact ih t _ hc
        · exact hc

/-- What is spent is what the calls cost: every try costs, the failed ones too. -/
theorem agent_spent_is_the_calls (c : AgCfg) : ∀ (ts : List Nat) (st : AgSt),
    st.spent = (st.calls.map c.cost).sum → (agRun c ts st).1.spent = ((agRun c ts st).1.calls.map c.cost).sum := by
  intro ts
  induction ts with
  | nil => intro st h; exact h
  | cons x xs ih =>
    intro st h
    have step : (agTry c c.tries x st).1.spent = ((agTry c c.tries x st).1.calls.map c.cost).sum :=
      ag_try_spent c c.tries x st h
    unfold agRun
    split
    · split
      · rename_i st' heq
        have : st' = (agTry c c.tries x st).1 := by rw [heq]
        subst this; exact ih _ step
      · rename_i st' e heq
        have : st' = (agTry c c.tries x st).1 := by rw [heq]
        subst this; exact step
    · exact h

/-- A step is tried at most `tries` times. -/
theorem agent_tries_bounded (c : AgCfg) (t : Nat) (st : AgSt) :
    ∃ n, (agTry c c.tries t st).1.calls = st.calls ++ List.replicate n t ∧ n ≤ c.tries :=
  ag_try_calls_tool c c.tries t st

/-- A refused tool ends the run before anything of it, or after it, runs. -/
theorem agent_denied_ends_the_run (c : AgCfg) (t : Nat) (ts : List Nat) (st : AgSt) (h : c.allowed t = false) :
    agRun c (t :: ts) st = (st, .denied t) := by
  simp [agRun, h]

end agent


/-! ## cli-tool: `--` ends the options, an unknown option is a usage error, the command is the
longest path, an option belongs to its command, exit codes 0, 1 and 2

The command line is read left to right. `--` ends the options: every token after it is an
argument. `--help` or `-h` asks for the help. `--name=value` and `--name value` give an option its
value; `-x` is the short name; a flag takes no value. A token that starts with `-` and is not one of
these (`-` alone is an argument) is an unknown option. An unknown option, a flag given a value or a
missing value is a usage error, and so is the first of these or the help that comes first. The
words that are not options are the command path, as long as each is a subcommand of the one before
(the first a top command), then the arguments. An option belongs to every command (global) or to one
command, and is a usage error unless its command is on the path; an option the path requires and
that is missing is a usage error. The handler runs only then: exit 0 when it succeeds, 1 when it
fails; the help exits 0, a usage error 2.
-/

section clitool

structure COpt where
  long : String
  short : String
  flag : Bool
  scope : Option Nat
  required : Bool

structure CCmd where
  name : String
  parent : Option Nat

structure CCfg where
  opts : List COpt
  cmds : List CCmd

inductive CTok where
  | word (w : String)
  | opt (o : Nat) (v : Option String)
  | dashdash
  | help
  | unknown

def cFindLong (c : CCfg) (n : String) : Option Nat := c.opts.findIdx? (·.long == n)
def cFindShort (c : CCfg) (n : String) : Option Nat := c.opts.findIdx? (·.short == n)

/-- What a token is, when it stands where an option may be. -/
def cClassify (c : CCfg) (s : String) : CTok :=
  if s = "--" then .dashdash
  else if s = "--help" ∨ s = "-h" then .help
  else if s.startsWith "--" then
    match (s.drop 2).toString.splitOn "=" with
    | [n] => match cFindLong c n with
      | some o => .opt o none
      | none => .unknown
    | n :: v => match cFindLong c n with
      | some o => .opt o (some ("=".intercalate v))
      | none => .unknown
    | [] => .unknown
  else if s.startsWith "-" ∧ s ≠ "-" then
    match cFindShort c (s.drop 1).toString with
    | some o => .opt o none
    | none => .unknown
  else .word s

def cFlag (c : CCfg) (o : Nat) : Bool := (c.opts.getD o ⟨"", "", false, none, false⟩).flag

inductive CParsed where
  | ok (words : List String) (given : List (Nat × String))
  | help
  | usage

def cCons (w : Option String) (g : Option (Nat × String)) : CParsed → CParsed
  | .ok ws gs => .ok (w.toList ++ ws) (g.toList ++ gs)
  | p => p

/-- The tokens, left to right; `true` once `--` was seen. -/
def cParse (c : CCfg) : Bool → List String → CParsed
  | _, [] => .ok [] []
  | true, s :: ss => cCons (some s) none (cParse c true ss)
  | false, s :: ss =>
    match cClassify c s with
    | .dashdash => cParse c true ss
    | .help => .help
    | .unknown => .usage
    | .word w => cCons (some w) none (cParse c false ss)
    | .opt o (some v) => if cFlag c o then .usage else cCons none (some (o, v)) (cParse c false ss)
    | .opt o none =>
      if cFlag c o then cCons none (some (o, "true")) (cParse c false ss)
      else match ss with
        | [] => .usage
        | v :: rest => cCons none (some (o, v)) (cParse c false rest)

def cChild (c : CCfg) (p : Option Nat) (w : String) : Option Nat :=
  c.cmds.findIdx? (fun k => k.name == w && k.parent == p)

/-- The longest command path the words give, from the command `p`, and the rest. -/
def cWalk (c : CCfg) (p : Nat) : List String → List Nat × List String
  | [] => ([], [])
  | w :: ws => match cChild c (some p) w with
    | some k => Prod.map (k :: ·) id (cWalk c k ws)
    | none => ([], w :: ws)

def cResolve (c : CCfg) : List String → Option (List Nat × List String)
  | [] => none
  | w :: ws => (cChild c none w).map fun k => Prod.map (k :: ·) id (cWalk c k ws)

def cScoped (c : CCfg) (path : List Nat) (o : Nat) : Bool :=
  match (c.opts.getD o ⟨"", "", false, none, false⟩).scope with
  | none => true
  | some k => path.contains k

def cMissing (c : CCfg) (path : List Nat) (given : List (Nat × String)) : Bool :=
  (List.range c.opts.length).any fun o =>
    (c.opts.getD o ⟨"", "", false, none, false⟩).required && cScoped c path o && !given.any (·.1 == o)

inductive COut where
  | help
  | usage
  | ran (path : List Nat) (given : List (Nat × String)) (args : List String)

def cRun (c : CCfg) (argv : List String) : COut :=
  match cParse c false argv with
  | .help => .help
  | .usage => .usage
  | .ok ws given =>
    match cResolve c ws with
    | none => .usage
    | some (path, args) =>
      if given.all (fun g => cScoped c path g.1) && !cMissing c path given then .ran path given args else .usage

/-- The exit code, with `fails` telling whether the handler fails on its arguments. -/
def cExit (fails : List String → Bool) : COut → Nat
  | .help => 0
  | .usage => 2
  | .ran _ _ args => if fails args then 1 else 0

/-- After `--`, every token is an argument, whatever it looks like. -/
theorem cli_after_dashdash_all_words (c : CCfg) (ss : List String) : cParse c true ss = .ok ss [] := by
  induction ss with
  | nil => rfl
  | cons s ss ih => simp [cParse, ih, cCons]

/-- An unknown option is a usage error. -/
theorem cli_unknown_is_usage (c : CCfg) (s : String) (ss : List String) (h : cClassify c s = .unknown) :
    cParse c false (s :: ss) = .usage := by
  simp [cParse, h]

/-- `--name=value` is `--name value`, for an option that takes a value. -/
theorem cli_eq_is_space (c : CCfg) (s n v : String) (ss : List String) (o : Nat)
    (h1 : cClassify c s = .opt o (some v)) (h2 : cClassify c n = .opt o none) (hf : cFlag c o = false) :
    cParse c false (s :: ss) = cParse c false (n :: v :: ss) := by
  simp [cParse, h1, h2, hf]

theorem cli_getLastD_cons (k d : Nat) : ∀ L : List Nat, (k :: L).getLastD d = L.getLastD k := by
  intro L
  induction L generalizing k with
  | nil => rfl
  | cons y ys ih => simp only [List.getLastD] at *; simp

theorem cli_walk_longest (c : CCfg) : ∀ (ws : List String) (p : Nat) (w : String) (rest : List String),
    (cWalk c p ws).2 = w :: rest → cChild c (some ((cWalk c p ws).1.getLastD p)) w = none := by
  intro ws
  induction ws with
  | nil => intro p w rest h; simp [cWalk] at h
  | cons x xs ih =>
    intro p w rest h
    cases hk : cChild c (some p) x with
    | none =>
      simp only [cWalk, hk] at h ⊢
      simp at h; obtain ⟨rfl, rfl⟩ := h; simpa using hk
    | some k =>
      simp only [cWalk, hk, Prod.map] at h ⊢
      rw [cli_getLastD_cons]; exact ih k w rest h

/-- The command is the longest path: the first argument is not a subcommand of the last command. -/
theorem cli_route_longest (c : CCfg) (ws : List String) (path : List Nat) (w : String) (rest : List String)
    (h : cResolve c ws = some (path, w :: rest)) : cChild c (some (path.getLastD 0)) w = none := by
  cases ws with
  | nil => simp [cResolve] at h
  | cons x xs =>
    cases hk : cChild c none x with
    | none => simp [cResolve, hk] at h
    | some k =>
      simp only [cResolve, hk, Option.map_some, Option.some.injEq, Prod.map, Prod.mk.injEq] at h
      obtain ⟨rfl, hr⟩ := h
      rw [cli_getLastD_cons]; exact cli_walk_longest c xs k w rest hr

/-- The handler runs only with options that belong to the path and with every required one. -/
theorem cli_ran_is_valid (c : CCfg) (argv : List String) (path : List Nat) (given : List (Nat × String))
    (args : List String) (h : cRun c argv = .ran path given args) :
    (∀ g ∈ given, cScoped c path g.1 = true) ∧ cMissing c path given = false := by
  unfold cRun at h
  split at h
  · simp at h
  · simp at h
  · split at h
    · simp at h
    · split at h
      · rename_i hv
        simp only [COut.ran.injEq] at h
        obtain ⟨rfl, rfl, rfl⟩ := h
        simp only [Bool.and_eq_true, List.all_eq_true, Bool.not_eq_true'] at hv
        exact ⟨hv.1, hv.2⟩
      · simp at h

/-- Exit codes: 2 for a usage error and nothing else; 1 only when the handler ran on a valid
command line and failed. -/
theorem cli_exit_codes (fails : List String → Bool) (o : COut) :
    (cExit fails o = 2 ↔ o = .usage) ∧ (cExit fails o = 1 → ∃ p g a, o = .ran p g a ∧ fails a = true) := by
  cases o with
  | help => simp [cExit]
  | usage => simp [cExit]
  | ran p g a =>
    constructor
    · simp only [cExit]; split <;> simp
    · intro h; refine ⟨p, g, a, rfl, ?_⟩
      simp only [cExit] at h; split at h <;> simp_all

end clitool


/-! ## web-service: parts start in order and a failed start undoes itself, stop reaches every part
in reverse, health is degraded while any part is unwell

A service is a row of parts. Start starts them in order; if one fails, the parts it had started are
stopped, last first, and the service is not running. Stop stops every started part, last first,
even when one of them fails to stop; then nothing is running. Start while running and stop while
stopped do nothing. Health: stopped while the service is not running, healthy while it runs and
every part is well, degraded while it runs and some part is not. Whether a start or a stop of a part
fails is given: it depends on the part and on how many times it was started or stopped before.
-/

section webservice

inductive WCall where
  | start (i : Nat)
  | stop (i : Nat)
  deriving DecidableEq

structure WCfg where
  parts : Nat
  startFails : Nat → Nat → Bool
  stopFails : Nat → Nat → Bool

structure WSt where
  running : Bool
  started : List Nat
  calls : List WCall
  unwell : List Nat

def wCount (st : WSt) (c : WCall) : Nat := (st.calls.filter (· == c)).length

/-- Stop the given parts, in the order given, whatever fails; true when all stopped. -/
def wStopAll (c : WCfg) : List Nat → WSt → WSt × Bool
  | [], st => (st, true)
  | i :: is, st =>
    ((wStopAll c is { st with calls := st.calls ++ [.stop i] }).1,
     (wStopAll c is { st with calls := st.calls ++ [.stop i] }).2 && !c.stopFails i (wCount st (.stop i)))

/-- Start parts `i`, `i+1`, ... (`n` of them); on a failure, stop the started ones, last first. -/
def wStartFrom (c : WCfg) : Nat → Nat → WSt → WSt × Bool
  | 0, _, st => ({ st with running := true }, true)
  | n + 1, i, st =>
    if c.startFails i (wCount st (.start i)) then
      ({ (wStopAll c st.started.reverse { st with calls := st.calls ++ [.start i] }).1 with started := [], running := false }, false)
    else wStartFrom c n (i + 1) { st with calls := st.calls ++ [.start i], started := st.started ++ [i] }

def wStart (c : WCfg) (st : WSt) : WSt × Bool :=
  if st.running then (st, true) else wStartFrom c c.parts 0 { st with started := [] }

def wStop (c : WCfg) (st : WSt) : WSt × Bool :=
  if st.running then
    ({ (wStopAll c st.started.reverse st).1 with started := [], running := false }, (wStopAll c st.started.reverse st).2)
  else (st, true)

inductive WHealth where
  | healthy
  | degraded
  | stopped
  deriving DecidableEq

def wHealth (st : WSt) : WHealth :=
  if !st.running then .stopped
  else if st.started.any (fun i => st.unwell.contains i) then .degraded
  else .healthy

theorem ws_stop_all_calls (c : WCfg) : ∀ (is : List Nat) (st : WSt),
    (wStopAll c is st).1.calls = st.calls ++ is.map WCall.stop ∧
    (wStopAll c is st).1.started = st.started ∧ (wStopAll c is st).1.running = st.running := by
  intro is
  induction is with
  | nil => intro st; simp [wStopAll]
  | cons i is ih =>
    intro st
    obtain ⟨h1, h2, h3⟩ := ih { st with calls := st.calls ++ [.stop i] }
    simp only [wStopAll]
    refine ⟨?_, h2, h3⟩
    rw [h1]; simp

/-- Stop reaches every started part, last first, whatever fails; then nothing is running. -/
theorem ws_stop_reverse_all (c : WCfg) (st : WSt) (h : st.running = true) :
    (wStop c st).1.calls = st.calls ++ st.started.reverse.map WCall.stop ∧
    (wStop c st).1.started = [] ∧ (wStop c st).1.running = false := by
  obtain ⟨h1, _, _⟩ := ws_stop_all_calls c st.started.reverse st
  simp only [wStop, h, if_true]
  exact ⟨h1, trivial, trivial⟩

theorem ws_start_from (c : WCfg) : ∀ (n i : Nat) (st : WSt), st.started = (List.range i) → (∀ j, j ∈ st.started → j < i) →
    ((wStartFrom c n i st).2 = true →
      (wStartFrom c n i st).1.running = true ∧
      (wStartFrom c n i st).1.started = List.range (i + n) ∧
      (wStartFrom c n i st).1.calls = st.calls ++ (List.range' i n).map WCall.start) ∧
    ((wStartFrom c n i st).2 = false →
      (wStartFrom c n i st).1.running = false ∧ (wStartFrom c n i st).1.started = [] ∧
      ∃ k, k < n ∧ (wStartFrom c n i st).1.calls =
        st.calls ++ (List.range' i (k + 1)).map WCall.start ++ (List.range (i + k)).reverse.map WCall.stop) := by
  intro n
  induction n with
  | zero => intro i st hs _; simp [wStartFrom, hs]
  | succ n ih =>
    intro i st hs hlt
    unfold wStartFrom
    split
    · obtain ⟨h1, _, _⟩ := ws_stop_all_calls c st.started.reverse { st with calls := st.calls ++ [.start i] }
      refine ⟨fun h => by simp at h, fun _ => ⟨rfl, rfl, 0, by omega, ?_⟩⟩
      show (wStopAll c st.started.reverse { st with calls := st.calls ++ [.start i] }).1.calls = _
      rw [h1, hs]; simp
    · have hs' : (st.started ++ [i]) = List.range (i + 1) := by rw [hs, List.range_succ]
      obtain ⟨a, b⟩ := ih (i + 1) { st with calls := st.calls ++ [.start i], started := st.started ++ [i] } hs'
        (by intro j hj; rw [hs'] at hj; simpa using hj)
      refine ⟨fun h => ?_, fun h => ?_⟩
      · obtain ⟨r1, r2, r3⟩ := a h
        refine ⟨r1, by rw [r2]; congr 1; omega, ?_⟩
        rw [r3]; simp [List.range'_succ]
      · obtain ⟨r1, r2, k, hk, r3⟩ := b h
        refine ⟨r1, r2, k + 1, by omega, ?_⟩
        rw [r3]; simp [List.range'_succ, Nat.add_assoc, Nat.add_comm 1 k]

/-- A start that succeeds started every part, in order, once. A start that fails at part `k`
started parts `0 … k`, then stopped `k-1 … 0`, last first: nothing is left running. -/
theorem ws_start_in_order_or_undone (c : WCfg) (st : WSt) (h : st.running = false) :
    ((wStart c st).2 = true → (wStart c st).1.running = true ∧ (wStart c st).1.started = List.range c.parts ∧
      (wStart c st).1.calls = st.calls ++ (List.range c.parts).map WCall.start) ∧
    ((wStart c st).2 = false → (wStart c st).1.running = false ∧ (wStart c st).1.started = [] ∧
      ∃ k, k < c.parts ∧ (wStart c st).1.calls =
        st.calls ++ (List.range (k + 1)).map WCall.start ++ (List.range k).reverse.map WCall.stop) := by
  obtain ⟨a, b⟩ := ws_start_from c c.parts 0 { st with started := [] } (by simp) (by simp)
  simp only [h] at a b
  simp only [wStart, h, Bool.false_eq_true, if_false]
  refine ⟨fun hh => ?_, fun hh => ?_⟩
  · obtain ⟨r1, r2, r3⟩ := a hh
    exact ⟨r1, by simpa using r2, by rw [r3, List.range_eq_range']⟩
  · obtain ⟨r1, r2, k, hk, r3⟩ := b hh
    refine ⟨r1, r2, k, hk, ?_⟩
    rw [r3]; simp [List.range_eq_range']

/-- Start while running and stop while stopped change nothing. -/
theorem ws_start_stop_idempotent (c : WCfg) (st : WSt) :
    (st.running = true → wStart c st = (st, true)) ∧ (st.running = false → wStop c st = (st, true)) := by
  refine ⟨fun h => by simp [wStart, h], fun h => by simp [wStop, h]⟩

/-- Health is stopped exactly while the service is not running, and never healthy while a started
part is unwell. -/
theorem ws_health (st : WSt) :
    (wHealth st = .stopped ↔ st.running = false) ∧
    (st.running = true → (∃ i ∈ st.started, i ∈ st.unwell) → wHealth st = .degraded) := by
  refine ⟨?_, fun hr ⟨i, hi, hu⟩ => ?_⟩
  · unfold wHealth
    cases hr : st.running <;> simp
    split <;> simp
  · have : st.started.any (fun i => st.unwell.contains i) = true := List.any_eq_true.mpr ⟨i, hi, by simpa using hu⟩
    simp only [wHealth, hr, Bool.not_true, Bool.false_eq_true, if_false, this, if_true]

end webservice

end Uncode.L5
