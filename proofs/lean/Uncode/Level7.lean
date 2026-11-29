import Uncode.Level6

/-!
# Level 7: registry

The rules of the bricks of level 7, proved on small models. Started 29 Nov 2026 with the registry.
-/

namespace Uncode.L7

/-! ## registry: only valid primitives get in, search skips the deprecated and ranks by matches,
dependents are exactly who composes from a primitive, a breaking change is reported to each of them

A catalog is a list of entries in the order they were first published; an entry is a name, a
language, a level, what it composes from, its words (for search) and whether it is deprecated. A
name, a language and a word are numbers here (the empty name is 0, and the names with ":" are
the ones a test marks as such). Publishing a valid primitive puts it in, or replaces the entry of
the same name and language, in its place, not deprecated; an invalid one changes nothing. A search
scores each entry that is not deprecated by how many of the query's words are among its words,
keeps those that score, best first (ties in catalog order), and at most `max` of them. The
dependents of a name are the entries, not deprecated, that compose from it.
-/

section registry

structure RgEntry where
  name : Nat
  lang : Nat
  level : Nat
  deps : List Nat
  words : List Nat
  deprecated : Bool

def rgValid (colon : Nat → Bool) (e : RgEntry) : Bool := e.name != 0 && !colon e.name && decide (e.level ≤ 7)

def rgPublish (colon : Nat → Bool) (cat : List RgEntry) (e : RgEntry) : List RgEntry :=
  if !rgValid colon e then cat
  else if cat.any (fun x => x.name == e.name && x.lang == e.lang) then
    cat.map fun x => if x.name == e.name && x.lang == e.lang then { e with deprecated := false } else x
  else cat ++ [{ e with deprecated := false }]

def rgScore (q : List Nat) (e : RgEntry) : Nat := (q.filter (fun w => e.words.contains w)).length

/-- Insert keeping the scores going down, after the ones of the same score (so ties keep order). -/
def rgInsert (q : List Nat) (e : RgEntry) : List RgEntry → List RgEntry
  | [] => [e]
  | x :: xs => if rgScore q e > rgScore q x then e :: x :: xs else x :: rgInsert q e xs

def rgFind (max : Nat) (q : List Nat) (cat : List RgEntry) : List RgEntry :=
  ((cat.filter (fun e => !e.deprecated && rgScore q e > 0)).foldl (fun acc e => rgInsert q e acc) []).take max

def rgResolve (cat : List RgEntry) (n : Nat) (lang : Option Nat) : Option RgEntry :=
  cat.find? fun e => e.name == n && !e.deprecated && (lang.map (· == e.lang)).getD true

def rgDependents (cat : List RgEntry) (n : Nat) : List Nat :=
  ((cat.filter fun e => !e.deprecated && e.deps.contains n).map (·.name)).eraseDups

/-- What republishing `n` with `newDeps` would remove, and so whom it would break. -/
def rgRemoved (cat : List RgEntry) (n : Nat) (newDeps : List Nat) : List Nat :=
  (((cat.filter (·.name == n)).flatMap (·.deps)).filter (fun d => !newDeps.contains d)).eraseDups

def rgBreaking (cat : List RgEntry) (n : Nat) (newDeps : List Nat) : List Nat :=
  if rgRemoved cat n newDeps = [] then [] else rgDependents cat n

def rgDeprecate (cat : List RgEntry) (n : Nat) : List RgEntry × Bool :=
  (cat.map fun e => if e.name == n then { e with deprecated := true } else e, cat.any (·.name == n))

/-- An invalid primitive changes nothing. -/
theorem registry_invalid_changes_nothing (colon : Nat → Bool) (cat : List RgEntry) (e : RgEntry)
    (h : rgValid colon e = false) : rgPublish colon cat e = cat := by
  simp [rgPublish, h]

theorem rg_insert_mem (q : List Nat) (e : RgEntry) : ∀ (xs : List RgEntry) (y : RgEntry),
    y ∈ rgInsert q e xs ↔ y = e ∨ y ∈ xs := by
  intro xs
  induction xs with
  | nil => intro y; simp [rgInsert]
  | cons x xs ih =>
    intro y
    unfold rgInsert
    split
    · simp
    · simp only [List.mem_cons, ih]
      exact ⟨fun h => h.elim (fun h => Or.inr (Or.inl h)) (fun h => h.elim Or.inl (fun h => Or.inr (Or.inr h))),
             fun h => h.elim (fun h => Or.inr (Or.inl h)) (fun h => h.elim Or.inl (fun h => Or.inr (Or.inr h)))⟩

theorem rg_fold_mem (q : List Nat) : ∀ (es acc : List RgEntry) (y : RgEntry),
    y ∈ es.foldl (fun acc e => rgInsert q e acc) acc ↔ y ∈ acc ∨ y ∈ es := by
  intro es
  induction es with
  | nil => intro acc y; simp
  | cons e es ih =>
    intro acc y
    simp only [List.foldl_cons, ih, rg_insert_mem, List.mem_cons]
    exact ⟨fun h => h.elim (fun h => h.elim (fun h => Or.inr (Or.inl h)) Or.inl) (fun h => Or.inr (Or.inr h)),
           fun h => h.elim (fun h => Or.inl (Or.inr h)) (fun h => h.elim (fun h => Or.inl (Or.inl h)) Or.inr)⟩

/-- A search gives no deprecated entry, only entries that match, and at most `max` of them. -/
theorem registry_find_skips_deprecated (max : Nat) (q : List Nat) (cat : List RgEntry) :
    (∀ e ∈ rgFind max q cat, e.deprecated = false ∧ rgScore q e > 0 ∧ e ∈ cat) ∧ (rgFind max q cat).length ≤ max := by
  refine ⟨fun e he => ?_, List.length_take_le _ _⟩
  have := List.mem_of_mem_take he
  rw [rg_fold_mem] at this
  rcases this with h | h
  · simp at h
  · simp only [List.mem_filter, Bool.and_eq_true, Bool.not_eq_true', decide_eq_true_eq] at h
    exact ⟨h.2.1, h.2.2, h.1⟩

theorem rg_insert_sorted (q : List Nat) (e : RgEntry) : ∀ (xs : List RgEntry),
    xs.Pairwise (fun a b => rgScore q a ≥ rgScore q b) → (rgInsert q e xs).Pairwise (fun a b => rgScore q a ≥ rgScore q b) := by
  intro xs
  induction xs with
  | nil => intro _; simp [rgInsert]
  | cons x xs ih =>
    intro h
    rw [List.pairwise_cons] at h
    unfold rgInsert
    split
    · rename_i hgt
      refine List.Pairwise.cons (fun b hb => ?_) (List.Pairwise.cons h.1 h.2)
      rcases List.mem_cons.mp hb with rfl | hb
      · omega
      · have := h.1 b hb; omega
    · rename_i hle
      refine List.Pairwise.cons (fun b hb => ?_) (ih h.2)
      rcases (rg_insert_mem q e xs b).mp hb with rfl | hb
      · omega
      · exact h.1 b hb

theorem rg_fold_sorted (q : List Nat) : ∀ (es acc : List RgEntry),
    acc.Pairwise (fun a b => rgScore q a ≥ rgScore q b) →
    (es.foldl (fun acc e => rgInsert q e acc) acc).Pairwise (fun a b => rgScore q a ≥ rgScore q b) := by
  intro es
  induction es with
  | nil => intro acc h; exact h
  | cons e es ih => intro acc h; exact ih _ (rg_insert_sorted q e acc h)

/-- A search is ranked: the scores go down. -/
theorem registry_find_ranked (max : Nat) (q : List Nat) (cat : List RgEntry) :
    (rgFind max q cat).Pairwise (fun a b => rgScore q a ≥ rgScore q b) :=
  List.Pairwise.take (rg_fold_sorted q _ [] List.Pairwise.nil)

/-- `resolve` gives an entry of that name, in that language when one is asked for, and never a
deprecated one. -/
theorem registry_resolve_is_live (cat : List RgEntry) (n : Nat) (lang : Option Nat) (e : RgEntry)
    (h : rgResolve cat n lang = some e) :
    e ∈ cat ∧ e.name = n ∧ e.deprecated = false ∧ (∀ l, lang = some l → e.lang = l) := by
  have hm := List.mem_of_find?_eq_some h
  have hp := List.find?_some h
  simp only [Bool.and_eq_true, beq_iff_eq, Bool.not_eq_true'] at hp
  obtain ⟨⟨h1, h2⟩, h3⟩ := hp
  refine ⟨hm, h1, h2, fun l hl => ?_⟩
  subst hl
  simp only [Option.map_some, Option.getD_some, beq_iff_eq] at h3
  exact h3.symm

/-- The dependents of a name are exactly the live entries that compose from it, whatever order
they were published in. -/
theorem registry_dependents_exact (cat : List RgEntry) (n d : Nat) :
    d ∈ rgDependents cat n ↔ ∃ e ∈ cat, e.name = d ∧ e.deprecated = false ∧ n ∈ e.deps := by
  simp only [rgDependents, List.mem_eraseDups, List.mem_map, List.mem_filter, Bool.and_eq_true, Bool.not_eq_true',
    List.contains_iff_mem]
  constructor
  · rintro ⟨e, ⟨he, h1, h2⟩, rfl⟩; exact ⟨e, he, rfl, h1, h2⟩
  · rintro ⟨e, he, rfl, h1, h2⟩; exact ⟨e, ⟨he, h1, h2⟩, rfl⟩

/-- A breaking change is reported to each dependent, and only when something is removed. -/
theorem registry_breaking_reaches_the_dependents (cat : List RgEntry) (n : Nat) (newDeps : List Nat) :
    (rgRemoved cat n newDeps = [] → rgBreaking cat n newDeps = []) ∧
    (rgRemoved cat n newDeps ≠ [] → rgBreaking cat n newDeps = rgDependents cat n) := by
  constructor
  · intro h; simp [rgBreaking, h]
  · intro h; simp [rgBreaking, h]

theorem rg_publish_valid (colon : Nat → Bool) (cat : List RgEntry) (e : RgEntry) (h : rgValid colon e = true) :
    { e with deprecated := false } ∈ rgPublish colon cat e := by
  unfold rgPublish
  simp only [h, Bool.not_true, Bool.false_eq_true, if_false]
  split
  · rename_i ha
    obtain ⟨x, hx, hxe⟩ := List.any_eq_true.mp ha
    exact List.mem_map.mpr ⟨x, hx, by simp only [Bool.and_eq_true, beq_iff_eq] at hxe; simp [hxe]⟩
  · simp

/-- After a valid publish the primitive is in the catalog, live. -/
theorem registry_published_is_in (colon : Nat → Bool) (cat : List RgEntry) (e : RgEntry) (h : rgValid colon e = true) :
    ∃ x ∈ rgPublish colon cat e, x.name = e.name ∧ x.lang = e.lang ∧ x.deprecated = false :=
  ⟨_, rg_publish_valid colon cat e h, rfl, rfl, rfl⟩

/-- `deprecate` is true exactly when an entry of that name was there; after it no entry of that
name is found, resolved or a dependent. -/
theorem registry_deprecate (cat : List RgEntry) (n : Nat) :
    ((rgDeprecate cat n).2 = true ↔ ∃ e ∈ cat, e.name = n) ∧
    (∀ e ∈ (rgDeprecate cat n).1, e.name = n → e.deprecated = true) := by
  constructor
  · simp [rgDeprecate, List.any_eq_true]
  · intro e he hn
    simp only [rgDeprecate, List.mem_map] at he
    obtain ⟨x, _, rfl⟩ := he
    split <;> simp_all

end registry

end Uncode.L7
