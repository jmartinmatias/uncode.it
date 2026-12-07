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

/-- With a depth of 1 or more, every primitive that depends on the target is affected. -/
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

/-- A proposal's impact is the impact of one of its changes. -/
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

/-! ## synthesizer: to be written -/

section synthesizer

end synthesizer

-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)
-- (kept apart from the next section so that work on the two does not collide)

/-! ## transcender: to be written -/

section transcender

end transcender

end Uncode.L9
