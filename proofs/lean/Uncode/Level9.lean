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

/-- An exact mapping is an isomorphism: every primitive of each domain is mapped, every
relationship of the first is carried onto one of the second, and every relationship of the second
comes from one of the first. -/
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

/-- The scores of an abstraction made from a pair are between 0 and 1000 thousandths, and its
novelty is at least 500. -/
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

/-- The new snapshot is kept, and is the last. -/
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

/-! ## transcender: to be written -/

section transcender

end transcender

end Uncode.L9
