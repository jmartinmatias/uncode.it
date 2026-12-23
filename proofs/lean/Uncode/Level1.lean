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

/-- After a call the answer is in the cache, so asking again does not compute again. -/
theorem memo_remembers (f : α → β) (cache : List (α × β)) (h : Honest f cache) (a : α) :
    lookup a (memoCall f cache a).2 = some (f a) := by
  unfold memoCall
  split
  · rename_i b hl; rw [hl, lookup_honest f cache h a b hl]
  · simp [lookup]

/-- A call forgets nothing that was already in the cache. -/
theorem memo_forgets_nothing (f : α → β) (cache : List (α × β)) (a k : α) (v : β)
    (hk : lookup k cache = some v) : lookup k (memoCall f cache a).2 = some v := by
  unfold memoCall
  split
  · exact hk
  · rename_i hl
    have hne : a ≠ k := fun e => by rw [e, hk] at hl; cases hl
    simp [lookup, hne, hk]

omit [DecidableEq α] in
/-- Evicting entries (the spec's maxSize) keeps a cache honest. -/
theorem evict_keeps_cache_honest (f : α → β) (cache : List (α × β)) (h : Honest f cache) (n : Nat) :
    Honest f (cache.take n) := fun e he => h e (List.mem_of_mem_take he)
end memo

/-! ## chain: an append-only log sealed by hashes

Each link stores its entry, the seal of the link before it, and its own seal, which is
`seal prev entry`. In the code `seal prev entry` is the level 0 hash of the two.
The first link's `prev` is a fixed starting value, `g` (genesis). -/
section chain
variable {H : Type u} {E : Type v}

structure Link (H : Type u) (E : Type v) where
  entry : E
  prev : H
  sealed : H

/-- A chain is valid from `g` when every link points at the seal before it and carries its own seal. -/
def chainValid (sealOf : H → E → H) : H → List (Link H E) → Prop
  | _, [] => True
  | g, l :: rest => l.prev = g ∧ l.sealed = sealOf l.prev l.entry ∧ chainValid sealOf l.sealed rest

/-- Build a chain from its entries, appending one at a time. -/
def chainBuild (sealOf : H → E → H) : H → List E → List (Link H E)
  | _, [] => []
  | g, e :: es => ⟨e, g, sealOf g e⟩ :: chainBuild sealOf (sealOf g e) es

/-- The head: the seal of the last link, or genesis for the empty chain. -/
def chainHead (sealOf : H → E → H) (g : H) (es : List E) : H := es.foldl sealOf g

/-- Rewrite the entry of link `i` and leave the seals as they were: what a tamperer does. -/
def chainTamper : List (Link H E) → Nat → E → List (Link H E)
  | [], _, _ => []
  | l :: rest, 0, e => { l with entry := e } :: rest
  | l :: rest, i + 1, e => l :: chainTamper rest i e

theorem chain_build_valid (sealOf : H → E → H) (g : H) (es : List E) :
    chainValid sealOf g (chainBuild sealOf g es) := by
  induction es generalizing g with
  | nil => trivial
  | cons e es ih => exact ⟨rfl, rfl, ih _⟩

theorem chain_entries_build (sealOf : H → E → H) (g : H) (es : List E) :
    (chainBuild sealOf g es).map Link.entry = es := by
  induction es generalizing g with
  | nil => rfl
  | cons e es ih => simp [chainBuild, ih]

/-- A valid chain holds nothing beyond its entries: it is the chain built from them. -/
theorem chain_valid_is_build (sealOf : H → E → H) (g : H) (c : List (Link H E))
    (h : chainValid sealOf g c) : c = chainBuild sealOf g (c.map Link.entry) := by
  induction c generalizing g with
  | nil => rfl
  | cons l rest ih =>
    obtain ⟨hp, hs, hr⟩ := h
    cases l with
    | mk entry prev sl =>
      simp only at hp hs hr
      subst hp; subst hs
      simp only [List.map, chainBuild]
      rw [← ih _ hr]

/-- The honest statement, with no assumption about the hash: if a chain was valid, one entry was
changed to a different value, and the chain still verifies, then the tamperer holds two different
entries with the same seal: a hash collision. -/
theorem chain_tamper_needs_collision (sealOf : H → E → H) (g : H) (c : List (Link H E)) (i : Nat) (e : E)
    (hi : i < c.length) (hne : ∀ l ∈ c[i]?, l.entry ≠ e)
    (hv : chainValid sealOf g c) (hv' : chainValid sealOf g (chainTamper c i e)) :
    ∃ p a b, a ≠ b ∧ sealOf p a = sealOf p b := by
  induction c generalizing g i with
  | nil => exact absurd hi (Nat.not_lt_zero _)
  | cons l rest ih =>
    cases i with
    | zero =>
      obtain ⟨_, hs, _⟩ := hv
      obtain ⟨_, hs', _⟩ := hv'
      exact ⟨l.prev, l.entry, e, hne l (by simp), by simpa [hs] using hs'⟩
    | succ j =>
      obtain ⟨_, _, hr⟩ := hv
      obtain ⟨_, _, hr'⟩ := hv'
      exact ih l.sealed j (Nat.lt_of_succ_lt_succ hi) (by simpa using hne) hr hr'

/-- So when the seal never gives two entries the same value, a changed entry always breaks the chain. -/
theorem chain_tamper_breaks (sealOf : H → E → H) (hinj : ∀ p a b, sealOf p a = sealOf p b → a = b)
    (g : H) (c : List (Link H E)) (i : Nat) (e : E)
    (hi : i < c.length) (hne : ∀ l ∈ c[i]?, l.entry ≠ e) (hv : chainValid sealOf g c) :
    ¬ chainValid sealOf g (chainTamper c i e) := by
  intro hv'
  obtain ⟨p, a, b, hab, hs⟩ := chain_tamper_needs_collision sealOf g c i e hi hne hv hv'
  exact hab (hinj p a b hs)

theorem chainHead_snoc (sealOf : H → E → H) (g : H) (es : List E) (e : E) :
    chainHead sealOf g (es ++ [e]) = sealOf (chainHead sealOf g es) e := by
  simp [chainHead, List.foldl_append]

/-- The head pins down the whole history: two lists of entries with the same head are the same
list, when the seal never repeats (`hinj`) and never lands back on genesis (`hg`). -/
theorem chain_head_injective (sealOf : H → E → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (xs ys : List E) (h : chainHead sealOf g xs = chainHead sealOf g ys) : xs = ys := by
  have key : ∀ rx ry : List E,
      chainHead sealOf g rx.reverse = chainHead sealOf g ry.reverse → rx = ry := by
    intro rx
    induction rx with
    | nil =>
      intro ry h
      cases ry with
      | nil => rfl
      | cons y ry =>
        rw [List.reverse_cons, chainHead_snoc] at h
        exact absurd h.symm (hg _ _)
    | cons x rx ih =>
      intro ry h
      cases ry with
      | nil =>
        rw [List.reverse_cons, chainHead_snoc] at h
        exact absurd h (hg _ _)
      | cons y ry =>
        rw [List.reverse_cons, chainHead_snoc, List.reverse_cons, chainHead_snoc] at h
        obtain ⟨hp, he⟩ := hinj _ _ _ _ h
        rw [he, ih ry hp]
  have := key xs.reverse ys.reverse (by simpa using h)
  simpa using congrArg List.reverse this

end chain

end Uncode.L1
