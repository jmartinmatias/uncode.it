import Uncode.Level1

/-!
# uncode.it, level 2, started: record, result, option, validator, circuit-breaker, fetcher, pool, scheduler

The file opens with record. Each later brick has its own section, with a note at its top on
what its model covers. The fetcher section is proved from the level 1 retry and timeout theorems.

## record

A decision record log: entries that say who did what, under which rule, and when, kept in a
level 1 chain. The chain's own proofs (an edit shows) are in `Level1.lean`. Here are the rules
the record layer adds: only well-formed records get in, and time never goes backwards.

The log is modelled newest first. `good` stands for "is a well-formed record" and `time` for its
`when`; the code compares UTC texts of one fixed shape, which order the same way as numbers.
-/

namespace Uncode.L2

universe u
variable {E : Type u}

/-- Time of the newest entry, or 0 for the empty log. -/
def lastTime (time : E → Nat) : List E → Nat
  | [] => 0
  | e :: _ => time e

/-- Add an entry: refused unless it is a good record and not dated before the newest one. -/
def add (good : E → Bool) (time : E → Nat) (log : List E) (e : E) : Option (List E) :=
  if good e = true ∧ lastTime time log ≤ time e then some (e :: log) else none

/-- Each entry is dated no earlier than the one before it (the list is newest first). -/
def Ordered (time : E → Nat) : List E → Prop
  | [] => True
  | [_] => True
  | a :: b :: rest => time b ≤ time a ∧ Ordered time (b :: rest)

/-- A good log: every entry is a good record, and time never goes backwards. -/
def Good (good : E → Bool) (time : E → Nat) (log : List E) : Prop :=
  (∀ e ∈ log, good e = true) ∧ Ordered time log

theorem record_empty_good (good : E → Bool) (time : E → Nat) : Good good time [] :=
  ⟨fun _ h => absurd h (List.not_mem_nil), trivial⟩

/-- An accepted entry goes on as the newest (the head of the list, which keeps the newest first)
and nothing before it changes. -/
theorem record_add_appends (good : E → Bool) (time : E → Nat) (log log' : List E) (e : E)
    (h : add good time log e = some log') : log' = e :: log := by
  unfold add at h
  split at h
  · exact (Option.some.inj h).symm
  · cases h

/-- Adding to a good log gives a good log: the step by which every log made only with `add`,
from a good start, stays good. -/
theorem record_add_keeps_good (good : E → Bool) (time : E → Nat) (log log' : List E) (e : E)
    (hg : Good good time log) (h : add good time log e = some log') : Good good time log' := by
  unfold add at h
  split at h
  · rename_i hc
    cases Option.some.inj h
    refine ⟨?_, ?_⟩
    · intro x hx
      cases hx with
      | head => exact hc.1
      | tail _ hx => exact hg.1 x hx
    · cases log with
      | nil => trivial
      | cons b rest => exact ⟨hc.2, hg.2⟩
  · cases h

/-- A good record dated no earlier than the newest one always gets in, equal times included. -/
theorem record_add_accepts (good : E → Bool) (time : E → Nat) (log : List E) (e : E)
    (hg : good e = true) (ht : lastTime time log ≤ time e) : add good time log e = some (e :: log) := by
  simp [add, hg, ht]

/-- Something that is not a good record never gets in. -/
theorem record_add_refuses (good : E → Bool) (time : E → Nat) (log : List E) (e : E)
    (hb : good e = false) : add good time log e = none := by
  simp [add, hb]

/-- An entry dated before the newest one never gets in. -/
theorem record_add_refuses_the_past (good : E → Bool) (time : E → Nat) (log : List E) (e : E)
    (hb : time e < lastTime time log) : add good time log e = none := by
  have : ¬ lastTime time log ≤ time e := Nat.not_le.mpr hb
  simp [add, this]

/-- In an ordered log the newest entry carries the latest time of all. -/
theorem record_newest_is_latest (time : E → Nat) (log : List E) (h : Ordered time log) :
    ∀ e ∈ log, time e ≤ lastTime time log := by
  induction log with
  | nil => intro e he; cases he
  | cons a rest ih =>
    intro e he
    cases he with
    | head => exact Nat.le_refl _
    | tail _ he =>
      cases rest with
      | nil => cases he
      | cons b rest' =>
        exact Nat.le_trans (ih h.2 e he) h.1

/-! ## result: success or failure, as a value

A result is `ok a` or `err e`. Nothing here can throw, so "the error short-circuits" is a plain
equation: on an error, the answer does not depend on the function at all. -/

section result

variable {α β γ ε φ ρ : Type}

inductive Res (α ε : Type) where
  | ok (a : α)
  | err (e : ε)

namespace Res

def isOk : Res α ε → Bool
  | ok _ => true
  | err _ => false

def isErr : Res α ε → Bool
  | ok _ => false
  | err _ => true

def map (r : Res α ε) (f : α → β) : Res β ε :=
  match r with
  | ok a => ok (f a)
  | err e => err e

def mapErr (r : Res α ε) (f : ε → φ) : Res α φ :=
  match r with
  | ok a => ok a
  | err e => err (f e)

def flatMap (r : Res α ε) (f : α → Res β ε) : Res β ε :=
  match r with
  | ok a => f a
  | err e => err e

def flatMapErr (r : Res α ε) (f : ε → Res α φ) : Res α φ :=
  match r with
  | ok a => ok a
  | err e => f e

def fold (r : Res α ε) (whenErr : ε → ρ) (whenOk : α → ρ) : ρ :=
  match r with
  | ok a => whenOk a
  | err e => whenErr e

def unwrapOr (r : Res α ε) (d : α) : α :=
  match r with
  | ok a => a
  | err _ => d

/-- All of them, in order, or the first error. -/
def all : List (Res α ε) → Res (List α) ε
  | [] => ok []
  | ok a :: rest => (all rest).map (a :: ·)
  | err e :: _ => err e

end Res

open Res

/-- A result is a success or a failure, never both and never neither. -/
theorem result_ok_or_err_not_both (r : Res α ε) : r.isOk = !r.isErr := by
  cases r <;> rfl

/-- Mapping with "do nothing" changes nothing. -/
theorem result_map_identity (r : Res α ε) : r.map id = r := by
  cases r <;> rfl

/-- Two maps in a row are one map with both steps. -/
theorem result_map_composes (r : Res α ε) (f : α → β) (g : β → γ) :
    (r.map f).map g = r.map (fun x => g (f x)) := by
  cases r <;> rfl

/-- An error passes through map untouched, whatever the function is: the function is not used. -/
theorem result_map_error_passes_through (e : ε) (f g : α → β) :
    (err e : Res α ε).map f = err e ∧ (err e : Res α ε).map f = (err e : Res α ε).map g :=
  ⟨rfl, rfl⟩

/-- mapErr leaves a success alone, and with "do nothing" changes nothing. -/
theorem result_mapErr_identity_and_ok (r : Res α ε) (a : α) (f : ε → φ) :
    r.mapErr id = r ∧ (ok a : Res α ε).mapErr f = ok a := by
  cases r <;> exact ⟨rfl, rfl⟩

/-- Two mapErrs in a row are one with both steps. -/
theorem result_mapErr_composes (r : Res α ε) (f : ε → φ) (g : φ → ρ) :
    (r.mapErr f).mapErr g = r.mapErr (fun x => g (f x)) := by
  cases r <;> rfl

/-- Changing the value and changing the error do not get in each other's way. -/
theorem result_map_and_mapErr_commute (r : Res α ε) (f : α → β) (g : ε → φ) :
    (r.mapErr g).map f = (r.map f).mapErr g := by
  cases r <;> rfl

/-- Monad law, left identity: starting from a success is just calling the function. -/
theorem result_flatMap_left_identity (a : α) (f : α → Res β ε) : (ok a : Res α ε).flatMap f = f a :=
  rfl

/-- Monad law, right identity: chaining "wrap as success" changes nothing. -/
theorem result_flatMap_right_identity (r : Res α ε) : r.flatMap ok = r := by
  cases r <;> rfl

/-- Monad law, associativity: how a chain is bracketed does not matter. -/
theorem result_flatMap_associative (r : Res α ε) (f : α → Res β ε) (g : β → Res γ ε) :
    (r.flatMap f).flatMap g = r.flatMap (fun x => (f x).flatMap g) := by
  cases r <;> rfl

/-- The first error ends a chain: nothing after it is used. -/
theorem result_flatMap_error_short_circuits (e : ε) (f g : α → Res β ε) :
    (err e : Res α ε).flatMap f = err e ∧ (err e : Res α ε).flatMap f = (err e : Res α ε).flatMap g :=
  ⟨rfl, rfl⟩

/-- map is flatMap that always succeeds. -/
theorem result_map_is_flatMap (r : Res α ε) (f : α → β) : r.map f = r.flatMap (fun x => ok (f x)) := by
  cases r <;> rfl

/-- Recovery (orElse, flatMapErr): a success is left alone, an error goes to the function. -/
theorem result_orElse_ok_and_err (a : α) (e : ε) (f : ε → Res α φ) :
    (ok a : Res α ε).flatMapErr f = ok a ∧ (err e : Res α ε).flatMapErr f = f e :=
  ⟨rfl, rfl⟩

/-- Recovering by failing again with the same error changes nothing. -/
theorem result_orElse_right_identity (r : Res α ε) : r.flatMapErr err = r := by
  cases r <;> rfl

/-- Recovery is associative too. -/
theorem result_orElse_associative (r : Res α ε) (f : ε → Res α φ) (g : φ → Res α ρ) :
    (r.flatMapErr f).flatMapErr g = r.flatMapErr (fun x => (f x).flatMapErr g) := by
  cases r <;> rfl

/-- fold calls exactly the handler for the case it is in. -/
theorem result_fold_picks_the_case (a : α) (e : ε) (whenErr : ε → ρ) (whenOk : α → ρ) :
    (ok a : Res α ε).fold whenErr whenOk = whenOk a ∧ (err e : Res α ε).fold whenErr whenOk = whenErr e :=
  ⟨rfl, rfl⟩

/-- Folding a result back into a result gives the same result: fold loses nothing. -/
theorem result_fold_rebuilds (r : Res α ε) : r.fold err ok = r := by
  cases r <;> rfl

/-- unwrapOr gives the value of a success and the default for an error. -/
theorem result_unwrapOr (a d : α) (e : ε) :
    (ok a : Res α ε).unwrapOr d = a ∧ (err e : Res α ε).unwrapOr d = d :=
  ⟨rfl, rfl⟩

/-- No results at all combine to a success with no values. -/
theorem result_all_empty : (Res.all ([] : List (Res α ε))) = ok [] := rfl

/-- If every result is a success, `all` is a success with every value, in order. -/
theorem result_all_of_successes (vs : List α) : Res.all (vs.map (ok : α → Res α ε)) = ok vs := by
  induction vs with
  | nil => rfl
  | cons v rest ih => simp [Res.all, ih, Res.map]

/-- `all` fails with the first error, whatever comes after it. -/
theorem result_all_first_error (vs : List α) (e : ε) (rest : List (Res α ε)) :
    Res.all (vs.map (ok : α → Res α ε) ++ err e :: rest) = err e := by
  induction vs with
  | nil => rfl
  | cons v more ih => simp [Res.all, ih, Res.map]

/-- `all` succeeds only if every result was a success: it never drops or invents one. -/
theorem result_all_ok_only_from_successes (rs : List (Res α ε)) (vs : List α)
    (h : Res.all rs = ok vs) : rs = vs.map ok := by
  induction rs generalizing vs with
  | nil => simp [Res.all] at h; simp [← h]
  | cons r rest ih =>
    cases r with
    | err e => simp [Res.all] at h
    | ok a =>
      simp only [Res.all] at h
      cases hr : Res.all rest with
      | err e => simp [hr, Res.map] at h
      | ok ws =>
        simp only [hr, Res.map, Res.ok.injEq] at h
        subst h
        simp [ih ws hr]

end result

/-! ## option: a value, or nothing

Stated for Lean's own `Option`: `map`, `bind` (the spec's flatMap), `filter`, `getD` (unwrapOr) and
`elim` (fold). A "null" inside an option is modelled as an inner `none`: `Option (Option β)`. -/

section option

variable {α β γ ρ : Type}

/-- An option holds a value or is empty, never both and never neither. -/
theorem option_some_or_none_not_both (o : Option α) : o.isSome = !o.isNone := by
  cases o <;> rfl

/-- Mapping with "do nothing" changes nothing. -/
theorem option_map_identity (o : Option α) : o.map id = o := by
  cases o <;> rfl

/-- Two maps in a row are one map with both steps. -/
theorem option_map_composes (o : Option α) (f : α → β) (g : β → γ) :
    (o.map f).map g = o.map (fun x => g (f x)) := by
  cases o <;> rfl

/-- Nothing stays nothing through map, whatever the function is: the function is not used. -/
theorem option_map_none (f g : α → β) :
    (none : Option α).map f = none ∧ (none : Option α).map f = (none : Option α).map g :=
  ⟨rfl, rfl⟩

/-- Monad law, left identity: starting from a value is just calling the function. -/
theorem option_flatMap_left_identity (a : α) (f : α → Option β) : (some a).bind f = f a := rfl

/-- Monad law, right identity: chaining "wrap it" changes nothing. -/
theorem option_flatMap_right_identity (o : Option α) : o.bind some = o := by
  cases o <;> rfl

/-- Monad law, associativity: how a chain is bracketed does not matter. -/
theorem option_flatMap_associative (o : Option α) (f : α → Option β) (g : β → Option γ) :
    (o.bind f).bind g = o.bind (fun x => (f x).bind g) := by
  cases o <;> rfl

/-- Nothing ends a chain: no later function is used. -/
theorem option_flatMap_none_short_circuits (f g : α → Option β) :
    (none : Option α).bind f = none ∧ (none : Option α).bind f = (none : Option α).bind g :=
  ⟨rfl, rfl⟩

/-- map is flatMap that always gives a value. -/
theorem option_map_is_flatMap (o : Option α) (f : α → β) : o.map f = o.bind (fun x => some (f x)) := by
  cases o <;> rfl

/-- Filter law: a test that always passes changes nothing. -/
theorem option_filter_always_true (o : Option α) : o.filter (fun _ => true) = o := by
  cases o <;> rfl

/-- A test that never passes leaves nothing. -/
theorem option_filter_always_false (o : Option α) : o.filter (fun _ => false) = none := by
  cases o <;> rfl

/-- Filter never invents or changes a value: what comes out was in there and passes the test. -/
theorem option_filter_keeps_only_what_passes (o : Option α) (p : α → Bool) (a : α)
    (h : o.filter p = some a) : o = some a ∧ p a = true := by
  cases o with
  | none => simp at h
  | some b =>
    by_cases hp : p b = true
    · simp [Option.filter, hp] at h; subst h; exact ⟨rfl, hp⟩
    · simp [Option.filter, hp] at h

/-- Filtering twice with the same test is filtering once. -/
theorem option_filter_twice_is_once (o : Option α) (p : α → Bool) : (o.filter p).filter p = o.filter p := by
  cases o with
  | none => rfl
  | some b => by_cases hp : p b = true <;> simp [Option.filter, hp]

/-- Two filters in a row are one filter with both tests. -/
theorem option_two_filters_are_one (o : Option α) (p q : α → Bool) :
    (o.filter p).filter q = o.filter (fun x => p x && q x) := by
  cases o with
  | none => rfl
  | some b => by_cases hp : p b = true <;> by_cases hq : q b = true <;> simp [Option.filter, hp, hq]

/-- fold calls exactly the handler for the case it is in. -/
theorem option_fold_picks_the_case (a : α) (whenNone : ρ) (whenSome : α → ρ) :
    (some a).elim whenNone whenSome = whenSome a ∧ (none : Option α).elim whenNone whenSome = whenNone :=
  ⟨rfl, rfl⟩

/-- Folding an option back into an option gives the same option: fold loses nothing. -/
theorem option_fold_rebuilds (o : Option α) : o.elim none some = o := by
  cases o <;> rfl

/-- unwrapOr gives the value if there is one and the default if not. -/
theorem option_unwrapOr (a d : α) : (some a).getD d = a ∧ (none : Option α).getD d = d :=
  ⟨rfl, rfl⟩

/-- A "some" that turns null into nothing, as scenario S9 of the spec asked for. -/
def someCollapsing (v : Option β) : Option (Option β) :=
  match v with
  | none => none
  | some b => some (some b)

/-- The spec's scenario S9 contradicts its own law 2. If wrapping null gives nothing, then
starting from a value is no longer just calling the function: left identity fails. -/
theorem option_collapsing_null_breaks_left_identity :
    ∃ f : Option β → Option (Option β), (someCollapsing (none : Option β)).bind f ≠ f none :=
  ⟨fun _ => some none, by simp [someCollapsing]⟩

/-- From a value that may be null: null gives nothing, anything else is wrapped. -/
def fromNullable (v : Option β) : Option (Option β) := someCollapsing v

/-- To a value that may be null: nothing and a wrapped null both give null. -/
def toNullable (o : Option (Option β)) : Option β :=
  match o with
  | none => none
  | some v => v

/-- A nullable value survives the trip into an option and back. -/
theorem option_nullable_round_trip (v : Option β) : toNullable (fromNullable v) = v := by
  cases v <;> rfl

/-- The other way round loses exactly one thing: an option holding null comes back as nothing. -/
theorem option_round_trip_loses_only_wrapped_null (o : Option (Option β)) :
    fromNullable (toNullable o) = o ↔ o ≠ some none := by
  cases o with
  | none => simp [toNullable, fromNullable, someCollapsing]
  | some v => cases v <;> simp [toNullable, fromNullable, someCollapsing]

/-- Two options are equal when both are empty, or both hold values the given comparison calls equal. -/
def optEq (eq : α → α → Bool) : Option α → Option α → Bool
  | none, none => true
  | some a, some b => eq a b
  | _, _ => false

/-- Nothing equals nothing, and a value never equals nothing, whatever the comparison. -/
theorem option_equals_cases (eq : α → α → Bool) (a : α) :
    optEq eq none none = true ∧ optEq eq (some a) none = false ∧ optEq eq none (some a) = false :=
  ⟨rfl, rfl, rfl⟩

/-- If every value equals itself, every option equals itself. -/
theorem option_equals_reflexive (eq : α → α → Bool) (h : ∀ a, eq a a = true) (o : Option α) :
    optEq eq o o = true := by
  cases o <;> simp [optEq, h]

/-- If the comparison does not care about order, neither does comparing options. -/
theorem option_equals_symmetric (eq : α → α → Bool) (h : ∀ a b, eq a b = eq b a) (o1 o2 : Option α) :
    optEq eq o1 o2 = optEq eq o2 o1 := by
  cases o1 <;> cases o2 <;> simp [optEq, h]

end option

/-! ## validator: checks that give back the value or say what is wrong

A validator takes a value and gives a result: the value, or a list of messages. There are two ways
to run several. `validate` stops at the first that fails. `validateAll` runs every rule and collects
every message. The theorems at the end tie the two together: they always agree on pass or fail. -/

section validator

variable {α μ : Type}

open Res

/-- A validator: the value back, or the messages that say what is wrong with it. -/
abbrev V (α μ : Type) := α → Res α (List μ)

/-- Both must pass, the first one first. The second sees what the first gave back. -/
def vAnd (v1 v2 : V α μ) : V α μ := fun x => (v1 x).flatMap v2

/-- The validator that always passes. -/
def vPass : V α μ := fun x => ok x

/-- Either may pass, the first one first. If both fail, the messages of both are kept. -/
def vOr (v1 v2 : V α μ) : V α μ := fun x =>
  match v1 x with
  | ok a => ok a
  | err e1 =>
    match v2 x with
    | ok a => ok a
    | err e2 => err (e1 ++ e2)

/-- The validator that always fails, with nothing to say. -/
def vFail : V α μ := fun _ => err []

/-- Change the value after it has passed. -/
def vMap (v : V α μ) (f : α → α) : V α μ := fun x => (v x).map f

/-- Run them in order and stop at the first that fails. -/
def validate : List (V α μ) → V α μ
  | [] => vPass
  | v :: vs => vAnd v (validate vs)

/-- A rule: a check, and the message to give when the check fails. -/
structure VRule (α μ : Type) where
  check : α → Bool
  msg : α → μ

/-- A rule as a validator: the value itself, or its one message. -/
def ofRule (r : VRule α μ) : V α μ := fun x => if r.check x then ok x else err [r.msg x]

/-- The messages of every rule that fails, in the order of the rules. -/
def collect (rs : List (VRule α μ)) (x : α) : List μ :=
  (rs.filter (fun r => !r.check x)).map (fun r => r.msg x)

/-- Run every rule, whatever the others said, and give every message. -/
def validateAll (rs : List (VRule α μ)) : V α μ := fun x =>
  match collect rs x with
  | [] => ok x
  | m :: ms => err (m :: ms)

/-- Combining with "and" can be bracketed either way. -/
theorem validator_and_associative (a b c : V α μ) : vAnd (vAnd a b) c = vAnd a (vAnd b c) := by
  funext x
  simp only [vAnd]
  cases a x <;> rfl

/-- The validator that always passes changes nothing when "and"-ed on either side. -/
theorem validator_and_identity (v : V α μ) : vAnd vPass v = v ∧ vAnd v vPass = v := by
  refine ⟨rfl, ?_⟩
  funext x
  simp only [vAnd]
  cases v x <;> rfl

/-- With "and", the first failure is the answer and the second validator is not used. -/
theorem validator_and_first_failure_wins (v1 v2 w : V α μ) (x : α) (e : List μ) (h : v1 x = err e) :
    vAnd v1 v2 x = err e ∧ vAnd v1 v2 x = vAnd v1 w x := by
  simp [vAnd, h, Res.flatMap]

/-- "and" passes exactly when the first passes and the second passes on what the first gave back. -/
theorem validator_and_passes_iff (v1 v2 : V α μ) (x c : α) :
    vAnd v1 v2 x = ok c ↔ ∃ b, v1 x = ok b ∧ v2 b = ok c := by
  simp only [vAnd]
  cases h : v1 x with
  | ok b => simp [Res.flatMap]
  | err e => simp [Res.flatMap]

/-- Combining with "or" can be bracketed either way. -/
theorem validator_or_associative (a b c : V α μ) : vOr (vOr a b) c = vOr a (vOr b c) := by
  funext x
  simp only [vOr]
  cases a x <;> cases b x <;> cases c x <;> simp

/-- The validator that always fails changes nothing when "or"-ed on either side. -/
theorem validator_or_identity (v : V α μ) : vOr vFail v = v ∧ vOr v vFail = v := by
  constructor <;> funext x <;> simp only [vOr, vFail] <;> cases v x <;> simp

/-- With "or", the first pass is the answer and the second validator is not used. -/
theorem validator_or_first_pass_wins (v1 v2 w : V α μ) (x a : α) (h : v1 x = ok a) :
    vOr v1 v2 x = ok a ∧ vOr v1 v2 x = vOr v1 w x := by
  simp [vOr, h]

/-- When both sides of an "or" fail, no message is lost: both lists come out, first side first. -/
theorem validator_or_keeps_every_message (v1 v2 : V α μ) (x : α) (e1 e2 : List μ)
    (h1 : v1 x = err e1) (h2 : v2 x = err e2) : vOr v1 v2 x = err (e1 ++ e2) := by
  simp [vOr, h1, h2]

/-- Changing the value with "do nothing" changes nothing, and a failure passes through a change untouched. -/
theorem validator_map_identity_and_failure (v : V α μ) (f : α → α) (x : α) (e : List μ) (h : v x = err e) :
    vMap v id = v ∧ vMap v f x = err e := by
  refine ⟨?_, by simp [vMap, h, Res.map]⟩
  funext y
  simp only [vMap]
  cases v y <;> rfl

/-- No validators at all: the value passes, unchanged. -/
theorem validate_nothing_passes (x : α) : validate ([] : List (V α μ)) x = ok x := rfl

/-- Running two lists one after the other is the "and" of running each. -/
theorem validate_append (vs ws : List (V α μ)) : validate (vs ++ ws) = vAnd (validate vs) (validate ws) := by
  induction vs with
  | nil => exact (validator_and_identity (validate ws)).1.symm
  | cons v rest ih =>
    simp only [List.cons_append, validate, ih]
    exact (validator_and_associative v (validate rest) (validate ws)).symm

/-- The messages of two lists of rules are the messages of the first, then of the second. -/
theorem collect_append (rs1 rs2 : List (VRule α μ)) (x : α) :
    collect (rs1 ++ rs2) x = collect rs1 x ++ collect rs2 x := by
  simp [collect]

/-- Every message that comes out belongs to a rule that failed. None is invented. -/
theorem collect_only_failing_rules (rs : List (VRule α μ)) (x : α) (m : μ) (h : m ∈ collect rs x) :
    ∃ r ∈ rs, r.check x = false ∧ r.msg x = m := by
  simp only [collect, List.mem_map, List.mem_filter] at h
  obtain ⟨r, ⟨hr, hc⟩, hm⟩ := h
  exact ⟨r, hr, by simpa using hc, hm⟩

/-- One message per failing rule: none dropped, none repeated. -/
theorem collect_one_message_per_failing_rule (rs : List (VRule α μ)) (x : α) :
    (collect rs x).length = (rs.filter (fun r => !r.check x)).length := by
  simp [collect]

/-- There is nothing to report exactly when every rule passes. -/
theorem collect_empty_iff_all_pass (rs : List (VRule α μ)) (x : α) :
    collect rs x = [] ↔ ∀ r ∈ rs, r.check x = true := by
  simp [collect, List.filter_eq_nil_iff]

/-- Collect-all passes exactly when every rule passes, and then gives the value back as it was. -/
theorem validateAll_passes_iff (rs : List (VRule α μ)) (x y : α) :
    validateAll rs x = ok y ↔ (∀ r ∈ rs, r.check x = true) ∧ y = x := by
  rw [← collect_empty_iff_all_pass]
  simp only [validateAll]
  cases h : collect rs x with
  | nil => simp [eq_comm]
  | cons m ms => simp

/-- When collect-all fails, what it gives is exactly the list of failing rules' messages, and it is not empty. -/
theorem validateAll_failure_is_every_message (rs : List (VRule α μ)) (x : α) (es : List μ)
    (h : validateAll rs x = err es) : es = collect rs x ∧ es ≠ [] := by
  simp only [validateAll] at h
  cases hc : collect rs x with
  | nil => simp [hc] at h
  | cons m ms => simp [hc] at h; simp [← h]

/-- No rules at all: the value passes. -/
theorem validateAll_nothing_passes (x : α) : validateAll ([] : List (VRule α μ)) x = ok x := rfl

theorem validate_rules_cons (r : VRule α μ) (rs : List (VRule α μ)) (x : α) :
    validate ((r :: rs).map ofRule) x
      = if r.check x then validate (rs.map ofRule) x else err [r.msg x] := by
  simp only [List.map_cons, validate, vAnd, ofRule]
  by_cases h : r.check x = true <;> simp [h, Res.flatMap]

/-- The two ways of running rules never disagree on pass or fail. -/
theorem validator_modes_agree (rs : List (VRule α μ)) (x : α) :
    (validate (rs.map ofRule) x).isOk = (validateAll rs x).isOk := by
  induction rs with
  | nil => rfl
  | cons r rest ih =>
    rw [validate_rules_cons]
    by_cases h : r.check x = true
    · simp only [h, if_true, ih]
      simp only [validateAll, collect, List.filter_cons, h, Bool.not_true]
      rfl
    · have hf : r.check x = false := by simpa using h
      simp only [hf, validateAll, collect, List.filter_cons, Bool.not_false]
      rfl

/-- Stopping at the first failure gives exactly the first message that collect-all would give. -/
theorem validator_first_error_is_first_collected (rs : List (VRule α μ)) (x : α) (e : List μ)
    (h : validate (rs.map ofRule) x = err e) : ∃ m rest, e = [m] ∧ collect rs x = m :: rest := by
  induction rs with
  | nil => simp [validate, vPass] at h
  | cons r rest ih =>
    rw [validate_rules_cons] at h
    by_cases hc : r.check x = true
    · simp only [hc, if_true] at h
      obtain ⟨m, more, he, hcol⟩ := ih h
      exact ⟨m, more, he, by simpa [collect, List.filter_cons, hc] using hcol⟩
    · have hf : r.check x = false := by simpa using hc
      simp only [hf] at h
      refine ⟨r.msg x, collect rest x, ?_, by simp [collect, hf]⟩
      simpa using h.symm

end validator

/-! ## circuit-breaker: stop calling what keeps failing

A machine with three states. Closed: calls go through, and failures in a row are counted. Open: calls
are refused without being made, until `wait` has passed. Half-open: calls go through as trials; one
failure reopens, enough successes close. Time is a number that only goes up, and calls happen one at a
time: two calls in flight at once are outside this model. -/

section breaker

inductive BMode where
  | closed
  | opened
  | halfOpen
  deriving DecidableEq

/-- What a breaker remembers. -/
structure BState where
  mode : BMode
  failures : Nat
  successes : Nat
  openedAt : Nat

/-- A fresh breaker: closed, nothing counted. -/
def bStart : BState := ⟨.closed, 0, 0, 0⟩

/-- Before a call at time `t`: an open breaker whose wait is over becomes half-open. -/
def bTick (wait t : Nat) (s : BState) : BState :=
  if s.mode = .opened ∧ s.openedAt + wait ≤ t then ⟨.halfOpen, s.failures, 0, s.openedAt⟩ else s

/-- After a call that ran at time `t` and succeeded (`true`) or failed (`false`). -/
def bRecord (failMax succMax t : Nat) (s : BState) (ok : Bool) : BState :=
  match s.mode, ok with
  | .closed, true => ⟨.closed, 0, 0, s.openedAt⟩
  | .closed, false => if s.failures + 1 ≥ failMax then ⟨.opened, 0, 0, t⟩ else ⟨.closed, s.failures + 1, 0, s.openedAt⟩
  | .halfOpen, true => if s.successes + 1 ≥ succMax then ⟨.closed, 0, 0, s.openedAt⟩ else ⟨.halfOpen, s.failures, s.successes + 1, s.openedAt⟩
  | .halfOpen, false => ⟨.opened, 0, 0, t⟩
  | .opened, _ => s

/-- One call at time `t` whose work would succeed or fail. Gives the new state and whether the work ran. -/
def bCall (failMax succMax wait t : Nat) (s : BState) (ok : Bool) : BState × Bool :=
  if (bTick wait t s).mode = .opened then (bTick wait t s, false)
  else (bRecord failMax succMax t (bTick wait t s) ok, true)

/-- Reset by hand: closed, nothing counted. -/
def bReset (s : BState) : BState := ⟨.closed, 0, 0, s.openedAt⟩

/-- A closed breaker lets the call through. -/
theorem breaker_closed_lets_calls_through (failMax succMax wait t : Nat) (s : BState) (ok : Bool)
    (h : s.mode = .closed) : (bCall failMax succMax wait t s ok).2 = true := by
  simp [bCall, bTick, h]

/-- An open breaker whose wait is not over refuses the call: the work is not run and nothing changes. -/
theorem breaker_open_refuses_without_calling (failMax succMax wait t : Nat) (s : BState) (ok : Bool)
    (h : s.mode = .opened) (ht : t < s.openedAt + wait) : bCall failMax succMax wait t s ok = (s, false) := by
  have : ¬ (s.openedAt + wait ≤ t) := by omega
  simp [bCall, bTick, h, this]

/-- Once the wait is over, the next call is let through as a trial. -/
theorem breaker_tries_again_after_the_wait (failMax succMax wait t : Nat) (s : BState) (ok : Bool)
    (h : s.mode = .opened) (ht : s.openedAt + wait ≤ t) : (bCall failMax succMax wait t s ok).2 = true := by
  simp [bCall, bTick, h, ht]

/-- A success while closed wipes the count of failures: only failures in a row count. -/
theorem breaker_success_resets_the_count (failMax succMax wait t : Nat) (s : BState) (h : s.mode = .closed) :
    (bCall failMax succMax wait t s true).1 = ⟨.closed, 0, 0, s.openedAt⟩ := by
  simp [bCall, bTick, bRecord, h]

/-- A failure that does not reach the limit leaves the breaker closed, with one more counted. -/
theorem breaker_failure_below_the_limit_stays_closed (failMax succMax wait t : Nat) (s : BState)
    (h : s.mode = .closed) (hf : s.failures + 1 < failMax) :
    (bCall failMax succMax wait t s false).1 = ⟨.closed, s.failures + 1, 0, s.openedAt⟩ := by
  have : ¬ (s.failures + 1 ≥ failMax) := by omega
  simp [bCall, bTick, bRecord, h, this]

/-- The failure that reaches the limit opens the breaker, at the time of that failure. -/
theorem breaker_opens_at_the_limit (failMax succMax wait t : Nat) (s : BState)
    (h : s.mode = .closed) (hf : s.failures + 1 ≥ failMax) :
    (bCall failMax succMax wait t s false).1 = ⟨.opened, 0, 0, t⟩ := by
  simp [bCall, bTick, bRecord, h, hf]

/-- One failed trial reopens the breaker and the wait starts again. -/
theorem breaker_failed_trial_reopens (failMax succMax wait t : Nat) (s : BState) (h : s.mode = .halfOpen) :
    (bCall failMax succMax wait t s false).1 = ⟨.opened, 0, 0, t⟩ := by
  simp [bCall, bTick, bRecord, h]

/-- Enough successful trials close the breaker, with nothing counted. -/
theorem breaker_enough_good_trials_close (failMax succMax wait t : Nat) (s : BState)
    (h : s.mode = .halfOpen) (hs : s.successes + 1 ≥ succMax) :
    (bCall failMax succMax wait t s true).1 = ⟨.closed, 0, 0, s.openedAt⟩ := by
  simp [bCall, bTick, bRecord, h, hs]

/-- Too few successful trials leave it half-open, with one more counted. -/
theorem breaker_too_few_good_trials_stay_half_open (failMax succMax wait t : Nat) (s : BState)
    (h : s.mode = .halfOpen) (hs : s.successes + 1 < succMax) :
    (bCall failMax succMax wait t s true).1 = ⟨.halfOpen, s.failures, s.successes + 1, s.openedAt⟩ := by
  have : ¬ (s.successes + 1 ≥ succMax) := by omega
  simp [bCall, bTick, bRecord, h, this]

/-- Reset closes the breaker from any state, with nothing counted. -/
theorem breaker_reset_closes (s : BState) : (bReset s).mode = .closed ∧ (bReset s).failures = 0 ∧ (bReset s).successes = 0 :=
  ⟨rfl, rfl, rfl⟩

/-- The count stays honest: a closed breaker has always seen fewer failures in a row than the limit. -/
def bSound (failMax : Nat) (s : BState) : Prop := s.mode = .closed → s.failures < failMax

theorem breaker_count_stays_below_the_limit (failMax succMax wait t : Nat) (s : BState) (ok : Bool)
    (hpos : 0 < failMax) (h : bSound failMax s) : bSound failMax (bCall failMax succMax wait t s ok).1 := by
  obtain ⟨mode, failures, successes, openedAt⟩ := s
  simp only [bSound] at h ⊢
  cases mode with
  | closed =>
    have hlt : failures < failMax := h rfl
    cases ok with
    | true => simp [bCall, bTick, bRecord, hpos]
    | false =>
      by_cases hf : failures + 1 ≥ failMax
      · simp [bCall, bTick, bRecord, hf]
      · simp [bCall, bTick, bRecord, hf]; omega
  | opened =>
    by_cases ht : openedAt + wait ≤ t
    · cases ok with
      | true => by_cases hs : (0 : Nat) + 1 ≥ succMax <;> simp [bCall, bTick, bRecord, ht, hs, hpos]
      | false => simp [bCall, bTick, bRecord, ht]
    · simp [bCall, bTick, ht]
  | halfOpen =>
    cases ok with
    | true => by_cases hs : successes + 1 ≥ succMax <;> simp [bCall, bTick, bRecord, hs, hpos]
    | false => simp [bCall, bTick, bRecord]

/-- Run `n` failing calls, one after the other, at the times given by `at`. -/
def bFailures (failMax succMax wait : Nat) (time : Nat → Nat) : Nat → BState → BState
  | 0, s => s
  | n + 1, s => bFailures failMax succMax wait time n (bCall failMax succMax wait (time n) s false).1

/-- The promise of the brick: from a closed breaker, enough failures in a row always open it,
whenever they happen. -/
theorem breaker_enough_failures_in_a_row_open_it (failMax succMax wait : Nat) (time : Nat → Nat) (n : Nat)
    (s : BState) (h : s.mode = .closed) (hn : s.failures + n = failMax) (hpos : 0 < n) :
    (bFailures failMax succMax wait time n s).mode = .opened := by
  induction n generalizing s with
  | zero => omega
  | succ k ih =>
    simp only [bFailures]
    by_cases hk : k = 0
    · subst hk
      rw [breaker_opens_at_the_limit failMax succMax wait _ s h (by omega)]
      rfl
    · rw [breaker_failure_below_the_limit_stays_closed failMax succMax wait _ s h (by omega)]
      exact ih _ rfl (by simp; omega) (by omega)

end breaker

/-! ## fetcher: retry, timeout and fallback put together

This section is the first that stands on the proofs of the level below. A fetch is the level 1
`retryRun` over the attempts, turned into a level 2 result, with an optional fallback. Its theorems
are proved from the level 1 retry and timeout theorems, not from scratch.

Attempts are numbered from 1, as in level 1. `outs i` is what attempt `i` gives if it is made, `dur i`
how long it takes, `wait i` the pause after it. What a real network does is outside the model. -/

section fetcher

variable {α ε : Type}

open Uncode.L1 (retryRun timeoutAt Outcome)

/-- An attempt's outcome as a level 2 result. -/
def toRes : Except ε α → Res α ε
  | .ok a => .ok a
  | .error e => .err e

/-- How many attempts a fetch makes. -/
def fetchAttempts (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α) : Nat :=
  (retryRun max should outs).2

/-- A fetch with retry: the result of the last attempt made. -/
def fetchRun (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α) : Res α ε :=
  toRes (retryRun max should outs).1

/-- A fetch with retry and a fallback that is given the last error. -/
def fetchWithFallback (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α)
    (fallback : ε → Except ε α) : Res α ε :=
  match fetchRun max should outs with
  | .ok a => .ok a
  | .err e => toRes (fallback e)

/-- At least one attempt is made, and, with a limit of at least one, never more than the limit.
From level 1. -/
theorem fetcher_attempts_within_the_limit (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α) :
    1 ≤ fetchAttempts max should outs ∧ (1 ≤ max → fetchAttempts max should outs ≤ max) :=
  Uncode.L1.retry_attempts_bounds max should outs

/-- What comes out is what the last attempt gave: a value, or that attempt's own error, unchanged. -/
theorem fetcher_result_is_the_last_attempts (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α) :
    fetchRun max should outs = toRes (outs (fetchAttempts max should outs)) := by
  simp only [fetchRun, fetchAttempts]
  rw [Uncode.L1.retry_result_is_last]

/-- If the first attempt succeeds, that is the answer and no other attempt is made. -/
theorem fetcher_first_success_is_the_answer (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α)
    (a : α) (h : outs 1 = .ok a) :
    fetchRun max should outs = .ok a ∧ fetchAttempts max should outs = 1 := by
  simp [fetchRun, fetchAttempts, Uncode.L1.retry_first_success max should outs a h, toRes]

/-- Every attempt before the last one failed with an error that was worth retrying. -/
theorem fetcher_earlier_attempts_all_failed (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α)
    (j : Nat) (h1 : 1 ≤ j) (hj : j < fetchAttempts max should outs) :
    ∃ e, outs j = .error e ∧ should e j = true :=
  Uncode.L1.retry_earlier_failed max should outs j h1 hj

/-- Without retry (a limit of one, or none) a fetch is its single attempt. -/
theorem fetcher_without_retry_is_one_attempt (should : ε → Nat → Bool) (outs : Nat → Except ε α) :
    fetchRun 1 should outs = toRes (outs 1) ∧ fetchRun 0 should outs = toRes (outs 1) := by
  simp [fetchRun, (Uncode.L1.retry_limit_one should outs).1, (Uncode.L1.retry_limit_one should outs).2]

/-- The fallback is not used when the fetch succeeds: the answer does not depend on it. -/
theorem fetcher_fallback_not_used_on_success (max : Nat) (should : ε → Nat → Bool)
    (outs : Nat → Except ε α) (fallback : ε → Except ε α) (a : α) (h : fetchRun max should outs = .ok a) :
    fetchWithFallback max should outs fallback = .ok a := by
  simp [fetchWithFallback, h]

/-- When every attempt has failed, the fallback is given the last error and decides the answer. -/
theorem fetcher_fallback_decides_after_failure (max : Nat) (should : ε → Nat → Bool)
    (outs : Nat → Except ε α) (fallback : ε → Except ε α) (e : ε) (h : fetchRun max should outs = .err e) :
    fetchWithFallback max should outs fallback = toRes (fallback e) := by
  simp [fetchWithFallback, h]

/-- How long `n` attempts take in all: each attempt, and the pause after each but the last. -/
def chainTime (dur wait : Nat → Nat) : Nat → Nat
  | 0 => 0
  | 1 => dur 1
  | n + 2 => chainTime dur wait (n + 1) + wait (n + 1) + dur (n + 2)

/-- One slow attempt is enough: the whole chain takes at least as long as any attempt in it. -/
theorem chainTime_at_least_each_attempt (dur wait : Nat → Nat) (n i : Nat) (h1 : 1 ≤ i) (hi : i ≤ n) :
    dur i ≤ chainTime dur wait n := by
  induction n using Nat.strongRecOn with
  | _ n ih =>
    match n, hi with
    | 0, hi => omega
    | 1, hi =>
      have : i = 1 := by omega
      subst this
      simp [chainTime]
    | m + 2, hi =>
      simp only [chainTime]
      by_cases hlast : i = m + 2
      · subst hlast; omega
      · have := ih (m + 1) (by omega) (by omega)
        omega

/-- One limit over the whole chain of attempts, as SPEC.md's law says. Built on level 1 `timeoutAt`. -/
def fetchWholeLimit (limit : Nat) (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α)
    (dur wait : Nat → Nat) : Outcome ε α :=
  timeoutAt (limit : Int) (some (chainTime dur wait (retryRun max should outs).2, (retryRun max should outs).1))

/-- A chain that finishes inside the limit gives what it would have given with no limit. -/
theorem fetcher_whole_limit_in_time (limit max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α)
    (dur wait : Nat → Nat) (h : chainTime dur wait (fetchAttempts max should outs) < limit) :
    fetchWholeLimit limit max should outs dur wait
      = (match (retryRun max should outs).1 with | .ok a => Outcome.value a | .error e => Outcome.failed e) := by
  have hi : ((chainTime dur wait (retryRun max should outs).2 : Nat) : Int) < (limit : Int) := by
    simp only [fetchAttempts] at h; exact_mod_cast h
  simp only [fetchWholeLimit]
  cases hr : (retryRun max should outs).1 with
  | ok a => exact Uncode.L1.timeout_in_time_value _ _ a hi
  | error e => exact Uncode.L1.timeout_in_time_own_error _ _ e hi

/-- A chain that runs past the limit times out, whatever its attempts gave. -/
theorem fetcher_whole_limit_too_late (limit max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α)
    (dur wait : Nat → Nat) (h : limit ≤ chainTime dur wait (fetchAttempts max should outs)) :
    fetchWholeLimit limit max should outs dur wait = Outcome.timedOut := by
  simp only [fetchWholeLimit]
  exact Uncode.L1.timeout_late _ _ _ (by simp only [fetchAttempts] at h; exact_mod_cast h)

/-- A limit on each attempt, as scenario S10 says: an attempt that is too slow counts as a failed
attempt with the error `tooSlow`, and the next attempt gets a fresh limit. -/
def perAttempt (limit : Nat) (tooSlow : ε) (dur : Nat → Nat) (outs : Nat → Except ε α) : Nat → Except ε α :=
  fun i => if dur i < limit then outs i else .error tooSlow

/-- Scenario S10: the first attempt is too slow, the second is quick and good. With a limit per
attempt the fetch succeeds. -/
theorem fetcher_per_attempt_slow_then_good_succeeds (limit max : Nat) (should : ε → Nat → Bool)
    (outs : Nat → Except ε α) (dur : Nat → Nat) (tooSlow : ε) (a : α)
    (hslow : limit ≤ dur 1) (hretry : should tooSlow 1 = true) (hmax : 2 ≤ max)
    (hquick : dur 2 < limit) (hgood : outs 2 = .ok a) :
    fetchRun max should (perAttempt limit tooSlow dur outs) = .ok a := by
  have h1 : perAttempt limit tooSlow dur outs 1 = .error tooSlow := by
    have : ¬ (dur 1 < limit) := by omega
    simp [perAttempt, this]
  have h2 : perAttempt limit tooSlow dur outs 2 = .ok a := by simp [perAttempt, hquick, hgood]
  obtain ⟨k, hk⟩ : ∃ k, max - 1 = k + 1 := ⟨max - 2, by omega⟩
  simp only [fetchRun, Uncode.L1.retryRun, hk, Uncode.L1.retryFrom, h1, hretry, if_true]
  cases k <;> simp [Uncode.L1.retryFrom, h2, toRes]

/-- The same run under SPEC.md's law (one limit over the whole chain) times out instead. So the
spec's law and its scenario S10 are two different bricks: they give different answers here. -/
theorem fetcher_whole_limit_slow_then_good_times_out (limit max : Nat) (should : ε → Nat → Bool)
    (outs : Nat → Except ε α) (dur wait : Nat → Nat) (hslow : limit ≤ dur 1) :
    fetchWholeLimit limit max should outs dur wait = Outcome.timedOut := by
  apply fetcher_whole_limit_too_late
  have h1 := (fetcher_attempts_within_the_limit max should outs).1
  exact Nat.le_trans hslow (chainTime_at_least_each_attempt dur wait _ 1 (Nat.le_refl 1) h1)

end fetcher

/-! ## pool: a fixed number of resources, shared

A pool owns at most `size` resources. Whoever asks gets an idle one, or a new one while there is
room, or waits in line. A released resource goes to the first in line, or back to idle. The model
counts resources and keeps the line; which resource is which is outside it. One thing happens at a
time: two requests arriving at the very same instant are taken one after the other. -/

section pool

variable {ω : Type}

/-- What a pool remembers: resources lying idle, resources handed out, and who is waiting, first in line first. -/
structure PState (ω : Type) where
  idle : Nat
  inUse : Nat
  waiting : List ω

/-- A fresh pool: nothing made yet, nobody waiting. -/
def pStart : PState ω := ⟨0, 0, []⟩

/-- `w` asks for a resource. Gives the new state and whether `w` was served at once. -/
def pAcquire (size : Nat) (s : PState ω) (w : ω) : PState ω × Bool :=
  if s.idle > 0 then (⟨s.idle - 1, s.inUse + 1, s.waiting⟩, true)
  else if s.idle + s.inUse < size then (⟨s.idle, s.inUse + 1, s.waiting⟩, true)
  else (⟨s.idle, s.inUse, s.waiting ++ [w]⟩, false)

/-- A resource is given back. Gives the new state and who it was handed to, if anyone. -/
def pRelease (s : PState ω) : PState ω × Option ω :=
  if s.inUse = 0 then (s, none)
  else match s.waiting with
    | w :: rest => (⟨s.idle, s.inUse, rest⟩, some w)
    | [] => (⟨s.idle + 1, s.inUse - 1, []⟩, none)

/-- `w` gives up waiting. Everyone else keeps their place. -/
def pGiveUp [DecidableEq ω] (s : PState ω) (w : ω) : PState ω := ⟨s.idle, s.inUse, s.waiting.erase w⟩

/-- What must always hold: never more resources than the size, and nobody waits while one lies idle
or while there is room to make one. -/
def pSound (size : Nat) (s : PState ω) : Prop :=
  s.idle + s.inUse ≤ size ∧ (s.waiting ≠ [] → s.idle = 0 ∧ s.inUse = size)

/-- A fresh pool is sound. -/
theorem pool_starts_sound (size : Nat) : pSound size (pStart : PState ω) := by
  simp [pSound, pStart]

/-- Asking never breaks the promise: still at most `size` resources, and nobody waits needlessly. -/
theorem pool_acquire_keeps_it_sound (size : Nat) (s : PState ω) (w : ω) (h : pSound size s) :
    pSound size (pAcquire size s w).1 := by
  obtain ⟨hle, hw⟩ := h
  unfold pAcquire
  by_cases hi : s.idle > 0
  · simp only [hi, if_true, pSound]
    refine ⟨by omega, fun hne => ?_⟩
    have := hw hne
    omega
  · by_cases hr : s.idle + s.inUse < size
    · simp only [hi, hr, if_false, if_true, pSound]
      refine ⟨by omega, fun hne => ?_⟩
      have := hw hne
      omega
    · simp only [hi, hr, if_false, pSound]
      exact ⟨hle, fun _ => by omega⟩

/-- Giving back never breaks the promise either. -/
theorem pool_release_keeps_it_sound (size : Nat) (s : PState ω) (h : pSound size s) :
    pSound size (pRelease s).1 := by
  obtain ⟨hle, hw⟩ := h
  unfold pRelease
  by_cases h0 : s.inUse = 0
  · simp [h0, pSound]
    exact ⟨by omega, fun hne => by have := hw hne; omega⟩
  · cases hq : s.waiting with
    | nil => simp [h0, pSound]; omega
    | cons w rest =>
      have := hw (by simp [hq])
      simp only [h0, if_false, pSound]
      exact ⟨hle, fun _ => this⟩

/-- Giving up a place in line never breaks it. -/
theorem pool_give_up_keeps_it_sound [DecidableEq ω] (size : Nat) (s : PState ω) (w : ω) (h : pSound size s) :
    pSound size (pGiveUp s w) := by
  obtain ⟨hle, hw⟩ := h
  refine ⟨hle, fun hne => hw ?_⟩
  intro hnil
  simp [pGiveUp, hnil] at hne

/-- An idle resource is handed over at once, and none is made. -/
theorem pool_idle_resource_is_reused (size : Nat) (s : PState ω) (w : ω) (h : s.idle > 0) :
    pAcquire size s w = (⟨s.idle - 1, s.inUse + 1, s.waiting⟩, true) := by
  simp [pAcquire, h]

/-- With nothing idle and room left, a new one is made and handed over at once. -/
theorem pool_makes_one_while_there_is_room (size : Nat) (s : PState ω) (w : ω)
    (h0 : s.idle = 0) (hr : s.inUse < size) :
    pAcquire size s w = (⟨0, s.inUse + 1, s.waiting⟩, true) := by
  simp [pAcquire, h0, hr]

/-- A full pool makes nothing more: the asker joins the end of the line and the counts do not move. -/
theorem pool_full_means_wait (size : Nat) (s : PState ω) (w : ω) (h0 : s.idle = 0) (hf : size ≤ s.inUse) :
    pAcquire size s w = (⟨0, s.inUse, s.waiting ++ [w]⟩, false) := by
  have : ¬ (s.inUse < size) := by omega
  simp [pAcquire, h0, this]

/-- A resource given back goes straight to the first in line: it never lies idle while someone waits. -/
theorem pool_release_serves_the_first_in_line (s : PState ω) (w : ω) (rest : List ω)
    (hu : s.inUse ≠ 0) (hq : s.waiting = w :: rest) :
    pRelease s = (⟨s.idle, s.inUse, rest⟩, some w) := by
  simp [pRelease, hu, hq]

/-- With nobody waiting, a resource given back lies idle for the next asker. -/
theorem pool_release_with_no_line_goes_idle (s : PState ω) (hu : s.inUse ≠ 0) (hq : s.waiting = []) :
    pRelease s = (⟨s.idle + 1, s.inUse - 1, []⟩, none) := by
  simp [pRelease, hu, hq]

/-- Giving back when nothing is out changes nothing: a pool cannot be made to grow by extra releases. -/
theorem pool_release_of_nothing_changes_nothing (s : PState ω) (hu : s.inUse = 0) :
    pRelease s = (s, none) := by
  simp [pRelease, hu]

/-- Giving a resource back and asking for one again leaves the counts where they were: nothing
new is made. The model counts resources; it does not tell them apart. -/
theorem pool_release_then_acquire_makes_nothing (size : Nat) (s : PState ω) (w : ω)
    (hu : s.inUse ≠ 0) (hq : s.waiting = []) :
    (pAcquire size (pRelease s).1 w).1 = ⟨s.idle, s.inUse, []⟩ := by
  have : s.inUse - 1 + 1 = s.inUse := by omega
  simp [pRelease, pAcquire, hu, hq, this]

/-- Whoever gives up leaves the line, and the order of everyone else is kept: stated here for the
second in line. -/
theorem pool_give_up_keeps_the_order [DecidableEq ω] (s : PState ω) (a w b : ω) (rest : List ω)
    (hq : s.waiting = a :: w :: b :: rest) (haw : a ≠ w) :
    (pGiveUp s w).waiting = a :: b :: rest := by
  have hne : (a == w) = false := by simpa using haw
  simp [pGiveUp, hq, hne]

/-- A pool from first use to closing, counting what becomes of every resource: lying idle, handed
out, destroyed, and how many were ever made. Who waits is left out here. -/
structure PLife where
  idle : Nat
  inUse : Nat
  destroyed : Nat
  made : Nat
  closed : Bool

/-- A fresh pool, open, nothing made. -/
def plStart : PLife := ⟨0, 0, 0, 0, false⟩

/-- Someone asks. A closed pool refuses; an open one reuses an idle resource or makes one while there is room. -/
def plAcquire (size : Nat) (s : PLife) : PLife × Bool :=
  if s.closed then (s, false)
  else if s.idle > 0 then (⟨s.idle - 1, s.inUse + 1, s.destroyed, s.made, false⟩, true)
  else if s.idle + s.inUse < size then (⟨s.idle, s.inUse + 1, s.destroyed, s.made + 1, false⟩, true)
  else (s, false)

/-- A resource is given back. An open pool keeps it idle; a closed pool destroys it. -/
def plRelease (s : PLife) : PLife :=
  if s.inUse = 0 then s
  else if s.closed then ⟨s.idle, s.inUse - 1, s.destroyed + 1, s.made, true⟩
  else ⟨s.idle + 1, s.inUse - 1, s.destroyed, s.made, false⟩

/-- Close: every idle resource is destroyed; the ones handed out are still out. -/
def plClose (s : PLife) : PLife := ⟨0, s.inUse, s.destroyed + s.idle, s.made, true⟩

/-- Every resource ever made is in exactly one place: idle, handed out, or destroyed. -/
def plAccounted (s : PLife) : Prop := s.made = s.idle + s.inUse + s.destroyed

/-- A fresh pool has every resource accounted for. -/
theorem pool_life_starts_accounted : plAccounted plStart := by simp [plAccounted, plStart]

/-- Asking loses no resource and destroys none twice. -/
theorem pool_life_acquire_keeps_account (size : Nat) (s : PLife) (h : plAccounted s) :
    plAccounted (plAcquire size s).1 := by
  unfold plAccounted at *
  unfold plAcquire
  split
  · exact h
  · split
    · simp only; omega
    · split
      · simp only; omega
      · exact h

/-- Giving back loses no resource, before or after close. -/
theorem pool_life_release_keeps_account (s : PLife) (h : plAccounted s) : plAccounted (plRelease s) := by
  unfold plAccounted at *
  unfold plRelease
  split
  · exact h
  · split
    · simp only; omega
    · simp only; omega

/-- Closing loses no resource. -/
theorem pool_life_close_keeps_account (s : PLife) (h : plAccounted s) : plAccounted (plClose s) := by
  unfold plAccounted at *
  simp only [plClose]; omega

/-- A closed pool hands out nothing and makes nothing. -/
theorem pool_closed_refuses (size : Nat) (s : PLife) (h : s.closed = true) : plAcquire size s = (s, false) := by
  simp [plAcquire, h]

/-- Once closed, a pool stays closed and keeps nothing idle, whatever is given back. -/
theorem pool_closed_keeps_nothing (s : PLife) (h : s.closed = true) (hi : s.idle = 0) :
    (plRelease s).closed = true ∧ (plRelease s).idle = 0 := by
  unfold plRelease
  split
  · exact ⟨h, hi⟩
  · simp [hi]

/-- A resource given back after close is destroyed, not dropped. -/
theorem pool_release_after_close_destroys (s : PLife) (h : s.closed = true) (hu : s.inUse ≠ 0) :
    (plRelease s).destroyed = s.destroyed + 1 := by
  simp [plRelease, h, hu]

/-- Close destroys every idle resource. -/
theorem pool_close_destroys_the_idle (s : PLife) :
    (plClose s).idle = 0 ∧ (plClose s).destroyed = s.destroyed + s.idle ∧ (plClose s).closed = true := by
  simp [plClose]

/-- Once nothing is idle and nothing is handed out, as after close when everything has come back,
every resource ever made was destroyed. -/
theorem pool_closed_and_all_back_destroys_everything (s : PLife) (h : plAccounted s)
    (hi : s.idle = 0) (hu : s.inUse = 0) : s.destroyed = s.made := by
  unfold plAccounted at h; omega

end pool

/-! ## scheduler: run this later, or again and again

Two parts. A one-time schedule is the level 1 `defer` under another name, so its rules are taken
from the defer theorems. A repeating schedule runs at `interval`, `2 * interval`, and so on, until
it is cancelled; `immediate` adds one run at the start. Time is a number; a run takes no time in
this model, so a task slower than its interval is outside it. -/

section scheduler

variable {α ε : Type}

open Uncode.L1 (deferRun DeferOutcome deferOutcomeOf)

/-- A one-time schedule is a deferred call. -/
abbrev scheduleRun (delay : Nat) (work : Except ε α) (cancels : List Nat) := deferRun delay work cancels

/-- Not cancelled: the task runs exactly once, exactly `delay` after it was scheduled. From level 1. -/
theorem schedule_runs_once_at_the_delay (delay : Nat) (work : Except ε α) :
    (scheduleRun delay work []).runs = 1 ∧ (scheduleRun delay work []).settledAt = delay :=
  Uncode.L1.defer_runs_once_at_the_delay delay work

/-- Cancelled in time: the task never runs, and whoever waits is told at once. From level 1. -/
theorem schedule_cancelled_in_time_never_runs (delay c : Nat) (work : Except ε α) (rest : List Nat)
    (h : c ≤ delay) : scheduleRun delay work (c :: rest) = ⟨.cancelled, 0, c⟩ :=
  Uncode.L1.defer_cancel_in_time delay c work rest h

/-- A cancel after the task has run changes nothing: the result stands. From level 1. -/
theorem schedule_late_cancel_changes_nothing (delay c : Nat) (work : Except ε α) (h : delay < c) :
    scheduleRun delay work [c] = scheduleRun delay work [] :=
  Uncode.L1.defer_cancel_too_late_changes_nothing delay c work h

/-- "Cancelled" is reported only when the task did not run. From level 1. -/
theorem schedule_cancelled_only_if_it_did_not_run (delay : Nat) (work : Except ε α) (cancels : List Nat)
    (h : (scheduleRun delay work cancels).runs = 1) :
    (scheduleRun delay work cancels).outcome = deferOutcomeOf work :=
  Uncode.L1.defer_cancelled_means_it_did_not_run delay work cancels h

/-- The times a repeating task runs, when it is cancelled at time `stop`: every `interval`, strictly
before `stop`. A cancel at the very instant of a run wins, as it does for a one-time schedule. -/
def repeatTimes (interval stop : Nat) : List Nat :=
  (List.range ((stop - 1) / interval)).map (fun k => (k + 1) * interval)

/-- The same with `immediate`: one more run, at the start. -/
def repeatTimesImmediate (interval stop : Nat) : List Nat :=
  if stop = 0 then [] else 0 :: repeatTimes interval stop

/-- Nothing runs at or after the cancel. -/
theorem repeating_never_runs_after_the_cancel (interval stop : Nat) (hi : 0 < interval) (t : Nat)
    (h : t ∈ repeatTimes interval stop) : t < stop := by
  simp only [repeatTimes, List.mem_map, List.mem_range] at h
  obtain ⟨k, hk, rfl⟩ := h
  have h1 : (k + 1) * interval ≤ ((stop - 1) / interval) * interval := Nat.mul_le_mul_right _ (by omega)
  have h2 : ((stop - 1) / interval) * interval ≤ stop - 1 := Nat.div_mul_le_self _ _
  have h3 : 0 < (k + 1) * interval := Nat.mul_pos (by omega) hi
  omega

/-- Every run is at a whole number of intervals after the start, and never at the start itself. -/
theorem repeating_runs_on_the_interval (interval stop : Nat) (hi : 0 < interval) (t : Nat)
    (h : t ∈ repeatTimes interval stop) : interval ∣ t ∧ 0 < t := by
  simp only [repeatTimes, List.mem_map, List.mem_range] at h
  obtain ⟨k, _, rfl⟩ := h
  exact ⟨Nat.dvd_mul_left _ _, Nat.mul_pos (by omega) hi⟩

/-- How many runs there are: one per whole interval that fits before the cancel. -/
theorem repeating_number_of_runs (interval stop : Nat) :
    (repeatTimes interval stop).length = (stop - 1) / interval := by
  simp [repeatTimes]

/-- The runs are evenly spaced: the k-th one (counting from 0) is at `(k + 1) * interval`. -/
theorem repeating_runs_are_evenly_spaced (interval stop k : Nat) (h : k < (stop - 1) / interval) :
    (repeatTimes interval stop)[k]? = some ((k + 1) * interval) := by
  simp [repeatTimes, h]

/-- Cancelled before the first interval is over: it never runs. -/
theorem repeating_cancelled_early_never_runs (interval stop : Nat) (hi : 0 < interval) (h : stop ≤ interval) :
    repeatTimes interval stop = [] := by
  have : (stop - 1) / interval = 0 := Nat.div_eq_of_lt (by omega)
  simp [repeatTimes, this]

/-- Letting it run longer only adds runs at the end: the earlier ones are the same. -/
theorem repeating_longer_only_adds_runs (interval stop stop' : Nat) (h : stop ≤ stop') :
    repeatTimes interval stop <+: repeatTimes interval stop' := by
  simp only [repeatTimes]
  have hle : (stop - 1) / interval ≤ (stop' - 1) / interval := Nat.div_le_div_right (by omega)
  obtain ⟨extra, he⟩ : ∃ extra, (stop' - 1) / interval = (stop - 1) / interval + extra := ⟨_, (Nat.add_sub_cancel' hle).symm⟩
  rw [he, List.range_add, List.map_append]
  exact List.prefix_append _ _

/-- `immediate` adds exactly one run, at the start, and changes none of the others. -/
theorem repeating_immediate_adds_one_run_at_the_start (interval stop : Nat) (h : 0 < stop) :
    repeatTimesImmediate interval stop = 0 :: repeatTimes interval stop := by
  have : stop ≠ 0 := by omega
  simp [repeatTimesImmediate, this]

/-- Cancelled in the same instant it was started, even an `immediate` task never runs. -/
theorem repeating_immediate_cancelled_at_once_never_runs (interval : Nat) :
    repeatTimesImmediate interval 0 = [] := rfl

end scheduler

/-! ## batch: cut a list into chunks, and work on them one at a time

Cut a list into chunks of at most `n`, and run a piece of work on each chunk in turn, stopping at
the first chunk that fails. The model is a list and a function; no clock and no concurrency, so
the rules below are about work done one chunk at a time.
-/

section batch

variable {α β ε : Type}

open Res

/-- Chunks of at most `n`, in order. A size of 0 is not a batch size: the model gives no chunks. -/
def chunk (n : Nat) (l : List α) : List (List α) :=
  if _h : n = 0 ∨ l = [] then [] else l.take n :: chunk n (l.drop n)
termination_by l.length
decreasing_by
  have hl : 0 < l.length := List.length_pos_iff.mpr (fun e => _h (Or.inr e))
  have hn : n ≠ 0 := fun e => _h (Or.inl e)
  simp only [List.length_drop]
  omega

/-- Nothing to cut gives no chunks, not one empty chunk. -/
theorem batch_of_nothing_is_no_chunks (n : Nat) : chunk n ([] : List α) = [] := by
  unfold chunk; simp

/-- The first chunk is the first `n` items; the rest are the chunks of what remains. -/
theorem batch_first_chunk_then_the_rest (n : Nat) (l : List α) (hn : 0 < n) (hl : l ≠ []) :
    chunk n l = l.take n :: chunk n (l.drop n) := by
  rw [chunk]
  have : ¬ (n = 0 ∨ l = []) := by
    intro h; cases h with
    | inl h => omega
    | inr h => exact hl h
  simp [this]

/-- Putting the chunks back end to end gives the list that went in: nothing lost, added or moved. -/
theorem batch_loses_nothing (n : Nat) (hn : 0 < n) (l : List α) : (chunk n l).flatten = l := by
  induction hlen : l.length using Nat.strongRecOn generalizing l with
  | _ k ih =>
    by_cases hl : l = []
    · subst hl; simp [batch_of_nothing_is_no_chunks]
    · rw [batch_first_chunk_then_the_rest n l hn hl, List.flatten_cons]
      have hpos : 0 < l.length := List.length_pos_iff.mpr hl
      rw [ih (l.drop n).length (by simp only [List.length_drop]; omega) (l.drop n) rfl]
      exact List.take_append_drop n l

/-- No chunk is larger than the batch size. -/
theorem batch_no_chunk_is_too_big (n : Nat) (hn : 0 < n) (l : List α) :
    ∀ c ∈ chunk n l, c.length ≤ n := by
  induction hlen : l.length using Nat.strongRecOn generalizing l with
  | _ k ih =>
    by_cases hl : l = []
    · subst hl; simp [batch_of_nothing_is_no_chunks]
    · rw [batch_first_chunk_then_the_rest n l hn hl]
      have hpos : 0 < l.length := List.length_pos_iff.mpr hl
      intro c hc
      rcases List.mem_cons.mp hc with rfl | hc
      · simp only [List.length_take]; omega
      · exact ih (l.drop n).length (by simp only [List.length_drop]; omega) (l.drop n) rfl c hc

/-- No chunk is empty. -/
theorem batch_no_chunk_is_empty (n : Nat) (hn : 0 < n) (l : List α) :
    ∀ c ∈ chunk n l, c ≠ [] := by
  induction hlen : l.length using Nat.strongRecOn generalizing l with
  | _ k ih =>
    by_cases hl : l = []
    · subst hl; simp [batch_of_nothing_is_no_chunks]
    · rw [batch_first_chunk_then_the_rest n l hn hl]
      have hpos : 0 < l.length := List.length_pos_iff.mpr hl
      intro c hc
      rcases List.mem_cons.mp hc with rfl | hc
      · intro h
        have := congrArg List.length h
        simp only [List.length_take, List.length_nil] at this
        omega
      · exact ih (l.drop n).length (by simp only [List.length_drop]; omega) (l.drop n) rfl c hc

/-- The k-th chunk (counting from 0) is the items from `k * n` on, at most `n` of them. So every
chunk but the last is full, and the chunks are in the order of the list. -/
theorem batch_kth_chunk (n : Nat) (hn : 0 < n) (k : Nat) (l : List α) (h : k * n < l.length) :
    (chunk n l)[k]? = some ((l.drop (k * n)).take n) := by
  induction k generalizing l with
  | zero =>
    have hl : l ≠ [] := by intro e; subst e; simp at h
    rw [batch_first_chunk_then_the_rest n l hn hl]; simp
  | succ k ih =>
    have hl : l ≠ [] := by intro e; subst e; simp at h
    rw [batch_first_chunk_then_the_rest n l hn hl, List.getElem?_cons_succ]
    have h' : k * n < (l.drop n).length := by
      simp only [List.length_drop]; rw [Nat.succ_mul] at h; omega
    rw [ih (l.drop n) h', List.drop_drop]
    have : n + k * n = (k + 1) * n := by rw [Nat.succ_mul]; omega
    rw [this]

/-- Every chunk before the last one is full. -/
theorem batch_all_but_the_last_are_full (n : Nat) (hn : 0 < n) (k : Nat) (l : List α)
    (h : (k + 1) * n ≤ l.length) : ((chunk n l)[k]?).map List.length = some n := by
  have hk : k * n < l.length := by rw [Nat.succ_mul] at h; omega
  rw [batch_kth_chunk n hn k l hk]
  simp only [Option.map_some, List.length_take, List.length_drop]
  rw [Nat.succ_mul] at h
  congr 1; omega

/-- How many chunks: the length divided by the size, rounded up. -/
theorem batch_number_of_chunks (n : Nat) (hn : 0 < n) (l : List α) :
    (chunk n l).length = (l.length + n - 1) / n := by
  induction hlen : l.length using Nat.strongRecOn generalizing l with
  | _ k ih =>
    by_cases hl : l = []
    · subst hl
      have : k = 0 := by simpa using hlen.symm
      subst this
      have h0 : (0 + n - 1) / n = 0 := Nat.div_eq_of_lt (by omega)
      rw [batch_of_nothing_is_no_chunks, h0]; rfl
    · rw [batch_first_chunk_then_the_rest n l hn hl, List.length_cons]
      have hpos : 0 < l.length := List.length_pos_iff.mpr hl
      rw [ih (l.drop n).length (by simp only [List.length_drop]; omega) (l.drop n) rfl]
      simp only [List.length_drop]
      by_cases hle : l.length ≤ n
      · have h1 : l.length - n + n - 1 < n := by omega
        have h2 : k + n - 1 = n + (k - 1) := by omega
        have h3 : (k - 1) < n := by omega
        rw [Nat.div_eq_of_lt h1, h2, Nat.add_div_left _ hn, Nat.div_eq_of_lt h3]
      · have h2 : k + n - 1 = (l.length - n + n - 1) + n := by omega
        rw [h2, Nat.add_div_right _ hn]

/-- A list no longer than the batch size is one chunk: the list itself. -/
theorem batch_that_fits_is_one_chunk (n : Nat) (hn : 0 < n) (l : List α) (hl : l ≠ [])
    (h : l.length ≤ n) : chunk n l = [l] := by
  rw [batch_first_chunk_then_the_rest n l hn hl, List.take_of_length_le h, List.drop_of_length_le h,
    batch_of_nothing_is_no_chunks]

/-- `take` gives the start of the list, and never more than there is. -/
theorem take_is_the_start (k : Nat) (l : List α) :
    l.take k <+: l ∧ (l.take k).length = min k l.length :=
  ⟨List.take_prefix k l, List.length_take⟩

/-- Work on the chunks one at a time: which chunks the work was called on, and what comes out.
It stops at the first chunk that fails. -/
def batchRun (f : List α → Res β ε) : List (List α) → List (List α) × Res (List β) ε
  | [] => ([], ok [])
  | c :: cs =>
    match f c with
    | err e => ([c], err e)
    | ok v => ((c :: (batchRun f cs).1), (batchRun f cs).2.map (v :: ·))

/-- The work is only ever called on the chunks from the start, in order, with none skipped. -/
theorem batch_calls_are_the_first_chunks (f : List α → Res β ε) (cs : List (List α)) :
    (batchRun f cs).1 <+: cs := by
  induction cs with
  | nil => simp [batchRun]
  | cons c cs ih =>
    simp only [batchRun]
    cases f c with
    | err e => exact ⟨cs, rfl⟩
    | ok v => obtain ⟨t, ht⟩ := ih; exact ⟨t, by simp [ht]⟩

/-- When every chunk succeeds, every chunk was worked on once and the results are in chunk order. -/
theorem batch_all_succeed (f : List α → Res β ε) (g : List α → β) (cs : List (List α))
    (h : ∀ c ∈ cs, f c = ok (g c)) : batchRun f cs = (cs, ok (cs.map g)) := by
  induction cs with
  | nil => rfl
  | cons c cs ih =>
    have hc := h c (List.mem_cons_self)
    have ih' := ih (fun c' hc' => h c' (List.mem_cons_of_mem _ hc'))
    simp [batchRun, hc, ih', Res.map]

/-- The first chunk that fails ends the run: its error comes out, and no later chunk is worked on. -/
theorem batch_stops_at_the_first_failure (f : List α → Res β ε) (g : List α → β)
    (before after : List (List α)) (c : List α) (e : ε)
    (h : ∀ b ∈ before, f b = ok (g b)) (hc : f c = err e) :
    batchRun f (before ++ c :: after) = (before ++ [c], err e) := by
  induction before with
  | nil => simp [batchRun, hc]
  | cons b bs ih =>
    have hb := h b (List.mem_cons_self)
    have ih' := ih (fun c' hc' => h c' (List.mem_cons_of_mem _ hc'))
    simp [batchRun, hb, ih', Res.map]

/-- What comes out is `all` from the result brick, applied to each chunk's own result: every
value in order, or the first error. -/
theorem batch_result_is_all_of_the_chunk_results (f : List α → Res β ε) (cs : List (List α)) :
    (batchRun f cs).2 = Res.all (cs.map f) := by
  induction cs with
  | nil => rfl
  | cons c cs ih =>
    simp only [batchRun, List.map_cons]
    cases hf : f c with
    | err e => rfl
    | ok v => simp only [ih, Res.all]

end batch

/-! ## stream: a sequence with no end, read a piece at a time

A stream is a rule that gives the element at every position: a function from the position to the
element. It is a value: reading from it does not use it up. `take` reads the first `n`. Filtering
a stream with no end may never find a match, so the model for filter looks only at the first
`fuel` elements; "this filter never ends" is outside it.
-/

section stream

variable {α β γ : Type}

/-- A stream: the element at each position. -/
abbrev Stream' (α : Type) := Nat → α

/-- `stream(initial, next)`: initial, next initial, next (next initial), ... -/
def iterate (initial : α) (next : α → α) : Stream' α
  | 0 => initial
  | n + 1 => next (iterate initial next n)

/-- The same value for ever. -/
def repeatOf (v : α) : Stream' α := fun _ => v

/-- The first `n` elements. -/
def sTake (n : Nat) (s : Stream' α) : List α := (List.range n).map s

def sMap (f : α → β) (s : Stream' α) : Stream' β := fun i => f (s i)

/-- Leave out the first `k`. -/
def sSkip (k : Nat) (s : Stream' α) : Stream' α := fun i => s (k + i)

def sZip (s : Stream' α) (t : Stream' β) : Stream' (α × β) := fun i => (s i, t i)

/-- The first `n` matches found among the first `fuel` elements. -/
def sFilterTake (p : α → Bool) (s : Stream' α) (fuel n : Nat) : List α :=
  ((sTake fuel s).filter p).take n

/-- `take n` gives exactly `n` elements: never more than asked, and a stream never runs out. -/
theorem stream_take_gives_exactly_n (n : Nat) (s : Stream' α) : (sTake n s).length = n := by
  simp [sTake]

/-- The k-th element taken is the k-th element of the stream. -/
theorem stream_take_kth (n k : Nat) (s : Stream' α) (h : k < n) : (sTake n s)[k]? = some (s k) := by
  simp [sTake, h]

/-- Lazy: the answer of `take n` depends only on the first `n` elements. Two streams that agree
there give the same answer, whatever comes later. -/
theorem stream_take_looks_no_further (n : Nat) (s t : Stream' α) (h : ∀ i, i < n → s i = t i) :
    sTake n s = sTake n t := by
  simp only [sTake]
  apply List.map_congr_left
  intro i hi
  exact h i (List.mem_range.mp hi)

/-- Taking more only adds at the end: what was taken before is unchanged. -/
theorem stream_taking_more_only_adds (n m : Nat) (s : Stream' α) :
    sTake n s <+: sTake (n + m) s := by
  simp only [sTake, List.range_add, List.map_append]
  exact List.prefix_append _ _

/-- The stream starts with the initial value, and each element is `next` of the one before. -/
theorem stream_starts_at_initial_and_steps (initial : α) (next : α → α) (n : Nat) :
    iterate initial next 0 = initial ∧ iterate initial next (n + 1) = next (iterate initial next n) :=
  ⟨rfl, rfl⟩

/-- Leaving out the first element of `stream(initial, next)` is `stream(next initial, next)`. -/
theorem stream_tail_is_stream_from_the_next (initial : α) (next : α → α) :
    sSkip 1 (iterate initial next) = iterate (next initial) next := by
  funext i
  simp only [sSkip]
  induction i with
  | zero => rfl
  | succ i ih =>
    have : 1 + (i + 1) = (1 + i) + 1 := by omega
    rw [this]; simp only [iterate]; rw [ih]

/-- `repeat` gives the value `n` times. -/
theorem stream_repeat_take (n : Nat) (v : α) : sTake n (repeatOf v) = List.replicate n v := by
  apply List.ext_getElem
  · simp [sTake]
  · intro i h1 h2; simp [sTake, repeatOf]

/-- `repeat v` is the stream that starts at `v` and never moves. -/
theorem stream_repeat_is_iterate_of_identity (v : α) : repeatOf v = iterate v (fun x => x) := by
  funext i
  induction i with
  | zero => rfl
  | succ i ih => simp only [iterate, ← ih]; rfl

/-- Map then take is take then map: mapping changes each element and nothing else. -/
theorem stream_map_then_take (f : α → β) (n : Nat) (s : Stream' α) :
    sTake n (sMap f s) = (sTake n s).map f := by
  simp [sTake, sMap]

/-- Mapping with "do nothing" changes nothing; two maps in a row are one map with both steps. -/
theorem stream_map_identity_and_compose (f : α → β) (g : β → γ) (s : Stream' α) :
    sMap (fun x => x) s = s ∧ sMap g (sMap f s) = sMap (fun x => g (f x)) s :=
  ⟨rfl, rfl⟩

/-- Skipping `k` then taking `n` is taking `k + n` and dropping the first `k`. -/
theorem stream_skip_then_take (k n : Nat) (s : Stream' α) :
    sTake n (sSkip k s) = (sTake (k + n) s).drop k := by
  apply List.ext_getElem
  · simp [sTake]
  · intro i h1 h2
    simp [sTake, sSkip]

/-- Skipping nothing changes nothing; skipping twice is skipping the sum. -/
theorem stream_skip_zero_and_twice (j k : Nat) (s : Stream' α) :
    sSkip 0 s = s ∧ sSkip k (sSkip j s) = sSkip (j + k) s := by
  constructor
  · funext i; simp [sSkip]
  · funext i; simp [sSkip, Nat.add_assoc]

/-- Zip pairs the elements position by position. -/
theorem stream_zip_then_take (n : Nat) (s : Stream' α) (t : Stream' β) :
    sTake n (sZip s t) = (sTake n s).zip (sTake n t) := by
  apply List.ext_getElem
  · simp [sTake]
  · intro i h1 h2; simp [sTake, sZip]

/-- Everything a filter lets through passes the test, and came from the stream. -/
theorem stream_filter_only_lets_matches_through (p : α → Bool) (s : Stream' α) (fuel n : Nat) :
    ∀ x ∈ sFilterTake p s fuel n, p x = true ∧ x ∈ sTake fuel s := by
  intro x hx
  have := List.mem_of_mem_take hx
  rw [List.mem_filter] at this
  exact ⟨this.2, this.1⟩

/-- A filter keeps the order and invents nothing: its output is the stream with elements left out. -/
theorem stream_filter_keeps_the_order (p : α → Bool) (s : Stream' α) (fuel n : Nat) :
    (sFilterTake p s fuel n).Sublist (sTake fuel s) :=
  (List.take_sublist _ _).trans List.filter_sublist

/-- A filter never gives more than was asked for. -/
theorem stream_filter_never_more_than_asked (p : α → Bool) (s : Stream' α) (fuel n : Nat) :
    (sFilterTake p s fuel n).length ≤ n := by
  simp only [sFilterTake, List.length_take]; omega

/-- Looking further down the stream only adds matches at the end. -/
theorem stream_filter_looking_further_only_adds (p : α → Bool) (s : Stream' α) (fuel more n : Nat) :
    sFilterTake p s fuel n <+: sFilterTake p s (fuel + more) n := by
  simp only [sFilterTake, sTake, List.range_add, List.map_append, List.filter_append, List.take_append]
  exact List.prefix_append _ _

/-- A filter that lets everything through is no filter. -/
theorem stream_filter_that_passes_all (s : Stream' α) (fuel n : Nat) (h : n ≤ fuel) :
    sFilterTake (fun _ => true) s fuel n = sTake n s := by
  obtain ⟨m, rfl⟩ : ∃ m, fuel = n + m := ⟨fuel - n, by omega⟩
  have hall : ∀ l : List α, l.filter (fun _ => true) = l := fun l => List.filter_eq_self.mpr (fun _ _ => rfl)
  simp only [sFilterTake, hall, sTake, List.range_add, List.map_append]
  exact List.take_left' (by simp)

end stream

/-! ## emitter: tell everyone who asked to be told

An emitter keeps a list of listeners, in the order they subscribed. Each has a number of its own,
the event it listens to, and whether it listens once only. Emitting an event calls the listeners
of that event, in order. The model is that list; one thing happens at a time, and what a listener
does while it is being called (subscribe, unsubscribe, emit again) is outside it.
-/

section emitter

variable {ε : Type} [DecidableEq ε]

/-- One subscription. -/
structure Listener (ε : Type) where
  id : Nat
  event : ε
  once : Bool

/-- Subscribe: the new listener goes to the end. -/
def eOn (s : List (Listener ε)) (l : Listener ε) : List (Listener ε) := s ++ [l]

/-- Unsubscribe by number. -/
def eOff (s : List (Listener ε)) (id : Nat) : List (Listener ε) := s.filter (fun l => l.id != id)

/-- Who is called when `e` is emitted: the numbers of its listeners, in order. -/
def eCalled (s : List (Listener ε)) (e : ε) : List Nat := (s.filter (fun l => l.event = e)).map (·.id)

/-- The listeners left after `e` was emitted: the once-only listeners of `e` are gone. -/
def eAfter (s : List (Listener ε)) (e : ε) : List (Listener ε) :=
  s.filter (fun l => !(decide (l.event = e) && l.once))

/-- Emit several events in a row: everyone called, in order of calling. -/
def eCalledAll : List (Listener ε) → List ε → List Nat
  | _, [] => []
  | s, e :: es => eCalled s e ++ eCalledAll (eAfter s e) es

/-- Emit calls exactly the listeners of that event, in the order they subscribed. -/
theorem emitter_calls_listeners_in_order (s : List (Listener ε)) (l : Listener ε) (e : ε) :
    eCalled (eOn s l) e = eCalled s e ++ (if l.event = e then [l.id] else []) := by
  simp only [eCalled, eOn, List.filter_append, List.map_append]
  by_cases h : l.event = e <;> simp [h]

/-- An event nobody listens to calls nobody and changes nothing. -/
theorem emitter_event_without_listeners (s : List (Listener ε)) (e : ε) (h : ∀ l ∈ s, l.event ≠ e) :
    eCalled s e = [] ∧ eAfter s e = s := by
  constructor
  · simp only [eCalled, List.map_eq_nil_iff, List.filter_eq_nil_iff]
    intro l hl; simpa using h l hl
  · simp only [eAfter]
    apply List.filter_eq_self.mpr
    intro l hl; simp [h l hl]

/-- A listener of another event is not called. -/
theorem emitter_other_events_are_not_called (s : List (Listener ε)) (e : ε) (l : Listener ε)
    (h : l.event ≠ e) (hu : ∀ m ∈ s, m.id = l.id → m = l) : l.id ∉ eCalled s e := by
  simp only [eCalled, List.mem_map, List.mem_filter, decide_eq_true_eq]
  rintro ⟨m, ⟨hm, hme⟩, hid⟩
  exact h (hu m hm hid ▸ hme)

/-- Everyone called was subscribed: emit invents no listener. -/
theorem emitter_only_subscribers_are_called (s : List (Listener ε)) (e : ε) (id : Nat)
    (h : id ∈ eCalled s e) : ∃ l ∈ s, l.id = id ∧ l.event = e := by
  simp only [eCalled, List.mem_map, List.mem_filter, decide_eq_true_eq] at h
  obtain ⟨l, ⟨hl, he⟩, hid⟩ := h
  exact ⟨l, hl, hid, he⟩

/-- After an emit, no once-only listener of that event is left. -/
theorem emitter_once_listeners_are_gone_after (s : List (Listener ε)) (e : ε) :
    ∀ l ∈ eAfter s e, ¬ (l.event = e ∧ l.once = true) := by
  intro l hl
  simp only [eAfter, List.mem_filter, Bool.not_eq_true', Bool.and_eq_false_iff, decide_eq_false_iff_not] at hl
  rintro ⟨he, ho⟩
  rcases hl.2 with h | h
  · exact h he
  · rw [ho] at h; exact Bool.noConfusion h

/-- A once-only listener is called the first time its event is emitted and not the second. -/
theorem emitter_once_is_not_called_twice (s : List (Listener ε)) (e : ε) (id : Nat)
    (h : id ∈ eCalled (eAfter s e) e) : ∃ l ∈ s, l.id = id ∧ l.once = false := by
  simp only [eCalled, eAfter, List.mem_map, List.mem_filter, decide_eq_true_eq, Bool.not_eq_true',
    Bool.and_eq_false_iff, decide_eq_false_iff_not] at h
  obtain ⟨l, ⟨⟨hl, hk⟩, he⟩, hid⟩ := h
  refine ⟨l, hl, hid, ?_⟩
  rcases hk with hk | hk
  · exact absurd he hk
  · exact hk

/-- An emit leaves every lasting listener, and every listener of another event, where it was. -/
theorem emitter_emit_keeps_the_rest (s : List (Listener ε)) (e : ε) (l : Listener ε)
    (hl : l ∈ s) (h : l.once = false ∨ l.event ≠ e) : l ∈ eAfter s e := by
  simp only [eAfter, List.mem_filter, Bool.not_eq_true', Bool.and_eq_false_iff, decide_eq_false_iff_not]
  refine ⟨hl, ?_⟩
  rcases h with h | h
  · exact Or.inr h
  · exact Or.inl h

/-- Emitting never adds a listener and never reorders them. -/
theorem emitter_emit_only_removes (s : List (Listener ε)) (e : ε) : (eAfter s e).Sublist s :=
  List.filter_sublist

omit [DecidableEq ε] in
/-- After unsubscribing, that listener is gone. -/
theorem emitter_unsubscribed_is_gone (s : List (Listener ε)) (id : Nat) :
    ∀ l ∈ eOff s id, l.id ≠ id := by
  intro l hl
  simp only [eOff, List.mem_filter, bne_iff_ne] at hl
  exact hl.2

/-- Once unsubscribed, a listener is never called again, whatever is emitted and however often. -/
theorem emitter_unsubscribed_is_never_called (es : List ε) :
    ∀ (s : List (Listener ε)) (id : Nat), (∀ l ∈ s, l.id ≠ id) → id ∉ eCalledAll s es := by
  induction es with
  | nil => intro s id _; simp [eCalledAll]
  | cons e es ih =>
    intro s id h
    simp only [eCalledAll, List.mem_append, not_or]
    constructor
    · intro hc
      obtain ⟨l, hl, hid, _⟩ := emitter_only_subscribers_are_called s e id hc
      exact h l hl hid
    · exact ih (eAfter s e) id (fun l hl => h l ((emitter_emit_only_removes s e).subset hl))

/-- Unsubscribing changes nothing for an event the removed listeners did not listen to: the same
listeners are called, in the same order. Doing it twice changes nothing more. -/
theorem emitter_unsubscribe_touches_no_one_else (s : List (Listener ε)) (id : Nat) (e : ε)
    (h : ∀ l ∈ s, l.id = id → l.event ≠ e) :
    eCalled (eOff s id) e = eCalled s e ∧ eOff (eOff s id) id = eOff s id := by
  constructor
  · simp only [eCalled, eOff, List.filter_filter]
    congr 1
    apply List.filter_congr
    intro l hl
    by_cases he : l.event = e
    · have : l.id ≠ id := fun hid => h l hl hid he
      simp [he, this]
    · simp [he]
  · simp only [eOff, List.filter_filter]
    apply List.filter_congr
    intro l _; simp

/-- With no listeners, nothing is ever called. -/
theorem emitter_cleared_calls_nobody (es : List ε) : eCalledAll ([] : List (Listener ε)) es = [] := by
  induction es with
  | nil => rfl
  | cons e es ih => simpa [eCalledAll, eCalled, eAfter] using ih

/-- Subscribing a listener adds exactly one call to its own event. -/
theorem emitter_listener_count (s : List (Listener ε)) (l : Listener ε) :
    (eCalled (eOn s l) l.event).length = (eCalled s l.event).length + 1 := by
  rw [emitter_calls_listeners_in_order]; simp

/-- A subscription that may be to every event: `none` listens to all of them. -/
structure WListener (ε : Type) where
  id : Nat
  event : Option ε

/-- Who is called when `e` is emitted and some listen to everything: the listeners of `e` in
order, then the listeners of every event in order. -/
def wCalled (s : List (WListener ε)) (e : ε) : List Nat :=
  ((s.filter (fun l => l.event = some e)).map (·.id)) ++ ((s.filter (fun l => l.event = none)).map (·.id))

/-- A listener of every event is told about each event, whatever its name. -/
theorem emitter_wildcard_hears_every_event (s : List (WListener ε)) (l : WListener ε) (e : ε)
    (hl : l ∈ s) (hw : l.event = none) : l.id ∈ wCalled s e := by
  simp only [wCalled, List.mem_append, List.mem_map, List.mem_filter]
  exact Or.inr ⟨l, ⟨hl, by simp [hw]⟩, rfl⟩

/-- Nobody is called twice for one event: a listener of every event is told once, not once as a
listener of that event and once more as a listener of all. -/
theorem emitter_nobody_is_called_twice (s : List (WListener ε)) (e : ε)
    (hn : (s.map (·.id)).Nodup) : (wCalled s e).Nodup := by
  induction s with
  | nil => simp [wCalled]
  | cons a t ih =>
    have hn' := List.nodup_cons.mp hn
    have iht := ih hn'.2
    have hsub : ∀ x ∈ wCalled t e, x ∈ t.map (·.id) := by
      intro x hx
      simp only [wCalled, List.mem_append, List.mem_map, List.mem_filter] at hx
      rcases hx with ⟨l, ⟨hl, _⟩, rfl⟩ | ⟨l, ⟨hl, _⟩, rfl⟩ <;> exact List.mem_map.mpr ⟨l, hl, rfl⟩
    have hna : a.id ∉ wCalled t e := fun hx => hn'.1 (hsub _ hx)
    simp only [wCalled] at iht hna ⊢
    cases hev : a.event with
    | none =>
      simp only [List.filter_cons, hev]
      simp only [reduceCtorEq, decide_false, decide_true, Bool.false_eq_true, ↓reduceIte, List.map_cons]
      rw [List.nodup_append] at iht ⊢
      refine ⟨iht.1, List.nodup_cons.mpr ⟨fun hx => hna (List.mem_append.mpr (Or.inr hx)), iht.2.1⟩, ?_⟩
      intro x hx y hy
      rcases List.mem_cons.mp hy with rfl | hy
      · intro hxy; exact hna (List.mem_append.mpr (Or.inl (hxy ▸ hx)))
      · exact iht.2.2 x hx y hy
    | some v =>
      by_cases hve : v = e
      · subst hve
        simp only [List.filter_cons, hev]
        simp only [reduceCtorEq, decide_false, decide_true, Bool.false_eq_true, ↓reduceIte, List.map_cons, List.cons_append]
        exact List.nodup_cons.mpr ⟨hna, iht⟩
      · have : (some v = some e) = False := by simp [hve]
        simp only [List.filter_cons, hev, this]
        simpa using iht

/-- A listener of every event, added last, is called last: after the listeners already there,
in their order. -/
theorem emitter_wildcard_comes_after (s : List (WListener ε)) (l : WListener ε) (e : ε) (hw : l.event = none) :
    wCalled (s ++ [l]) e = wCalled s e ++ [l.id] := by
  simp [wCalled, List.filter_append, hw]

/-- With no listener of every event, emit calls exactly the listeners of that event. -/
theorem emitter_without_wildcards (s : List (WListener ε)) (e : ε) (h : ∀ l ∈ s, l.event ≠ none) :
    wCalled s e = (s.filter (fun l => l.event = some e)).map (·.id) := by
  have : s.filter (fun l => decide (l.event = none)) = [] := by
    rw [List.filter_eq_nil_iff]; intro l hl; simpa using h l hl
  simp [wCalled, this]

end emitter

/-! ## iterator: walk through a collection one element at a time

An iterator is a list and a position in it. `hasNext` asks whether anything is left, `next` gives
the element at the position and moves on, `reset` goes back to the start. What is left to read is
the list from the position on; map, filter, take, drop and fold are the list operations on that.
One thing reads the iterator at a time; two readers sharing one position are outside the model.
-/

section iterator

variable {α β : Type}

/-- A list and how far we have read. -/
structure Iter (α : Type) where
  all : List α
  pos : Nat

namespace Iter

/-- What is left to read. -/
def rest (it : Iter α) : List α := it.all.drop it.pos

def hasNext (it : Iter α) : Bool := decide (it.pos < it.all.length)

/-- The next element and the iterator after it, or nothing when exhausted. -/
def next (it : Iter α) : Option (α × Iter α) :=
  match it.all[it.pos]? with
  | some x => some (x, { it with pos := it.pos + 1 })
  | none => none

def reset (it : Iter α) : Iter α := { it with pos := 0 }

/-- Read everything that is left: the elements, and the iterator afterwards. -/
def drain (it : Iter α) : List α × Iter α := (it.rest, { it with pos := max it.pos it.all.length })

end Iter

/-- A new iterator has everything left to read. -/
theorem iterator_starts_with_everything (l : List α) : (Iter.mk l 0).rest = l := by
  simp [Iter.rest]

/-- `hasNext` and `next` agree: there is a next element exactly when `hasNext` says so. -/
theorem iterator_hasNext_agrees_with_next (it : Iter α) : it.hasNext = true ↔ it.next.isSome = true := by
  simp only [Iter.hasNext, Iter.next, decide_eq_true_eq]
  constructor
  · intro h
    simp [List.getElem?_eq_getElem h]
  · intro h
    by_cases hp : it.pos < it.all.length
    · exact hp
    · simp [List.getElem?_eq_none (Nat.le_of_not_lt hp)] at h

/-- Exhaustion: once `hasNext` is false, `next` gives nothing. -/
theorem iterator_exhausted_gives_nothing (it : Iter α) (h : it.hasNext = false) : it.next = none := by
  simp only [Iter.hasNext, decide_eq_false_iff_not, Nat.not_lt] at h
  simp [Iter.next, List.getElem?_eq_none h]

/-- `next` gives the first element left, and what is left afterwards is the rest: in order, none skipped. -/
theorem iterator_next_gives_the_first_left (it it' : Iter α) (x : α) (h : it.next = some (x, it')) :
    it.rest = x :: it'.rest := by
  simp only [Iter.next] at h
  cases hx : it.all[it.pos]? with
  | none => simp [hx] at h
  | some y =>
    simp only [hx, Option.some.injEq, Prod.mk.injEq] at h
    obtain ⟨rfl, rfl⟩ := h
    have hlt : it.pos < it.all.length := by
      by_cases hp : it.pos < it.all.length
      · exact hp
      · simp [List.getElem?_eq_none (Nat.le_of_not_lt hp)] at hx
    have hy : it.all[it.pos] = y := by
      simpa [List.getElem?_eq_getElem hlt] using hx
    simp only [Iter.rest]
    rw [List.drop_eq_getElem_cons hlt, hy]

/-- Reset goes back to the start, in the middle or after the end: everything is there to read again. -/
theorem iterator_reset_gives_everything_again (it : Iter α) : it.reset.rest = it.all := by
  simp [Iter.reset, Iter.rest]

/-- Resetting twice is resetting once. -/
theorem iterator_reset_twice_is_once (it : Iter α) : it.reset.reset = it.reset := rfl

/-- After reading everything, nothing is left; a reset brings it all back. -/
theorem iterator_drained_is_exhausted (it : Iter α) :
    it.drain.2.hasNext = false ∧ it.drain.2.reset.rest = it.all := by
  constructor
  · have h : ¬ (max it.pos it.all.length < it.all.length) := by omega
    simp [Iter.drain, Iter.hasNext, h]
  · simp [Iter.drain, Iter.reset, Iter.rest]

/-- `take n` never gives more than `n`, and gives the first ones. -/
theorem iterator_take_gives_the_first_n (n : Nat) (l : List α) :
    (l.take n).length ≤ n ∧ l.take n <+: l :=
  ⟨by simp only [List.length_take]; omega, List.take_prefix n l⟩

/-- Taking `n` and dropping `n` split the elements: nothing lost, nothing read twice. -/
theorem iterator_take_and_drop_split (n : Nat) (l : List α) : l.take n ++ l.drop n = l :=
  List.take_append_drop n l

/-- Take after drop (law 4): skip `n`, then the next `m`. The k-th of them is element `n + k`. -/
theorem iterator_take_after_drop (n m k : Nat) (l : List α) (h : k < m) :
    ((l.drop n).take m)[k]? = l[n + k]? := by
  simp [h]

/-- Law 1 as the spec states it is false: filtering after a map is not mapping after a filter.
Doubling 1, 2, 3 and keeping what is above 2 gives 4, 6; keeping first and doubling gives 6. -/
theorem iterator_law_filter_and_map_do_not_swap :
    (([1, 2, 3] : List Nat).map (· * 2)).filter (fun x => decide (x > 2))
      ≠ (([1, 2, 3] : List Nat).filter (fun x => decide (x > 2))).map (· * 2) := by
  decide

/-- The law that does hold: filtering after a map is mapping after a filter that tests the mapped value. -/
theorem iterator_filter_after_map (f : α → β) (p : β → Bool) (l : List α) :
    (l.map f).filter p = (l.filter (fun x => p (f x))).map f := by
  induction l with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.map_cons, List.filter_cons]
    by_cases h : p (f x) = true <;> simp [h, ih]

/-- So the two orders agree when the test cannot tell a value from its mapped value. -/
theorem iterator_filter_and_map_swap_when_test_ignores_map (f : α → α) (p : α → Bool) (l : List α)
    (h : ∀ x, p (f x) = p x) : (l.map f).filter p = (l.filter p).map f := by
  rw [iterator_filter_after_map]
  congr 1
  apply List.filter_congr
  intro x _; exact h x

/-- `toList` is a fold that appends each element: fold sees every element once, in order. -/
theorem iterator_toList_is_a_fold (l : List α) : l.foldl (fun acc x => acc ++ [x]) [] = l := by
  suffices h : ∀ acc : List α, l.foldl (fun acc x => acc ++ [x]) acc = acc ++ l by simpa using h []
  induction l with
  | nil => intro acc; simp
  | cons x xs ih => intro acc; simp [List.foldl_cons, ih]

end iterator

/-! ## list: a list that is never changed, only built on

The brick's list is Lean's own list: empty, or a first element in front of a list. Most of the
rules below are Lean's own facts about lists, restated under the names the spec uses. Sharing of
memory between lists, and that nothing can write into a list, are facts about each language and
are outside the model.
-/

section list

variable {α β γ : Type}

/-- Are two lists equal, given a way to compare two elements? -/
def listEq (eq : α → α → Bool) : List α → List α → Bool
  | [], [] => true
  | x :: xs, y :: ys => eq x y && listEq eq xs ys
  | _, _ => false

/-- A list is empty exactly when its length is zero. -/
theorem list_empty_iff_length_zero (l : List α) : l.isEmpty = true ↔ l.length = 0 := by
  cases l <;> simp

/-- Putting an element in front: it is the head, what was there is the tail, and the length grows by one. -/
theorem list_cons_head_tail_length (x : α) (l : List α) :
    (x :: l).head? = some x ∧ (x :: l).tail = l ∧ (x :: l).length = l.length + 1 :=
  ⟨rfl, rfl, rfl⟩

/-- A list that is not empty is its head in front of its tail. An empty list has no head. -/
theorem list_is_head_then_tail (l : List α) :
    (l = [] ∧ l.head? = none) ∨ (∃ x, l.head? = some x ∧ l = x :: l.tail) := by
  cases l with
  | nil => exact Or.inl ⟨rfl, rfl⟩
  | cons x xs => exact Or.inr ⟨x, rfl, rfl⟩

/-- Law 1: two maps in a row are one map with both steps; mapping with "do nothing" changes nothing. -/
theorem list_map_laws (f : α → β) (g : β → γ) (l : List α) :
    (l.map f).map g = l.map (fun x => g (f x)) ∧ l.map (fun x => x) = l := by
  constructor
  · simp [List.map_map, Function.comp_def]
  · simp

/-- Map keeps the length; filter never makes a list longer and keeps only what passes. -/
theorem list_map_and_filter_sizes (f : α → β) (p : α → Bool) (l : List α) :
    (l.map f).length = l.length ∧ (l.filter p).length ≤ l.length ∧ ∀ x ∈ l.filter p, p x = true :=
  ⟨List.length_map f, List.length_filter_le p l, fun _ hx => (List.mem_filter.mp hx).2⟩

/-- Law 2, on both sides: appending the empty list changes nothing. -/
theorem list_append_empty (l : List α) : l ++ [] = l ∧ [] ++ l = l := ⟨List.append_nil l, rfl⟩

/-- Appending is associative: three lists in a row give the same list however they are grouped. -/
theorem list_append_is_associative (a b c : List α) : (a ++ b) ++ c = a ++ (b ++ c) :=
  List.append_assoc a b c

/-- Law 4: the length of two lists appended is the sum of their lengths. -/
theorem list_append_adds_lengths (a b : List α) : (a ++ b).length = a.length + b.length :=
  List.length_append

/-- Appending keeps both lists whole and in order: the first is the start, the second the end. -/
theorem list_append_keeps_both (a b : List α) : a <+: a ++ b ∧ b <:+ a ++ b :=
  ⟨List.prefix_append a b, List.suffix_append a b⟩

/-- Reversing twice gives the list back; reversing keeps the length. -/
theorem list_reverse_twice (l : List α) : l.reverse.reverse = l ∧ l.reverse.length = l.length :=
  ⟨List.reverse_reverse l, List.length_reverse⟩

/-- Reversing two lists appended is the second reversed, then the first reversed. -/
theorem list_reverse_of_append (a b : List α) : (a ++ b).reverse = b.reverse ++ a.reverse :=
  List.reverse_append

/-- What law 3 should say: folding two lists appended is folding the first, then the second
from where the first ended. (The law as written folds an accumulator as if it were a list; it
cannot be written down.) -/
theorem list_fold_of_append (f : β → α → β) (init : β) (a b : List α) :
    (a ++ b).foldl f init = b.foldl f (a.foldl f init) :=
  List.foldl_append

/-- Folding from the left is folding from the right over the reversed list. -/
theorem list_fold_left_is_fold_right_reversed (f : β → α → β) (init : β) (l : List α) :
    l.foldl f init = l.reverse.foldr (fun x acc => f acc x) init := by
  simp [List.foldr_reverse]

/-- Length is a fold that counts. -/
theorem list_length_is_a_fold (l : List α) : l.foldl (fun n _ => n + 1) 0 = l.length := by
  suffices h : ∀ k, l.foldl (fun n _ => n + 1) k = k + l.length by simp [h]
  induction l with
  | nil => intro k; rfl
  | cons x xs ih => intro k; simp only [List.foldl_cons, ih, List.length_cons]; omega

/-- Lists of different lengths are never equal. -/
theorem list_equals_needs_same_length (eq : α → α → Bool) (a b : List α)
    (h : listEq eq a b = true) : a.length = b.length := by
  induction a generalizing b with
  | nil => cases b <;> simp_all [listEq]
  | cons x xs ih =>
    cases b with
    | nil => simp [listEq] at h
    | cons y ys =>
      simp only [listEq, Bool.and_eq_true] at h
      simp [ih ys h.2]

/-- If every element equals itself, every list equals itself. With a comparison that fails on
some element (NaN under `==`), a list holding it does not equal itself. -/
theorem list_equals_itself_iff_elements_do (eq : α → α → Bool) (l : List α) :
    listEq eq l l = true ↔ ∀ x ∈ l, eq x x = true := by
  induction l with
  | nil => simp [listEq]
  | cons x xs ih => simp [listEq, ih]

/-- With an exact comparison of elements, `equals` says yes exactly for the same list. -/
theorem list_equals_is_sameness [DecidableEq α] (a b : List α) :
    listEq (fun x y => decide (x = y)) a b = true ↔ a = b := by
  induction a generalizing b with
  | nil => cases b <;> simp [listEq]
  | cons x xs ih =>
    cases b with
    | nil => simp [listEq]
    | cons y ys => simp [listEq, ih]

end list

/-! ## lens: read and replace one part of a value, without touching the rest

A lens is two functions: `get` reads a part out of a whole, `set` gives a new whole with that
part replaced. A lens is well-behaved when three laws hold: you read back what you set, setting
what is already there changes nothing, and the second of two sets wins. The model is the pair of
functions; that the old whole is left untouched in memory is a fact about each language.
-/

section lens

variable {σ α β γ κ : Type}

structure Lens (σ α : Type) where
  get : σ → α
  set : σ → α → σ

/-- The three lens laws. -/
structure Lens.Lawful (l : Lens σ α) : Prop where
  get_set : ∀ s a, l.get (l.set s a) = a
  set_get : ∀ s, l.set s (l.get s) = s
  set_set : ∀ s a b, l.set (l.set s a) b = l.set s b

/-- Change the part with a function. -/
def Lens.modify (l : Lens σ α) (s : σ) (f : α → α) : σ := l.set s (f (l.get s))

/-- First `outer`, then `inner` inside what `outer` sees. -/
def Lens.comp (outer : Lens σ α) (inner : Lens α β) : Lens σ β where
  get s := inner.get (outer.get s)
  set s b := outer.set s (inner.set (outer.get s) b)

/-- The lens that sees the whole. -/
def Lens.whole : Lens σ σ := ⟨fun s => s, fun _ a => a⟩

/-- One field of a record, the record seen as a function from field names to values. -/
def Lens.field [DecidableEq κ] (k : κ) : Lens (κ → α) α where
  get s := s k
  set s a := fun j => if j = k then a else s j

/-- One position of a list. Outside the list there is nothing to see and nothing is changed. -/
def Lens.at (i : Nat) : Lens (List α) (Option α) where
  get l := l[i]?
  set l a := match a with
    | some x => l.set i x
    | none => l

/-- Modifying reads back as the function applied to what was there. -/
theorem lens_modify_reads_back (l : Lens σ α) (h : l.Lawful) (s : σ) (f : α → α) :
    l.get (l.modify s f) = f (l.get s) := h.get_set s _

/-- Modifying with "do nothing" changes nothing. -/
theorem lens_modify_identity (l : Lens σ α) (h : l.Lawful) (s : σ) : l.modify s (fun a => a) = s :=
  h.set_get s

/-- Two modifications in a row are one with both steps (holdout 4). -/
theorem lens_modify_twice (l : Lens σ α) (h : l.Lawful) (s : σ) (f g : α → α) :
    l.modify (l.modify s f) g = l.modify s (fun a => g (f a)) := by
  simp only [Lens.modify, h.get_set, h.set_set]

/-- Setting is modifying with a function that ignores what was there. -/
theorem lens_set_is_modify_with_a_constant (l : Lens σ α) (s : σ) (a : α) :
    l.set s a = l.modify s (fun _ => a) := rfl

/-- Composing two well-behaved lenses gives a well-behaved lens: nesting keeps the laws (holdouts 2, 5). -/
theorem lens_compose_keeps_the_laws (outer : Lens σ α) (inner : Lens α β)
    (ho : outer.Lawful) (hi : inner.Lawful) : (outer.comp inner).Lawful where
  get_set s b := by simp [Lens.comp, ho.get_set, hi.get_set]
  set_get s := by simp [Lens.comp, hi.set_get, ho.set_get]
  set_set s a b := by simp [Lens.comp, ho.get_set, ho.set_set, hi.set_set]

/-- A composed lens reads the inner part of the outer part. -/
theorem lens_compose_reads_through (outer : Lens σ α) (inner : Lens α β) (s : σ) :
    (outer.comp inner).get s = inner.get (outer.get s) := rfl

/-- Composition is associative: three lenses nest the same way however they are grouped. -/
theorem lens_compose_is_associative (a : Lens σ α) (b : Lens α β) (c : Lens β γ) :
    (a.comp b).comp c = a.comp (b.comp c) := rfl

/-- The lens that sees the whole is well-behaved and composing with it changes nothing. -/
theorem lens_whole_is_neutral (l : Lens σ α) :
    (Lens.whole : Lens σ σ).Lawful ∧ Lens.whole.comp l = l ∧ l.comp Lens.whole = l :=
  ⟨⟨fun _ _ => rfl, fun _ => rfl, fun _ _ _ => rfl⟩, rfl, rfl⟩

/-- A field lens is well-behaved. -/
theorem lens_field_is_lawful [DecidableEq κ] (k : κ) : (Lens.field k : Lens (κ → α) α).Lawful where
  get_set s a := by simp [Lens.field]
  set_get s := by funext j; by_cases h : j = k <;> simp [Lens.field, h]
  set_set s a b := by funext j; by_cases h : j = k <;> simp [Lens.field, h]

/-- Setting one field leaves every other field as it was. -/
theorem lens_field_leaves_the_others [DecidableEq κ] (k j : κ) (s : κ → α) (a : α) (h : j ≠ k) :
    (Lens.field k).get ((Lens.field j).set s a) = s k := by
  have : k ≠ j := fun e => h e.symm
  simp [Lens.field, this]

/-- Inside the list, a position lens gives back what was set, keeps the length and leaves every
other position as it was. -/
theorem lens_position_inside_the_list (i : Nat) (l : List α) (x : α) (h : i < l.length) :
    (Lens.at i).get ((Lens.at i).set l (some x)) = some x
      ∧ ((Lens.at i).set l (some x)).length = l.length
      ∧ ∀ j, j ≠ i → ((Lens.at i).set l (some x))[j]? = l[j]? := by
  refine ⟨?_, ?_, ?_⟩
  · simp [Lens.at, h]
  · simp [Lens.at]
  · intro j hj
    have : i ≠ j := fun e => hj e.symm
    simp [Lens.at, List.getElem?_set_ne this]

/-- Outside the list a set changes nothing, so the value set does not read back: the first lens
law fails there. -/
theorem lens_position_outside_the_list (i : Nat) (l : List α) (x : α) (h : l.length ≤ i) :
    (Lens.at i).set l (some x) = l ∧ (Lens.at i).get ((Lens.at i).set l (some x)) = none := by
  have hs : l.set i x = l := List.set_eq_of_length_le h
  simp [Lens.at, hs, List.getElem?_eq_none h]

/-- The custom lens in the scenarios (read the number of items, write a separate count) is not
well-behaved: what is set does not read back. A whole is modelled as its item count and its count field. -/
theorem lens_scenario_custom_lens_breaks_a_law :
    ¬ (Lens.mk (fun s : Nat × Nat => s.1) (fun s v => (s.1, v))).Lawful := by
  intro h
  have := h.get_set (3, 0) 10
  simp at this

end lens

/-! ## matcher: a list of cases, and the first one that fits decides

A matcher is the level 1 `select` with one thing added: a case can name a value instead of a
test, and then it fits exactly that value. So the rules here are taken from the select theorems.
Patterns that take a value apart (the spec's "destructuring") and the compiler's check that no
case is missing are outside the model.
-/

section matcher

variable {α β : Type} [DecidableEq α]

open Uncode.L1 (select selectTestsRun)

/-- A pattern: this very value, or anything that passes a test. -/
inductive Pat (α : Type) where
  | value (v : α)
  | test (p : α → Bool)

/-- Whether a value fits a pattern. -/
def Pat.fits : Pat α → α → Bool
  | .value v, x => decide (x = v)
  | .test p, x => p x

/-- Run a matcher: the cases in order, then the default if there is one. `none` is "no match". -/
def matchRun (cases : List (Pat α × (α → β))) (dflt : Option (α → β)) (x : α) : Option β :=
  select (cases.map (fun c => (c.1.fits, c.2))) dflt x

/-- A value pattern fits that value and no other. -/
theorem matcher_value_pattern_fits_only_that_value (v x : α) :
    (Pat.value v).fits x = true ↔ x = v := by
  simp [Pat.fits]

/-- A value pattern is the test "is it this value?": naming a value adds nothing a test cannot say. -/
theorem matcher_value_pattern_is_a_test (v : α) (h : α → β) (rest : List (Pat α × (α → β)))
    (d : Option (α → β)) (x : α) :
    matchRun ((Pat.value v, h) :: rest) d x = matchRun ((Pat.test (fun y => decide (y = v)), h) :: rest) d x := rfl

/-- Law "ordered matching": the first case that fits decides, whatever comes after it. -/
theorem matcher_first_match_wins (before after : List (Pat α × (α → β))) (c : Pat α × (α → β))
    (d : Option (α → β)) (x : α) (hb : ∀ b ∈ before, b.1.fits x = false) (hc : c.1.fits x = true) :
    matchRun (before ++ c :: after) d x = some (c.2 x) := by
  simp only [matchRun, List.map_append, List.map_cons]
  apply Uncode.L1.select_first_match_wins
  · intro b hb'
    obtain ⟨b0, hb0, rfl⟩ := List.mem_map.mp hb'
    exact hb b0 hb0
  · exact hc

/-- When nothing fits, the default decides; with no default there is no answer (a match error). -/
theorem matcher_nothing_fits (cases : List (Pat α × (α → β))) (d : Option (α → β)) (x : α)
    (h : ∀ c ∈ cases, c.1.fits x = false) : matchRun cases d x = d.map (fun f => f x) := by
  apply Uncode.L1.select_nothing_matches
  intro c hc
  obtain ⟨c0, hc0, rfl⟩ := List.mem_map.mp hc
  exact h c0 hc0

/-- With a default there is always an answer. -/
theorem matcher_with_default_always_answers (cases : List (Pat α × (α → β))) (d : α → β) (x : α) :
    ∃ r, matchRun cases (some d) x = some r :=
  Uncode.L1.select_with_default_always_answers _ d x

/-- Exhaustive without a default: if every value fits some case, there is always an answer. -/
theorem matcher_all_cases_covered_always_answers (cases : List (Pat α × (α → β))) (x : α)
    (h : ∃ c ∈ cases, c.1.fits x = true) : (matchRun cases none x).isSome = true := by
  induction cases with
  | nil => obtain ⟨c, hc, _⟩ := h; cases hc
  | cons c rest ih =>
    by_cases hf : c.1.fits x = true
    · simp [matchRun, select, hf]
    · obtain ⟨c', hc', hfit⟩ := h
      rcases List.mem_cons.mp hc' with rfl | hin
      · exact absurd hfit hf
      · have := ih ⟨c', hin, hfit⟩
        simpa [matchRun, select, hf] using this

/-- Adding cases at the end never changes an answer already given: later cases only catch what
earlier ones let through. -/
theorem matcher_later_cases_change_nothing_decided (cases more : List (Pat α × (α → β)))
    (d : Option (α → β)) (x : α) (r : β) (h : matchRun cases none x = some r) :
    matchRun (cases ++ more) d x = some r := by
  simp only [matchRun, List.map_append] at *
  rw [Uncode.L1.select_joins, h]

/-- The default is used only when nothing fits: if some case fits, the default does not matter. -/
theorem matcher_default_only_when_nothing_fits (cases : List (Pat α × (α → β)))
    (d d' : Option (α → β)) (x : α) (h : ∃ c ∈ cases, c.1.fits x = true) :
    matchRun cases d x = matchRun cases d' x := by
  have hs := matcher_all_cases_covered_always_answers (β := β) cases x h
  cases hr : matchRun cases none x with
  | none => rw [hr] at hs; cases hs
  | some r =>
    have h1 := matcher_later_cases_change_nothing_decided cases [] d x r hr
    have h2 := matcher_later_cases_change_nothing_decided cases [] d' x r hr
    simp only [List.append_nil] at h1 h2
    rw [h1, h2]

/-- A case that fits nothing an earlier case does not already catch never decides: it can be
taken out and no answer changes. This is the dead case behind a catch-all, or a repeated value. -/
theorem matcher_shadowed_case_never_decides (before after : List (Pat α × (α → β)))
    (c : Pat α × (α → β)) (d : Option (α → β)) (x : α)
    (h : c.1.fits x = true → ∃ b ∈ before, b.1.fits x = true) :
    matchRun (before ++ c :: after) d x = matchRun (before ++ after) d x := by
  induction before with
  | nil =>
    have hc : c.1.fits x = false := by
      cases hf : c.1.fits x with
      | false => rfl
      | true => obtain ⟨b, hb, _⟩ := h hf; cases hb
    simp [matchRun, select, hc]
  | cons b bs ih =>
    by_cases hb : b.1.fits x = true
    · simp [matchRun, select, hb]
    · have ih' := ih (fun hf => by
        obtain ⟨b', hb', hfit⟩ := h hf
        rcases List.mem_cons.mp hb' with rfl | hin
        · exact absurd hfit hb
        · exact ⟨b', hin, hfit⟩)
      simpa [matchRun, select, hb] using ih'

/-- Short-circuit: never more tests are looked at than there are cases. -/
theorem matcher_stops_testing_at_the_first_fit (cases : List (Pat α × (α → β))) (x : α) :
    selectTestsRun (cases.map (fun c => (c.1.fits, c.2))) x ≤ cases.length := by
  have := Uncode.L1.select_tests_run_bounds (cases.map (fun c => (c.1.fits, c.2))) x
  simpa using this

/-! ### Shapes: a pattern for a value made of parts

A shape names a pattern for each part. A list shape fits a list of the same length whose items
fit one by one. A record shape names some fields; the others are not looked at. -/

/-- A list shape: one pattern per position. -/
def shapeFits : List (Pat α) → List α → Bool
  | [], [] => true
  | p :: ps, x :: xs => p.fits x && shapeFits ps xs
  | _, _ => false

/-- A record shape: a pattern for each named field of a record seen as a function from names to values. -/
def recordFits {κ : Type} (parts : List (κ × Pat α)) (r : κ → α) : Bool :=
  parts.all (fun kp => kp.2.fits (r kp.1))

/-- A list shape fits only a list of its own length. -/
theorem matcher_shape_needs_the_same_length (ps : List (Pat α)) (xs : List α)
    (h : shapeFits ps xs = true) : ps.length = xs.length := by
  induction ps generalizing xs with
  | nil => cases xs <;> simp_all [shapeFits]
  | cons p ps ih =>
    cases xs with
    | nil => simp [shapeFits] at h
    | cons x xs =>
      simp only [shapeFits, Bool.and_eq_true] at h
      simp [ih xs h.2]

/-- A list shape fits exactly when every part fits its own position, and the lengths agree. -/
theorem matcher_shape_fits_iff_every_part_fits (ps : List (Pat α)) (xs : List α) :
    shapeFits ps xs = true ↔
      ps.length = xs.length ∧ ∀ i (hp : i < ps.length) (hx : i < xs.length), ps[i].fits xs[i] = true := by
  induction ps generalizing xs with
  | nil => cases xs <;> simp [shapeFits]
  | cons p ps ih =>
    cases xs with
    | nil => simp [shapeFits]
    | cons x xs =>
      simp only [shapeFits, Bool.and_eq_true, ih, List.length_cons, Nat.add_right_cancel_iff]
      constructor
      · rintro ⟨hp, hl, hrest⟩
        refine ⟨hl, ?_⟩
        intro i hi hx
        cases i with
        | zero => simpa using hp
        | succ j => simpa using hrest j (by omega) (by omega)
      · rintro ⟨hl, hall⟩
        refine ⟨by simpa using hall 0 (by omega) (by omega), hl, ?_⟩
        intro i hi hx
        have := hall (i + 1) (by omega) (by omega)
        simp only [List.getElem_cons_succ] at this
        exact this

/-- A shape made of value patterns fits exactly that list: taking a value apart and naming each
part is naming the value. -/
theorem matcher_shape_of_values_is_that_list (vs xs : List α) :
    shapeFits (vs.map Pat.value) xs = true ↔ xs = vs := by
  induction vs generalizing xs with
  | nil => cases xs <;> simp [shapeFits]
  | cons v vs ih =>
    cases xs with
    | nil => simp [shapeFits]
    | cons x xs => simp [shapeFits, Pat.fits, ih]

/-- A record shape fits exactly when every named field fits its pattern. -/
theorem matcher_record_shape_fits_iff_every_named_part_fits {κ : Type} (parts : List (κ × Pat α)) (r : κ → α) :
    recordFits parts r = true ↔ ∀ kp ∈ parts, kp.2.fits (r kp.1) = true := by
  simp [recordFits, List.all_eq_true]

/-- A record shape does not look at fields it does not name: two records that agree on the named
fields get the same answer. -/
theorem matcher_record_shape_ignores_other_fields {κ : Type} (parts : List (κ × Pat α)) (r r' : κ → α)
    (h : ∀ kp ∈ parts, r kp.1 = r' kp.1) : recordFits parts r = recordFits parts r' := by
  induction parts with
  | nil => rfl
  | cons kp rest ih =>
    have h0 := h kp (List.mem_cons_self ..)
    have ih' := ih (fun q hq => h q (List.mem_cons_of_mem _ hq))
    simp only [recordFits, List.all_cons] at ih' ⊢
    rw [h0, ih']

/-- A shape is a test like any other, so every matcher rule holds for it: here, the first case
whose shape fits decides. -/
theorem matcher_shape_is_a_test (ps : List (Pat α)) (h : List α → β)
    (rest : List (Pat (List α) × (List α → β))) (d : Option (List α → β)) (xs : List α)
    (hf : shapeFits ps xs = true) :
    matchRun ((Pat.test (shapeFits ps), h) :: rest) d xs = some (h xs) := by
  simp [matchRun, select, Pat.fits, hf]

/-! Tests that can fail. Above, a test says yes or no. In code a test is the caller's function and
can fail with an error. Then the match stops with that error: a failed test is not a "no". -/

/-- Run a matcher whose tests can fail: the cases in order, then the default. A test that fails
ends the match with its error. -/
def matchRunE {ε : Type} : List ((α → Except ε Bool) × (α → β)) → Option (α → β) → α → Except ε (Option β)
  | [], d, x => .ok (d.map (fun f => f x))
  | (t, h) :: rest, d, x =>
      match t x with
      | .error e => .error e
      | .ok true => .ok (some (h x))
      | .ok false => matchRunE rest d x

omit [DecidableEq α] in
/-- A test that fails is not a "no": if the cases before it did not fit, the match ends with
that test's error, whatever comes after it. -/
theorem matcher_a_failed_test_ends_the_match {ε : Type} (before after : List ((α → Except ε Bool) × (α → β)))
    (c : (α → Except ε Bool) × (α → β)) (d : Option (α → β)) (x : α) (e : ε)
    (hb : ∀ b ∈ before, b.1 x = .ok false) (hc : c.1 x = .error e) :
    matchRunE (before ++ c :: after) d x = .error e := by
  induction before with
  | nil => simp [matchRunE, hc]
  | cons b rest ih =>
      have hb0 := hb b (by simp)
      obtain ⟨t, h⟩ := b
      simp only [List.cons_append, matchRunE]
      simp only at hb0
      rw [hb0]
      exact ih (fun y hy => hb y (List.mem_cons_of_mem _ hy))

omit [DecidableEq α] in
/-- A test after the case that fits is never called, so its failure is never seen. -/
theorem matcher_a_failure_after_the_fit_is_not_seen {ε : Type} (before after : List ((α → Except ε Bool) × (α → β)))
    (c : (α → Except ε Bool) × (α → β)) (d : Option (α → β)) (x : α)
    (hb : ∀ b ∈ before, b.1 x = .ok false) (hc : c.1 x = .ok true) :
    matchRunE (before ++ c :: after) d x = .ok (some (c.2 x)) := by
  induction before with
  | nil => simp [matchRunE, hc]
  | cons b rest ih =>
      have hb0 := hb b (by simp)
      obtain ⟨t, h⟩ := b
      simp only [List.cons_append, matchRunE]
      simp only at hb0
      rw [hb0]
      exact ih (fun y hy => hb y (List.mem_cons_of_mem _ hy))

/-- When no test ever fails this is the matcher of the rules above. -/
theorem matcher_tests_that_never_fail_are_matchRun {ε : Type} (cases : List (Pat α × (α → β)))
    (d : Option (α → β)) (x : α) :
    matchRunE (cases.map (fun c => ((fun y => (Except.ok (c.1.fits y) : Except ε Bool)), c.2))) d x
      = .ok (matchRun cases d x) := by
  induction cases with
  | nil => cases d <;> simp [matchRunE, matchRun, select]
  | cons c rest ih =>
      simp only [List.map_cons, matchRunE]
      cases hf : c.1.fits x
      · simp only [ih]
        simp [matchRun, select, hf]
      · simp [matchRun, select, hf]

end matcher

/-! ## transformer: a row of steps that data passes through

A transformer is a list of steps applied to a list of items, one step after the other: change
each item, keep some, or just look. A final step may combine what is left into one value. The
model is that list of steps; work on several items at once (`parallel`) is outside it.
-/

section transformer

variable {α β : Type}

/-- One step: change each item, keep the items that pass, or look without touching. -/
inductive TStep (α : Type) where
  | map (f : α → α)
  | filter (p : α → Bool)
  | tap

/-- What one step does to the items. Looking changes nothing. -/
def TStep.apply : TStep α → List α → List α
  | .map f, l => l.map f
  | .filter p, l => l.filter p
  | .tap, l => l

/-- Run the steps in order. -/
def tRun (steps : List (TStep α)) (l : List α) : List α := steps.foldl (fun acc s => s.apply acc) l

/-- What each `tap` saw, in order: the items as they were at its place in the row. -/
def tSeen : List (TStep α) → List α → List (List α)
  | [], _ => []
  | .tap :: rest, l => l :: tSeen rest l
  | s :: rest, l => tSeen rest (s.apply l)

/-- A transformer with no steps gives back what it was given. -/
theorem transformer_no_steps_is_identity (l : List α) : tRun ([] : List (TStep α)) l = l := rfl

/-- Steps chain: running two rows one after the other is running them joined. So adding a step
to a transformer never changes what the steps before it do. -/
theorem transformer_steps_chain (first second : List (TStep α)) (l : List α) :
    tRun (first ++ second) l = tRun second (tRun first l) := by
  simp [tRun, List.foldl_append]

/-- Two maps in a row are one map with both changes. -/
theorem transformer_two_maps_are_one (f g : α → α) (l : List α) :
    tRun [.map f, .map g] l = tRun [.map (fun x => g (f x))] l := by
  simp [tRun, TStep.apply, List.map_map, Function.comp_def]

/-- Two filters in a row are one filter that asks for both. -/
theorem transformer_two_filters_are_one (p q : α → Bool) (l : List α) :
    tRun [.filter p, .filter q] l = tRun [.filter (fun x => p x && q x)] l := by
  simp [tRun, TStep.apply, List.filter_filter, Bool.and_comm]

/-- A map followed by a filter is a filter on the changed value followed by the map. Taken from
the iterator brick's corrected law. -/
theorem transformer_map_then_filter (f : α → α) (p : α → Bool) (l : List α) :
    tRun [.map f, .filter p] l = tRun [.filter (fun x => p (f x)), .map f] l := by
  simp only [tRun, List.foldl_cons, List.foldl_nil, TStep.apply]
  exact iterator_filter_after_map f p l

/-- Looking changes nothing: a `tap` can be taken out of the row and the result is the same. -/
theorem transformer_tap_changes_nothing (before after : List (TStep α)) (l : List α) :
    tRun (before ++ .tap :: after) l = tRun (before ++ after) l := by
  simp [tRun, TStep.apply]

/-- A `tap` sees the items as they are at its place: after every step before it, before any step after it. -/
theorem transformer_tap_sees_its_place (before : List (TStep α)) (l : List α)
    (h : ∀ s ∈ before, s ≠ TStep.tap) : tSeen (before ++ [.tap]) l = [tRun before l] := by
  induction before generalizing l with
  | nil => rfl
  | cons s rest ih =>
    have hs : s ≠ TStep.tap := h s (List.mem_cons_self ..)
    have ih' := ih (s.apply l) (fun t ht => h t (List.mem_cons_of_mem _ ht))
    cases s with
    | tap => exact absurd rfl hs
    | map f => simpa [tSeen, tRun] using ih'
    | filter p => simpa [tSeen, tRun] using ih'

/-- No step adds items: what comes out is never longer than what went in. -/
theorem transformer_never_adds_items (steps : List (TStep α)) (l : List α) :
    (tRun steps l).length ≤ l.length := by
  induction steps generalizing l with
  | nil => exact Nat.le_refl _
  | cons s rest ih =>
    have h1 : (s.apply l).length ≤ l.length := by
      cases s with
      | map f => simp [TStep.apply]
      | filter p => exact List.length_filter_le p l
      | tap => exact Nat.le_refl _
    exact Nat.le_trans (ih (s.apply l)) h1

/-- A map followed by a final combining step is one combining step that changes each item as it goes. -/
theorem transformer_map_then_reduce (g : α → α) (f : β → α → β) (init : β) (l : List α) :
    (tRun [.map g] l).foldl f init = l.foldl (fun acc x => f acc (g x)) init := by
  simp [tRun, TStep.apply, List.foldl_map]

/-- Working in batches gives the same as working on everything at once, whatever the batch size,
when the work is done item by item. Taken from the batch brick: the chunks lose nothing. -/
theorem transformer_batches_give_the_same (n : Nat) (hn : 0 < n) (g : α → β) (l : List α) :
    ((chunk n l).map (List.map g)).flatten = l.map g := by
  rw [← List.map_flatten, batch_loses_nothing n hn l]

/-! ### Several items at once

`parallel` works on several items at the same time and puts each result at the position of its
item. In what order the items finish is not up to the caller. The model is that order: any
ordering of the positions. What it does not model is time, or the limit on how many run at once. -/

/-- The results as they come in: each finished position with its result, in the order of finishing. -/
def finished (f : α → β) (l : List α) (order : List Nat) : List (Nat × Option β) :=
  order.map (fun i => (i, l[i]?.map f))

/-- The result filed at position `i`. -/
def filedAt (done : List (Nat × Option β)) (i : Nat) : Option β :=
  (done.find? (fun e => e.1 == i)).bind (·.2)

/-- Whatever the order of finishing, the result filed at a position is the work done on the item
at that position. So the results come out in the order of the input. -/
theorem transformer_parallel_order_of_finishing_does_not_matter (f : α → β) (l : List α)
    (order : List Nat) (i : Nat) (hi : i ∈ order) :
    filedAt (finished f l order) i = l[i]?.map f := by
  induction order with
  | nil => cases hi
  | cons j rest ih =>
    by_cases hj : j = i
    · subst hj; simp [filedAt, finished]
    · have hin : i ∈ rest := by
        rcases List.mem_cons.mp hi with h | h
        · exact absurd h.symm hj
        · exact h
      have := ih hin
      simp only [filedAt, finished, List.map_cons] at this ⊢
      have hne : (j == i) = false := by simpa using hj
      simp only [List.find?_cons, hne]
      exact this

/-- When every position has finished, the results read off in input order are the plain map:
doing the work at once and doing it in turn give the same list. -/
theorem transformer_parallel_gives_the_plain_map (f : α → β) (l : List α) (order : List Nat)
    (h : ∀ i, i < l.length → i ∈ order) :
    (List.range l.length).map (filedAt (finished f l order)) = (l.map f).map some := by
  apply List.ext_getElem
  · simp
  · intro i h1 h2
    have hi : i < l.length := by simpa using h1
    simp [transformer_parallel_order_of_finishing_does_not_matter f l order i (h i hi), hi]

end transformer

end Uncode.L2
