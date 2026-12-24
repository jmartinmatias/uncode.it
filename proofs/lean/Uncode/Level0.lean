/-!
# uncode.it, level 0: the 19 axioms, proved in Lean 4

Each primitive is written as a Lean function and every law its spec states
(`specs/level-0/*/SPEC.md`) is a theorem below. Lean checks every proof.

What this proves: the *spec* is consistent, for every possible input.
What it does not prove: that the TypeScript, Python and Go code follow it.
That link is made by tests in each language (see README.md here).

tap and memoize moved to level 1 on 22 Nov 2026 (they break level 0's own rule of
no side effects and no hidden state); their proofs are in Level1.lean.

Primitives whose meaning depends on memory or run-time types (clone, is-type, noop) are modelled in the smallest pure form that keeps the
law the spec cares about. `equals` and `compare` are modelled with a number
type that has NaN, because that is where the spec leaves a gap.
-/

namespace Uncode.L0

universe u v w x
variable {α : Type u} {β : Type v} {γ : Type w} {δ : Type x}

/-! ## identity -/
def identity (a : α) : α := a

theorem identity_returns_input (a : α) : identity a = a := rfl
theorem identity_of_identity : identity (identity : α → α) = identity := rfl

/-! ## compose (left to right: f first, then g) -/
def compose (f : α → β) (g : β → γ) : α → γ := fun a => g (f a)
def composeRight (f : β → γ) (g : α → β) : α → γ := fun a => f (g a)

theorem compose_left_identity (f : α → β) : compose identity f = f := rfl
theorem compose_right_identity (f : α → β) : compose f identity = f := rfl
theorem compose_assoc (f : α → β) (g : β → γ) (h : γ → δ) :
    compose (compose f g) h = compose f (compose g h) := rfl
theorem composeRight_is_compose_flipped (f : β → γ) (g : α → β) :
    composeRight f g = compose g f := rfl

/-- `composeAll f g h = h ∘ g ∘ f`, for functions of one type (as the spec's examples are). -/
def composeAll : List (α → α) → α → α
  | [] => identity
  | f :: fs => compose f (composeAll fs)

theorem composeAll_empty : composeAll ([] : List (α → α)) = identity := rfl
theorem composeAll_single (f : α → α) : composeAll [f] = f := rfl
theorem composeAll_three (f g h : α → α) (a : α) : composeAll [f, g, h] a = h (g (f a)) := rfl
theorem composeAll_append (fs gs : List (α → α)) :
    composeAll (fs ++ gs) = compose (composeAll fs) (composeAll gs) := by
  induction fs with
  | nil => rfl
  | cons f fs ih => simp only [List.cons_append, composeAll, ih]; rfl

/-! ## constant -/
def constant (c : α) : β → α := fun _ => c

theorem constant_ignores_input (c : α) (a b : β) : constant c a = constant c b := rfl
theorem constant_returns_value (c : α) (b : β) : constant c b = c := rfl

/-! ## converge: one input, two functions, one combined answer (the S combinator) -/
/-- `converge combine f g x = combine (f x) (g x)`. -/
def converge (combine : β → γ → δ) (f : α → β) (g : α → γ) : α → δ := fun a => combine (f a) (g a)
/-- The classic S combinator: `S f g x = f x (g x)`. -/
def S (f : α → β → γ) (g : α → β) : α → γ := fun a => f a (g a)

theorem converge_applies_both (combine : β → γ → δ) (f : α → β) (g : α → γ) (a : α) :
    converge combine f g a = combine (f a) (g a) := rfl
/-- S is converge with identity as its first branch. -/
theorem S_is_converge_with_identity (f : α → β → γ) (g : α → β) : S f g = converge f identity g := rfl
/-- converge into a pair applies two functions to one input and pairs the results. -/
theorem converge_pair_fork (f : α → β) (g : α → γ) (a : α) : converge Prod.mk f g a = (f a, g a) := rfl
/-- converge after compose: preparing the input first is the same as preparing it in each branch. -/
theorem converge_compose (combine : β → γ → δ) (f : α → β) (g : α → γ) {ε : Type u} (h : ε → α) :
    compose h (converge combine f g) = converge combine (compose h f) (compose h g) := rfl
/-- S, K and nothing else rebuild identity: S K K = I, for any second branch. -/
theorem SKK_is_identity (g : α → β) : S (fun a (_ : β) => constant a ()) g = identity := rfl
/-- With K and S (constant and converge), composition can be built: S (K f) g = f ∘ g. -/
theorem SK_builds_compose (f : β → γ) (g : α → β) : S (fun _ => f) g = compose g f := rfl

/-! ## apply -/
def apply (f : α → β) (a : α) : β := f a
def applyTo (a : α) (f : α → β) : β := f a
def applyLater (f : α → β) (a : α) : Unit → β := fun _ => f a

theorem applyTo_is_apply (f : α → β) (a : α) : applyTo a f = apply f a := rfl
theorem apply_identity (a : α) : apply identity a = a := rfl
theorem apply_constant (c : β) (a : α) : apply (constant c) a = c := rfl
theorem applyLater_runs_when_called (f : α → β) (a : α) : applyLater f a () = apply f a := rfl

/-! ## flip -/
def flip (f : α → β → γ) : β → α → γ := fun b a => f a b

theorem flip_swaps (f : α → β → γ) (a : α) (b : β) : flip f b a = f a b := rfl
theorem flip_flip (f : α → β → γ) : flip (flip f) = f := rfl

/-! ## curry and partial -/
def curry (f : α × β → γ) : α → β → γ := fun a b => f (a, b)
def uncurry (f : α → β → γ) : α × β → γ := fun p => f p.1 p.2
def «partial» (f : α → β → γ) (a : α) : β → γ := f a

theorem curry_then_uncurry (f : α × β → γ) : uncurry (curry f) = f := by
  funext p; cases p; rfl
theorem uncurry_then_curry (f : α → β → γ) : curry (uncurry f) = f := rfl
theorem curry_one_at_a_time (f : α × β → γ) (a : α) (b : β) : curry f a b = f (a, b) := rfl
theorem flip_of_curry (f : α × β → γ) (a : α) (b : β) : flip (curry f) b a = f (a, b) := rfl
theorem partial_fixes_first (f : α → β → γ) (a : α) (b : β) : «partial» f a b = f a b := rfl
theorem partial_is_curry (f : α × β → γ) (a : α) (b : β) : «partial» (curry f) a b = f (a, b) := rfl

/-! ## not, and, or (with the predicate forms) -/
def notFn (p : α → Bool) : α → Bool := fun a => !p a
def andFn (p q : α → Bool) : α → Bool := fun a => p a && q a
def orFn (p q : α → Bool) : α → Bool := fun a => p a || q a
def andAll (ps : List (α → Bool)) (a : α) : Bool := ps.all (fun p => p a)
def orAll (ps : List (α → Bool)) (a : α) : Bool := ps.any (fun p => p a)

/-- Short-circuit: the second argument is a thunk that is never forced when the first decides. -/
def andLazy (a : Bool) (b : Unit → Bool) : Bool := if a then b () else false
def orLazy (a : Bool) (b : Unit → Bool) : Bool := if a then true else b ()

theorem not_not (b : Bool) : (!!b) = b := by cases b <;> rfl
theorem notFn_notFn (p : α → Bool) : notFn (notFn p) = p := by
  funext a; simp [notFn]
theorem and_false_skips_second (b : Unit → Bool) : andLazy false b = false := rfl
theorem or_true_skips_second (b : Unit → Bool) : orLazy true b = true := rfl
theorem andLazy_is_and (a b : Bool) : andLazy a (fun _ => b) = (a && b) := by cases a <;> rfl
theorem orLazy_is_or (a b : Bool) : orLazy a (fun _ => b) = (a || b) := by cases a <;> rfl
theorem andAll_empty_is_true (a : α) : andAll ([] : List (α → Bool)) a = true := rfl
theorem orAll_empty_is_false (a : α) : orAll ([] : List (α → Bool)) a = false := rfl
theorem andFn_is_andAll (p q : α → Bool) (a : α) : andFn p q a = andAll [p, q] a := by
  simp [andFn, andAll]
theorem orFn_is_orAll (p q : α → Bool) (a : α) : orFn p q a = orAll [p, q] a := by
  simp [orFn, orAll]
/-- De Morgan: "not all" is "at least one is not". -/
theorem not_andAll (ps : List (α → Bool)) (a : α) :
    notFn (andAll ps) a = orAll (ps.map notFn) a := by
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    simp only [notFn, andAll, orAll, List.all_cons, List.map_cons, List.any_cons] at *
    rw [Bool.not_and, ih]

/-! ## pair -/
def pair (a : α) (b : β) : α × β := (a, b)
def mapPair (f : α → γ) (g : β → δ) (p : α × β) : γ × δ := (f p.1, g p.2)

theorem first_of_pair (a : α) (b : β) : (pair a b).1 = a := rfl
theorem second_of_pair (a : α) (b : β) : (pair a b).2 = b := rfl
theorem mapPair_identity (p : α × β) : mapPair identity identity p = p := rfl
theorem mapPair_compose {ε : Type u} {ζ : Type v} (f₁ : α → γ) (f₂ : γ → ε) (g₁ : β → δ) (g₂ : δ → ζ)
    (p : α × β) : mapPair (compose f₁ f₂) (compose g₁ g₂) p = mapPair f₂ g₂ (mapPair f₁ g₁ p) := rfl

/-! ## nothing (absence is a value of its own, distinct from 0, "" and false) -/
def nothing : Option α := none
def isNothing : Option α → Bool
  | none => true
  | some _ => false
def withDefault (o : Option α) (d : α) : α := o.getD d

theorem isNothing_nothing : isNothing (nothing : Option α) = true := rfl
theorem isNothing_value (a : α) : isNothing (some a) = false := rfl
theorem zero_is_not_nothing : isNothing (some (0 : Nat)) = false := rfl
theorem empty_string_is_not_nothing : isNothing (some "") = false := rfl
theorem false_is_not_nothing : isNothing (some false) = false := rfl
theorem withDefault_nothing (d : α) : withDefault nothing d = d := rfl
theorem withDefault_value (a d : α) : withDefault (some a) d = a := rfl

/-! ## noop: every function that returns nothing useful is the same function -/
def noop (_ : α) : Unit := ()

theorem noop_unique (f : α → Unit) : f = noop := by funext a; rfl

/-! ## clone: on immutable data a copy equals the original -/
def clone (a : α) : α := a
theorem clone_equals_original (a : α) : clone a = a := rfl
-- That the copy shares no memory with the original cannot be stated in pure Lean:
-- it is a fact about each language's heap, checked by that language's tests.

/-! ## is-type: every value has exactly one type name -/
inductive Value where
  | number (n : Int)
  | string (s : String)
  | boolean (b : Bool)
  | function
  | pair (a b : Value)
  | list (xs : List Value)
  | nothing
  | object

def isType : Value → String
  | .number _ => "number" | .string _ => "string" | .boolean _ => "boolean"
  | .function => "function" | .pair _ _ => "pair" | .list _ => "list"
  | .nothing => "nothing" | .object => "object"

def isNumber (v : Value) : Bool := isType v == "number"
def isNothingType (v : Value) : Bool := isType v == "nothing"

theorem isNumber_matches_isType (v : Value) : isNumber v = (isType v == "number") := rfl
theorem isType_nothing : isType .nothing = "nothing" := rfl
theorem isType_pair (a b : Value) : isType (.pair a b) = "pair" := rfl
/-- Each kind of value gets its own name, as the spec lists them. -/
theorem isType_names (n : Int) (s : String) (b : Bool) (x y : Value) (xs : List Value) :
    isType (.number n) = "number" ∧ isType (.string s) = "string" ∧ isType (.boolean b) = "boolean" ∧
    isType .function = "function" ∧ isType (.pair x y) = "pair" ∧ isType (.list xs) = "list" ∧
    isType .nothing = "nothing" ∧ isType .object = "object" := ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩
/-- isNothingType is true of nothing, and of nothing else. -/
theorem isNothingType_only_nothing (v : Value) : isNothingType v = true ↔ v = .nothing := by
  cases v <;> simp [isNothingType, isType]
theorem isType_one_of_eight (v : Value) :
    isType v ∈ ["number", "string", "boolean", "function", "pair", "list", "nothing", "object"] := by
  cases v <;> simp [isType]

/-! ## equals and compare, on numbers that include NaN -/

/-- A floating-point number as far as ordering is concerned: NaN, or an ordinary value. -/
inductive Num where
  | nan
  | val (q : Int)
  deriving DecidableEq

/-- IEEE 754 equality, the language default: NaN is not equal to itself. -/
def ieeeEq : Num → Num → Bool
  | .val a, .val b => a == b
  | _, _ => false

/-- The spec's equality: like IEEE, except NaN equals NaN. -/
def specEq : Num → Num → Bool
  | .nan, .nan => true
  | .val a, .val b => a == b
  | _, _ => false

theorem ieee_nan_not_equal_to_itself : ieeeEq .nan .nan = false := rfl
theorem specEq_reflexive (a : Num) : specEq a a = true := by cases a <;> simp [specEq]
theorem specEq_symmetric (a b : Num) : specEq a b = specEq b a := by
  cases a <;> cases b <;> simp only [specEq]
  rename_i x y
  by_cases h : x = y
  · subst h; rfl
  · have h2 : (x == y) = false := by simpa using h
    have h3 : (y == x) = false := by simpa using Ne.symm h
    rw [h2, h3]
theorem specEq_transitive (a b c : Num) (h₁ : specEq a b = true) (h₂ : specEq b c = true) :
    specEq a c = true := by
  cases a <;> cases b <;> cases c <;> simp_all [specEq]
/-- The spec's equality is exactly "is the same number". -/
theorem specEq_is_identity (a b : Num) : specEq a b = true ↔ a = b := by
  cases a <;> cases b <;> simp [specEq]

/-! ### deepEquals on nested data -/

/-- Data as JSON has it. Lists and objects are written cell by cell, so Lean can recurse on
    them directly. Objects are compared in a fixed key order: the implementations compare keys
    regardless of order, which is the same as comparing both objects with their keys sorted. -/
inductive Json where
  | null
  | undef
  | num (n : Num)
  | str (s : String)
  | bool (b : Bool)
  | nil
  | cons (head tail : Json)
  | empty
  | field (key : String) (value rest : Json)
  deriving DecidableEq

def deepEq : Json → Json → Bool
  | .null, .null => true
  | .undef, .undef => true
  | .num a, .num b => specEq a b
  | .str a, .str b => a == b
  | .bool a, .bool b => a == b
  | .nil, .nil => true
  | .cons h t, .cons h' t' => deepEq h h' && deepEq t t'
  | .empty, .empty => true
  | .field k v r, .field k' v' r' => k == k' && deepEq v v' && deepEq r r'
  | _, _ => false

/-- deepEquals is exactly "the same data": nothing more is equal, nothing less. -/
theorem deepEq_iff_eq (a b : Json) : deepEq a b = true ↔ a = b := by
  induction a generalizing b with
  | num n => cases b <;> simp [deepEq, specEq_is_identity]
  | cons h t ih₁ ih₂ => cases b <;> simp [deepEq, ih₁, ih₂]
  | field k v r ih₁ ih₂ => cases b <;> simp [deepEq, ih₁, ih₂, and_assoc]
  | _ => cases b <;> simp [deepEq]

theorem deepEq_reflexive (a : Json) : deepEq a a = true := (deepEq_iff_eq a a).2 rfl
theorem deepEq_symmetric (a b : Json) : deepEq a b = deepEq b a := by
  rw [Bool.eq_iff_iff, deepEq_iff_eq, deepEq_iff_eq]; exact ⟨Eq.symm, Eq.symm⟩
theorem deepEq_transitive (a b c : Json) (h₁ : deepEq a b = true) (h₂ : deepEq b c = true) :
    deepEq a c = true := by
  rw [deepEq_iff_eq] at *; rw [h₁, h₂]
/-- On single values deepEquals is equals: the two must never disagree. -/
theorem deepEq_agrees_with_equals (a b : Num) : deepEq (.num a) (.num b) = specEq a b := rfl
theorem deepEq_nan_inside_a_list :
    deepEq (.cons (.num .nan) .nil) (.cons (.num .nan) .nil) = true := rfl
theorem deepEq_null_is_not_undefined : deepEq .null .undef = false := rfl
theorem deepEq_list_is_not_object : deepEq .nil .empty = false := rfl
/-- A value with one more key in front is not deep-equal to the value without it. -/
theorem deepEq_extra_key (k : String) (v r : Json) : deepEq r (.field k v r) = false := by
  cases h : deepEq r (.field k v r)
  · rfl
  · rw [deepEq_iff_eq] at h
    have : sizeOf r < sizeOf (Json.field k v r) := by simp; omega
    rw [← h] at this; omega

/-! ### hash: any fingerprint taken from the value respects equals -/

/-- Deep-equal values have equal hashes, for any hash that is a function of the value. Which values
    count as equal is decided by `deepEq` on this model's values. -/
theorem hash_respects_equals {H : Type} (h : Json → H) (a b : Json) (e : deepEq a b = true) :
    h a = h b := by
  rw [(deepEq_iff_eq a b).1 e]
-- Not proved: that the canonical encoding is one-to-one, and that SHA-256 does not collide.

/-- Ordering of two ordinary numbers: -1, 0 or 1. -/
def cmpInt (a b : Int) : Int := if a < b then -1 else if a = b then 0 else 1

theorem cmpInt_neg (a b : Int) : cmpInt a b = -1 ↔ a < b := by
  unfold cmpInt; split <;> (try split) <;> omega
theorem cmpInt_pos (a b : Int) : cmpInt a b = 1 ↔ b < a := by
  unfold cmpInt; split <;> (try split) <;> omega
theorem cmpInt_zero (a b : Int) : cmpInt a b = 0 ↔ a = b := by
  unfold cmpInt; split <;> (try split) <;> omega

/-- On ordinary numbers, ordering is consistent: a is below b exactly when b is above a.
    Transitivity is the next theorem. -/
theorem cmpInt_consistent (a b : Int) : cmpInt a b = -1 ↔ cmpInt b a = 1 := by
  rw [cmpInt_neg, cmpInt_pos]
theorem cmpInt_transitive (a b c : Int) (h₁ : cmpInt a b = -1) (h₂ : cmpInt b c = -1) :
    cmpInt a c = -1 := by
  rw [cmpInt_neg] at *; omega

/-- Ordering as the spec states it, read literally: -1 if a < b, 0 if equal, 1 otherwise. -/
def lessThan : Num → Num → Bool
  | .val a, .val b => decide (a < b)
  | _, _ => false
def compareLiteral (a b : Num) : Int :=
  if lessThan a b then -1 else if specEq a b then 0 else 1

theorem compareLiteral_on_numbers (a b : Int) : compareLiteral (.val a) (.val b) = cmpInt a b := by
  simp [compareLiteral, lessThan, specEq, cmpInt]

/-- THE GAP: read literally, the spec breaks its own consistency rule once NaN is in play.
    NaN compared with 1 says "greater", and 1 compared with NaN also says "greater". -/
theorem spec_compare_inconsistent_with_nan :
    compareLiteral .nan (.val 1) = 1 ∧ compareLiteral (.val 1) .nan = 1 := by decide

/-- Code that orders with the language's own `<` and `==` (as the Python code does)
    also disagrees with equals: NaN equals NaN, yet compares as "greater" than itself. -/
def compareIEEE (a b : Num) : Int :=
  if lessThan a b then -1 else if ieeeEq a b then 0 else 1

theorem ieee_compare_disagrees_with_equals :
    specEq .nan .nan = true ∧ compareIEEE .nan .nan = 1 := by decide
theorem ieee_compare_inconsistent_with_nan :
    compareIEEE .nan (.val 1) = 1 ∧ compareIEEE (.val 1) .nan = 1 := by decide

/-- One fix: put NaN after every number (what the TypeScript code does). -/
def compareNaNLast : Num → Num → Int
  | .nan, .nan => 0
  | .nan, .val _ => 1
  | .val _, .nan => -1
  | .val a, .val b => cmpInt a b

/-- The other fix: put NaN before every number (what Go's `cmp.Compare` does). -/
def compareNaNFirst : Num → Num → Int
  | .nan, .nan => 0
  | .nan, .val _ => -1
  | .val _, .nan => 1
  | .val a, .val b => cmpInt a b

theorem nanLast_consistent (a b : Num) : compareNaNLast a b = -1 ↔ compareNaNLast b a = 1 := by
  cases a <;> cases b <;> simp [compareNaNLast, cmpInt_consistent]
theorem nanLast_agrees_with_equals (a b : Num) : compareNaNLast a b = 0 ↔ specEq a b = true := by
  cases a <;> cases b <;> simp [compareNaNLast, specEq, cmpInt_zero]
theorem nanLast_transitive (a b c : Num) (h₁ : compareNaNLast a b = -1) (h₂ : compareNaNLast b c = -1) :
    compareNaNLast a c = -1 := by
  cases a <;> cases b <;> cases c <;> simp_all [compareNaNLast]
  exact cmpInt_transitive _ _ _ h₁ h₂

theorem nanFirst_consistent (a b : Num) : compareNaNFirst a b = -1 ↔ compareNaNFirst b a = 1 := by
  cases a <;> cases b <;> simp [compareNaNFirst, cmpInt_consistent]
theorem nanFirst_agrees_with_equals (a b : Num) : compareNaNFirst a b = 0 ↔ specEq a b = true := by
  cases a <;> cases b <;> simp [compareNaNFirst, specEq, cmpInt_zero]
theorem nanFirst_transitive (a b c : Num) (h₁ : compareNaNFirst a b = -1) (h₂ : compareNaNFirst b c = -1) :
    compareNaNFirst a c = -1 := by
  cases a <;> cases b <;> cases c <;> simp_all [compareNaNFirst]
  exact cmpInt_transitive _ _ _ h₁ h₂

/-- The two fixes disagree on NaN against 0, so the spec has to choose one. That each fix is sound
    is proved by the `nanLast_*` and `nanFirst_*` theorems. -/
theorem the_two_fixes_disagree : compareNaNLast .nan (.val 0) ≠ compareNaNFirst .nan (.val 0) := by decide

/-- THE CHOICE (owner, 22 Nov 2026): NaN goes last. This is the spec's compare on numbers. -/
def compare : Num → Num → Int := compareNaNLast

theorem compare_consistent (a b : Num) : compare a b = -1 ↔ compare b a = 1 := nanLast_consistent a b
theorem compare_transitive (a b c : Num) (h₁ : compare a b = -1) (h₂ : compare b c = -1) :
    compare a c = -1 := nanLast_transitive a b c h₁ h₂
theorem compare_agrees_with_equals (a b : Num) : compare a b = 0 ↔ specEq a b = true :=
  nanLast_agrees_with_equals a b
theorem compare_nan_last (q : Int) : compare .nan (.val q) = 1 ∧ compare (.val q) .nan = -1 := ⟨rfl, rfl⟩

/-! ## compareBy and reverseCompare -/
def compareBy (cmp : β → β → Int) (key : α → β) : α → α → Int := fun a b => cmp (key a) (key b)
def reverseCompare (cmp : α → α → Int) : α → α → Int := fun a b => cmp b a

theorem compareBy_uses_key (cmp : β → β → Int) (key : α → β) (a b : α) :
    compareBy cmp key a b = cmp (key a) (key b) := rfl
theorem reverse_reverse (cmp : α → α → Int) : reverseCompare (reverseCompare cmp) = cmp := rfl
theorem reverse_swaps (cmp : α → α → Int) (a b : α) : reverseCompare cmp a b = cmp b a := rfl

/-! ## valid-text: text that is, or is not, valid Unicode

A text is a list of code points, given as numbers. A code point from D800 to DFFF is a surrogate:
half of a pair, not a character. Python and lunna text is exactly such a list. TypeScript text is
the same list with one difference of form: a high surrogate followed by a low one cannot be held
apart from the character the pair stands for, so such a text is already joined there. Go and Rust
text is bytes; their rule (one U+FFFD for each byte that is not part of valid UTF-8) is tested in
those languages and is not modelled here. `scripts/valid_text_diff.py` runs these definitions next
to the five languages. -/

/-- A surrogate: a code point from D800 to DFFF. -/
def vtSur (c : Nat) : Bool := 0xD800 ≤ c && c ≤ 0xDFFF
/-- A high surrogate, the first half of a pair. -/
def vtHi (c : Nat) : Bool := 0xD800 ≤ c && c ≤ 0xDBFF
/-- A low surrogate, the second half of a pair. -/
def vtLo (c : Nat) : Bool := 0xDC00 ≤ c && c ≤ 0xDFFF
/-- The character a pair stands for. -/
def vtJoin (h l : Nat) : Nat := 0x10000 + (h - 0xD800) * 0x400 + (l - 0xDC00)
/-- A surrogate that is left alone is read as U+FFFD. -/
def vtFix (c : Nat) : Nat := if vtSur c then 0xFFFD else c

/-- Valid text holds no surrogate. -/
def vtValid (t : List Nat) : Bool := t.all (fun c => !vtSur c)

/-- The text with every high surrogate that is followed by a low one joined with it into the
    character the pair stands for, and every other surrogate read as U+FFFD. -/
def vtRepaired : List Nat → List Nat
  | [] => []
  | [c] => [vtFix c]
  | h :: l :: rest => if vtHi h && vtLo l then vtJoin h l :: vtRepaired rest else vtFix h :: vtRepaired (l :: rest)

/-- The UTF-8 bytes of one code point. -/
def vtUtf8 (c : Nat) : List Nat :=
  if c < 0x80 then [c]
  else if c < 0x800 then [0xC0 + c / 64, 0x80 + c % 64]
  else if c < 0x10000 then [0xE0 + c / 4096, 0x80 + c / 64 % 64, 0x80 + c % 64]
  else [0xF0 + c / 262144, 0x80 + c / 4096 % 64, 0x80 + c / 64 % 64, 0x80 + c % 64]

/-- The bytes a text is hashed and stored as: the UTF-8 of the repaired text. -/
def vtEncoded (t : List Nat) : List Nat := (vtRepaired t).flatMap vtUtf8

theorem vtFix_not_sur (c : Nat) : vtSur (vtFix c) = false := by
  unfold vtFix; split <;> simp_all [vtSur]
theorem vtJoin_not_sur (h l : Nat) : vtSur (vtJoin h l) = false := by
  have : ¬ vtJoin h l ≤ 0xDFFF := by unfold vtJoin; omega
  simp [vtSur, this]
theorem vtHi_sur {c : Nat} (h : vtHi c = true) : vtSur c = true := by
  simp [vtHi, vtSur] at *; omega

/-- Repaired text is valid. -/
theorem valid_text_repaired_is_valid (t : List Nat) : vtValid (vtRepaired t) = true := by
  fun_induction vtRepaired t <;> simp_all [vtValid, vtFix_not_sur, vtJoin_not_sur]

/-- Repairing valid text changes nothing. -/
theorem valid_text_repaired_of_valid (t : List Nat) (h : vtValid t = true) : vtRepaired t = t := by
  fun_induction vtRepaired t with
  | case1 => rfl
  | case2 c => simp_all [vtValid, vtFix]
  | case3 c l rest hp ih =>
    have := vtHi_sur (c := c) (by simp_all)
    simp_all [vtValid]
  | case4 c l rest hp ih =>
    simp_all [vtValid, vtFix]

/-- Repairing twice is repairing once. -/
theorem valid_text_repaired_twice (t : List Nat) : vtRepaired (vtRepaired t) = vtRepaired t :=
  valid_text_repaired_of_valid _ (valid_text_repaired_is_valid t)

/-- A text is valid exactly when repairing it changes nothing. -/
theorem valid_text_valid_iff_unchanged (t : List Nat) : vtValid t = true ↔ vtRepaired t = t :=
  ⟨valid_text_repaired_of_valid t, fun h => h ▸ valid_text_repaired_is_valid t⟩

/-- Repairing never makes a text longer (a joined pair makes it shorter). -/
theorem valid_text_repaired_not_longer (t : List Nat) : (vtRepaired t).length ≤ t.length := by
  fun_induction vtRepaired t <;> simp_all <;> omega

/-- Two valid texts side by side are valid, and a valid text cut in two gives two valid texts. -/
theorem valid_text_valid_append (a b : List Nat) : vtValid (a ++ b) = (vtValid a && vtValid b) := by
  simp [vtValid]

/-- Repair is of the whole text, not of its pieces: a pair cut in two is two U+FFFD, the pair in
    one piece is one character. -/
theorem valid_text_repair_is_not_piecewise :
    vtRepaired ([0xD83D] ++ [0xDE00]) ≠ vtRepaired [0xD83D] ++ vtRepaired [0xDE00] := by decide

/-- Two different texts can repair to the same text, and then they have the same bytes. That is
    why hash refuses an object with two keys that repair alike, and why record refuses text that
    is not valid. -/
theorem valid_text_repair_collides :
    ∃ a b : List Nat, a ≠ b ∧ vtRepaired a = vtRepaired b ∧ vtEncoded a = vtEncoded b :=
  ⟨[0xD800], [0xDC00], by decide, by decide, by decide⟩

/-- The bytes of a text are the bytes of its repair: hash cannot tell a text from its repair. -/
theorem valid_text_encoded_of_repaired (t : List Nat) : vtEncoded (vtRepaired t) = vtEncoded t := by
  simp [vtEncoded, valid_text_repaired_twice]

/-- Every text that is not valid has a twin: another text, its repair, with the same bytes. -/
theorem valid_text_invalid_has_a_twin (t : List Nat) (h : vtValid t = false) :
    vtRepaired t ≠ t ∧ vtEncoded (vtRepaired t) = vtEncoded t := by
  refine ⟨fun e => ?_, valid_text_encoded_of_repaired t⟩
  have := (valid_text_valid_iff_unchanged t).mpr e
  simp_all

/-- Two valid texts that repair alike are the same text: valid keys never collide. -/
theorem valid_text_valid_never_collide (a b : List Nat) (ha : vtValid a = true) (hb : vtValid b = true)
    (h : vtRepaired a = vtRepaired b) : a = b := by
  rw [valid_text_repaired_of_valid a ha, valid_text_repaired_of_valid b hb] at h; exact h

/-- The UTF-8 of a code point, with anything after it, gives back the code point and the rest:
    no code point's bytes are the start of another's. -/
theorem valid_text_utf8_one_to_one (x y : Nat) (r s : List Nat) (h : vtUtf8 x ++ r = vtUtf8 y ++ s) :
    x = y ∧ r = s := by
  unfold vtUtf8 at h
  split at h <;> split at h <;> (try split at h) <;> (try split at h) <;> (try split at h) <;> (try split at h) <;>
    simp only [List.cons_append, List.nil_append, List.cons.injEq] at h <;> refine ⟨by omega, ?_⟩ <;>
    first
      | omega
      | exact h.2
      | exact h.2.2
      | exact h.2.2.2
      | exact h.2.2.2.2

theorem vtUtf8_not_empty (c : Nat) : vtUtf8 c ≠ [] := by
  unfold vtUtf8; split <;> (try split) <;> (try split) <;> simp

theorem vtFlatUtf8_one_to_one (a b : List Nat) (h : a.flatMap vtUtf8 = b.flatMap vtUtf8) : a = b := by
  induction a generalizing b with
  | nil =>
    cases b with
    | nil => rfl
    | cons y ys => simp [List.flatMap_cons, vtUtf8_not_empty] at h
  | cons x xs ih =>
    cases b with
    | nil => simp [List.flatMap_cons, vtUtf8_not_empty] at h
    | cons y ys =>
      simp only [List.flatMap_cons] at h
      have ⟨e, r⟩ := valid_text_utf8_one_to_one x y _ _ h
      rw [e, ih ys r]

/-- Two valid texts with the same bytes are the same text. This is what hash and record rely on:
    among valid texts, the bytes name one text. -/
theorem valid_text_same_bytes_same_text (a b : List Nat) (ha : vtValid a = true) (hb : vtValid b = true)
    (h : vtEncoded a = vtEncoded b) : a = b :=
  valid_text_valid_never_collide a b ha hb (vtFlatUtf8_one_to_one _ _ h)

/-- A pair stands for a character outside the sixteen-bit range, never a surrogate. -/
theorem valid_text_join_range (h l : Nat) (a : vtHi h = true) (b : vtLo l = true) :
    0x10000 ≤ vtJoin h l ∧ vtJoin h l ≤ 0x10FFFF := by
  simp only [vtHi, vtLo, Bool.and_eq_true, decide_eq_true_eq] at a b
  unfold vtJoin; omega

/-- Two different pairs stand for two different characters. -/
theorem valid_text_join_one_to_one (h l h' l' : Nat) (a : vtHi h = true) (b : vtLo l = true)
    (c : vtHi h' = true) (d : vtLo l' = true) (e : vtJoin h l = vtJoin h' l') : h = h' ∧ l = l' := by
  simp only [vtHi, vtLo, Bool.and_eq_true, decide_eq_true_eq] at a b c d
  unfold vtJoin at e; omega

/-! ### valid-text over a value: every text in it, keys included -/

/-- A JSON-like value, as far as text goes: a text, something that holds no text, a list, or an
    object given as its keys and its values. -/
inductive VtValue where
  | text (t : List Nat)
  | other
  | list (items : List VtValue)
  | object (keys : List (List Nat)) (items : List VtValue)

mutual
/-- Every text of the value, keys included, is valid. -/
def vtValueValid : VtValue → Bool
  | .text t => vtValid t
  | .other => true
  | .list items => vtAllValid items
  | .object keys items => keys.all vtValid && vtAllValid items
def vtAllValid : List VtValue → Bool
  | [] => true
  | v :: rest => vtValueValid v && vtAllValid rest
end

mutual
/-- Every text of the value, keys included. -/
def vtTexts : VtValue → List (List Nat)
  | .text t => [t]
  | .other => []
  | .list items => vtAllTexts items
  | .object keys items => keys ++ vtAllTexts items
def vtAllTexts : List VtValue → List (List Nat)
  | [] => []
  | v :: rest => vtTexts v ++ vtAllTexts rest
end

mutual
/-- The same check that stops looking below a given depth, as Go's does (1000 there): what lies
    deeper is taken as valid. -/
def vtValueValidTo : Nat → VtValue → Bool
  | _, .text t => vtValid t
  | _, .other => true
  | 0, _ => true
  | n + 1, .list items => vtAllValidTo n items
  | n + 1, .object keys items => keys.all vtValid && vtAllValidTo n items
def vtAllValidTo : Nat → List VtValue → Bool
  | _, [] => true
  | n, v :: rest => vtValueValidTo n v && vtAllValidTo n rest
end

mutual
/-- A value is valid exactly when every text in it, keys included, is valid. -/
theorem valid_text_value_valid_iff (v : VtValue) :
    vtValueValid v = true ↔ ∀ t ∈ vtTexts v, vtValid t = true := by
  cases v with
  | text t => simp [vtValueValid, vtTexts]
  | other => simp [vtValueValid, vtTexts]
  | list items => simp [vtValueValid, vtTexts, vtAllValid_iff items]
  | object keys items =>
    simp only [vtValueValid, vtTexts, Bool.and_eq_true, List.all_eq_true, vtAllValid_iff items, List.mem_append]
    exact ⟨fun h t m => m.elim (h.1 t) (h.2 t), fun h => ⟨fun t m => h t (.inl m), fun t m => h t (.inr m)⟩⟩
theorem vtAllValid_iff (vs : List VtValue) :
    vtAllValid vs = true ↔ ∀ t ∈ vtAllTexts vs, vtValid t = true := by
  cases vs with
  | nil => simp [vtAllValid, vtAllTexts]
  | cons v rest =>
    simp only [vtAllValid, vtAllTexts, Bool.and_eq_true, valid_text_value_valid_iff v, vtAllValid_iff rest, List.mem_append]
    exact ⟨fun h t m => m.elim (h.1 t) (h.2 t), fun h => ⟨fun t m => h t (.inl m), fun t m => h t (.inr m)⟩⟩
end

mutual
/-- The check with a depth limit never refuses a value that is valid. -/
theorem valid_text_value_limit_accepts_valid (n : Nat) (v : VtValue) (h : vtValueValid v = true) :
    vtValueValidTo n v = true := by
  cases v with
  | text t => simpa [vtValueValidTo, vtValueValid] using h
  | other => simp [vtValueValidTo]
  | list items =>
    cases n with
    | zero => simp [vtValueValidTo]
    | succ n => simp only [vtValueValidTo]; exact vtAllValidTo_of_valid n items (by simpa [vtValueValid] using h)
  | object keys items =>
    cases n with
    | zero => simp [vtValueValidTo]
    | succ n =>
      simp only [vtValueValid, Bool.and_eq_true] at h
      simp only [vtValueValidTo, Bool.and_eq_true]; exact ⟨h.1, vtAllValidTo_of_valid n items h.2⟩
theorem vtAllValidTo_of_valid (n : Nat) (vs : List VtValue) (h : vtAllValid vs = true) :
    vtAllValidTo n vs = true := by
  cases vs with
  | nil => simp [vtAllValidTo]
  | cons v rest =>
    simp only [vtAllValid, Bool.and_eq_true] at h
    simp only [vtAllValidTo, Bool.and_eq_true]
    exact ⟨valid_text_value_limit_accepts_valid n v h.1, vtAllValidTo_of_valid n rest h.2⟩
end

/-- A check with a depth limit can let text through that is not valid, when it lies deeper than
    the limit: here limit 1, and a lone surrogate two lists down. -/
theorem valid_text_value_limit_can_miss :
    vtValueValidTo 1 (.list [.list [.text [0xD800]]]) = true ∧
    vtValueValid (.list [.list [.text [0xD800]]]) = false := by
  simp [vtValueValidTo, vtAllValidTo, vtValueValid, vtAllValid, vtValid, vtSur]

/-! ### valid-text: a value that is too deep is refused

The check that stops looking below a depth (above) can miss. The rule of 7 Dec 2026 is that a value
nested deeper than the limit is refused: `vtFits` is the count the code keeps while it walks, and
`vtValueChecked` is what `validValue` answers. It cannot miss, and within the limit it is exact. -/

mutual
/-- How many lists and objects lie one inside the other in the value. -/
def vtDepth : VtValue → Nat
  | .text _ => 0
  | .other => 0
  | .list items => vtAllDepth items + 1
  | .object _ items => vtAllDepth items + 1
def vtAllDepth : List VtValue → Nat
  | [] => 0
  | v :: rest => max (vtDepth v) (vtAllDepth rest)
end

mutual
/-- The walk the code does, with the room that is left: a list or an object met when no room is
    left does not fit. -/
def vtFits : Nat → VtValue → Bool
  | _, .text _ => true
  | _, .other => true
  | 0, .list _ => false
  | 0, .object _ _ => false
  | n + 1, .list items => vtAllFit n items
  | n + 1, .object _ items => vtAllFit n items
def vtAllFit : Nat → List VtValue → Bool
  | _, [] => true
  | n, v :: rest => vtFits n v && vtAllFit n rest
end

/-- The limit of every language: 200 lists and objects one inside the other. -/
def vtMaxDepth : Nat := 200

/-- What `validValue` answers with a limit: the value fits, and every text in it is valid. -/
def vtValueChecked (n : Nat) (v : VtValue) : Bool := vtFits n v && vtValueValid v

mutual
/-- The count the code keeps is the depth: a value fits a limit exactly when it is no deeper. -/
theorem valid_text_fits_iff_depth (n : Nat) (v : VtValue) : vtFits n v = true ↔ vtDepth v ≤ n := by
  cases v with
  | text t => simp [vtFits, vtDepth]
  | other => simp [vtFits, vtDepth]
  | list items =>
    cases n with
    | zero => simp [vtFits, vtDepth]
    | succ n => simp only [vtFits, vtDepth, vtAllFit_iff_depth n items]; omega
  | object keys items =>
    cases n with
    | zero => simp [vtFits, vtDepth]
    | succ n => simp only [vtFits, vtDepth, vtAllFit_iff_depth n items]; omega
theorem vtAllFit_iff_depth (n : Nat) (vs : List VtValue) : vtAllFit n vs = true ↔ vtAllDepth vs ≤ n := by
  cases vs with
  | nil => simp [vtAllFit, vtAllDepth]
  | cons v rest =>
    simp only [vtAllFit, vtAllDepth, Bool.and_eq_true, valid_text_fits_iff_depth n v, vtAllFit_iff_depth n rest]
    omega
end

/-- The check with the rule cannot miss: a value it accepts holds no text that is not valid, at
    any depth and with any limit. -/
theorem valid_text_value_checked_cannot_miss (n : Nat) (v : VtValue) (h : vtValueChecked n v = true) :
    ∀ t ∈ vtTexts v, vtValid t = true := by
  simp only [vtValueChecked, Bool.and_eq_true] at h
  exact (valid_text_value_valid_iff v).mp h.2

/-- Within the limit the check is exact: the value is accepted exactly when every text in it is valid. -/
theorem valid_text_value_checked_exact_within (n : Nat) (v : VtValue) (h : vtDepth v ≤ n) :
    vtValueChecked n v = true ↔ ∀ t ∈ vtTexts v, vtValid t = true := by
  simp [vtValueChecked, (valid_text_fits_iff_depth n v).mpr h, valid_text_value_valid_iff]

/-- Beyond the limit the value is refused, whatever its texts are. -/
theorem valid_text_value_too_deep_refused (n : Nat) (v : VtValue) (h : n < vtDepth v) :
    vtValueChecked n v = false := by
  have : vtFits n v = false := by
    cases e : vtFits n v with
    | false => rfl
    | true => have := (valid_text_fits_iff_depth n v).mp e; omega
  simp [vtValueChecked, this]

/-- With the limit of every language: a value that is accepted is no deeper than 200 and holds no
    text that is not valid. -/
theorem valid_text_value_accepted_fits_and_is_valid (v : VtValue) (h : vtValueChecked vtMaxDepth v = true) :
    vtDepth v ≤ 200 ∧ ∀ t ∈ vtTexts v, vtValid t = true := by
  refine ⟨?_, valid_text_value_checked_cannot_miss _ v h⟩
  simp only [vtValueChecked, Bool.and_eq_true] at h
  exact (valid_text_fits_iff_depth vtMaxDepth v).mp h.1

/-- The value the old check let through (limit 1, a lone surrogate two lists down) is refused. -/
theorem valid_text_value_checked_closes_the_hole :
    vtValueValidTo 1 (.list [.list [.text [0xD800]]]) = true ∧
    vtValueChecked 1 (.list [.list [.text [0xD800]]]) = false := by
  simp [vtValueValidTo, vtAllValidTo, vtValueChecked, vtFits, vtAllFit]

mutual
/-- Within its limit the old check was exact too: it missed only below it. So one walk that both
    counts and reads the texts, as the code does, is right. -/
theorem valid_text_value_limit_exact_within (n : Nat) (v : VtValue) (h : vtFits n v = true) :
    vtValueValidTo n v = vtValueValid v := by
  cases v with
  | text t => simp [vtValueValidTo, vtValueValid]
  | other => simp [vtValueValidTo, vtValueValid]
  | list items =>
    cases n with
    | zero => simp [vtFits] at h
    | succ n => simp only [vtFits] at h; simp only [vtValueValidTo, vtValueValid, vtAllValidTo_exact_within n items h]
  | object keys items =>
    cases n with
    | zero => simp [vtFits] at h
    | succ n => simp only [vtFits] at h; simp only [vtValueValidTo, vtValueValid, vtAllValidTo_exact_within n items h]
theorem vtAllValidTo_exact_within (n : Nat) (vs : List VtValue) (h : vtAllFit n vs = true) :
    vtAllValidTo n vs = vtAllValid vs := by
  cases vs with
  | nil => simp [vtAllValidTo, vtAllValid]
  | cons v rest =>
    simp only [vtAllFit, Bool.and_eq_true] at h
    simp only [vtAllValidTo, vtAllValid, valid_text_value_limit_exact_within n v h.1, vtAllValidTo_exact_within n rest h.2]
end

/-- A value that fits a limit fits every greater one: what `record` takes with its smaller limit,
    `hash` takes with the whole one. -/
theorem valid_text_fits_greater_limit (n m : Nat) (v : VtValue) (h : vtFits n v = true) (le : n ≤ m) :
    vtFits m v = true :=
  (valid_text_fits_iff_depth m v).mpr (Nat.le_trans ((valid_text_fits_iff_depth n v).mp h) le)

/-- A value put into a list, or into an object, is one level deeper and no more. So the detail of a
    record, which is sealed as a list that holds the record that holds the detail, has two levels
    around it: detail that fits the limit less two, sealed after a previous entry of depth 0, is
    within the limit. -/
theorem valid_text_wrapped_twice_fits (n : Nat) (prev : VtValue) (keys : List (List Nat)) (detail : VtValue)
    (hp : vtDepth prev = 0) (h : vtFits n detail = true) :
    vtFits (n + 2) (.list [prev, .object keys [detail]]) = true := by
  have hd := (valid_text_fits_iff_depth n detail).mp h
  apply (valid_text_fits_iff_depth _ _).mpr
  simp only [vtDepth, vtAllDepth, hp]
  omega

end Uncode.L0
