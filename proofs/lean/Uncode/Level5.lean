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

end toolbox

end Uncode.L5
