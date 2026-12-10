import Uncode.Level8

/-!
# Level 9: philosopher, synthesizer, transcender

Small models of the level 9 bricks and the rules proved on them. The code in each language is
tested against these rules and compared with these definitions; it is not proved.
-/

namespace Uncode.L9

/-! ## philosopher: what rests on a primitive, what a merge or a move would touch, the heaviest
questions first, and a proposal as bad as its worst change

The philosopher is given a system: primitives, each with a level and the names it depends on, and
rules about them. It changes nothing. A removal is simulated by following the dependents of the
target step by step, for at most a given number of steps. A merge names what the merged primitive
would depend on and who refers to one of the two. A move to another level names the primitives it
would break the level order with. Questions are candidates with a weight; the heaviest are asked,
up to a budget. A proposal's impact is the worst impact among its changes, and its recommendation
follows from that alone. Names are numbers here, and an impact is 0 (none) to 4 (critical). -/

section philosopher

/-- A primitive of the system: its name, its level, what it depends on, whether it is marked essential. -/
structure PhPrim where
  name : Nat
  level : Nat
  deps : List Nat
  essential : Bool

/-- A rule of the system and the names it is about. -/
structure PhRule where
  name : Nat
  applies : List Nat

/-- One step of a cascade: the primitives not met yet that depend on one of the frontier. -/
def phStep (sys : List PhPrim) (seen frontier : List Nat) : List Nat :=
  (sys.filter fun p => !seen.contains p.name && p.deps.any frontier.contains).map (·.name)

/-- The cascade step by step, for at most `d` steps, stopping at the first empty step. -/
def phLayers (sys : List PhPrim) : Nat → List Nat → List Nat → List (List Nat)
  | 0, _, _ => []
  | d + 1, seen, fr =>
    if (phStep sys seen fr).isEmpty then []
    else phStep sys seen fr :: phLayers sys d (seen ++ phStep sys seen fr) (phStep sys seen fr)

/-- What removing `t` affects: what rests on it within `d` steps, nearest first. -/
def phCascade (sys : List PhPrim) (d t : Nat) : List Nat := (phLayers sys d [t] [t]).flatten

/-- How many steps the cascade of `t` took. -/
def phDepth (sys : List PhPrim) (d t : Nat) : Nat := (phLayers sys d [t] [t]).length

/-- How much `a` of `n` primitives is: 0 none, 1 low (below a tenth), 2 medium (below three tenths),
3 high (below six tenths), 4 critical. -/
def phImpact (a n : Nat) : Nat :=
  if a = 0 then 0 else if 10 * a < n then 1 else if 10 * a < 3 * n then 2 else if 10 * a < 6 * n then 3 else 4

theorem ph_step_mem (sys : List PhPrim) (seen fr : List Nat) (x : Nat) :
    x ∈ phStep sys seen fr ↔ ∃ p ∈ sys, p.name = x ∧ x ∉ seen ∧ ∃ y ∈ p.deps, y ∈ fr := by
  simp only [phStep, List.mem_map, List.mem_filter, Bool.and_eq_true, Bool.not_eq_true',
    List.any_eq_true, List.contains_eq_mem, decide_eq_true_eq, decide_eq_false_iff_not]
  constructor
  · rintro ⟨p, ⟨hp, hs, y, hy, hf⟩, rfl⟩; exact ⟨p, hp, rfl, hs, y, hy, hf⟩
  · rintro ⟨p, hp, rfl, hs, y, hy, hf⟩; exact ⟨p, ⟨hp, hs, y, hy, hf⟩, rfl⟩

theorem ph_layers_length (sys : List PhPrim) : ∀ (d : Nat) (seen fr : List Nat),
    (phLayers sys d seen fr).length ≤ d
  | 0, _, _ => by simp [phLayers]
  | d + 1, seen, fr => by
    simp only [phLayers]
    split
    · simp
    · have := ph_layers_length sys d (seen ++ phStep sys seen fr) (phStep sys seen fr)
      simp only [List.length_cons]; omega

theorem ph_layers_unseen (sys : List PhPrim) : ∀ (d : Nat) (seen fr : List Nat) (x : Nat),
    x ∈ seen → x ∉ (phLayers sys d seen fr).flatten
  | 0, _, _, _ => by simp [phLayers]
  | d + 1, seen, fr, x => by
    intro hx
    simp only [phLayers]
    split
    · simp
    · simp only [List.flatten_cons, List.mem_append, not_or]
      refine ⟨fun h => ?_, ph_layers_unseen sys d _ _ x (List.mem_append_left _ hx)⟩
      obtain ⟨_, _, _, hs, _⟩ := (ph_step_mem sys seen fr x).1 h
      exact hs hx

theorem ph_layers_sound (sys : List PhPrim) : ∀ (d : Nat) (seen fr : List Nat) (x : Nat),
    x ∈ (phLayers sys d seen fr).flatten →
      ∃ p ∈ sys, p.name = x ∧ ∃ y ∈ p.deps, y ∈ fr ∨ y ∈ (phLayers sys d seen fr).flatten
  | 0, _, _, _ => by simp [phLayers]
  | d + 1, seen, fr, x => by
    simp only [phLayers]
    split
    · simp
    · simp only [List.flatten_cons, List.mem_append]
      rintro (h | h)
      · obtain ⟨p, hp, hn, _, y, hy, hf⟩ := (ph_step_mem sys seen fr x).1 h
        exact ⟨p, hp, hn, y, hy, Or.inl hf⟩
      · obtain ⟨p, hp, hn, y, hy, hf⟩ := ph_layers_sound sys d _ _ x h
        exact ⟨p, hp, hn, y, hy, Or.inr hf⟩

theorem ph_layers_complete (sys : List PhPrim) : ∀ (d : Nat) (seen fr : List Nat),
    (∀ p ∈ sys, (∃ y ∈ p.deps, y ∈ seen) → p.name ∈ seen ∨ ∃ y ∈ p.deps, y ∈ fr) →
    (phLayers sys d seen fr).length < d →
    ∀ p ∈ sys, (∃ y ∈ p.deps, y ∈ seen ∨ y ∈ (phLayers sys d seen fr).flatten) →
      p.name ∈ seen ∨ p.name ∈ (phLayers sys d seen fr).flatten
  | 0, _, _ => by simp
  | d + 1, seen, fr => by
    intro H
    simp only [phLayers]
    split
    · rename_i hnil
      intro _ p hp
      simp only [List.flatten_nil, List.not_mem_nil, or_false]
      intro hy
      rcases H p hp hy with h | ⟨y, hy, hf⟩
      · exact h
      · by_cases hs : p.name ∈ seen
        · exact hs
        · have : p.name ∈ phStep sys seen fr := (ph_step_mem sys seen fr p.name).2 ⟨p, hp, rfl, hs, y, hy, hf⟩
          rw [List.isEmpty_iff.1 hnil] at this
          simp at this
    · intro hlen p hp
      simp only [List.length_cons] at hlen
      simp only [List.flatten_cons, List.mem_append]
      have H' : ∀ p ∈ sys, (∃ y ∈ p.deps, y ∈ seen ++ phStep sys seen fr) →
          p.name ∈ seen ++ phStep sys seen fr ∨ ∃ y ∈ p.deps, y ∈ phStep sys seen fr := by
        intro q hq ⟨y, hy, hm⟩
        rcases List.mem_append.1 hm with hm | hm
        · rcases H q hq ⟨y, hy, hm⟩ with h | ⟨z, hz, hf⟩
          · exact Or.inl (List.mem_append_left _ h)
          · by_cases hs : q.name ∈ seen
            · exact Or.inl (List.mem_append_left _ hs)
            · exact Or.inl (List.mem_append_right _ ((ph_step_mem sys seen fr q.name).2 ⟨q, hq, rfl, hs, z, hz, hf⟩))
        · exact Or.inr ⟨y, hy, hm⟩
      have ih := ph_layers_complete sys d _ _ H' (by omega) p hp
      rintro ⟨y, hy, hm⟩
      have : p.name ∈ seen ++ phStep sys seen fr ∨
          p.name ∈ (phLayers sys d (seen ++ phStep sys seen fr) (phStep sys seen fr)).flatten := by
        apply ih
        rcases hm with hm | hm | hm
        · exact ⟨y, hy, Or.inl (List.mem_append_left _ hm)⟩
        · exact ⟨y, hy, Or.inl (List.mem_append_right _ hm)⟩
        · exact ⟨y, hy, Or.inr hm⟩
      rcases this with h | h
      · rcases List.mem_append.1 h with h | h
        · exact Or.inl h
        · exact Or.inr (Or.inl h)
      · exact Or.inr (Or.inr h)

/-- A cascade takes no more steps than the depth it is given. -/
theorem philosopher_cascade_depth_bounded (sys : List PhPrim) (d t : Nat) : phDepth sys d t ≤ d :=
  ph_layers_length sys d [t] [t]

/-- The primitive that is removed is not among those its removal affects. -/
theorem philosopher_cascade_without_target (sys : List PhPrim) (d t : Nat) : t ∉ phCascade sys d t :=
  ph_layers_unseen sys d [t] [t] t (by simp)

/-- Everything a removal affects is a primitive of the system that depends on the target or on
something else the removal affects. -/
theorem philosopher_cascade_sound (sys : List PhPrim) (d t x : Nat) (h : x ∈ phCascade sys d t) :
    ∃ p ∈ sys, p.name = x ∧ ∃ y ∈ p.deps, y = t ∨ y ∈ phCascade sys d t := by
  obtain ⟨p, hp, hn, y, hy, hf⟩ := ph_layers_sound sys d [t] [t] x h
  exact ⟨p, hp, hn, y, hy, by simpa [phCascade] using hf⟩

/-- With a depth of 1 or more, every primitive other than the target itself that depends on the
target is affected. -/
theorem philosopher_cascade_direct (sys : List PhPrim) (d t : Nat) (hd : 0 < d) (p : PhPrim)
    (hp : p ∈ sys) (ht : t ∈ p.deps) (hn : p.name ≠ t) : p.name ∈ phCascade sys d t := by
  obtain ⟨d, rfl⟩ : ∃ k, d = k + 1 := ⟨d - 1, by omega⟩
  have hm : p.name ∈ phStep sys [t] [t] :=
    (ph_step_mem sys [t] [t] p.name).2 ⟨p, hp, rfl, by simpa using hn, t, ht, by simp⟩
  simp only [phCascade, phLayers]
  split
  · rename_i hnil; rw [List.isEmpty_iff.1 hnil] at hm; simp at hm
  · simp only [List.flatten_cons, List.mem_append]; exact Or.inl hm

/-- When the cascade ended before the depth ran out, nothing is missed: every primitive that
depends on the target or on an affected primitive is the target or is affected. -/
theorem philosopher_cascade_complete (sys : List PhPrim) (d t : Nat) (hd : phDepth sys d t < d)
    (p : PhPrim) (hp : p ∈ sys) (h : ∃ y ∈ p.deps, y = t ∨ y ∈ phCascade sys d t) :
    p.name = t ∨ p.name ∈ phCascade sys d t := by
  have := ph_layers_complete sys d [t] [t] (fun q _ hq => Or.inr hq) hd p hp (by simpa [phCascade] using h)
  simpa [phCascade] using this

/-- Removing a primitive nothing else depends on affects nothing. -/
theorem philosopher_leaf_removal (sys : List PhPrim) (d t : Nat)
    (h : ∀ p ∈ sys, t ∈ p.deps → p.name = t) : phCascade sys d t = [] := by
  cases d with
  | zero => simp [phCascade, phLayers]
  | succ d =>
    have : phStep sys [t] [t] = [] := by
      apply List.eq_nil_iff_forall_not_mem.2
      intro x hx
      obtain ⟨p, hp, hn, hs, y, hy, hf⟩ := (ph_step_mem sys [t] [t] x).1 hx
      simp only [List.mem_singleton] at hf hs
      subst hf
      exact hs (hn ▸ h p hp hy)
    simp [phCascade, phLayers, this]

/-- The impact is none exactly when nothing is affected. -/
theorem philosopher_impact_none_iff (a n : Nat) : phImpact a n = 0 ↔ a = 0 := by
  unfold phImpact; grind

/-- Affecting more primitives of the same system never gives a lower impact. -/
theorem philosopher_impact_monotone (a b n : Nat) (h : a ≤ b) : phImpact a n ≤ phImpact b n := by
  unfold phImpact; grind

/-- An impact is one of the five levels. -/
theorem philosopher_impact_bounded (a n : Nat) : phImpact a n ≤ 4 := by
  unfold phImpact; grind

/-- What the primitive named `a` depends on (nothing when there is none). -/
def phDepsOf (sys : List PhPrim) (a : Nat) : List Nat := ((sys.find? (·.name == a)).map (·.deps)).getD []

/-- The level of the primitive named `a` (0 when there is none). -/
def phLevelOf (sys : List PhPrim) (a : Nat) : Nat := ((sys.find? (·.name == a)).map (·.level)).getD 0

/-- What the merge of `a` and `b` would depend on: what either depends on, each once, without the two. -/
def phMergeDeps (sys : List PhPrim) (a b : Nat) : List Nat :=
  ((phDepsOf sys a ++ phDepsOf sys b).eraseDups).filter fun d => d != a && d != b

/-- Who a merge of `a` and `b` touches: the other primitives that depend on one of the two. -/
def phMergeAffected (sys : List PhPrim) (a b : Nat) : List Nat :=
  (sys.filter fun p => p.name != a && p.name != b && (p.deps.contains a || p.deps.contains b)).map (·.name)

/-- How many dependencies between the two a merge does away with. -/
def phMergeEliminated (sys : List PhPrim) (a b : Nat) : Nat :=
  (if (phDepsOf sys a).contains b then 1 else 0) + (if (phDepsOf sys b).contains a then 1 else 0)

/-- The merged primitive depends on exactly what one of the two depends on, the two themselves left out. -/
theorem philosopher_merge_deps_exact (sys : List PhPrim) (a b x : Nat) :
    x ∈ phMergeDeps sys a b ↔ x ≠ a ∧ x ≠ b ∧ (x ∈ phDepsOf sys a ∨ x ∈ phDepsOf sys b) := by
  simp only [phMergeDeps, List.mem_filter, List.mem_eraseDups, List.mem_append, Bool.and_eq_true,
    bne_iff_ne, ne_eq]
  constructor
  · rintro ⟨h, ha, hb⟩; exact ⟨ha, hb, h⟩
  · rintro ⟨ha, hb, h⟩; exact ⟨h, ha, hb⟩

/-- A merge touches exactly the primitives, other than the two, that depend on one of the two. -/
theorem philosopher_merge_affected_exact (sys : List PhPrim) (a b x : Nat) :
    x ∈ phMergeAffected sys a b ↔ ∃ p ∈ sys, p.name = x ∧ x ≠ a ∧ x ≠ b ∧ (a ∈ p.deps ∨ b ∈ p.deps) := by
  simp only [phMergeAffected, List.mem_map, List.mem_filter, Bool.and_eq_true, Bool.or_eq_true,
    bne_iff_ne, ne_eq, List.contains_eq_mem, decide_eq_true_eq]
  constructor
  · rintro ⟨p, ⟨hp, ⟨ha, hb⟩, h⟩, rfl⟩; exact ⟨p, hp, rfl, ha, hb, h⟩
  · rintro ⟨p, hp, rfl, ha, hb, h⟩; exact ⟨p, ⟨hp, ⟨ha, hb⟩, h⟩, rfl⟩

/-- A merge touches the same primitives, depends on the same names and does away with as many
dependencies whichever of the two is named first. -/
theorem philosopher_merge_symmetric (sys : List PhPrim) (a b : Nat) :
    phMergeAffected sys a b = phMergeAffected sys b a ∧
      (∀ x, x ∈ phMergeDeps sys a b ↔ x ∈ phMergeDeps sys b a) ∧
      phMergeEliminated sys a b = phMergeEliminated sys b a := by
  refine ⟨?_, ?_, ?_⟩
  · simp only [phMergeAffected]
    congr 1
    apply List.filter_congr
    intro p _
    cases (p.name != a) <;> cases (p.name != b) <;> cases (p.deps.contains a) <;> cases (p.deps.contains b) <;> rfl
  · intro x
    simp only [philosopher_merge_deps_exact]
    constructor <;> (rintro ⟨h1, h2, h3 | h3⟩ <;> simp [h1, h2, h3])
  · simp only [phMergeEliminated]; omega

/-- Who a move of `t` to level `lvl` breaks the level order with: what `t` depends on that would be
at its level or above, and what depends on `t` that would be at its level or below. -/
def phViolations (sys : List PhPrim) (t lvl : Nat) : List Nat :=
  (sys.filter fun p => p.name != t &&
    ((phDepsOf sys t).contains p.name && decide (lvl ≤ p.level) || p.deps.contains t && decide (p.level ≤ lvl))).map (·.name)

/-- The impact of a move: high when it breaks the level order, low when it only changes the level,
none when it changes nothing. -/
def phMoveImpact (sys : List PhPrim) (t lvl : Nat) : Nat :=
  if (phViolations sys t lvl).isEmpty then (if phLevelOf sys t = lvl then 0 else 1) else 3

/-- A move breaks the level order with exactly the other primitives that the target depends on and
that would not be below it, or that depend on the target and would not be above it. -/
theorem philosopher_restructure_exact (sys : List PhPrim) (t lvl x : Nat) :
    x ∈ phViolations sys t lvl ↔ ∃ p ∈ sys, p.name = x ∧ x ≠ t ∧
      ((x ∈ phDepsOf sys t ∧ lvl ≤ p.level) ∨ (t ∈ p.deps ∧ p.level ≤ lvl)) := by
  simp only [phViolations, List.mem_map, List.mem_filter, Bool.and_eq_true, Bool.or_eq_true,
    bne_iff_ne, ne_eq, List.contains_eq_mem, decide_eq_true_eq]
  constructor
  · rintro ⟨p, ⟨hp, hn, h⟩, rfl⟩; exact ⟨p, hp, rfl, hn, h⟩
  · rintro ⟨p, hp, rfl, hn, h⟩; exact ⟨p, ⟨hp, hn, h⟩, rfl⟩

/-- A move breaks nothing exactly when every other primitive the target depends on stays below the
new level and every other primitive that depends on the target stays above it. -/
theorem philosopher_restructure_clean (sys : List PhPrim) (t lvl : Nat) :
    phViolations sys t lvl = [] ↔ ∀ p ∈ sys, p.name ≠ t →
      (p.name ∈ phDepsOf sys t → p.level < lvl) ∧ (t ∈ p.deps → lvl < p.level) := by
  rw [List.eq_nil_iff_forall_not_mem]
  simp only [philosopher_restructure_exact]
  constructor
  · intro h p hp hn
    refine ⟨fun hd => ?_, fun hd => ?_⟩
    · apply Nat.lt_of_not_le; intro hl; exact h p.name ⟨p, hp, rfl, hn, Or.inl ⟨hd, hl⟩⟩
    · apply Nat.lt_of_not_le; intro hl; exact h p.name ⟨p, hp, rfl, hn, Or.inr ⟨hd, hl⟩⟩
  · rintro h x ⟨p, hp, rfl, hn, h1 | h1⟩
    · have := (h p hp hn).1 h1.1; omega
    · have := (h p hp hn).2 h1.1; omega

/-- A move that breaks the level order has a high impact; one that breaks nothing has a low impact,
or none when the level is the one the primitive has. -/
theorem philosopher_restructure_impact (sys : List PhPrim) (t lvl : Nat) :
    (phMoveImpact sys t lvl = 3 ↔ phViolations sys t lvl ≠ []) ∧
      (phMoveImpact sys t lvl = 0 ↔ phViolations sys t lvl = [] ∧ phLevelOf sys t = lvl) := by
  simp only [phMoveImpact, List.isEmpty_iff]
  by_cases h : phViolations sys t lvl = [] <;> by_cases h2 : phLevelOf sys t = lvl <;> simp [h, h2]

/-- What a question is about. -/
inductive PhKind where
  | foundation | necessity | redundancy | missing | coherence
  deriving DecidableEq, Repr

/-- A question: its kind, the name it is about, a second name (0 when none), and its weight. -/
structure PhQ where
  kind : PhKind
  target : Nat
  other : Nat
  weight : Nat

/-- How many primitives rest on `n`. -/
def phReach (sys : List PhPrim) (d n : Nat) : Nat := (phCascade sys d n).length

/-- Whether no other primitive depends on `n`. -/
def phUnused (sys : List PhPrim) (n : Nat) : Bool := sys.all fun q => q.name == n || !q.deps.contains n

/-- Whether a primitive of that name is in the system. -/
def phKnown (sys : List PhPrim) (n : Nat) : Bool := sys.any (·.name == n)

/-- How many dependencies of `p`, each counted once, `q` has too. -/
def phShared (p q : PhPrim) : Nat := (p.deps.eraseDups.filter q.deps.contains).length

/-- Every two primitives, the earlier first. -/
def phPairs : List PhPrim → List (PhPrim × PhPrim)
  | [] => []
  | p :: ps => ps.map (fun q => (p, q)) ++ phPairs ps

/-- Every question the system raises, before ranking: what rests on each primitive something rests
on; each primitive, not marked essential, that nothing else depends on; each two primitives of one
level that share two dependencies or more; each dependency that is not in the system; each rule
about a name that is not in the system. -/
def phCandidates (sys : List PhPrim) (rules : List PhRule) (d : Nat) : List PhQ :=
  ((sys.filter fun p => decide (1 ≤ phReach sys d p.name)).map fun p => ⟨.foundation, p.name, 0, phReach sys d p.name⟩)
  ++ ((sys.filter fun p => !p.essential && phUnused sys p.name).map fun p => ⟨.necessity, p.name, 0, 1⟩)
  ++ (((phPairs sys).filter fun x => x.1.level == x.2.level && decide (2 ≤ phShared x.1 x.2)).map
        fun x => ⟨.redundancy, x.1.name, x.2.name, phShared x.1 x.2⟩)
  ++ (sys.flatMap fun p => (p.deps.eraseDups.filter fun x => !phKnown sys x).map
        fun x => ⟨.missing, p.name, x, 1 + phReach sys d p.name⟩)
  ++ (rules.flatMap fun r => (r.applies.eraseDups.filter fun x => !phKnown sys x).map
        fun x => ⟨.coherence, r.name, x, 1⟩)

/-- Put a question before the first lighter one. -/
def phInsert (x : PhQ) : List PhQ → List PhQ
  | [] => [x]
  | y :: ys => if x.weight > y.weight then x :: y :: ys else y :: phInsert x ys

/-- The questions heaviest first, those of one weight in the order they came. -/
def phSort (qs : List PhQ) : List PhQ := qs.foldl (fun acc x => phInsert x acc) []

/-- The questions asked: the `budget` heaviest. -/
def phRank (budget : Nat) (qs : List PhQ) : List PhQ := (phSort qs).take budget

theorem ph_insert_mem (x : PhQ) : ∀ (ys : List PhQ) (y : PhQ), y ∈ phInsert x ys ↔ y = x ∨ y ∈ ys
  | [], y => by simp [phInsert]
  | z :: zs, y => by
    simp only [phInsert]
    split
    · simp
    · simp only [List.mem_cons, ph_insert_mem x zs y]
      constructor
      · rintro (h | h | h) <;> simp [h]
      · rintro (h | h | h) <;> simp [h]

theorem ph_insert_length (x : PhQ) : ∀ ys : List PhQ, (phInsert x ys).length = ys.length + 1
  | [] => by simp [phInsert]
  | z :: zs => by
    simp only [phInsert]
    split
    · simp
    · simp [ph_insert_length x zs]

theorem ph_insert_sorted (x : PhQ) : ∀ ys : List PhQ,
    ys.Pairwise (fun a b => a.weight ≥ b.weight) → (phInsert x ys).Pairwise (fun a b => a.weight ≥ b.weight)
  | [], _ => by simp [phInsert]
  | y :: ys, h => by
    simp only [phInsert]
    obtain ⟨hy, hys⟩ := List.pairwise_cons.mp h
    split
    · refine List.pairwise_cons.mpr ⟨fun z hz => ?_, h⟩
      rcases List.mem_cons.mp hz with rfl | hz
      · omega
      · have := hy z hz; omega
    · refine List.pairwise_cons.mpr ⟨fun z hz => ?_, ph_insert_sorted x ys hys⟩
      rcases (ph_insert_mem x ys z).mp hz with rfl | hz
      · omega
      · exact hy z hz

theorem ph_fold_spec : ∀ (xs acc : List PhQ), acc.Pairwise (fun a b => a.weight ≥ b.weight) →
    (xs.foldl (fun acc x => phInsert x acc) acc).Pairwise (fun a b => a.weight ≥ b.weight) ∧
    (xs.foldl (fun acc x => phInsert x acc) acc).length = xs.length + acc.length ∧
    ∀ y, y ∈ xs.foldl (fun acc x => phInsert x acc) acc ↔ y ∈ xs ∨ y ∈ acc
  | [], acc, h => by simp [h]
  | x :: xs, acc, h => by
    obtain ⟨h1, h2, h3⟩ := ph_fold_spec xs _ (ph_insert_sorted x acc h)
    refine ⟨h1, ?_, ?_⟩
    · simp only [List.foldl_cons, h2, ph_insert_length, List.length_cons]; omega
    · intro y
      simp only [List.foldl_cons, h3, ph_insert_mem, List.mem_cons]
      constructor
      · rintro (h | h | h) <;> simp [h]
      · rintro ((h | h) | h) <;> simp [h]

theorem ph_sort_spec (qs : List PhQ) :
    (phSort qs).Pairwise (fun a b => a.weight ≥ b.weight) ∧ (phSort qs).length = qs.length ∧
      ∀ y, y ∈ phSort qs ↔ y ∈ qs := by
  have h := ph_fold_spec qs [] List.Pairwise.nil
  exact ⟨h.1, by simpa [phSort] using h.2.1, fun y => by simpa [phSort] using h.2.2 y⟩

/-- No more questions are asked than the budget. -/
theorem philosopher_questions_budget (budget : Nat) (qs : List PhQ) : (phRank budget qs).length ≤ budget := by
  simp only [phRank, List.length_take]; omega

/-- The questions asked are as many as the budget, or all the candidates when they are fewer. -/
theorem philosopher_questions_count (budget : Nat) (qs : List PhQ) :
    (phRank budget qs).length = min budget qs.length := by
  simp [phRank, List.length_take, (ph_sort_spec qs).2.1]

/-- The questions come heaviest first. -/
theorem philosopher_questions_ranked (budget : Nat) (qs : List PhQ) :
    (phRank budget qs).Pairwise (fun a b => a.weight ≥ b.weight) :=
  (ph_sort_spec qs).1.sublist (List.take_sublist _ _)

/-- Every question asked is one of the candidates. -/
theorem philosopher_questions_are_candidates (budget : Nat) (qs : List PhQ) (q : PhQ)
    (h : q ∈ phRank budget qs) : q ∈ qs :=
  ((ph_sort_spec qs).2.2 q).1 (List.mem_of_mem_take h)

/-- A candidate that is left out weighs no more than any question that is asked. -/
theorem philosopher_questions_keep_heaviest (budget : Nat) (qs : List PhQ) (c : PhQ) (hc : c ∈ qs)
    (hout : c ∉ phRank budget qs) : ∀ q ∈ phRank budget qs, c.weight ≤ q.weight := by
  intro q hq
  have hs : c ∈ phSort qs := ((ph_sort_spec qs).2.2 c).2 hc
  have hsorted := (ph_sort_spec qs).1
  rw [← List.take_append_drop budget (phSort qs)] at hs hsorted
  rcases List.mem_append.1 hs with h | h
  · exact absurd h hout
  · exact (List.pairwise_append.1 hsorted).2.2 q hq c h

/-- When the candidates fit in the budget every one of them is asked. -/
theorem philosopher_questions_all_when_room (budget : Nat) (qs : List PhQ) (h : qs.length ≤ budget)
    (c : PhQ) (hc : c ∈ qs) : c ∈ phRank budget qs := by
  have hl := (ph_sort_spec qs).2.1
  simp only [phRank]
  rw [List.take_of_length_le (by omega)]
  exact ((ph_sort_spec qs).2.2 c).2 hc

/-- Every candidate weighs 1 or more. -/
theorem philosopher_candidates_weigh (sys : List PhPrim) (rules : List PhRule) (d : Nat) (q : PhQ)
    (h : q ∈ phCandidates sys rules d) : 1 ≤ q.weight := by
  simp only [phCandidates, List.mem_append, List.mem_map, List.mem_filter, List.mem_flatMap,
    decide_eq_true_eq, Bool.and_eq_true] at h
  rcases h with (((⟨p, ⟨_, hw⟩, rfl⟩ | ⟨p, _, rfl⟩) | ⟨x, ⟨_, _, hw⟩, rfl⟩) | ⟨p, _, x, _, rfl⟩) | ⟨r, _, x, _, rfl⟩
  · exact hw
  · exact Nat.le_refl 1
  · show 1 ≤ phShared x.1 x.2; omega
  · show 1 ≤ 1 + _; omega
  · exact Nat.le_refl 1

/-- A question about what rests on a primitive weighs as many primitives as its removal affects. -/
theorem philosopher_foundation_weight (sys : List PhPrim) (rules : List PhRule) (d : Nat) (q : PhQ)
    (h : q ∈ phCandidates sys rules d) (hk : q.kind = .foundation) :
    q.weight = (phCascade sys d q.target).length := by
  simp only [phCandidates, List.mem_append, List.mem_map, List.mem_filter, List.mem_flatMap] at h
  rcases h with (((⟨p, _, rfl⟩ | ⟨p, _, rfl⟩) | ⟨x, _, rfl⟩) | ⟨p, _, x, _, rfl⟩) | ⟨r, _, x, _, rfl⟩
  · rfl
  all_goals simp at hk

/-- A primitive is asked whether it is necessary exactly when it is not marked essential and no
other primitive depends on it. -/
theorem philosopher_necessity_exact (sys : List PhPrim) (rules : List PhRule) (d n : Nat) :
    (∃ q ∈ phCandidates sys rules d, q.kind = .necessity ∧ q.target = n) ↔
      ∃ p ∈ sys, p.name = n ∧ p.essential = false ∧ ∀ q ∈ sys, n ∈ q.deps → q.name = n := by
  have hu : ∀ m, phUnused sys m = true ↔ ∀ q ∈ sys, m ∈ q.deps → q.name = m := by
    intro m
    simp only [phUnused, List.all_eq_true, Bool.or_eq_true, beq_iff_eq, Bool.not_eq_true',
      List.contains_eq_mem, decide_eq_false_iff_not]
    constructor
    · intro h q hq hm; rcases h q hq with h | h
      · exact h
      · exact absurd hm h
    · intro h q hq; by_cases hm : m ∈ q.deps
      · exact Or.inl (h q hq hm)
      · exact Or.inr hm
  constructor
  · rintro ⟨q, h, hk, rfl⟩
    simp only [phCandidates, List.mem_append, List.mem_map, List.mem_filter, List.mem_flatMap,
      Bool.and_eq_true, Bool.not_eq_true'] at h
    rcases h with (((⟨p, _, rfl⟩ | ⟨p, ⟨hp, he, hun⟩, rfl⟩) | ⟨x, _, rfl⟩) | ⟨p, _, x, _, rfl⟩) | ⟨r, _, x, _, rfl⟩
    · simp at hk
    · exact ⟨p, hp, rfl, he, (hu p.name).1 hun⟩
    all_goals simp at hk
  · rintro ⟨p, hp, rfl, he, hun⟩
    refine ⟨⟨.necessity, p.name, 0, 1⟩, ?_, rfl, rfl⟩
    simp only [phCandidates, List.mem_append, List.mem_map, List.mem_filter, Bool.and_eq_true,
      Bool.not_eq_true']
    exact Or.inl (Or.inl (Or.inl (Or.inr ⟨p, ⟨hp, he, (hu p.name).2 hun⟩, rfl⟩)))

/-- The worst of some impacts; none when there is none. -/
def phWorst (xs : List Nat) : Nat := xs.foldl max 0

/-- What the philosopher says of a proposal. -/
inductive PhRec where
  | proceed | defer | reject
  deriving DecidableEq, Repr

/-- Proceed on none or low, defer on medium, reject on high or critical. -/
def phRecommend (w : Nat) : PhRec := if w ≤ 1 then .proceed else if w = 2 then .defer else .reject

theorem ph_foldl_max_le : ∀ (xs : List Nat) (m k : Nat), xs.foldl max m ≤ k ↔ m ≤ k ∧ ∀ x ∈ xs, x ≤ k
  | [], m, k => by simp
  | y :: ys, m, k => by
    simp only [List.foldl_cons, ph_foldl_max_le ys (max m y) k, List.mem_cons, forall_eq_or_imp,
      Nat.max_le, and_assoc]

theorem ph_foldl_max_mem : ∀ (xs : List Nat) (m : Nat), xs.foldl max m = m ∨ xs.foldl max m ∈ xs
  | [], m => by simp
  | y :: ys, m => by
    simp only [List.foldl_cons, List.mem_cons]
    rcases ph_foldl_max_mem ys (max m y) with h | h
    · rw [h]; omega
    · exact Or.inr (Or.inr h)

/-- A proposal's impact is no lower than the impact of any of its changes. -/
theorem philosopher_worst_is_upper (xs : List Nat) (x : Nat) (h : x ∈ xs) : x ≤ phWorst xs :=
  ((ph_foldl_max_le xs 0 (phWorst xs)).1 (Nat.le_refl _)).2 x h

/-- A proposal with at least one change has the impact of one of its changes. -/
theorem philosopher_worst_is_one (xs : List Nat) (h : xs ≠ []) : phWorst xs ∈ xs := by
  rcases ph_foldl_max_mem xs 0 with h0 | h0
  · cases xs with
    | nil => exact absurd rfl h
    | cons y ys =>
      have hy := philosopher_worst_is_upper (y :: ys) y (by simp)
      have : y = 0 := by simp only [phWorst] at hy; omega
      simp only [phWorst, h0, List.mem_cons]; exact Or.inl this.symm
  · exact h0

/-- A proposal is recommended to proceed exactly when every change has an impact of none or low. -/
theorem philosopher_proceed_iff (xs : List Nat) :
    phRecommend (phWorst xs) = .proceed ↔ ∀ x ∈ xs, x ≤ 1 := by
  have h := ph_foldl_max_le xs 0 1
  simp only [phRecommend, phWorst]
  constructor
  · intro hr
    by_cases h1 : xs.foldl max 0 ≤ 1
    · exact (h.1 h1).2
    · by_cases h2 : xs.foldl max 0 = 2 <;> simp [h1, h2] at hr
  · intro ha; have := h.2 ⟨by omega, ha⟩; simp [this]

/-- A proposal is recommended to be rejected exactly when some change has a high or critical impact. -/
theorem philosopher_reject_iff (xs : List Nat) :
    phRecommend (phWorst xs) = .reject ↔ ∃ x ∈ xs, 3 ≤ x := by
  have h := ph_foldl_max_le xs 0 2
  simp only [phRecommend, phWorst]
  constructor
  · intro hr
    apply Classical.byContradiction
    intro hne
    have h2 : xs.foldl max 0 ≤ 2 := h.2 ⟨by omega, fun x hx => by
      apply Nat.le_of_not_lt; intro hl; exact hne ⟨x, hx, hl⟩⟩
    by_cases h1 : xs.foldl max 0 ≤ 1
    · simp [h1] at hr
    · have h3 : xs.foldl max 0 = 2 := by omega
      simp [h3] at hr
  · rintro ⟨x, hx, h3⟩
    have := philosopher_worst_is_upper xs x hx
    simp only [phWorst] at this
    have h1 : ¬ xs.foldl max 0 ≤ 1 := by omega
    have h2 : ¬ xs.foldl max 0 = 2 := by omega
    simp [h1, h2]

/-- Adding changes to a proposal never lowers its impact. -/
theorem philosopher_more_changes_never_better (xs ys : List Nat) : phWorst xs ≤ phWorst (xs ++ ys) := by
  apply (ph_foldl_max_le xs 0 _).2
  exact ⟨Nat.zero_le _, fun x hx => philosopher_worst_is_upper (xs ++ ys) x (List.mem_append_left _ hx)⟩

end philosopher

-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)

/-! ## synthesizer: a mapping between two domains is one to one and passes the threshold, what it
leaves over cannot be paired, a primitive is mapped or a gap and never both, and the abstractions
kept are the most novel, in order, and no more than the cap

A domain is a list of primitives, each with properties, and a list of relationships between them.
For two domains the synthesizer maps primitives of the first to primitives of the second: it goes
through the first domain in order and gives each primitive the best scoring primitive of the
second that is still free, when that score reaches the threshold and is above zero. A primitive
left without a partner is a gap. Each mapped pair gives a fusion or a bridge, by its score, and
each gap a transposition; of those that are novel enough the most novel are kept, up to a cap.
Scores are whole thousandths. Names, properties and relationship types are numbers here. The rules
of the mapping hold for any score; the score the code uses is `sySim`. -/

section synthesizer

/-- A primitive of a domain: its name and its properties. -/
structure SyPrim where
  name : Nat
  props : List Nat

/-- A relationship of a domain: from one primitive to another, of a type. -/
structure SyRel where
  src : Nat
  tgt : Nat
  kind : Nat
  deriving DecidableEq

/-- A domain: its id, its primitives and the relationships between them. -/
structure SyDom where
  id : Nat
  prims : List SyPrim
  rels : List SyRel

/-- How many properties of `a` are also in `b`. -/
def syShared (a b : List Nat) : Nat := (a.filter b.contains).length

/-- How many different properties `a` and `b` have together. -/
def syUnion (a b : List Nat) : Nat := a.length + (b.filter fun x => !a.contains x).length

/-- How many relationships of type `k` leave the primitive `p`. -/
def syOut (rels : List SyRel) (p k : Nat) : Nat := (rels.filter fun r => r.src == p && r.kind == k).length

/-- How many relationships of type `k` arrive at the primitive `p`. -/
def syIn (rels : List SyRel) (p k : Nat) : Nat := (rels.filter fun r => r.tgt == p && r.kind == k).length

/-- The relationship types of two domains. -/
def syKinds (ra rb : List SyRel) : List Nat := ((ra ++ rb).map (·.kind)).eraseDups

/-- The connections two primitives have in common: for each type and direction, the smaller count. -/
def syConnMin (ra rb : List SyRel) (pa pb : Nat) : Nat :=
  ((syKinds ra rb).map fun k => min (syOut ra pa k) (syOut rb pb k) + min (syIn ra pa k) (syIn rb pb k)).sum

/-- The connections either primitive has: for each type and direction, the larger count. -/
def syConnMax (ra rb : List SyRel) (pa pb : Nat) : Nat :=
  ((syKinds ra rb).map fun k => max (syOut ra pa k) (syOut rb pb k) + max (syIn ra pa k) (syIn rb pb k)).sum

/-- The score in thousandths: six tenths of `s / u` plus four tenths of `m / M`, rounded to the
nearest thousandth, a half going up. A share whose total is zero counts as zero. -/
def syScore (s u m M : Nat) : Nat :=
  (2000 * (6 * (s * max M 1) + 4 * (m * max u 1)) + 10 * (max u 1 * max M 1)) / (2 * (10 * (max u 1 * max M 1)))

/-- The similarity of a primitive of `A` and a primitive of `B`, in thousandths: six tenths for the
properties they share among all they have, four tenths for the connections they share among all
they have. -/
def sySim (A B : SyDom) (pa pb : SyPrim) : Nat :=
  syScore (syShared pa.props pb.props) (syUnion pa.props pb.props)
    (syConnMin A.rels B.rels pa.name pb.name) (syConnMax A.rels B.rels pa.name pb.name)

/-- The best of a list: the first of those with the highest score, when that score is at least `th`
and above zero. -/
def syPick (score : SyPrim → Nat) (th : Nat) : List SyPrim → Option SyPrim
  | [] => none
  | b :: rest =>
    match syPick score th rest with
    | some c => if score c ≤ score b then some b else some c
    | none => if th ≤ score b ∧ 0 < score b then some b else none

/-- A mapped pair: a primitive of the first domain, one of the second, and their score. -/
structure SyPair where
  a : Nat
  b : Nat
  sim : Nat

/-- The mapping: each primitive of the first domain in turn takes the best of the second that is
still free. -/
def syMap (sim : SyPrim → SyPrim → Nat) (th : Nat) : List SyPrim → List SyPrim → List SyPair
  | [], _ => []
  | a :: rest, free =>
    match syPick (sim a) th free with
    | some b => ⟨a.name, b.name, sim a b⟩ :: syMap sim th rest (free.filter fun x => x.name != b.name)
    | none => syMap sim th rest free

/-- The gaps of the first domain: its primitives the mapping leaves out. -/
def syGapsA (m : List SyPair) (prims : List SyPrim) : List Nat :=
  (prims.map (·.name)).filter fun n => !m.any (·.a == n)

/-- The gaps of the second domain. -/
def syGapsB (m : List SyPair) (prims : List SyPrim) : List Nat :=
  (prims.map (·.name)).filter fun n => !m.any (·.b == n)

/-- Where the mapping sends a primitive of the first domain. -/
def syImg (m : List SyPair) (n : Nat) : Option Nat := (m.find? (·.a == n)).map (·.b)

/-- Where a primitive of the second domain comes from. -/
def syPre (m : List SyPair) (n : Nat) : Option Nat := (m.find? (·.b == n)).map (·.a)

/-- Whether the mapping carries a relationship of the first domain onto one of the second. -/
def syCarried (m : List SyPair) (rb : List SyRel) (r : SyRel) : Bool :=
  match syImg m r.src, syImg m r.tgt with
  | some x, some y => rb.contains ⟨x, y, r.kind⟩
  | _, _ => false

/-- Whether a relationship of the second domain comes from one of the first. -/
def syBack (m : List SyPair) (ra : List SyRel) (r : SyRel) : Bool :=
  match syPre m r.src, syPre m r.tgt with
  | some x, some y => ra.contains ⟨x, y, r.kind⟩
  | _, _ => false

/-- How many relationships of the first domain the mapping carries onto the second. -/
def syPreserved (m : List SyPair) (A B : SyDom) : Nat := (A.rels.filter (syCarried m B.rels)).length

/-- Exact: no gap on either side, and every relationship of each domain is one of the other. -/
def syExact (m : List SyPair) (A B : SyDom) : Bool :=
  (syGapsA m A.prims).isEmpty && (syGapsB m B.prims).isEmpty &&
    A.rels.all (syCarried m B.rels) && B.rels.all (syBack m A.rels)

/-- The confidence: the mean score of the pairs, rounded to the nearest thousandth. -/
def syConfidence (m : List SyPair) : Nat :=
  if m.isEmpty then 0 else (2 * (m.map (·.sim)).sum + m.length) / (2 * m.length)

/-- The three kinds of abstraction. -/
inductive SyKind where
  | fusion | bridge | transpose
  deriving DecidableEq, Repr

/-- An abstraction: its kind, the two domains, the concept or the two concepts, and its scores. -/
structure SyAbs where
  kind : SyKind
  src : Nat
  tgt : Nat
  a : Nat
  b : Option Nat
  novelty : Nat
  utility : Nat
  feasibility : Nat

/-- What a mapped pair gives: a fusion from a score of 500, a bridge above 200, else nothing. -/
def syOfPair (da db : Nat) (p : SyPair) : List SyAbs :=
  if 500 ≤ p.sim then [⟨.fusion, da, db, p.a, some p.b, 1000 - p.sim / 2, p.sim, (p.sim + 1001) / 2⟩]
  else if 200 < p.sim then [⟨.bridge, da, db, p.a, some p.b, 1200 - p.sim, 500 + (3 * p.sim + 5) / 10, p.sim + 300⟩]
  else []

/-- What a gap gives: the concept `n` of `src` transposed into `tgt`. -/
def syOfGap (src tgt n : Nat) : SyAbs := ⟨.transpose, src, tgt, n, none, 800, 600, 500⟩

/-- The pairs of domains, in the order the code takes them. -/
def syPairsOf : List SyDom → List (SyDom × SyDom)
  | [] => []
  | d :: ds => ds.map (d, ·) ++ syPairsOf ds

/-- The mapping of a pair of domains, with the score of the code. -/
def syIso (th : Nat) (A B : SyDom) : List SyPair := syMap (sySim A B) th A.prims B.prims

/-- Every candidate: what the mapped pairs give, then what the gaps give. -/
def syCands (th : Nat) (doms : List SyDom) : List SyAbs :=
  ((syPairsOf doms).flatMap fun x => (syIso th x.1 x.2).flatMap (syOfPair x.1.id x.2.id)) ++
  ((syPairsOf doms).flatMap fun x =>
    (syGapsA (syIso th x.1 x.2) x.1.prims).map (syOfGap x.1.id x.2.id) ++
    (syGapsB (syIso th x.1 x.2) x.2.prims).map (syOfGap x.2.id x.1.id))

/-- Insert keeping the novelty going down, after those of the same novelty. -/
def syInsert (x : SyAbs) : List SyAbs → List SyAbs
  | [] => [x]
  | y :: ys => if x.novelty > y.novelty then x :: y :: ys else y :: syInsert x ys

/-- Most novel first, those of the same novelty in the order they came. -/
def sySort (xs : List SyAbs) : List SyAbs := xs.foldl (fun acc x => syInsert x acc) []

/-- The abstractions kept: those of novelty at least `nv`, most novel first, no more than `cap`. -/
def syKeep (nv cap : Nat) (cands : List SyAbs) : List SyAbs :=
  (sySort (cands.filter fun x => decide (nv ≤ x.novelty))).take cap

/-- Keep a snapshot: the newest `cap` of those there were and the new one. -/
def syRetain {α : Type} (cap : Nat) (xs : List α) (x : α) : List α :=
  (xs ++ [x]).drop ((xs ++ [x]).length - cap)

/-- Add a domain: one of the same id is replaced where it stands, else the domain goes last. -/
def syAdd (doms : List SyDom) (d : SyDom) : List SyDom :=
  if doms.any (·.id == d.id) then doms.map (fun x => if x.id == d.id then d else x) else doms ++ [d]

/-- Remove the domain of an id. -/
def syRemove (doms : List SyDom) (id : Nat) : List SyDom := doms.filter (·.id != id)

/-- Whether the code takes a domain: no two primitives of one name, and every relationship between
two of its primitives. -/
def syValid (d : SyDom) : Bool :=
  (d.prims.map (·.name)).Nodup && d.rels.all fun r => (d.prims.any (·.name == r.src)) && d.prims.any (·.name == r.tgt)

theorem sy_pick_spec (score : SyPrim → Nat) (th : Nat) : ∀ l : List SyPrim,
    (∀ c, syPick score th l = some c →
      c ∈ l ∧ th ≤ score c ∧ 0 < score c ∧ ∀ x ∈ l, score x ≤ score c) ∧
    (syPick score th l = none → ∀ x ∈ l, ¬(th ≤ score x ∧ 0 < score x))
  | [] => by simp [syPick]
  | b :: rest => by
    obtain ⟨ih1, ih2⟩ := sy_pick_spec score th rest
    simp only [syPick]
    cases h : syPick score th rest with
    | none =>
      have hn := ih2 h
      by_cases hb : th ≤ score b ∧ 0 < score b
      · simp only [if_pos hb]
        refine ⟨fun c hc => ?_, fun hc => by simp at hc⟩
        cases hc
        refine ⟨List.mem_cons_self, hb.1, hb.2, fun x hx => ?_⟩
        rcases List.mem_cons.1 hx with rfl | hx
        · exact Nat.le_refl _
        · have := hn x hx; omega
      · simp only [if_neg hb]
        refine ⟨fun c hc => by simp at hc, fun _ x hx => ?_⟩
        rcases List.mem_cons.1 hx with rfl | hx
        · exact hb
        · exact hn x hx
    | some c0 =>
      obtain ⟨hm, h1, h2, h3⟩ := ih1 c0 h
      by_cases hb : score c0 ≤ score b
      · simp only [if_pos hb]
        refine ⟨fun c hc => ?_, fun hc => by simp at hc⟩
        cases hc
        refine ⟨List.mem_cons_self, by omega, by omega, fun x hx => ?_⟩
        rcases List.mem_cons.1 hx with rfl | hx
        · exact Nat.le_refl _
        · have := h3 x hx; omega
      · simp only [if_neg hb]
        refine ⟨fun c hc => ?_, fun hc => by simp at hc⟩
        cases hc
        refine ⟨List.mem_cons_of_mem _ hm, h1, h2, fun x hx => ?_⟩
        rcases List.mem_cons.1 hx with rfl | hx
        · omega
        · exact h3 x hx

/-- What is picked from a list is in it, reaches the threshold, is above zero, and nothing in the
list scores higher. -/
theorem synthesizer_pick_is_best (score : SyPrim → Nat) (th : Nat) (l : List SyPrim) (c : SyPrim)
    (h : syPick score th l = some c) :
    c ∈ l ∧ th ≤ score c ∧ 0 < score c ∧ ∀ x ∈ l, score x ≤ score c :=
  (sy_pick_spec score th l).1 c h

/-- Nothing is picked only when nothing in the list reaches the threshold with a score above zero. -/
theorem synthesizer_pick_none (score : SyPrim → Nat) (th : Nat) (l : List SyPrim)
    (h : syPick score th l = none) : ∀ x ∈ l, ¬(th ≤ score x ∧ 0 < score x) :=
  (sy_pick_spec score th l).2 h

theorem sy_map_mem (sim : SyPrim → SyPrim → Nat) (th : Nat) : ∀ (as free : List SyPrim) (p : SyPair),
    p ∈ syMap sim th as free →
      ∃ a ∈ as, ∃ b ∈ free, p = ⟨a.name, b.name, sim a b⟩ ∧ th ≤ sim a b ∧ 0 < sim a b
  | [], _, p => by simp [syMap]
  | a :: rest, free, p => by
    simp only [syMap]
    cases h : syPick (sim a) th free with
    | none =>
      intro hp
      obtain ⟨a', ha', b', hb', e⟩ := sy_map_mem sim th rest free p hp
      exact ⟨a', List.mem_cons_of_mem _ ha', b', hb', e⟩
    | some b =>
      obtain ⟨hm, h1, h2, _⟩ := (sy_pick_spec (sim a) th free).1 b h
      intro hp
      rcases List.mem_cons.1 hp with rfl | hp
      · exact ⟨a, List.mem_cons_self, b, hm, rfl, h1, h2⟩
      · obtain ⟨a', ha', b', hb', e⟩ := sy_map_mem sim th rest _ p hp
        exact ⟨a', List.mem_cons_of_mem _ ha', b', (List.mem_filter.1 hb').1, e⟩

/-- Every mapped pair is a primitive of the first domain with a primitive of the second, carries
their score, and that score reaches the threshold and is above zero. -/
theorem synthesizer_mapping_within (sim : SyPrim → SyPrim → Nat) (th : Nat) (as bs : List SyPrim)
    (p : SyPair) (h : p ∈ syMap sim th as bs) :
    ∃ a ∈ as, ∃ b ∈ bs, p = ⟨a.name, b.name, sim a b⟩ ∧ th ≤ sim a b ∧ 0 < sim a b :=
  sy_map_mem sim th as bs p h

/-- No primitive of the second domain is the partner of two. -/
theorem synthesizer_mapping_one_to_one_right (sim : SyPrim → SyPrim → Nat) (th : Nat) :
    ∀ as bs : List SyPrim, ((syMap sim th as bs).map (·.b)).Nodup
  | [], _ => by simp [syMap]
  | a :: rest, free => by
    simp only [syMap]
    cases h : syPick (sim a) th free with
    | none => exact synthesizer_mapping_one_to_one_right sim th rest free
    | some b =>
      simp only [List.map_cons, List.nodup_cons]
      refine ⟨?_, synthesizer_mapping_one_to_one_right sim th rest _⟩
      intro hmem
      obtain ⟨p, hp, hpb⟩ := List.mem_map.1 hmem
      obtain ⟨a', _, b', hb', e, _⟩ := sy_map_mem sim th rest _ p hp
      have hne := (List.mem_filter.1 hb').2
      subst e
      simp at hne hpb
      exact hne hpb

/-- No primitive of the first domain is mapped twice (its primitives have different names). -/
theorem synthesizer_mapping_one_to_one_left (sim : SyPrim → SyPrim → Nat) (th : Nat) :
    ∀ as bs : List SyPrim, (as.map (·.name)).Nodup → ((syMap sim th as bs).map (·.a)).Nodup
  | [], _, _ => by simp [syMap]
  | a :: rest, free, hnd => by
    simp only [List.map_cons, List.nodup_cons] at hnd
    simp only [syMap]
    cases h : syPick (sim a) th free with
    | none => exact synthesizer_mapping_one_to_one_left sim th rest free hnd.2
    | some b =>
      simp only [List.map_cons, List.nodup_cons]
      refine ⟨?_, synthesizer_mapping_one_to_one_left sim th rest _ hnd.2⟩
      intro hmem
      obtain ⟨p, hp, hpa⟩ := List.mem_map.1 hmem
      obtain ⟨a', ha', b', _, e, _⟩ := sy_map_mem sim th rest _ p hp
      subst e
      simp at hpa
      exact hnd.1 (List.mem_map.2 ⟨a', ha', hpa⟩)

/-- What the mapping leaves over cannot be paired: a primitive of the first domain and one of the
second, both without a partner, score below the threshold or zero. -/
theorem synthesizer_leftovers_cannot_pair (sim : SyPrim → SyPrim → Nat) (th : Nat) :
    ∀ (as bs : List SyPrim) (a b : SyPrim), a ∈ as → b ∈ bs →
      (∀ p ∈ syMap sim th as bs, p.a ≠ a.name) → (∀ p ∈ syMap sim th as bs, p.b ≠ b.name) →
      ¬(th ≤ sim a b ∧ 0 < sim a b)
  | [], _, a, b, ha, _, _, _ => by simp at ha
  | a0 :: rest, free, a, b, ha, hb, hna, hnb => by
    simp only [syMap] at hna hnb
    cases h : syPick (sim a0) th free with
    | none =>
      rw [h] at hna hnb
      rcases List.mem_cons.1 ha with rfl | ha
      · exact (sy_pick_spec (sim a) th free).2 h b hb
      · exact synthesizer_leftovers_cannot_pair sim th rest free a b ha hb hna hnb
    | some b0 =>
      rw [h] at hna hnb
      have ha0 : a.name ≠ a0.name := fun e => hna _ List.mem_cons_self e.symm
      have hb0 : b.name ≠ b0.name := fun e => hnb _ List.mem_cons_self e.symm
      have ha' : a ∈ rest := by
        rcases List.mem_cons.1 ha with rfl | ha
        · exact absurd rfl ha0
        · exact ha
      have hb' : b ∈ free.filter fun x => x.name != b0.name := by
        simp only [List.mem_filter]; exact ⟨hb, by simpa using hb0⟩
      exact synthesizer_leftovers_cannot_pair sim th rest _ a b ha' hb'
        (fun p hp => hna p (List.mem_cons_of_mem _ hp)) (fun p hp => hnb p (List.mem_cons_of_mem _ hp))

/-- A gap of the first domain is exactly one of its primitives that no pair maps. -/
theorem synthesizer_gap_exact (m : List SyPair) (prims : List SyPrim) (n : Nat) :
    n ∈ syGapsA m prims ↔ (∃ p ∈ prims, p.name = n) ∧ ∀ q ∈ m, q.a ≠ n := by
  simp [syGapsA, List.mem_filter]

/-- The same for the second domain. -/
theorem synthesizer_gap_exact_right (m : List SyPair) (prims : List SyPrim) (n : Nat) :
    n ∈ syGapsB m prims ↔ (∃ p ∈ prims, p.name = n) ∧ ∀ q ∈ m, q.b ≠ n := by
  simp [syGapsB, List.mem_filter]

/-- Every primitive is mapped or a gap, and never both. -/
theorem synthesizer_mapped_or_gap (m : List SyPair) (prims : List SyPrim) (p : SyPrim) (hp : p ∈ prims) :
    (p.name ∈ syGapsA m prims ∧ p.name ∉ m.map (·.a)) ∨ (p.name ∉ syGapsA m prims ∧ p.name ∈ m.map (·.a)) := by
  by_cases h : p.name ∈ m.map (·.a)
  · refine Or.inr ⟨fun hg => ?_, h⟩
    obtain ⟨q, hq, e⟩ := List.mem_map.1 h
    exact ((synthesizer_gap_exact m prims p.name).1 hg).2 q hq e
  · refine Or.inl ⟨(synthesizer_gap_exact m prims p.name).2 ⟨⟨p, hp, rfl⟩, fun q hq e => h (List.mem_map.2 ⟨q, hq, e⟩)⟩, h⟩

theorem sy_find_a (m : List SyPair) (n x : Nat) (h : syImg m n = some x) : ∃ q ∈ m, q.a = n ∧ q.b = x := by
  simp only [syImg, Option.map_eq_some_iff] at h
  obtain ⟨q, hq, rfl⟩ := h
  exact ⟨q, List.mem_of_find?_eq_some hq, by simpa using List.find?_some hq, rfl⟩

theorem sy_find_b (m : List SyPair) (n x : Nat) (h : syPre m n = some x) : ∃ q ∈ m, q.b = n ∧ q.a = x := by
  simp only [syPre, Option.map_eq_some_iff] at h
  obtain ⟨q, hq, rfl⟩ := h
  exact ⟨q, List.mem_of_find?_eq_some hq, by simpa using List.find?_some hq, rfl⟩

/-- A relationship that is carried has both ends mapped, and its image is a relationship of the
second domain. -/
theorem synthesizer_carried_exact (m : List SyPair) (rb : List SyRel) (r : SyRel)
    (h : syCarried m rb r = true) :
    ∃ x y, (∃ q ∈ m, q.a = r.src ∧ q.b = x) ∧ (∃ q ∈ m, q.a = r.tgt ∧ q.b = y) ∧ (⟨x, y, r.kind⟩ : SyRel) ∈ rb := by
  unfold syCarried at h
  cases hs : syImg m r.src with
  | none => simp [hs] at h
  | some x =>
    cases ht : syImg m r.tgt with
    | none => simp [hs, ht] at h
    | some y =>
      simp only [hs, ht] at h
      exact ⟨x, y, sy_find_a m _ _ hs, sy_find_a m _ _ ht, by simpa using h⟩

/-- An exact mapping covers both domains and carries structure both ways: every primitive of each
domain is mapped, every relationship of the first is carried onto one of the second, and every
relationship of the second comes from one of the first. That the pairing is one to one, which an
isomorphism also needs, is not stated here. -/
theorem synthesizer_exact_is_isomorphism (m : List SyPair) (A B : SyDom) (h : syExact m A B = true) :
    (∀ p ∈ A.prims, ∃ q ∈ m, q.a = p.name) ∧ (∀ p ∈ B.prims, ∃ q ∈ m, q.b = p.name) ∧
    (∀ r ∈ A.rels, ∃ x y, (∃ q ∈ m, q.a = r.src ∧ q.b = x) ∧ (∃ q ∈ m, q.a = r.tgt ∧ q.b = y) ∧
      (⟨x, y, r.kind⟩ : SyRel) ∈ B.rels) ∧
    (∀ r ∈ B.rels, ∃ x y, (∃ q ∈ m, q.b = r.src ∧ q.a = x) ∧ (∃ q ∈ m, q.b = r.tgt ∧ q.a = y) ∧
      (⟨x, y, r.kind⟩ : SyRel) ∈ A.rels) := by
  simp only [syExact, Bool.and_eq_true, List.isEmpty_iff, List.all_eq_true] at h
  obtain ⟨⟨⟨hga, hgb⟩, hca⟩, hcb⟩ := h
  refine ⟨fun p hp => ?_, fun p hp => ?_, fun r hr => synthesizer_carried_exact m B.rels r (hca r hr), fun r hr => ?_⟩
  · rcases synthesizer_mapped_or_gap m A.prims p hp with ⟨hg, _⟩ | ⟨_, hm⟩
    · simp [hga] at hg
    · obtain ⟨q, hq, e⟩ := List.mem_map.1 hm; exact ⟨q, hq, e⟩
  · by_cases hm : ∃ q ∈ m, q.b = p.name
    · exact hm
    · have : p.name ∈ syGapsB m B.prims :=
        (synthesizer_gap_exact_right m B.prims p.name).2 ⟨⟨p, hp, rfl⟩, fun q hq e => hm ⟨q, hq, e⟩⟩
      simp [hgb] at this
  · have hb := hcb r hr
    unfold syBack at hb
    cases hs : syPre m r.src with
    | none => simp [hs] at hb
    | some x =>
      cases ht : syPre m r.tgt with
      | none => simp [hs, ht] at hb
      | some y =>
        simp only [hs, ht] at hb
        exact ⟨x, y, sy_find_b m _ _ hs, sy_find_b m _ _ ht, by simpa using hb⟩

theorem sy_sum_le (f g : Nat → Nat) (hfg : ∀ k, f k ≤ g k) : ∀ l : List Nat, (l.map f).sum ≤ (l.map g).sum
  | [] => by simp
  | k :: ks => by
    have := sy_sum_le f g hfg ks
    have := hfg k
    simp only [List.map_cons, List.sum_cons]; omega

/-- A score is never above 1000 thousandths when the shared part is no more than the whole. -/
theorem sy_score_le (s u m M : Nat) (hs : s ≤ u) (hm : m ≤ M) : syScore s u m M ≤ 1000 := by
  have h1 : s * max M 1 ≤ max u 1 * max M 1 := Nat.mul_le_mul_right _ (by omega)
  have h2 : m * max u 1 ≤ max u 1 * max M 1 := by
    rw [Nat.mul_comm (max u 1)]; exact Nat.mul_le_mul_right _ (by omega)
  have h3 : 0 < max u 1 * max M 1 := Nat.mul_pos (by omega) (by omega)
  unfold syScore
  generalize s * max M 1 = x at *
  generalize m * max u 1 = y at *
  generalize max u 1 * max M 1 = z at *
  have : (2000 * (6 * x + 4 * y) + 10 * z) / (2 * (10 * z)) < 1001 := by
    rw [Nat.div_lt_iff_lt_mul (by omega)]; omega
  omega

/-- The similarity of two primitives is between 0 and 1000 thousandths. -/
theorem synthesizer_similarity_in_range (A B : SyDom) (pa pb : SyPrim) : sySim A B pa pb ≤ 1000 := by
  refine sy_score_le _ _ _ _ ?_ ?_
  · simp only [syShared, syUnion]
    have := List.length_filter_le pb.props.contains pa.props
    omega
  · exact sy_sum_le _ _ (fun k => by omega) _

/-- A pair gives a fusion exactly from a score of 500, a bridge between 200 and 500, both ends
out, and nothing at 200 or below. -/
theorem synthesizer_kind_by_score (da db : Nat) (p : SyPair) :
    (500 ≤ p.sim → ∃ q, syOfPair da db p = [q] ∧ q.kind = .fusion) ∧
    (200 < p.sim → p.sim < 500 → ∃ q, syOfPair da db p = [q] ∧ q.kind = .bridge) ∧
    (p.sim ≤ 200 → syOfPair da db p = []) := by
  refine ⟨fun h => ?_, fun h1 h2 => ?_, fun h => ?_⟩
  · simp [syOfPair, h]
  · simp [syOfPair, h1, show ¬ 500 ≤ p.sim by omega]
  · simp [syOfPair, show ¬ 500 ≤ p.sim by omega, show ¬ 200 < p.sim by omega]

/-- The scores of an abstraction made from a pair whose similarity is at most 1000 are between 0
and 1000 thousandths, and its novelty is at least 500. -/
theorem synthesizer_scores_in_range (da db : Nat) (p : SyPair) (hp : p.sim ≤ 1000) (q : SyAbs)
    (hq : q ∈ syOfPair da db p) :
    500 ≤ q.novelty ∧ q.novelty ≤ 1000 ∧ q.utility ≤ 1000 ∧ q.feasibility ≤ 1000 := by
  unfold syOfPair at hq
  split at hq
  · simp only [List.mem_singleton] at hq; subst hq; simp only; omega
  · split at hq
    · simp only [List.mem_singleton] at hq; subst hq; simp only; omega
    · simp at hq

theorem sy_insert_mem (x : SyAbs) : ∀ (ys : List SyAbs) (y : SyAbs), y ∈ syInsert x ys ↔ y = x ∨ y ∈ ys
  | [], y => by simp [syInsert]
  | z :: zs, y => by
    simp only [syInsert]
    split
    · simp
    · simp only [List.mem_cons, sy_insert_mem x zs y]
      constructor
      · rintro (h | h | h) <;> simp [h]
      · rintro (h | h | h) <;> simp [h]

theorem sy_fold_mem : ∀ (xs acc : List SyAbs) (y : SyAbs),
    y ∈ xs.foldl (fun acc x => syInsert x acc) acc ↔ y ∈ xs ∨ y ∈ acc
  | [], acc, y => by simp
  | x :: xs, acc, y => by
    simp only [List.foldl_cons, sy_fold_mem xs _ y, sy_insert_mem, List.mem_cons]
    constructor
    · rintro (h | h | h) <;> simp [h]
    · rintro ((h | h) | h) <;> simp [h]

theorem sy_insert_sorted (x : SyAbs) : ∀ ys : List SyAbs,
    ys.Pairwise (fun a b => a.novelty ≥ b.novelty) → (syInsert x ys).Pairwise (fun a b => a.novelty ≥ b.novelty)
  | [], _ => by simp [syInsert]
  | y :: ys, h => by
    simp only [syInsert]
    obtain ⟨hy, hys⟩ := List.pairwise_cons.mp h
    split
    · refine List.pairwise_cons.mpr ⟨fun z hz => ?_, h⟩
      rcases List.mem_cons.mp hz with rfl | hz
      · omega
      · have := hy z hz; omega
    · refine List.pairwise_cons.mpr ⟨fun z hz => ?_, sy_insert_sorted x ys hys⟩
      rcases (sy_insert_mem x ys z).mp hz with rfl | hz
      · omega
      · exact hy z hz

theorem sy_fold_sorted : ∀ (xs acc : List SyAbs), acc.Pairwise (fun a b => a.novelty ≥ b.novelty) →
    (xs.foldl (fun acc x => syInsert x acc) acc).Pairwise (fun a b => a.novelty ≥ b.novelty)
  | [], _, h => h
  | x :: xs, acc, h => sy_fold_sorted xs _ (sy_insert_sorted x acc h)

/-- The abstractions kept come most novel first. -/
theorem synthesizer_abstractions_ranked (nv cap : Nat) (cands : List SyAbs) :
    (syKeep nv cap cands).Pairwise (fun a b => a.novelty ≥ b.novelty) :=
  (sy_fold_sorted _ [] List.Pairwise.nil).sublist (List.take_sublist _ _)

/-- No more are kept than the cap. -/
theorem synthesizer_abstractions_capped (nv cap : Nat) (cands : List SyAbs) :
    (syKeep nv cap cands).length ≤ cap := by
  simp only [syKeep, List.length_take]; omega

/-- Every abstraction kept is a candidate whose novelty reaches the threshold. -/
theorem synthesizer_kept_is_novel_candidate (nv cap : Nat) (cands : List SyAbs) (x : SyAbs)
    (h : x ∈ syKeep nv cap cands) : x ∈ cands ∧ nv ≤ x.novelty := by
  have := (sy_fold_mem _ [] x).1 (List.mem_of_mem_take h)
  simpa [List.mem_filter] using this

/-- The most novel are kept: a candidate novel enough that is left out is no more novel than any
that is kept. -/
theorem synthesizer_most_novel_kept (nv cap : Nat) (cands : List SyAbs) (x : SyAbs) (hx : x ∈ cands)
    (hn : nv ≤ x.novelty) (hout : x ∉ syKeep nv cap cands) : ∀ y ∈ syKeep nv cap cands, x.novelty ≤ y.novelty := by
  intro y hy
  have hs : (sySort (cands.filter fun x => decide (nv ≤ x.novelty))).Pairwise (fun a b => a.novelty ≥ b.novelty) :=
    sy_fold_sorted _ [] List.Pairwise.nil
  have hxs : x ∈ sySort (cands.filter fun x => decide (nv ≤ x.novelty)) :=
    (sy_fold_mem _ [] x).2 (Or.inl (List.mem_filter.2 ⟨hx, by simpa using hn⟩))
  rw [← List.take_append_drop cap (sySort _)] at hs hxs
  rcases List.mem_append.1 hxs with h | h
  · exact absurd h hout
  · exact (List.pairwise_append.1 hs).2.2 y hy x h

/-- With room for all, every candidate novel enough is kept. -/
theorem synthesizer_all_kept_when_room (nv cap : Nat) (cands : List SyAbs) (x : SyAbs) (hx : x ∈ cands)
    (hn : nv ≤ x.novelty) (hroom : cands.length ≤ cap) : x ∈ syKeep nv cap cands := by
  have hxs : x ∈ sySort (cands.filter fun x => decide (nv ≤ x.novelty)) :=
    (sy_fold_mem _ [] x).2 (Or.inl (List.mem_filter.2 ⟨hx, by simpa using hn⟩))
  have hlen : ∀ (xs acc : List SyAbs), (xs.foldl (fun acc x => syInsert x acc) acc).length = xs.length + acc.length := by
    intro xs
    induction xs with
    | nil => intro acc; simp
    | cons z zs ih =>
      intro acc
      have hi : ∀ ys : List SyAbs, (syInsert z ys).length = ys.length + 1 := by
        intro ys
        induction ys with
        | nil => simp [syInsert]
        | cons w ws ihw => simp only [syInsert]; split <;> simp [ihw]
      simp only [List.foldl_cons, ih, hi, List.length_cons]; omega
  have hl : (sySort (cands.filter fun x => decide (nv ≤ x.novelty))).length ≤ cap := by
    have := List.length_filter_le (fun x : SyAbs => decide (nv ≤ x.novelty)) cands
    simp only [sySort, hlen, List.length_nil]; omega
  simp only [syKeep, List.take_of_length_le hl]; exact hxs

/-- No more snapshots are kept than the cap. -/
theorem synthesizer_snapshots_bounded {α : Type} (cap : Nat) (xs : List α) (x : α) :
    (syRetain cap xs x).length ≤ cap := by
  simp only [syRetain, List.length_drop]; omega

/-- The snapshots kept are the newest, in their order. -/
theorem synthesizer_snapshots_are_newest {α : Type} (cap : Nat) (xs : List α) (x : α) :
    ∃ old, old ++ syRetain cap xs x = xs ++ [x] :=
  ⟨_, List.take_append_drop _ _⟩

/-- With room for at least one snapshot, the new snapshot is kept, and is the last. -/
theorem synthesizer_newest_snapshot_kept {α : Type} (cap : Nat) (xs : List α) (x : α) (h : 0 < cap) :
    (syRetain cap xs x).getLast? = some x := by
  simp only [syRetain, List.getLast?_drop, List.length_append, List.length_cons, List.length_nil]
  rw [if_neg (by omega)]; simp

/-- Adding a domain whose id is there keeps every domain in its place. -/
theorem synthesizer_add_keeps_order (doms : List SyDom) (d : SyDom) (h : doms.any (·.id == d.id) = true) :
    (syAdd doms d).map (·.id) = doms.map (·.id) := by
  simp only [syAdd, h, if_true, List.map_map]
  apply List.map_congr_left
  intro x _
  by_cases hx : x.id = d.id <;> simp [hx]

theorem sy_add_new (doms : List SyDom) (d : SyDom) (h : ¬ doms.any (·.id == d.id) = true) :
    syAdd doms d = doms ++ [d] := by
  unfold syAdd; rw [if_neg h]

/-- Adding never makes two domains of one id. -/
theorem synthesizer_add_ids_unique (doms : List SyDom) (d : SyDom) (h : (doms.map (·.id)).Nodup) :
    ((syAdd doms d).map (·.id)).Nodup := by
  by_cases hd : doms.any (·.id == d.id) = true
  · rw [synthesizer_add_keeps_order doms d hd]; exact h
  · simp only [sy_add_new doms d hd, List.map_append, List.map_cons, List.map_nil]
    refine List.nodup_append.2 ⟨h, by simp, ?_⟩
    intro a ha b hb
    simp only [List.mem_singleton] at hb
    subst hb
    rintro rfl
    obtain ⟨x, hx, e⟩ := List.mem_map.1 ha
    exact hd (List.any_eq_true.2 ⟨x, hx, by simp [e]⟩)

/-- After adding a domain it is there, and it is the only one of its id: an earlier one of the same
id is gone. -/
theorem synthesizer_add_overwrites (doms : List SyDom) (d : SyDom) :
    d ∈ syAdd doms d ∧ ∀ x ∈ syAdd doms d, x.id = d.id → x = d := by
  by_cases hd : doms.any (·.id == d.id) = true
  · simp only [syAdd, hd, if_true, List.mem_map]
    obtain ⟨y, hy, e⟩ := List.any_eq_true.1 hd
    refine ⟨⟨y, hy, by simp [e]⟩, ?_⟩
    rintro x ⟨z, _, rfl⟩ hx
    by_cases hz : z.id = d.id
    · simp [hz]
    · simp [hz] at hx
  · rw [sy_add_new doms d hd]
    refine ⟨List.mem_append_right _ List.mem_cons_self, ?_⟩
    simp only [List.mem_append, List.mem_singleton]
    rintro x (hx | rfl) e
    · exact absurd (List.any_eq_true.2 ⟨x, hx, by simp [e]⟩) hd
    · rfl

/-- Adding a domain leaves every domain of another id as it was. -/
theorem synthesizer_add_keeps_others (doms : List SyDom) (d x : SyDom) (hx : x.id ≠ d.id) :
    x ∈ syAdd doms d ↔ x ∈ doms := by
  by_cases hd : doms.any (·.id == d.id) = true
  · simp only [syAdd, hd, if_true, List.mem_map]
    constructor
    · rintro ⟨z, hz, rfl⟩
      by_cases hzd : z.id = d.id
      · simp [hzd] at hx
      · simpa [hzd] using hz
    · intro h; exact ⟨x, h, by simp [hx]⟩
  · simp only [sy_add_new doms d hd, List.mem_append, List.mem_singleton]
    constructor
    · rintro (h | rfl)
      · exact h
      · exact absurd rfl hx
    · exact Or.inl

/-- Removing takes away exactly the domain of that id. -/
theorem synthesizer_remove_exact (doms : List SyDom) (id : Nat) (x : SyDom) :
    x ∈ syRemove doms id ↔ x ∈ doms ∧ x.id ≠ id := by
  simp [syRemove, List.mem_filter]

end synthesizer

-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)

/-! ## transcender: every concept sits above all it builds on, in the lowest layer that allows it;
what builds in a circle gets no layer; a concept maps to the primitive most similar to it

The transcender takes the concepts of a domain and the relationships between them. A relationship
is kept when both its ends are concepts. A concept builds on the ends of the kept builds-on
relationships that start at it. The layers are made in rounds: a round takes the concepts all of
whose builds-on are in a layer already, and the rounds stop when one takes nothing; what is left
has no layer. Each concept is then mapped to the registered primitive it shares most words with,
when that share is above nothing and at least the strictness, and the mappings come most similar
first. Concepts, words and primitives are numbers here; a similarity is a fraction, a pair of
numbers, and the strictness is the fraction `sn / sd`. -/

section transcender

/-- The relationships kept: those whose two ends are concepts. -/
def trKeep (cs : List Nat) (rels : List (Nat × Nat)) : List (Nat × Nat) :=
  rels.filter fun r => cs.contains r.1 && cs.contains r.2

/-- A list without its repeats, the first of each kept. -/
def trDedup : List Nat → List Nat
  | [] => []
  | x :: xs => x :: (trDedup xs).filter (· != x)

/-- What `c` builds on: the ends of the builds-on relationships that start at `c`, each once. -/
def trDeps (rels : List (Nat × Nat)) (c : Nat) : List Nat :=
  trDedup ((rels.filter (·.1 == c)).map (·.2))

/-- The concepts of `rest` all of whose builds-on are placed. -/
def trReady (deps : Nat → List Nat) (placed rest : List Nat) : List Nat :=
  rest.filter fun c => (deps c).all placed.contains

/-- The rounds: each takes the concepts that are ready, until a round takes nothing. -/
def trRounds (deps : Nat → List Nat) : Nat → List Nat → List Nat → List (List Nat)
  | 0, _, _ => []
  | fuel + 1, placed, rest =>
    if trReady deps placed rest = [] then []
    else trReady deps placed rest :: trRounds deps fuel (placed ++ trReady deps placed rest)
      (rest.filter fun c => !(trReady deps placed rest).contains c)

/-- The layers of the concepts `cs`, the lowest first. -/
def trLayers (deps : Nat → List Nat) (cs : List Nat) : List (List Nat) := trRounds deps cs.length [] cs

/-- Whether `c` is in a layer. -/
def trLayered (deps : Nat → List Nat) (cs : List Nat) (c : Nat) : Bool :=
  (trLayers deps cs).any (·.contains c)

/-- The concepts that have no layer. -/
def trUnlayered (deps : Nat → List Nat) (cs : List Nat) : List Nat :=
  cs.filter fun c => !trLayered deps cs c

/-- A relationship is kept exactly when it was given and both its ends are concepts. -/
theorem transcender_kept_exact (cs : List Nat) (rels : List (Nat × Nat)) (r : Nat × Nat) :
    r ∈ trKeep cs rels ↔ r ∈ rels ∧ r.1 ∈ cs ∧ r.2 ∈ cs := by
  simp [trKeep]

theorem tr_dedup_mem : ∀ (xs : List Nat) (y : Nat), y ∈ trDedup xs ↔ y ∈ xs
  | [], y => by simp [trDedup]
  | x :: xs, y => by
    simp only [trDedup, List.mem_cons, List.mem_filter, tr_dedup_mem xs y]
    by_cases h : y = x <;> simp [h]

theorem tr_dedup_nodup : ∀ xs : List Nat, (trDedup xs).Nodup
  | [] => by simp [trDedup]
  | x :: xs => by
    simp only [trDedup]
    exact List.nodup_cons.2 ⟨by simp, (tr_dedup_nodup xs).sublist List.filter_sublist⟩

/-- A concept builds on exactly the ends of the relationships that start at it. -/
theorem transcender_builds_on_exact (rels : List (Nat × Nat)) (c d : Nat) :
    d ∈ trDeps rels c ↔ (c, d) ∈ rels := by
  simp only [trDeps, tr_dedup_mem, List.mem_map, List.mem_filter]
  constructor
  · rintro ⟨⟨a, b⟩, ⟨h, ha⟩, rfl⟩
    have : a = c := by simpa using ha
    subst this
    exact h
  · intro h
    exact ⟨(c, d), ⟨h, by simp⟩, rfl⟩

/-- What a concept builds on is listed once each. -/
theorem transcender_builds_on_once (rels : List (Nat × Nat)) (c : Nat) : (trDeps rels c).Nodup :=
  tr_dedup_nodup _

/-- With the kept relationships, a concept that builds on something is a concept, and so is what
it builds on: a relationship that names an unknown concept never counts. -/
theorem transcender_builds_on_known (cs : List Nat) (rels : List (Nat × Nat)) (c d : Nat)
    (h : d ∈ trDeps (trKeep cs rels) c) : c ∈ cs ∧ d ∈ cs :=
  ((transcender_kept_exact cs rels (c, d)).1 ((transcender_builds_on_exact _ c d).1 h)).2

theorem tr_ready_mem (deps : Nat → List Nat) (placed rest : List Nat) (c : Nat) :
    c ∈ trReady deps placed rest ↔ c ∈ rest ∧ ∀ d ∈ deps c, d ∈ placed := by
  simp [trReady]

theorem tr_rounds_head (deps : Nat → List Nat) (fuel : Nat) (placed rest l : List Nat)
    (h : (trRounds deps fuel placed rest)[0]? = some l) : l = trReady deps placed rest ∧ l ≠ [] := by
  cases fuel with
  | zero => simp [trRounds] at h
  | succ fuel =>
    simp only [trRounds] at h
    by_cases he : trReady deps placed rest = []
    · rw [if_pos he] at h; simp at h
    · rw [if_neg he] at h
      simp only [List.getElem?_cons_zero, Option.some.injEq] at h
      subst h
      exact ⟨rfl, he⟩

theorem tr_rounds_lower (deps : Nat → List Nat) : ∀ (fuel : Nat) (placed rest : List Nat) (i : Nat) (l : List Nat),
    (trRounds deps fuel placed rest)[i]? = some l → ∀ c ∈ l, ∀ d ∈ deps c,
      d ∈ placed ∨ ∃ j l', j < i ∧ (trRounds deps fuel placed rest)[j]? = some l' ∧ d ∈ l'
  | 0, _, _, _, _, h => by simp [trRounds] at h
  | fuel + 1, placed, rest, i, l, h => by
    intro c hc d hd
    simp only [trRounds] at h ⊢
    by_cases he : trReady deps placed rest = []
    · rw [if_pos he] at h; simp at h
    · rw [if_neg he] at h ⊢
      cases i with
      | zero =>
        simp only [List.getElem?_cons_zero, Option.some.injEq] at h
        subst h
        exact Or.inl (((tr_ready_mem deps placed rest c).1 hc).2 d hd)
      | succ i =>
        simp only [List.getElem?_cons_succ] at h
        rcases tr_rounds_lower deps fuel _ _ i l h c hc d hd with hp | ⟨j, l', hj, hl, hdl⟩
        · rcases List.mem_append.1 hp with hp | hp
          · exact Or.inl hp
          · exact Or.inr ⟨0, _, Nat.succ_pos i, by simp, hp⟩
        · exact Or.inr ⟨j + 1, l', Nat.succ_lt_succ hj, by simpa using hl, hdl⟩

theorem tr_rounds_tight (deps : Nat → List Nat) : ∀ (fuel : Nat) (placed rest : List Nat) (i : Nat) (l : List Nat),
    (trRounds deps fuel placed rest)[i + 1]? = some l → ∀ c ∈ l,
      ∃ d ∈ deps c, ∃ l', (trRounds deps fuel placed rest)[i]? = some l' ∧ d ∈ l'
  | 0, _, _, _, _, h => by simp [trRounds] at h
  | fuel + 1, placed, rest, i, l, h => by
    intro c hc
    simp only [trRounds] at h ⊢
    by_cases he : trReady deps placed rest = []
    · rw [if_pos he] at h; simp at h
    · rw [if_neg he] at h ⊢
      simp only [List.getElem?_cons_succ] at h
      cases i with
      | zero =>
        obtain ⟨hl, _⟩ := tr_rounds_head deps fuel _ _ l h
        subst hl
        obtain ⟨hrest, hall⟩ := (tr_ready_mem deps _ _ c).1 hc
        obtain ⟨hcr, hnot⟩ := List.mem_filter.1 hrest
        have hnr : c ∉ trReady deps placed rest := by simpa using hnot
        have hsome : ∃ d ∈ deps c, d ∉ placed := by
          apply Classical.byContradiction
          intro hno
          apply hnr
          refine (tr_ready_mem deps placed rest c).2 ⟨hcr, fun d hd => ?_⟩
          apply Classical.byContradiction
          intro hdp
          exact hno ⟨d, hd, hdp⟩
        obtain ⟨d, hd, hdp⟩ := hsome
        rcases List.mem_append.1 (hall d hd) with hp | hp
        · exact absurd hp hdp
        · exact ⟨d, hd, _, by simp, hp⟩
      | succ i =>
        obtain ⟨d, hd, l', hl', hdl⟩ := tr_rounds_tight deps fuel _ _ i l h c hc
        exact ⟨d, hd, l', by simpa using hl', hdl⟩

theorem tr_rounds_nonempty (deps : Nat → List Nat) : ∀ (fuel : Nat) (placed rest : List Nat),
    ∀ l ∈ trRounds deps fuel placed rest, l ≠ []
  | 0, _, _, l, h => by simp [trRounds] at h
  | fuel + 1, placed, rest, l, h => by
    simp only [trRounds] at h
    by_cases he : trReady deps placed rest = []
    · rw [if_pos he] at h; simp at h
    · rw [if_neg he] at h
      rcases List.mem_cons.1 h with rfl | h
      · exact he
      · exact tr_rounds_nonempty deps fuel _ _ l h

theorem tr_rounds_sub (deps : Nat → List Nat) : ∀ (fuel : Nat) (placed rest : List Nat),
    ∀ l ∈ trRounds deps fuel placed rest, ∀ c ∈ l, c ∈ rest
  | 0, _, _, l, h => by simp [trRounds] at h
  | fuel + 1, placed, rest, l, h => by
    intro c hc
    simp only [trRounds] at h
    by_cases he : trReady deps placed rest = []
    · rw [if_pos he] at h; simp at h
    · rw [if_neg he] at h
      rcases List.mem_cons.1 h with rfl | h
      · exact ((tr_ready_mem deps placed rest c).1 hc).1
      · exact (List.mem_filter.1 (tr_rounds_sub deps fuel _ _ l h c hc)).1

theorem tr_rounds_nodup (deps : Nat → List Nat) : ∀ (fuel : Nat) (placed rest : List Nat),
    rest.Nodup → (trRounds deps fuel placed rest).flatten.Nodup
  | 0, _, _, _ => by simp [trRounds]
  | fuel + 1, placed, rest, hn => by
    simp only [trRounds]
    by_cases he : trReady deps placed rest = []
    · rw [if_pos he]; simp
    · rw [if_neg he, List.flatten_cons]
      refine List.nodup_append.2 ⟨hn.sublist List.filter_sublist,
        tr_rounds_nodup deps fuel _ _ (hn.sublist List.filter_sublist), ?_⟩
      intro a ha b hb hab
      subst hab
      obtain ⟨l, hl, hal⟩ := List.mem_flatten.1 hb
      have := (List.mem_filter.1 (tr_rounds_sub deps fuel _ _ l hl a hal)).2
      simp [ha] at this

theorem tr_filter_lt (p : Nat → Bool) : ∀ (xs : List Nat) (x : Nat), x ∈ xs → p x = false →
    (xs.filter p).length < xs.length
  | [], _, h, _ => by simp at h
  | y :: ys, x, h, hp => by
    rcases List.mem_cons.1 h with rfl | h
    · have := List.length_filter_le p ys
      simp only [List.filter_cons, hp, List.length_cons]
      exact Nat.lt_succ_of_le this
    · have ih := tr_filter_lt p ys x h hp
      simp only [List.filter_cons, List.length_cons]
      split
      · simp only [List.length_cons]; exact Nat.succ_lt_succ ih
      · exact Nat.lt_succ_of_lt ih

theorem tr_rounds_stuck (deps : Nat → List Nat) : ∀ (fuel : Nat) (placed rest : List Nat),
    rest.length ≤ fuel → ∀ c ∈ rest, (∀ l ∈ trRounds deps fuel placed rest, c ∉ l) →
      ∃ d ∈ deps c, d ∉ placed ∧ ∀ l ∈ trRounds deps fuel placed rest, d ∉ l
  | 0, _, rest, hlen, c, hc, _ => by
    have : rest = [] := List.length_eq_zero_iff.1 (Nat.le_zero.1 hlen)
    subst this
    simp at hc
  | fuel + 1, placed, rest, hlen, c, hc, hout => by
    simp only [trRounds] at hout ⊢
    have hnotall : c ∉ trReady deps placed rest → ∃ d ∈ deps c, d ∉ placed := by
      intro hnr
      apply Classical.byContradiction
      intro hno
      apply hnr
      refine (tr_ready_mem deps placed rest c).2 ⟨hc, fun d hd => ?_⟩
      apply Classical.byContradiction
      intro hdp
      exact hno ⟨d, hd, hdp⟩
    by_cases he : trReady deps placed rest = []
    · rw [if_pos he]
      obtain ⟨d, hd, hdp⟩ := hnotall (by simp [he])
      exact ⟨d, hd, hdp, by simp⟩
    · rw [if_neg he] at hout ⊢
      have hnr : c ∉ trReady deps placed rest := hout _ List.mem_cons_self
      have hcr : c ∈ rest.filter fun c => !(trReady deps placed rest).contains c :=
        List.mem_filter.2 ⟨hc, by simpa using hnr⟩
      obtain ⟨x, hx⟩ := List.exists_mem_of_ne_nil _ he
      have hlt := tr_filter_lt (fun c => !(trReady deps placed rest).contains c) rest x
        ((tr_ready_mem deps placed rest x).1 hx).1 (by simpa using hx)
      obtain ⟨d, hd, hdp, hdl⟩ := tr_rounds_stuck deps fuel (placed ++ trReady deps placed rest) _
        (Nat.le_of_lt_succ (Nat.lt_of_lt_of_le hlt hlen)) c hcr
        (fun l hl => hout l (List.mem_cons_of_mem _ hl))
      refine ⟨d, hd, fun h => hdp (List.mem_append_left _ h), ?_⟩
      intro l hl
      rcases List.mem_cons.1 hl with rfl | hl
      · exact fun h => hdp (List.mem_append_right _ h)
      · exact hdl l hl

theorem tr_layered_false (deps : Nat → List Nat) (cs : List Nat) (c : Nat) :
    trLayered deps cs c = false ↔ ∀ l ∈ trLayers deps cs, c ∉ l := by
  simp [trLayered]

/-- A concept that builds on nothing is in layer 0. -/
theorem transcender_layer_zero (deps : Nat → List Nat) (cs : List Nat) (c : Nat) (hc : c ∈ cs)
    (h : deps c = []) : ∃ l, (trLayers deps cs)[0]? = some l ∧ c ∈ l := by
  have hr : c ∈ trReady deps [] cs := (tr_ready_mem deps [] cs c).2 ⟨hc, by simp [h]⟩
  have he : trReady deps [] cs ≠ [] := List.ne_nil_of_mem hr
  cases hn : cs.length with
  | zero => rw [List.length_eq_zero_iff.1 hn] at hc; simp at hc
  | succ n =>
    refine ⟨trReady deps [] cs, ?_, hr⟩
    simp only [trLayers, hn, trRounds]
    rw [if_neg he]
    simp

/-- Layer 0 holds nothing else: what is in it is a concept that builds on nothing. -/
theorem transcender_layer_zero_only (deps : Nat → List Nat) (cs l : List Nat) (c : Nat)
    (h : (trLayers deps cs)[0]? = some l) (hc : c ∈ l) : c ∈ cs ∧ deps c = [] := by
  obtain ⟨hl, _⟩ := tr_rounds_head deps _ _ _ l h
  subst hl
  obtain ⟨h1, h2⟩ := (tr_ready_mem deps [] cs c).1 hc
  exact ⟨h1, List.eq_nil_iff_forall_not_mem.2 fun d hd => by simpa using h2 d hd⟩

/-- Everything a layered concept builds on is in a lower layer. -/
theorem transcender_builds_on_lower (deps : Nat → List Nat) (cs l : List Nat) (i c d : Nat)
    (h : (trLayers deps cs)[i]? = some l) (hc : c ∈ l) (hd : d ∈ deps c) :
    ∃ j l', j < i ∧ (trLayers deps cs)[j]? = some l' ∧ d ∈ l' := by
  rcases tr_rounds_lower deps _ _ _ i l h c hc d hd with hp | hx
  · simp at hp
  · exact hx

/-- No layer is skipped: a concept above layer 0 builds on something in the layer just below, so
it is in the lowest layer that is above all it builds on. -/
theorem transcender_layer_is_tight (deps : Nat → List Nat) (cs l : List Nat) (i c : Nat)
    (h : (trLayers deps cs)[i + 1]? = some l) (hc : c ∈ l) :
    ∃ d ∈ deps c, ∃ l', (trLayers deps cs)[i]? = some l' ∧ d ∈ l' :=
  tr_rounds_tight deps _ _ _ i l h c hc

/-- No layer is empty. -/
theorem transcender_no_empty_layer (deps : Nat → List Nat) (cs l : List Nat)
    (h : l ∈ trLayers deps cs) : l ≠ [] :=
  tr_rounds_nonempty deps _ _ _ l h

/-- A layer holds concepts and nothing else. -/
theorem transcender_layers_hold_concepts (deps : Nat → List Nat) (cs l : List Nat) (c : Nat)
    (h : l ∈ trLayers deps cs) (hc : c ∈ l) : c ∈ cs :=
  tr_rounds_sub deps _ _ _ l h c hc

/-- When the concepts have no repeats, no concept is in two layers, or twice in one. -/
theorem transcender_layered_once (deps : Nat → List Nat) (cs : List Nat) (h : cs.Nodup) :
    (trLayers deps cs).flatten.Nodup :=
  tr_rounds_nodup deps _ _ _ h

/-- Every concept is in a layer or among the unlayered, never both. -/
theorem transcender_layered_or_not (deps : Nat → List Nat) (cs : List Nat) (c : Nat) (hc : c ∈ cs) :
    c ∈ trUnlayered deps cs ↔ trLayered deps cs c = false := by
  simp [trUnlayered, hc]

/-- A concept with no layer builds on something with no layer: it is held back by something, never
left out for nothing. -/
theorem transcender_unlayered_is_stuck (deps : Nat → List Nat) (cs : List Nat) (c : Nat)
    (h : c ∈ trUnlayered deps cs) : ∃ d ∈ deps c, trLayered deps cs d = false := by
  obtain ⟨hc, hl⟩ := List.mem_filter.1 h
  have hl' : trLayered deps cs c = false := by simpa using hl
  obtain ⟨d, hd, _, hdl⟩ := tr_rounds_stuck deps cs.length [] cs (Nat.le_refl _) c hc
    ((tr_layered_false deps cs c).1 hl')
  exact ⟨d, hd, (tr_layered_false deps cs d).2 hdl⟩

theorem tr_descent (ls : List (List Nat)) (c : Nat)
    (h : ∀ (i : Nat) (l : List Nat), ls[i]? = some l → c ∈ l →
      ∃ (j : Nat) (l' : List Nat), j < i ∧ ls[j]? = some l' ∧ c ∈ l') :
    ∀ (i : Nat) (l : List Nat), ls[i]? = some l → c ∉ l := by
  intro i
  induction i using Nat.strongRecOn with
  | _ i ih =>
    intro l hl hc
    obtain ⟨j, l', hj, hl', hc'⟩ := h i l hl hc
    exact ih j hj l' hl' hc'

theorem tr_not_layered (deps : Nat → List Nat) (cs : List Nat) (c : Nat)
    (h : ∀ (i : Nat) (l : List Nat), (trLayers deps cs)[i]? = some l → c ∉ l) : trLayered deps cs c = false := by
  refine (tr_layered_false deps cs c).2 fun l hl hc => ?_
  obtain ⟨i, hi⟩ := List.getElem?_of_mem hl
  exact h i l hi hc

/-- A concept that builds on itself has no layer. -/
theorem transcender_self_has_no_layer (deps : Nat → List Nat) (cs : List Nat) (c : Nat)
    (h : c ∈ deps c) : trLayered deps cs c = false :=
  tr_not_layered deps cs c (tr_descent _ c fun _ l hl hc => transcender_builds_on_lower deps cs l _ c c hl hc h)

/-- Two concepts that build on each other have no layer. -/
theorem transcender_pair_has_no_layer (deps : Nat → List Nat) (cs : List Nat) (a b : Nat)
    (hab : b ∈ deps a) (hba : a ∈ deps b) : trLayered deps cs a = false := by
  refine tr_not_layered deps cs a (tr_descent _ a fun i l hl hc => ?_)
  obtain ⟨j, l', hj, hl', hb⟩ := transcender_builds_on_lower deps cs l i a b hl hc hab
  obtain ⟨k, l'', hk, hl'', ha⟩ := transcender_builds_on_lower deps cs l' j b a hl' hb hba
  exact ⟨k, l'', Nat.lt_trans hk hj, hl'', ha⟩

/-- A concept that builds on a concept with no layer has no layer. -/
theorem transcender_above_unlayered_has_no_layer (deps : Nat → List Nat) (cs : List Nat) (c d : Nat)
    (hd : d ∈ deps c) (h : trLayered deps cs d = false) : trLayered deps cs c = false := by
  refine tr_not_layered deps cs c fun i l hl hc => ?_
  obtain ⟨j, l', _, hl', hdl⟩ := transcender_builds_on_lower deps cs l i c d hl hc hd
  exact (tr_layered_false deps cs d).1 h l' (List.mem_of_getElem? hl') hdl

/-- When nothing builds in a circle (the concepts can be ranked so that each builds only on
concepts of a lower rank), every concept gets a layer. -/
theorem transcender_ranked_all_layered (deps : Nat → List Nat) (cs : List Nat) (rank : Nat → Nat)
    (h : ∀ c ∈ cs, ∀ d ∈ deps c, d ∈ cs ∧ rank d < rank c) : trUnlayered deps cs = [] := by
  have key : ∀ n, ∀ c ∈ cs, rank c < n → trLayered deps cs c = true := by
    intro n
    induction n with
    | zero => intro c _ hr; exact absurd hr (Nat.not_lt_zero _)
    | succ n ih =>
      intro c hc hr
      cases hl : trLayered deps cs c with
      | true => rfl
      | false =>
        obtain ⟨d, hd, hdl⟩ := transcender_unlayered_is_stuck deps cs c
          ((transcender_layered_or_not deps cs c hc).2 hl)
        have := ih d (h c hc d hd).1 (Nat.lt_of_lt_of_le (h c hc d hd).2 (Nat.le_of_lt_succ hr))
        rw [this] at hdl
        cases hdl
  apply List.eq_nil_iff_forall_not_mem.2
  intro c hc
  obtain ⟨hcs, hl⟩ := List.mem_filter.1 hc
  rw [key (rank c + 1) c hcs (Nat.lt_succ_self _)] at hl
  cases hl

/-- A registered primitive: its name, its level and its words (those of its name and tags). -/
structure TrPrim where
  name : Nat
  level : Nat
  toks : List Nat

/-- The similarity of two lists of words, as a fraction: the words they share over the words they
have together; 0 over 1 when there is no word at all. -/
def trSim (c p : List Nat) : Nat × Nat :=
  if (trDedup c).length + ((trDedup p).filter fun w => !c.contains w).length = 0 then (0, 1)
  else (((trDedup c).filter p.contains).length,
    (trDedup c).length + ((trDedup p).filter fun w => !c.contains w).length)

/-- Whether the fraction `x` is more than the fraction `y`. -/
def trMore (x y : Nat × Nat) : Bool := decide (y.1 * x.2 < x.1 * y.2)

/-- The primitive most similar to the words `c`, the first registered among equals. -/
def trBest (c : List Nat) : List TrPrim → Option TrPrim
  | [] => none
  | p :: ps =>
    match trBest c ps with
    | none => some p
    | some q => if trMore (trSim c q.toks) (trSim c p.toks) then some q else some p

/-- Whether a similarity is enough: above nothing and at least the strictness `sn / sd`. -/
def trBar (sn sd : Nat) (x : Nat × Nat) : Bool := decide (0 < x.1) && decide (sn * x.2 ≤ x.1 * sd)

/-- A mapping: the concept, its words and the primitive it maps to. -/
structure TrMap where
  concept : Nat
  toks : List Nat
  prim : TrPrim

/-- The similarity of a mapping. -/
def trMapSim (m : TrMap) : Nat × Nat := trSim m.toks m.prim.toks

/-- The mapping of one concept, when its best primitive is similar enough. -/
def trOne (sn sd : Nat) (prims : List TrPrim) (c : Nat × List Nat) : Option TrMap :=
  match trBest c.2 prims with
  | none => none
  | some p => if trBar sn sd (trSim c.2 p.toks) then some ⟨c.1, c.2, p⟩ else none

/-- Insert keeping the similarities going down, after those of the same similarity. -/
def trInsert (m : TrMap) : List TrMap → List TrMap
  | [] => [m]
  | y :: ys => if trMore (trMapSim m) (trMapSim y) then m :: y :: ys else y :: trInsert m ys

/-- The mappings of the concepts `cs` (each an id and its words), most similar first, equals in
the order of the concepts. -/
def trMappings (sn sd : Nat) (prims : List TrPrim) (cs : List (Nat × List Nat)) : List TrMap :=
  (cs.filterMap (trOne sn sd prims)).foldl (fun acc m => trInsert m acc) []

/-- The concepts no mapping was found for. -/
def trUnmapped (sn sd : Nat) (prims : List TrPrim) (cs : List (Nat × List Nat)) : List Nat :=
  (cs.map (·.1)).filter fun c => !(trMappings sn sd prims cs).any (·.concept == c)

/-- A similarity is a fraction from 0 to 1. -/
theorem transcender_similarity_bounded (c p : List Nat) :
    (trSim c p).1 ≤ (trSim c p).2 ∧ 0 < (trSim c p).2 := by
  have h := List.length_filter_le p.contains (trDedup c)
  unfold trSim
  split <;> dsimp only <;> omega

/-- Two lists with no word in common have similarity 0. -/
theorem transcender_nothing_shared (c p : List Nat) (h : ∀ w ∈ c, w ∉ p) : (trSim c p).1 = 0 := by
  have : (trDedup c).filter p.contains = [] := by
    simp only [List.filter_eq_nil_iff]
    intro w hw
    simpa using h w ((tr_dedup_mem c w).1 hw)
  unfold trSim
  split <;> simp [this]

theorem tr_frac_trans (a b c d e f : Nat) (hd : 0 < d) (h1 : a * d ≤ c * b) (h2 : c * f ≤ e * d) :
    a * f ≤ e * b := by
  refine Nat.le_of_mul_le_mul_right ?_ hd
  calc a * f * d = a * d * f := by ac_rfl
    _ ≤ c * b * f := Nat.mul_le_mul_right f h1
    _ = c * f * b := by ac_rfl
    _ ≤ e * d * b := Nat.mul_le_mul_right b h2
    _ = e * b * d := by ac_rfl

theorem tr_more_false (x y : Nat × Nat) : trMore x y = false ↔ x.1 * y.2 ≤ y.1 * x.2 := by
  simp [trMore, Nat.not_lt]

theorem tr_le_trans (x y z : Nat × Nat) (hy : 0 < y.2) (h1 : trMore x y = false)
    (h2 : trMore y z = false) : trMore x z = false :=
  (tr_more_false x z).2 (tr_frac_trans x.1 x.2 y.1 y.2 z.1 z.2 hy ((tr_more_false x y).1 h1)
    ((tr_more_false y z).1 h2))

theorem tr_more_asymm (x y : Nat × Nat) (h : trMore x y = true) : trMore y x = false := by
  have h' : y.1 * x.2 < x.1 * y.2 := by simpa [trMore] using h
  exact (tr_more_false y x).2 (Nat.le_of_lt h')

theorem tr_bar_mono (sn sd : Nat) (x y : Nat × Nat) (hx : 0 < x.2) (hy : 0 < y.2)
    (hxy : trMore x y = false) (hb : trBar sn sd x = true) : trBar sn sd y = true := by
  have hle := (tr_more_false x y).1 hxy
  simp only [trBar, Bool.and_eq_true, decide_eq_true_eq] at hb ⊢
  refine ⟨?_, tr_frac_trans sn sd x.1 x.2 y.1 y.2 hx hb.2 hle⟩
  rcases Nat.eq_zero_or_pos y.1 with h0 | h0
  · rw [h0, Nat.zero_mul] at hle
    exact absurd (Nat.mul_pos hb.1 hy) (Nat.not_lt.2 hle)
  · exact h0

theorem tr_best_spec (c : List Nat) : ∀ (ps : List TrPrim) (p : TrPrim), trBest c ps = some p →
    p ∈ ps ∧ ∀ q ∈ ps, trMore (trSim c q.toks) (trSim c p.toks) = false
  | [], p, h => by simp [trBest] at h
  | p0 :: ps, p, h => by
    simp only [trBest] at h
    cases hb : trBest c ps with
    | none =>
      rw [hb] at h
      simp only [Option.some.injEq] at h
      subst h
      have : ps = [] := by
        cases ps with
        | nil => rfl
        | cons a as =>
          simp only [trBest] at hb
          cases h2 : trBest c as <;> rw [h2] at hb
          · simp at hb
          · simp only at hb; split at hb <;> simp at hb
      subst this
      refine ⟨List.mem_cons_self, fun q hq => ?_⟩
      rw [List.mem_singleton.1 hq]
      exact (tr_more_false _ _).2 (Nat.le_refl _)
    | some q0 =>
      rw [hb] at h
      obtain ⟨hq0, hmax⟩ := tr_best_spec c ps q0 hb
      simp only at h
      by_cases hm : trMore (trSim c q0.toks) (trSim c p0.toks) = true
      · rw [if_pos hm] at h
        simp only [Option.some.injEq] at h
        subst h
        refine ⟨List.mem_cons_of_mem _ hq0, fun q hq => ?_⟩
        rcases List.mem_cons.1 hq with rfl | hq
        · exact tr_more_asymm _ _ hm
        · exact hmax q hq
      · rw [if_neg hm] at h
        simp only [Option.some.injEq] at h
        subst h
        have hm' : trMore (trSim c q0.toks) (trSim c p0.toks) = false := by simpa using hm
        refine ⟨List.mem_cons_self, fun q hq => ?_⟩
        rcases List.mem_cons.1 hq with rfl | hq
        · exact (tr_more_false _ _).2 (Nat.le_refl _)
        · exact tr_le_trans _ _ _ (transcender_similarity_bounded c q0.toks).2 (hmax q hq) hm'

theorem tr_best_none (c : List Nat) (ps : List TrPrim) (h : trBest c ps = none) : ps = [] := by
  cases ps with
  | nil => rfl
  | cons a as =>
    simp only [trBest] at h
    cases h2 : trBest c as <;> rw [h2] at h
    · simp at h
    · simp only at h; split at h <;> simp at h

theorem tr_one_some (sn sd : Nat) (prims : List TrPrim) (c : Nat × List Nat) (m : TrMap)
    (h : trOne sn sd prims c = some m) :
    m.concept = c.1 ∧ m.toks = c.2 ∧ trBest c.2 prims = some m.prim ∧ trBar sn sd (trMapSim m) = true := by
  simp only [trOne] at h
  cases hb : trBest c.2 prims with
  | none => rw [hb] at h; simp at h
  | some p =>
    rw [hb] at h
    simp only at h
    by_cases hbar : trBar sn sd (trSim c.2 p.toks) = true
    · rw [if_pos hbar] at h
      simp only [Option.some.injEq] at h
      subst h
      exact ⟨rfl, rfl, rfl, hbar⟩
    · rw [if_neg hbar] at h; simp at h

theorem tr_insert_perm (m : TrMap) : ∀ ys : List TrMap, (trInsert m ys).Perm (m :: ys)
  | [] => by simp [trInsert]
  | y :: ys => by
    simp only [trInsert]
    split
    · exact List.Perm.refl _
    · exact ((tr_insert_perm m ys).cons y).trans (List.Perm.swap m y ys)

theorem tr_fold_perm : ∀ (xs acc : List TrMap),
    (xs.foldl (fun acc m => trInsert m acc) acc).Perm (xs ++ acc)
  | [], acc => by simp
  | x :: xs, acc => by
    simp only [List.foldl_cons, List.cons_append]
    exact (tr_fold_perm xs (trInsert x acc)).trans
      (((tr_insert_perm x acc).append_left xs).trans List.perm_middle)

theorem tr_mappings_mem (sn sd : Nat) (prims : List TrPrim) (cs : List (Nat × List Nat)) (m : TrMap) :
    m ∈ trMappings sn sd prims cs ↔ ∃ c ∈ cs, trOne sn sd prims c = some m := by
  simp only [trMappings]
  rw [(tr_fold_perm _ []).mem_iff]
  simp

theorem tr_insert_sorted (m : TrMap) : ∀ ys : List TrMap,
    ys.Pairwise (fun a b => trMore (trMapSim b) (trMapSim a) = false) →
    (trInsert m ys).Pairwise (fun a b => trMore (trMapSim b) (trMapSim a) = false)
  | [], _ => by simp [trInsert]
  | y :: ys, h => by
    simp only [trInsert]
    obtain ⟨hy, hys⟩ := List.pairwise_cons.mp h
    by_cases hm : trMore (trMapSim m) (trMapSim y) = true
    · rw [if_pos hm]
      refine List.pairwise_cons.mpr ⟨fun z hz => ?_, h⟩
      rcases List.mem_cons.mp hz with rfl | hz
      · exact tr_more_asymm _ _ hm
      · exact tr_le_trans _ _ _ (transcender_similarity_bounded _ _).2 (hy z hz) (tr_more_asymm _ _ hm)
    · rw [if_neg hm]
      refine List.pairwise_cons.mpr ⟨fun z hz => ?_, tr_insert_sorted m ys hys⟩
      rcases List.mem_cons.mp ((tr_insert_perm m ys).mem_iff.1 hz) with rfl | hz
      · simpa using hm
      · exact hy z hz

theorem tr_fold_sorted : ∀ (xs acc : List TrMap),
    acc.Pairwise (fun a b => trMore (trMapSim b) (trMapSim a) = false) →
    (xs.foldl (fun acc m => trInsert m acc) acc).Pairwise (fun a b => trMore (trMapSim b) (trMapSim a) = false)
  | [], _, h => by simpa using h
  | x :: xs, acc, h => by
    simp only [List.foldl_cons]
    exact tr_fold_sorted xs _ (tr_insert_sorted x acc h)

/-- A mapping is for a concept that was given, to a registered primitive, with a similarity that is
enough; and no registered primitive is more similar to the concept. -/
theorem transcender_mapping_is_best (sn sd : Nat) (prims : List TrPrim) (cs : List (Nat × List Nat))
    (m : TrMap) (h : m ∈ trMappings sn sd prims cs) :
    (m.concept, m.toks) ∈ cs ∧ m.prim ∈ prims ∧ trBar sn sd (trMapSim m) = true ∧
      ∀ q ∈ prims, trMore (trSim m.toks q.toks) (trMapSim m) = false := by
  obtain ⟨c, hc, hone⟩ := (tr_mappings_mem sn sd prims cs m).1 h
  obtain ⟨h1, h2, h3, h4⟩ := tr_one_some sn sd prims c m hone
  rw [← h2] at h3
  obtain ⟨hp, hmax⟩ := tr_best_spec m.toks prims m.prim h3
  refine ⟨?_, hp, h4, hmax⟩
  rw [h1, h2]
  exact hc

/-- A concept is mapped exactly when some registered primitive is similar enough to it. -/
theorem transcender_mapped_exact (sn sd : Nat) (prims : List TrPrim) (cs : List (Nat × List Nat))
    (c : Nat × List Nat) (hc : c ∈ cs) :
    (∃ m ∈ trMappings sn sd prims cs, m.concept = c.1 ∧ m.toks = c.2) ↔
      ∃ p ∈ prims, trBar sn sd (trSim c.2 p.toks) = true := by
  constructor
  · rintro ⟨m, hm, _, h2⟩
    obtain ⟨_, hp, hbar, _⟩ := transcender_mapping_is_best sn sd prims cs m hm
    refine ⟨m.prim, hp, ?_⟩
    rw [← h2]
    exact hbar
  · rintro ⟨p, hp, hbar⟩
    cases hb : trBest c.2 prims with
    | none => rw [tr_best_none c.2 prims hb] at hp; simp at hp
    | some q =>
      obtain ⟨_, hmax⟩ := tr_best_spec c.2 prims q hb
      have hq : trBar sn sd (trSim c.2 q.toks) = true :=
        tr_bar_mono sn sd _ _ (transcender_similarity_bounded _ _).2 (transcender_similarity_bounded _ _).2
          (hmax p hp) hbar
      refine ⟨⟨c.1, c.2, q⟩, (tr_mappings_mem sn sd prims cs _).2 ⟨c, hc, ?_⟩, rfl, rfl⟩
      simp only [trOne, hb]
      rw [if_pos hq]

/-- With no primitive registered, nothing is mapped. -/
theorem transcender_no_primitive_no_mapping (sn sd : Nat) (cs : List (Nat × List Nat)) :
    trMappings sn sd [] cs = [] := by
  have : cs.filterMap (trOne sn sd []) = [] := by
    simp only [List.filterMap_eq_nil_iff]
    intro c _
    simp [trOne, trBest]
  simp [trMappings, this]

/-- The mappings come most similar first. -/
theorem transcender_mappings_ranked (sn sd : Nat) (prims : List TrPrim) (cs : List (Nat × List Nat)) :
    (trMappings sn sd prims cs).Pairwise (fun a b => trMore (trMapSim b) (trMapSim a) = false) :=
  tr_fold_sorted _ [] List.Pairwise.nil

theorem tr_found_sub (sn sd : Nat) (prims : List TrPrim) : ∀ cs : List (Nat × List Nat),
    ((cs.filterMap (trOne sn sd prims)).map (·.concept)).Sublist (cs.map (·.1))
  | [] => by simp
  | c :: cs => by
    have ih := tr_found_sub sn sd prims cs
    cases h : trOne sn sd prims c with
    | none =>
      simp only [List.filterMap_cons, h, List.map_cons]
      exact ih.cons _
    | some m =>
      simp only [List.filterMap_cons, h, List.map_cons]
      rw [(tr_one_some sn sd prims c m h).1]
      exact ih.cons_cons _

/-- When the concept ids are distinct, no concept gets two mappings. -/
theorem transcender_one_mapping_per_concept (sn sd : Nat) (prims : List TrPrim)
    (cs : List (Nat × List Nat)) (h : (cs.map (·.1)).Nodup) :
    ((trMappings sn sd prims cs).map (·.concept)).Nodup := by
  have hp := (tr_fold_perm (cs.filterMap (trOne sn sd prims)) []).map (·.concept)
  simp only [List.append_nil] at hp
  exact hp.nodup_iff.2 (h.sublist (tr_found_sub sn sd prims cs))

/-- The unmapped are exactly the concepts no mapping is for. -/
theorem transcender_unmapped_exact (sn sd : Nat) (prims : List TrPrim) (cs : List (Nat × List Nat))
    (c : Nat) : c ∈ trUnmapped sn sd prims cs ↔
      c ∈ cs.map (·.1) ∧ ∀ m ∈ trMappings sn sd prims cs, m.concept ≠ c := by
  simp [trUnmapped]

end transcender

end Uncode.L9
