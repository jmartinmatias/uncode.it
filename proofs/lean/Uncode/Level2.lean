/-!
# uncode.it, level 2, started: record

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

/-- An accepted entry goes on the end and nothing before it changes. -/
theorem record_add_appends (good : E → Bool) (time : E → Nat) (log log' : List E) (e : E)
    (h : add good time log e = some log') : log' = e :: log := by
  unfold add at h
  split at h
  · exact (Option.some.inj h).symm
  · cases h

/-- Adding to a good log gives a good log. So every log made only with `add` is good. -/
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

end Uncode.L2
