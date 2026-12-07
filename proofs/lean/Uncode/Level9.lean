import Uncode.Level8

/-!
# Level 9: philosopher, synthesizer, transcender

Small models of the level 9 bricks and the rules proved on them. The code in each language is
tested against these rules and compared with these definitions; it is not proved.
-/

namespace Uncode.L9

/-! ## philosopher: to be written -/

section philosopher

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

/-- No concept is in two layers, or twice in one. -/
theorem transcender_layered_once (deps : Nat → List Nat) (cs : List Nat) (h : cs.Nodup) :
    (trLayers deps cs).flatten.Nodup :=
  tr_rounds_nodup deps _ _ _ h

/-- Every concept is in a layer or among the unlayered, never both. -/
theorem transcender_layered_or_not (deps : Nat → List Nat) (cs : List Nat) (c : Nat) (hc : c ∈ cs) :
    c ∈ trUnlayered deps cs ↔ trLayered deps cs c = false := by
  simp [trUnlayered, hc]

/-- A concept with no layer builds on a concept with no layer: it is held back by something, never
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

/-- No concept gets two mappings. -/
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
