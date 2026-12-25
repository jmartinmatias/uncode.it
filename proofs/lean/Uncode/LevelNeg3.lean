import Uncode.Level0

/-!
# uncode.it, level −3: the mathematics underneath, checked in Lean 4

The four law files in `specs/level-neg3/*/LAWS.md`, each law a theorem about the level 0 and
level 1 blocks it names. The files `implementations/*/level-neg3/*proof*` in each language try
these laws on a few sample values; here they hold for every value, or are shown false.

The relations section (equivalence for equals, total order for compare) was added on
22 Nov 2026 with specs/level-neg3/relations/LAWS.md.

Two stated laws are false as written and are proved false below, with the corrected law
proved beside them:
- category theory, "pipe(f, g)(x) ≡ compose(g, f)(x)": level 0's compose already runs left to
  right, so pipe IS compose; with the arguments swapped the law fails.
- lambda calculus, "there exists a fixed point where f(x) = x": not every function has one
  (`not` on booleans has none). The Y-combinator principle is about untyped lambda terms.
-/


namespace Uncode.LNeg3
open Uncode.L0

universe u v w
variable {α : Type u} {β : Type v} {γ : Type w}

/-! ## Boolean algebra, on level 0's not, and, or -/
section bool
variable (a b c : Bool)

theorem and_identity : (a && true) = a := by cases a <;> rfl
theorem or_identity : (a || false) = a := by cases a <;> rfl
theorem and_annihilation : (a && false) = false := by cases a <;> rfl
theorem or_annihilation : (a || true) = true := by cases a <;> rfl
theorem and_idempotent : (a && a) = a := by cases a <;> rfl
theorem or_idempotent : (a || a) = a := by cases a <;> rfl
theorem and_complement : (a && !a) = false := by cases a <;> rfl
theorem or_complement : (a || !a) = true := by cases a <;> rfl
theorem double_negation : (!!a) = a := by cases a <;> rfl
theorem and_commutative : (a && b) = (b && a) := by cases a <;> cases b <;> rfl
theorem or_commutative : (a || b) = (b || a) := by cases a <;> cases b <;> rfl
theorem and_associative : (a && (b && c)) = ((a && b) && c) := by cases a <;> cases b <;> cases c <;> rfl
theorem or_associative : (a || (b || c)) = ((a || b) || c) := by cases a <;> cases b <;> cases c <;> rfl
theorem and_distributes : (a && (b || c)) = ((a && b) || (a && c)) := by cases a <;> cases b <;> cases c <;> rfl
theorem or_distributes : (a || (b && c)) = ((a || b) && (a || c)) := by cases a <;> cases b <;> cases c <;> rfl
theorem de_morgan_and : (!(a && b)) = (!a || !b) := by cases a <;> cases b <;> rfl
theorem de_morgan_or : (!(a || b)) = (!a && !b) := by cases a <;> cases b <;> rfl
theorem and_absorption : (a && (a || b)) = a := by cases a <;> cases b <;> rfl
theorem or_absorption : (a || (a && b)) = a := by cases a <;> cases b <;> rfl
end bool

/-! ## Level 1 blocks the laws use, as their specs define them -/
def map (f : α → β) : List α → List β := List.map f
def filter (xs : List α) (p : α → Bool) : List α := xs.filter p
def reduce (f : β → α → β) (init : β) (xs : List α) : β := xs.foldl f init
def merge (xs ys : List α) : List α := xs ++ ys
/-- pipe(f, g)(x) = g(f(x)): left to right, as level 1's spec says. -/
def pipe (f : α → β) (g : β → γ) : α → γ := fun a => g (f a)

/-! ## Category theory -/
theorem left_identity (f : α → β) : compose identity f = f := rfl
theorem right_identity (f : α → β) : compose f identity = f := rfl
theorem associativity {δ : Type u} (f : α → β) (g : β → γ) (h : γ → δ) :
    compose f (compose g h) = compose (compose f g) h := rfl

/-- Functor law 1: map preserves identity. -/
theorem map_identity : map (identity : α → α) = identity := by
  funext xs; exact List.map_id xs
/-- Functor law 2: map preserves composition. -/
theorem map_compose (f : α → β) (g : β → γ) : map (compose f g) = compose (map f) (map g) := by
  funext xs; simp [map, compose, List.map_map]
/-- map preserves structure: the length stays the same. -/
theorem map_preserves_length (f : α → β) (xs : List α) : (map f xs).length = xs.length := by
  simp [map]

/-- The law as written is FALSE: with level 0's left-to-right compose, pipe(f, g) is
    compose(f, g), not compose(g, f). Counterexample on numbers: f = +1, g = ×2. -/
theorem pipe_is_not_reversed_compose :
    ¬ (∀ (f g : Nat → Nat) (x : Nat), pipe f g x = compose g f x) := by
  intro h
  have := h (· + 1) (· * 2) 1
  simp [pipe, compose] at this
/-- The corrected law: pipe is compose (both run left to right). -/
theorem pipe_is_compose (f : α → β) (g : β → γ) : pipe f g = compose f g := rfl
/-- And pipe is the reverse of the mathematical composition, `∘`. -/
theorem pipe_is_reversed_math_composition (f : α → β) (g : β → γ) : pipe f g = g ∘ f := rfl

/-! ## Lambda calculus -/
/-- Alpha equivalence: `identity` is the function `x => x` and it is also `y => y`: the name of the
variable does not matter. Lean ignores the names of bound variables when it compares terms, so to
it both halves are one statement; what is checked is that `identity` is that function. -/
theorem alpha : (identity : α → α) = (fun x => x) ∧ (identity : α → α) = (fun y => y) := ⟨rfl, rfl⟩
/-- Beta reduction: applying a function substitutes its argument. -/
theorem beta (body : α → β) (arg : α) : apply (fun x => body x) arg = body arg := rfl
theorem beta_example : apply (fun x => x + 1) 5 = 6 := rfl
/-- Eta conversion: wrapping a function in a lambda changes nothing. -/
theorem eta (f : α → β) : (fun x => f x) = f := rfl
theorem eta_identity : (fun x => identity x) = (identity : α → α) := rfl
/-- The law the spec calls confluence, in the form it states it: compose then apply gives
    g(f(x)), here by definition. Confluence in general (every order of evaluation reaching one
    result) is not proved; in Lean every term has one value. -/
theorem compose_then_apply (f : α → β) (g : β → γ) (x : α) : apply (compose f g) x = g (f x) := rfl
/-- Currying keeps the meaning: the curried function, given `a` then `b`, gives what `f` gives on
    the pair. The spec names this law after Curry-Howard; what is proved is currying, not the
    correspondence between proofs and programs. -/
theorem curry_keeps_meaning (f : α × β → γ) (a : α) (b : β) : curry f a b = f (a, b) := rfl
theorem partial_keeps_meaning (f : α → β → γ) (a : α) (b : β) : «partial» f a b = f a b := rfl
theorem identity_is_its_own_fixed_point : identity (identity : α → α) = identity := rfl

/-- The law as written is FALSE: not every function has a fixed point. `not` has none. -/
theorem not_every_function_has_a_fixed_point : ¬ (∀ f : Bool → Bool, ∃ x, f x = x) := by
  intro h
  obtain ⟨x, hx⟩ := h (fun b => !b)
  cases x <;> simp at hx
/-- What does hold: every constant function has a fixed point, its value. -/
theorem constant_has_a_fixed_point (c : α) : ∃ x, constant c x = x := ⟨c, rfl⟩

/-! ## Set theory, on level 1's filter, map, reduce, merge -/
section sets
variable (xs ys : List α) (p q : α → Bool)

theorem filter_and_is_intersection : filter xs (fun a => p a && q a) = filter (filter xs p) q := by
  simp [filter, List.filter_filter, Bool.and_comm]
/-- Union: every element kept by p or q is in merge(filter p, filter q). -/
theorem merge_contains_union (a : α) (h : a ∈ filter xs (fun a => p a || q a)) :
    a ∈ merge (filter xs p) (filter xs q) := by
  simp [filter, merge] at *
  obtain ⟨hm, hpq⟩ := h
  rcases hpq with hp | hq
  · exact Or.inl ⟨hm, hp⟩
  · exact Or.inr ⟨hm, hq⟩
/-- Complement: an element is kept by not(p) exactly when it is in A and not kept by p. -/
theorem filter_not_is_complement (a : α) :
    a ∈ filter xs (fun a => !p a) ↔ a ∈ xs ∧ a ∉ filter xs p := by
  simp only [filter, List.mem_filter]
  constructor
  · rintro ⟨h, hp⟩; exact ⟨h, fun ⟨_, hp'⟩ => by simp_all⟩
  · rintro ⟨h, hn⟩; exact ⟨h, by cases hpa : p a <;> simp_all⟩
theorem filter_true_is_everything : filter xs (fun _ => true) = xs := by simp [filter]
theorem filter_false_is_empty : filter xs (fun _ => false) = [] := by simp [filter]
theorem filter_idempotent : filter (filter xs p) p = filter xs p := by
  simp [filter, List.filter_filter]
theorem map_cardinality (f : α → β) : (map f xs).length = xs.length := by simp [map]
theorem map_identity_on_sets : map identity xs = xs := List.map_id xs
theorem map_distributes_over_compose (f : α → β) (g : β → γ) :
    map (compose f g) xs = map g (map f xs) := by simp [map, compose, List.map_map]
theorem reduce_empty (f : β → α → β) (init : β) : reduce f init [] = init := rfl
theorem reduce_singleton (f : β → α → β) (init : β) (x : α) : reduce f init [x] = f init x := rfl
/-- reduce works from the first element to the last. -/
theorem reduce_first_to_last (f : β → α → β) (init : β) (x : α) :
    reduce f init (x :: xs) = reduce f (f init x) xs := rfl
theorem merge_total : (merge xs ys).length = xs.length + ys.length := by simp [merge]
theorem merge_empty_right : merge xs [] = xs := by simp [merge]
theorem merge_empty_left : merge [] xs = xs := rfl
/-- merge keeps the order: the first list, then the second. -/
theorem merge_first_then_second (x : α) : merge (x :: xs) ys = x :: merge xs ys := rfl
end sets

/-! ## Relations: what equals and compare must be -/
section relations

/-- equals is an equivalence relation, NaN included. -/
theorem equals_is_equivalence :
    (∀ a, specEq a a = true) ∧ (∀ a b, specEq a b = specEq b a) ∧
    (∀ a b c, specEq a b = true → specEq b c = true → specEq a c = true) :=
  ⟨specEq_reflexive, specEq_symmetric, specEq_transitive⟩

/-- deepEquals is an equivalence relation on nested data. -/
theorem deepEquals_is_equivalence :
    (∀ a, deepEq a a = true) ∧ (∀ a b, deepEq a b = deepEq b a) ∧
    (∀ a b c, deepEq a b = true → deepEq b c = true → deepEq a c = true) :=
  ⟨deepEq_reflexive, deepEq_symmetric, deepEq_transitive⟩

theorem deepEquals_agrees_with_equals (a b : Num) : deepEq (.num a) (.num b) = specEq a b := rfl

theorem cmpInt_answers (a b : Int) : cmpInt a b = -1 ∨ cmpInt a b = 0 ∨ cmpInt a b = 1 := by
  unfold cmpInt; split <;> (try split) <;> simp

/-- L0.compare always answers -1, 0 or 1. -/
theorem compare_total (a b : Num) : L0.compare a b = -1 ∨ L0.compare a b = 0 ∨ L0.compare a b = 1 := by
  cases a <;> cases b <;> simp [L0.compare, compareNaNLast, cmpInt_answers]

theorem compare_reflexive (a : Num) : L0.compare a a = 0 := by
  cases a <;> simp [L0.compare, compareNaNLast, cmpInt_zero]

/-- compare is a total order: it answers for every pair, is reflexive, consistent and
    transitive, and calls two things equal exactly when equals does. -/
theorem compare_is_total_order :
    (∀ a b, L0.compare a b = -1 ∨ L0.compare a b = 0 ∨ L0.compare a b = 1) ∧
    (∀ a, L0.compare a a = 0) ∧
    (∀ a b, L0.compare a b = -1 ↔ L0.compare b a = 1) ∧
    (∀ a b c, L0.compare a b = -1 → L0.compare b c = -1 → L0.compare a c = -1) ∧
    (∀ a b, L0.compare a b = 0 ↔ specEq a b = true) :=
  ⟨compare_total, compare_reflexive, compare_consistent, compare_transitive, compare_agrees_with_equals⟩

end relations

end Uncode.LNeg3
