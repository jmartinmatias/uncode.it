/-!
# uncode.it, level 1, started: tap and memo

tap and memoize moved here from level 0 on 22 Nov 2026: tap exists to run a side effect and
memo keeps a cache, which level 0's constraints forbid (no side effects, no hidden state).
Level 1 already had both blocks; these are their proofs, carried over from level 0.
-/

namespace Uncode.L1

universe u v
variable {α : Type u} {β : Type v}

/-! ## tap: the side effect is recorded beside the value, the value passes through -/
/-- A tap returns the value and the effects it produced (as a log). -/
def tap (effect : α → List String) (a : α) : α × List String := (a, effect a)

theorem tap_passes_value_through (effect : α → List String) (a : α) : (tap effect a).1 = a := rfl
theorem tap_with_no_effect (a : α) : tap (fun _ => []) a = (a, []) := rfl
/-- Two taps in a row: the value is unchanged and both effects happen, in order. -/
theorem two_taps (e₁ e₂ : α → List String) (a : α) :
    let r₁ := tap e₁ a; let r₂ := tap e₂ r₁.1
    r₂.1 = a ∧ r₁.2 ++ r₂.2 = e₁ a ++ e₂ a := ⟨rfl, rfl⟩

/-! ## memoize: a cache never changes the answer of a pure function -/
section memo
variable [DecidableEq α]

/-- The cache is a list of (input, output) entries. -/
def lookup (a : α) : List (α × β) → Option β
  | [] => none
  | (k, v) :: rest => if k = a then some v else lookup a rest

/-- One call: answer from the cache, or compute and remember. -/
def memoCall (f : α → β) (cache : List (α × β)) (a : α) : β × List (α × β) :=
  match lookup a cache with
  | some b => (b, cache)
  | none => (f a, (a, f a) :: cache)

/-- A cache is honest when every entry it holds is what `f` would return. -/
def Honest (f : α → β) (cache : List (α × β)) : Prop := ∀ e ∈ cache, e.2 = f e.1

theorem lookup_honest (f : α → β) (cache : List (α × β)) (h : Honest f cache) (a : α) (b : β)
    (hl : lookup a cache = some b) : b = f a := by
  induction cache with
  | nil => simp [lookup] at hl
  | cons e rest ih =>
    obtain ⟨k, v⟩ := e
    simp only [lookup] at hl
    split at hl
    · rename_i hk
      have := h (k, v) (List.mem_cons_self ..)
      simp at this hl; subst hk; rw [← hl]; exact this
    · exact ih (fun e he => h e (List.mem_cons_of_mem _ he)) hl

/-- The memoized answer is always `f a`, whatever is in an honest cache. -/
theorem memo_answer_is_f (f : α → β) (cache : List (α × β)) (h : Honest f cache) (a : α) :
    (memoCall f cache a).1 = f a := by
  unfold memoCall
  split
  · rename_i b hl; exact lookup_honest f cache h a b hl
  · rfl

/-- After a call the cache is still honest, so the next call is right too. -/
theorem memo_keeps_cache_honest (f : α → β) (cache : List (α × β)) (h : Honest f cache) (a : α) :
    Honest f (memoCall f cache a).2 := by
  unfold memoCall
  split
  · exact h
  · intro e he
    simp only [List.mem_cons] at he
    rcases he with rfl | he
    · rfl
    · exact h e he

omit [DecidableEq α] in
/-- Evicting entries (the spec's maxSize) keeps a cache honest. -/
theorem evict_keeps_cache_honest (f : α → β) (cache : List (α × β)) (h : Honest f cache) (n : Nat) :
    Honest f (cache.take n) := fun e he => h e (List.mem_of_mem_take he)
end memo

end Uncode.L1
