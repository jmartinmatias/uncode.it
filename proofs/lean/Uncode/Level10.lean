import Uncode.Level9

/-!
# Level 10: mirror, empathy, narrative

Small models of the level 10 bricks and the rules proved on them. The code in each language is
tested against these rules and compared with these definitions; it is not proved.
-/

namespace Uncode.L10

/-! ## mirror: the decisions traced, the biases and blind spots they show, and the journal

The model: outcomes, alternatives, step descriptions and pieces of evidence are numbers, a
confidence is in hundredths, a decision carries the number it was traced under, and the key of an
outcome (in the code its first three words) is any function `key`. -/

section mirror

/-- A step of a chain of reasoning: what it says, the evidence it relies on, its confidence in hundredths. -/
structure MiStep where
  desc : Nat
  evidence : List Nat
  conf : Nat

/-- A traced decision: its number, what was decided, what else could have been, and the chain. -/
structure MiDec where
  id : Nat
  outcome : Nat
  alts : List Nat
  chain : List MiStep

/-- The kinds of bias, in the order they come among biases of the same frequency. -/
inductive MiKind where
  | confirmation | recency | anchoring
  deriving DecidableEq

/-- A bias: its kind, what the decisions share (0 for recency), and the decisions that show it. -/
structure MiBias where
  kind : MiKind
  key : Nat
  ids : List Nat
  deriving DecidableEq

/-- The kinds of blind spot. -/
inductive MiSpotKind where
  | assumed | unexplored | neglected
  deriving DecidableEq

/-- A blind spot: its kind and the text it is about. -/
structure MiSpot where
  kind : MiSpotKind
  text : Nat
  deriving DecidableEq

/-- How severe a kind of blind spot is: high 3, medium 2, low 1. -/
def miSeverity : MiSpotKind → Nat
  | .assumed => 3
  | .unexplored => 2
  | .neglected => 1

/-- Tracing a decision: it comes after the others, under the next number. -/
def miTrace (ds : List MiDec) (outcome : Nat) (alts : List Nat) (chain : List MiStep) : List MiDec :=
  ds ++ [⟨ds.length + 1, outcome, alts, chain⟩]

/-- Each value once, in the order first seen. -/
def miDedup : List Nat → List Nat
  | [] => []
  | x :: xs => x :: (miDedup xs).filter (· != x)

/-- The numbers of the decisions whose value under `f` is `k`, oldest first. -/
def miIds (f : MiDec → Option Nat) (ds : List MiDec) (k : Nat) : List Nat :=
  (ds.filter fun d => f d == some k).map (·.id)

/-- A bias of the kind for every value under `f` that at least `th` decisions have, in the order first seen. -/
def miGroups (kind : MiKind) (f : MiDec → Option Nat) (th : Nat) (ds : List MiDec) : List MiBias :=
  ((miDedup (ds.filterMap f)).filter fun k => decide (th ≤ (miIds f ds k).length)).map
    fun k => ⟨kind, k, miIds f ds k⟩

/-- What a confirmation bias groups by: the key of the outcome. -/
def miOutcome (key : Nat → Nat) (d : MiDec) : Option Nat := some (key d.outcome)

/-- What an anchoring bias groups by: the first step of the chain. -/
def miAnchor (d : MiDec) : Option Nat := d.chain.head?.map (·.desc)

/-- The evidence a decision relies on. -/
def miEvidence (d : MiDec) : List Nat := d.chain.flatMap (·.evidence)

/-- The evidence at least two of three decisions rely on, each once, in the order first seen. -/
def miShared (a b c : MiDec) : List Nat :=
  miDedup ((miEvidence a ++ miEvidence b ++ miEvidence c).filter fun e =>
    ((miEvidence a).contains e && (miEvidence b).contains e) ||
    ((miEvidence a).contains e && (miEvidence c).contains e) ||
    ((miEvidence b).contains e && (miEvidence c).contains e))

/-- The recency bias: the last three decisions, when they share evidence. -/
def miRecency (ds : List MiDec) : List MiBias :=
  match ds.drop (ds.length - 3) with
  | [a, b, c] => if (miShared a b c).isEmpty then [] else [⟨.recency, 0, [a.id, b.id, c.id]⟩]
  | _ => []

/-- Insert keeping the frequencies going down, after those of the same frequency. -/
def miInsert (x : MiBias) : List MiBias → List MiBias
  | [] => [x]
  | y :: ys => if x.ids.length > y.ids.length then x :: y :: ys else y :: miInsert x ys

/-- Most frequent first, those of the same frequency in the order given. -/
def miRank (bs : List MiBias) : List MiBias := bs.foldl (fun acc x => miInsert x acc) []

/-- The biases before they are ranked: confirmation, recency, anchoring. -/
def miFound (th : Nat) (key : Nat → Nat) (ds : List MiDec) : List MiBias :=
  miGroups .confirmation (miOutcome key) th ds ++ miRecency ds ++ miGroups .anchoring miAnchor th ds

/-- The biases the decisions show, none with fewer than `th` decisions. -/
def miBiases (th : Nat) (key : Nat → Nat) (ds : List MiDec) : List MiBias :=
  if ds.length < th then [] else miRank (miFound th key ds)

/-- The descriptions of the steps of some decisions. -/
def miTopics (ds : List MiDec) : List Nat := ds.flatMap fun d => d.chain.map (·.desc)

/-- The untested assumptions: steps with a confidence below 0.3 and no evidence. -/
def miAssumed (ds : List MiDec) : List Nat :=
  miDedup (ds.flatMap fun d => (d.chain.filter fun s => decide (s.conf < 30) && s.evidence.isEmpty).map (·.desc))

/-- The alternatives that are the outcome of no decision. -/
def miUnexplored (ds : List MiDec) : List Nat :=
  miDedup ((ds.flatMap (·.alts)).filter fun a => !ds.any (·.outcome == a))

/-- With four decisions or more: the topics of the first half that the second half does not have. -/
def miNeglected (ds : List MiDec) : List Nat :=
  if ds.length < 4 then []
  else miDedup ((miTopics (ds.take (ds.length / 2))).filter fun t => !(miTopics (ds.drop (ds.length / 2))).contains t)

/-- The blind spots, most severe first. -/
def miSpots (ds : List MiDec) : List MiSpot :=
  (miAssumed ds).map (⟨.assumed, ·⟩) ++ (miUnexplored ds).map (⟨.unexplored, ·⟩) ++
    (miNeglected ds).map (⟨.neglected, ·⟩)

/-- The number of the last decision that has a step of description `t`. -/
def miLastSeen (ds : List MiDec) (t : Nat) : Option Nat :=
  ds.foldl (fun acc d => if d.chain.any (·.desc == t) then some d.id else acc) none

/-- What is told of: what was found and never found before, `ident` saying what makes two the same. -/
def miFresh {α β : Type} [BEq β] (ident : α → β) (seen : List β) (found : List α) : List α :=
  found.filter fun x => !seen.contains (ident x)

/-- What makes two biases the same: the kind and what the decisions share. -/
def miBiasId (b : MiBias) : MiKind × Nat := (b.kind, b.key)

/-- Writing a journal entry: it comes last, and only the last `cap` entries are kept. -/
def miWrite {α : Type} (cap : Nat) (j : List α) (e : α) : List α := (j ++ [e]).drop (j.length + 1 - cap)

/-! ### helpers -/

theorem mi_dedup_mem : ∀ (xs : List Nat) (x : Nat), x ∈ miDedup xs ↔ x ∈ xs
  | [], x => by simp [miDedup]
  | y :: ys, x => by
    simp only [miDedup, List.mem_cons, List.mem_filter, mi_dedup_mem ys x, bne_iff_ne, ne_eq]
    by_cases h : x = y <;> simp [h]

theorem mi_dedup_nodup : ∀ xs : List Nat, (miDedup xs).Nodup
  | [] => by simp [miDedup]
  | y :: ys => by
    simp only [miDedup, List.nodup_cons, List.mem_filter, bne_self_eq_false, Bool.false_eq_true,
      and_false, not_false_eq_true, true_and]
    exact (mi_dedup_nodup ys).sublist List.filter_sublist

theorem mi_insert_mem (x : MiBias) : ∀ (ys : List MiBias) (y : MiBias), y ∈ miInsert x ys ↔ y = x ∨ y ∈ ys
  | [], y => by simp [miInsert]
  | z :: zs, y => by
    simp only [miInsert]
    split
    · simp
    · simp only [List.mem_cons, mi_insert_mem x zs y]
      constructor
      · rintro (h | h | h) <;> simp [h]
      · rintro (h | h | h) <;> simp [h]

theorem mi_fold_mem : ∀ (xs acc : List MiBias) (y : MiBias),
    y ∈ xs.foldl (fun acc x => miInsert x acc) acc ↔ y ∈ xs ∨ y ∈ acc
  | [], acc, y => by simp
  | x :: xs, acc, y => by
    simp only [List.foldl_cons, mi_fold_mem xs _ y, mi_insert_mem, List.mem_cons]
    constructor
    · rintro (h | h | h) <;> simp [h]
    · rintro ((h | h) | h) <;> simp [h]

theorem mi_rank_mem (bs : List MiBias) (y : MiBias) : y ∈ miRank bs ↔ y ∈ bs := by
  simp [miRank, mi_fold_mem]

theorem mi_insert_sorted (x : MiBias) : ∀ ys : List MiBias,
    ys.Pairwise (fun a b => a.ids.length ≥ b.ids.length) →
    (miInsert x ys).Pairwise (fun a b => a.ids.length ≥ b.ids.length)
  | [], _ => by simp [miInsert]
  | z :: zs, h => by
    simp only [miInsert]
    have hz := List.pairwise_cons.mp h
    split
    · next hgt =>
      refine List.pairwise_cons.mpr ⟨?_, h⟩
      intro b hb
      rcases List.mem_cons.mp hb with rfl | hb
      · omega
      · have := hz.1 b hb
        omega
    · next hle =>
      refine List.pairwise_cons.mpr ⟨?_, mi_insert_sorted x zs hz.2⟩
      intro b hb
      rcases (mi_insert_mem x zs b).mp hb with rfl | hb
      · omega
      · exact hz.1 b hb

theorem mi_fold_sorted : ∀ (xs acc : List MiBias),
    acc.Pairwise (fun a b => a.ids.length ≥ b.ids.length) →
    (xs.foldl (fun acc x => miInsert x acc) acc).Pairwise (fun a b => a.ids.length ≥ b.ids.length)
  | [], _, h => h
  | x :: xs, acc, h => mi_fold_sorted xs _ (mi_insert_sorted x acc h)

theorem mi_insert_perm (x : MiBias) : ∀ ys : List MiBias, (miInsert x ys).Perm (x :: ys)
  | [] => by simp [miInsert]
  | z :: zs => by
    simp only [miInsert]
    split
    · exact List.Perm.refl _
    · exact ((mi_insert_perm x zs).cons z).trans (List.Perm.swap x z zs)

theorem mi_fold_perm : ∀ (xs acc : List MiBias),
    (xs.foldl (fun acc x => miInsert x acc) acc).Perm (xs ++ acc)
  | [], acc => by simp
  | x :: xs, acc => by
    simp only [List.foldl_cons]
    refine (mi_fold_perm xs _).trans ?_
    refine ((mi_insert_perm x acc).append_left xs).trans ?_
    exact List.perm_middle

theorem mi_rank_perm (bs : List MiBias) : (miRank bs).Perm bs := by
  simpa [miRank] using mi_fold_perm bs []

theorem mi_ids_length (f : MiDec → Option Nat) (ds : List MiDec) (k : Nat) :
    (miIds f ds k).length ≤ ds.length := by
  simp only [miIds, List.length_map]
  exact List.length_filter_le _ _

/-- What a group holds: a bias of the kind whose decisions are all those of its value, `th` or more. -/
theorem mi_groups_mem (kind : MiKind) (f : MiDec → Option Nat) (th : Nat) (hth : 0 < th) (ds : List MiDec)
    (b : MiBias) :
    b ∈ miGroups kind f th ds ↔ b.kind = kind ∧ b.ids = miIds f ds b.key ∧ th ≤ b.ids.length := by
  simp only [miGroups, List.mem_map, List.mem_filter, mi_dedup_mem, List.mem_filterMap, decide_eq_true_eq]
  constructor
  · rintro ⟨k, ⟨_, hk⟩, rfl⟩
    exact ⟨rfl, rfl, hk⟩
  · rintro ⟨h1, h2, h3⟩
    refine ⟨b.key, ⟨?_, h2 ▸ h3⟩, ?_⟩
    · have hpos : 0 < (miIds f ds b.key).length := by rw [← h2]; omega
      simp only [miIds, List.length_map] at hpos
      obtain ⟨d, hd⟩ := List.exists_mem_of_length_pos hpos
      simp only [List.mem_filter, beq_iff_eq] at hd
      exact ⟨d, hd.1, hd.2⟩
    · cases b
      simp_all

theorem mi_recency_mem (ds : List MiDec) (x : MiBias) :
    x ∈ miRecency ds ↔
      ∃ pre a b c, ds = pre ++ [a, b, c] ∧ miShared a b c ≠ [] ∧ x = ⟨.recency, 0, [a.id, b.id, c.id]⟩ := by
  unfold miRecency
  constructor
  · intro h
    split at h
    · next a b c heq =>
      split at h
      · simp at h
      · next hne =>
        refine ⟨ds.take (ds.length - 3), a, b, c, ?_, ?_, by simpa using h⟩
        · rw [← heq, List.take_append_drop]
        · simpa using hne
    · simp at h
  · rintro ⟨pre, a, b, c, rfl, hne, rfl⟩
    have : (pre ++ [a, b, c]).drop ((pre ++ [a, b, c]).length - 3) = [a, b, c] :=
      List.drop_left' (by simp)
    rw [this]
    simp [hne]

/-! ### the rules -/

/-- Tracing changes no decision already traced: they are the first part of what is there after. -/
theorem mirror_trace_keeps (ds : List MiDec) (o : Nat) (alts : List Nat) (chain : List MiStep) :
    ds <+: miTrace ds o alts chain ∧ (miTrace ds o alts chain).length = ds.length + 1 := by
  simp [miTrace]

/-- The decisions are numbered 1, 2, 3 in the order traced, so no two share a number. -/
theorem mirror_trace_numbered (ds : List MiDec) (o : Nat) (alts : List Nat) (chain : List MiStep)
    (h : ds.map (·.id) = List.range' 1 ds.length) :
    (miTrace ds o alts chain).map (·.id) = List.range' 1 (ds.length + 1) ∧
      ((miTrace ds o alts chain).map (·.id)).Nodup := by
  have : (miTrace ds o alts chain).map (·.id) = List.range' 1 (ds.length + 1) := by
    simp [miTrace, h, List.range'_concat, Nat.add_comm]
  exact ⟨this, this ▸ List.nodup_range' 1⟩

/-- With fewer decisions than the threshold there is no bias. -/
theorem mirror_below_threshold_none (th : Nat) (key : Nat → Nat) (ds : List MiDec) (h : ds.length < th) :
    miBiases th key ds = [] := by
  simp [miBiases, h]

/-- A confirmation bias is exactly a key that the outcomes of at least `th` decisions have, with
all the decisions of that key. -/
theorem mirror_confirmation_exact (th : Nat) (hth : 0 < th) (key : Nat → Nat) (ds : List MiDec)
    (k : Nat) (ids : List Nat) :
    ⟨.confirmation, k, ids⟩ ∈ miBiases th key ds ↔
      ids = ((ds.filter fun d => key d.outcome == k).map (·.id)) ∧ th ≤ ids.length := by
  have hids : miIds (miOutcome key) ds k = (ds.filter fun d => key d.outcome == k).map (·.id) := by
    simp [miIds, miOutcome]
  have hle := mi_ids_length (miOutcome key) ds k
  unfold miBiases
  split
  · next hlt =>
    simp only [List.not_mem_nil, false_iff, not_and]
    intro h1 h2
    rw [h1, ← hids] at h2
    omega
  · simp only [mi_rank_mem, miFound, List.mem_append, mi_groups_mem _ _ _ hth, mi_recency_mem, hids]
    constructor
    · rintro ((h | ⟨_, _, _, _, _, _, h⟩) | h)
      · exact ⟨h.2.1, h.2.2⟩
      · simp at h
      · simp at h
    · rintro ⟨h1, h2⟩
      exact Or.inl (Or.inl ⟨trivial, h1, h2⟩)

/-- An anchoring bias is exactly a first step that the chains of at least `th` decisions start
with, with all the decisions that start so. -/
theorem mirror_anchoring_exact (th : Nat) (hth : 0 < th) (key : Nat → Nat) (ds : List MiDec)
    (k : Nat) (ids : List Nat) :
    ⟨.anchoring, k, ids⟩ ∈ miBiases th key ds ↔
      ids = ((ds.filter fun d => d.chain.head?.map (·.desc) == some k).map (·.id)) ∧ th ≤ ids.length := by
  have hids : miIds miAnchor ds k = (ds.filter fun d => d.chain.head?.map (·.desc) == some k).map (·.id) := by
    simp [miIds, miAnchor]
  have hle := mi_ids_length miAnchor ds k
  unfold miBiases
  split
  · next hlt =>
    simp only [List.not_mem_nil, false_iff, not_and]
    intro h1 h2
    rw [h1, ← hids] at h2
    omega
  · simp only [mi_rank_mem, miFound, List.mem_append, mi_groups_mem _ _ _ hth, mi_recency_mem, hids]
    constructor
    · rintro ((h | ⟨_, _, _, _, _, _, h⟩) | h)
      · simp at h
      · simp at h
      · exact ⟨h.2.1, h.2.2⟩
    · rintro ⟨h1, h2⟩
      exact Or.inr ⟨trivial, h1, h2⟩

/-- A piece of evidence is shared by three decisions exactly when at least two of them rely on it. -/
theorem mirror_shared_exact (a b c : MiDec) (e : Nat) :
    e ∈ miShared a b c ↔
      (e ∈ miEvidence a ∧ e ∈ miEvidence b) ∨ (e ∈ miEvidence a ∧ e ∈ miEvidence c) ∨
        (e ∈ miEvidence b ∧ e ∈ miEvidence c) := by
  simp only [miShared, mi_dedup_mem, List.mem_filter, List.mem_append, Bool.or_eq_true,
    Bool.and_eq_true, List.contains_iff_mem]
  constructor
  · rintro ⟨_, (h | h) | h⟩
    · exact Or.inl h
    · exact Or.inr (Or.inl h)
    · exact Or.inr (Or.inr h)
  · rintro (h | h | h)
    · exact ⟨Or.inl (Or.inl h.1), Or.inl (Or.inl h)⟩
    · exact ⟨Or.inl (Or.inl h.1), Or.inl (Or.inr h)⟩
    · exact ⟨Or.inl (Or.inr h.1), Or.inr h⟩

/-- A recency bias is there exactly when there are at least `th` decisions and the last three
share evidence; it is of those three. -/
theorem mirror_recency_exact (th : Nat) (hth : 0 < th) (key : Nat → Nat) (ds : List MiDec)
    (k : Nat) (ids : List Nat) :
    ⟨.recency, k, ids⟩ ∈ miBiases th key ds ↔
      th ≤ ds.length ∧ ∃ pre a b c, ds = pre ++ [a, b, c] ∧ miShared a b c ≠ [] ∧
        k = 0 ∧ ids = [a.id, b.id, c.id] := by
  unfold miBiases
  split
  · next hlt =>
    simp only [List.not_mem_nil, false_iff, not_and]
    intro h
    omega
  · next hge =>
    simp only [mi_rank_mem, miFound, List.mem_append, mi_groups_mem _ _ _ hth, mi_recency_mem]
    constructor
    · rintro ((h | ⟨pre, a, b, c, h1, h2, h3⟩) | h)
      · simp at h
      · simp only [MiBias.mk.injEq, true_and] at h3
        exact ⟨by omega, pre, a, b, c, h1, h2, h3.1, h3.2⟩
      · simp at h
    · rintro ⟨_, pre, a, b, c, h1, h2, rfl, rfl⟩
      exact Or.inl (Or.inr ⟨pre, a, b, c, h1, h2, rfl⟩)

/-- The biases come most frequent first. -/
theorem mirror_biases_ranked (th : Nat) (key : Nat → Nat) (ds : List MiDec) :
    (miBiases th key ds).Pairwise (fun x y => x.ids.length ≥ y.ids.length) := by
  unfold miBiases
  split
  · exact List.Pairwise.nil
  · exact mi_fold_sorted _ [] List.Pairwise.nil

theorem mi_groups_nodup (kind : MiKind) (f : MiDec → Option Nat) (th : Nat) (ds : List MiDec) :
    ((miGroups kind f th ds).map miBiasId).Nodup := by
  simp only [miGroups, List.map_map]
  have : (miBiasId ∘ fun k => (⟨kind, k, miIds f ds k⟩ : MiBias)) = fun k => (kind, k) := rfl
  rw [this]
  refine List.Pairwise.map _ ?_ ((mi_dedup_nodup _).sublist List.filter_sublist)
  intro a b hab h
  exact hab (Prod.mk.inj h).2

/-- No bias is listed twice: no two have the same kind and share the same thing. -/
theorem mirror_bias_once (th : Nat) (hth : 0 < th) (key : Nat → Nat) (ds : List MiDec) :
    ((miBiases th key ds).map miBiasId).Nodup := by
  unfold miBiases
  split
  · exact List.Pairwise.nil
  · refine (((mi_rank_perm _).map miBiasId).nodup_iff).mpr ?_
    simp only [miFound, List.map_append]
    have hrec : ∀ x ∈ (miRecency ds).map miBiasId, x = (MiKind.recency, 0) := by
      intro x hx
      obtain ⟨y, hy, rfl⟩ := List.mem_map.mp hx
      obtain ⟨_, _, _, _, _, _, rfl⟩ := (mi_recency_mem ds y).mp hy
      rfl
    have hrn : ((miRecency ds).map miBiasId).Nodup := by
      unfold miRecency
      split
      · split <;> simp
      · simp
    have hg : ∀ kind f, ∀ x ∈ (miGroups kind f th ds).map miBiasId, x.1 = kind := by
      intro kind f x hx
      obtain ⟨y, hy, rfl⟩ := List.mem_map.mp hx
      exact ((mi_groups_mem kind f th hth ds y).mp hy).1
    refine List.nodup_append.mpr ⟨List.nodup_append.mpr ⟨mi_groups_nodup _ _ _ _, hrn, ?_⟩,
      mi_groups_nodup _ _ _ _, ?_⟩
    · intro a ha b hb hab
      have h1 := hg _ _ a ha
      have h2 := hrec b hb
      rw [hab, h2] at h1
      cases h1
    · intro a ha b hb hab
      have h2 := hg _ _ b hb
      rcases List.mem_append.mp ha with ha | ha
      · have h1 := hg _ _ a ha
        rw [hab, h2] at h1
        cases h1
      · have h1 := hrec a ha
        rw [← hab, h1] at h2
        cases h2

/-- An untested assumption is exactly the description of a step, of some decision, with a
confidence below 0.3 and no evidence. -/
theorem mirror_assumed_exact (ds : List MiDec) (t : Nat) :
    ⟨.assumed, t⟩ ∈ miSpots ds ↔ ∃ d ∈ ds, ∃ s ∈ d.chain, s.desc = t ∧ s.conf < 30 ∧ s.evidence = [] := by
  simp only [miSpots, List.mem_append, List.mem_map, MiSpot.mk.injEq, reduceCtorEq, false_and,
    and_false, exists_false, or_false, true_and, exists_eq_right, miAssumed, mi_dedup_mem,
    List.mem_flatMap, List.mem_filter, Bool.and_eq_true, decide_eq_true_eq, List.isEmpty_iff]
  constructor
  · rintro ⟨d, hd, s, ⟨hs, h1, h2⟩, rfl⟩
    exact ⟨d, hd, s, hs, rfl, h1, h2⟩
  · rintro ⟨d, hd, s, hs, rfl, h1, h2⟩
    exact ⟨d, hd, s, ⟨hs, h1, h2⟩, rfl⟩

/-- An unexplored area is exactly an alternative of some decision that is the outcome of none. -/
theorem mirror_unexplored_exact (ds : List MiDec) (a : Nat) :
    ⟨.unexplored, a⟩ ∈ miSpots ds ↔ (∃ d ∈ ds, a ∈ d.alts) ∧ ∀ d ∈ ds, d.outcome ≠ a := by
  simp only [miSpots, List.mem_append, List.mem_map, MiSpot.mk.injEq, reduceCtorEq, false_and,
    and_false, exists_false, or_false, false_or, true_and, exists_eq_right, miUnexplored, mi_dedup_mem,
    List.mem_flatMap, List.mem_filter, Bool.not_eq_true', List.any_eq_false, beq_iff_eq]

/-- An alternative that was chosen once is not an unexplored area, however often it was passed over. -/
theorem mirror_chosen_is_explored (ds : List MiDec) (d : MiDec) (hd : d ∈ ds) :
    ⟨.unexplored, d.outcome⟩ ∉ miSpots ds := by
  rw [mirror_unexplored_exact]
  rintro ⟨_, h⟩
  exact h d hd rfl

/-- A neglected topic is exactly, with four decisions or more, the description of a step of the
first half of the decisions that no step of the second half has. -/
theorem mirror_neglected_exact (ds : List MiDec) (t : Nat) :
    ⟨.neglected, t⟩ ∈ miSpots ds ↔
      4 ≤ ds.length ∧ t ∈ miTopics (ds.take (ds.length / 2)) ∧ t ∉ miTopics (ds.drop (ds.length / 2)) := by
  simp only [miSpots, List.mem_append, List.mem_map, MiSpot.mk.injEq, reduceCtorEq, false_and,
    and_false, exists_false, false_or, true_and, exists_eq_right, miNeglected]
  split
  · next h => simp; omega
  · next h =>
    simp only [mi_dedup_mem, List.mem_filter, Bool.not_eq_true']
    constructor
    · rintro ⟨h1, h2⟩
      exact ⟨by omega, h1, by simpa using h2⟩
    · rintro ⟨_, h1, h2⟩
      exact ⟨h1, by simpa using h2⟩

/-- The blind spots come most severe first. -/
theorem mirror_spots_by_severity (ds : List MiDec) :
    (miSpots ds).Pairwise (fun x y => miSeverity x.kind ≥ miSeverity y.kind) := by
  have hsame : ∀ (k : MiSpotKind) (xs : List Nat),
      (xs.map (MiSpot.mk k ·)).Pairwise (fun x y => miSeverity x.kind ≥ miSeverity y.kind) := by
    intro k xs
    induction xs with
    | nil => exact List.Pairwise.nil
    | cons x xs ih =>
      refine List.pairwise_cons.mpr ⟨?_, ih⟩
      intro b hb
      obtain ⟨_, _, rfl⟩ := List.mem_map.mp hb
      exact Nat.le_refl _
  simp only [miSpots]
  refine List.pairwise_append.mpr ⟨List.pairwise_append.mpr ⟨hsame _ _, hsame _ _, ?_⟩, hsame _ _, ?_⟩
  · intro a ha b hb
    obtain ⟨_, _, rfl⟩ := List.mem_map.mp ha
    obtain ⟨_, _, rfl⟩ := List.mem_map.mp hb
    simp [miSeverity]
  · intro a ha b hb
    obtain ⟨_, _, rfl⟩ := List.mem_map.mp hb
    rcases List.mem_append.mp ha with ha | ha <;> obtain ⟨_, _, rfl⟩ := List.mem_map.mp ha <;>
      simp [miSeverity]

/-- No blind spot is listed twice. -/
theorem mirror_spots_once (ds : List MiDec) : (miSpots ds).Nodup := by
  simp only [miSpots]
  have hm : ∀ (k : MiSpotKind) (xs : List Nat), xs.Nodup → (xs.map (MiSpot.mk k ·)).Nodup := by
    intro k xs h
    refine List.Pairwise.map _ ?_ h
    intro a b hab h
    exact hab (MiSpot.mk.inj h).2
  refine List.nodup_append.mpr ⟨List.nodup_append.mpr ⟨hm _ _ (mi_dedup_nodup _), hm _ _ ?_, ?_⟩, hm _ _ ?_, ?_⟩
  · exact mi_dedup_nodup _
  · intro a ha b hb hab
    obtain ⟨_, _, rfl⟩ := List.mem_map.mp ha
    obtain ⟨_, _, rfl⟩ := List.mem_map.mp hb
    cases hab
  · unfold miNeglected
    split
    · exact List.Pairwise.nil
    · exact mi_dedup_nodup _
  · intro a ha b hb hab
    obtain ⟨_, _, rfl⟩ := List.mem_map.mp hb
    rcases List.mem_append.mp ha with ha | ha <;> obtain ⟨_, _, rfl⟩ := List.mem_map.mp ha <;> cases hab

/-- The last time a topic was considered is the last decision that has it: no later one does. -/
theorem mirror_last_considered (pre post : List MiDec) (d : MiDec) (t : Nat)
    (hd : ∃ s ∈ d.chain, s.desc = t) (hpost : ∀ x ∈ post, ∀ s ∈ x.chain, s.desc ≠ t) :
    miLastSeen (pre ++ d :: post) t = some d.id := by
  have hdany : d.chain.any (·.desc == t) = true := by
    obtain ⟨s, hs, rfl⟩ := hd
    exact List.any_eq_true.mpr ⟨s, hs, by simp⟩
  have hkeep : ∀ (xs : List MiDec) (acc : Option Nat), (∀ x ∈ xs, ∀ s ∈ x.chain, s.desc ≠ t) →
      xs.foldl (fun acc d => if d.chain.any (·.desc == t) then some d.id else acc) acc = acc := by
    intro xs
    induction xs with
    | nil => intros; rfl
    | cons x xs ih =>
      intro acc h
      have hx : x.chain.any (·.desc == t) = false := by
        simp only [List.any_eq_false, beq_iff_eq]
        exact h x List.mem_cons_self
      simp only [List.foldl_cons, hx, Bool.false_eq_true, if_false]
      exact ih acc fun y hy => h y (List.mem_cons_of_mem _ hy)
  simp only [miLastSeen, List.foldl_append, List.foldl_cons, hdany, if_true]
  exact hkeep post _ hpost

/-- What is told of is exactly what was found and had not been found before. -/
theorem mirror_fresh_exact {α β : Type} [BEq β] [LawfulBEq β] (ident : α → β) (seen : List β)
    (found : List α) (x : α) : x ∈ miFresh ident seen found ↔ x ∈ found ∧ ident x ∉ seen := by
  simp [miFresh]

/-- Nothing is told of twice: once what was found is remembered, finding the same again tells of nothing. -/
theorem mirror_told_once {α β : Type} [BEq β] [LawfulBEq β] (ident : α → β) (seen : List β)
    (found : List α) :
    miFresh ident (seen ++ (miFresh ident seen found).map ident) found = [] := by
  simp only [miFresh, List.filter_eq_nil_iff, Bool.not_eq_true', Bool.not_eq_false,
    List.contains_iff_mem, List.mem_append, List.mem_map, List.mem_filter, Bool.not_eq_true']
  intro x hx
  by_cases h : ident x ∈ seen
  · exact Or.inl h
  · exact Or.inr ⟨x, ⟨hx, by simpa using h⟩, rfl⟩

/-- The journal never holds more than its capacity. -/
theorem mirror_journal_bounded {α : Type} (cap : Nat) (j : List α) (e : α) :
    (miWrite cap j e).length ≤ cap := by
  simp only [miWrite, List.length_drop, List.length_append, List.length_singleton]
  omega

/-- The entry written is the last of the journal, and the journal is the end of what was written. -/
theorem mirror_journal_keeps_newest {α : Type} (cap : Nat) (j : List α) (e : α) (hc : 0 < cap) :
    (miWrite cap j e).getLast? = some e ∧ miWrite cap j e <:+ j ++ [e] := by
  refine ⟨?_, List.drop_suffix _ _⟩
  simp only [miWrite, List.getLast?_drop, List.length_append, List.length_singleton]
  split
  · omega
  · simp

/-- While the journal is under its capacity nothing is dropped. -/
theorem mirror_journal_under_cap {α : Type} (cap : Nat) (j : List α) (e : α) (h : j.length < cap) :
    miWrite cap j e = j ++ [e] := by
  have : j.length + 1 - cap = 0 := by omega
  simp [miWrite, this]

end mirror

-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)

/-! ## empathy: a user is read from the newest interactions kept of that user and from nothing
else; the expertise follows the complex and simple queries and the share of errors; a destination
gone to twice, an error type met twice and any negative feedback are read as such, each once; the
needs come most certain first and the recommendations are the most certain of them; the profiles
come the user seen last first.

The model: users, destinations and error types are numbers; a query has a complexity (0 simple,
1 moderate, 2 complex); the expertise is 0 novice, 1 intermediate, 2 advanced, 3 expert; a
severity is 1 low, 2 medium, 3 high; a confidence is in tenths; a time is a whole number.
The code is `implementations/*/level-10/empathy`; `scripts/empathy_diff.py` compares it with these
definitions. -/

section empathy

/-- What a user was seen to do: a query of a complexity, a navigation to a destination, an error
of a type, or a feedback that is negative or not. -/
inductive EmKind where
  | query (cx : Nat)
  | nav (dest : Nat)
  | err (ty : Nat)
  | fb (neg : Bool)
  deriving DecidableEq, Repr

/-- An interaction: when, and what. -/
structure EmInt where
  ts : Nat
  kind : EmKind
  deriving DecidableEq, Repr

/-- The newest `depth` of a list whose last is the newest. -/
def emKeep {α : Type} (depth : Nat) (xs : List α) : List α := xs.drop (xs.length - depth)

/-- The interactions kept of user `u`, oldest first, after the observations `obs`. -/
def emOf (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat) : List EmInt :=
  emKeep depth ((obs.filter fun o => o.1 == u).map (·.2))

/-- The complexities of the queries, in order. -/
def emQueries (xs : List EmInt) : List Nat :=
  xs.filterMap fun i => match i.kind with | .query c => some c | _ => none

/-- The destinations of the navigations, in order. -/
def emDests (xs : List EmInt) : List Nat :=
  xs.filterMap fun i => match i.kind with | .nav d => some d | _ => none

/-- The types of the errors, in order. -/
def emErrs (xs : List EmInt) : List Nat :=
  xs.filterMap fun i => match i.kind with | .err t => some t | _ => none

/-- The times of the errors of type `t`. -/
def emErrTimes (xs : List EmInt) (t : Nat) : List Nat :=
  xs.filterMap fun i => match i.kind with | .err t' => if t' = t then some i.ts else none | _ => none

/-- The times of the negative feedback. -/
def emNegTimes (xs : List EmInt) : List Nat :=
  xs.filterMap fun i => match i.kind with | .fb true => some i.ts | _ => none

/-- The different numbers of a list, in the order they first come. -/
def emDedup : List Nat → List Nat
  | [] => []
  | x :: xs => x :: (emDedup xs).filter (· != x)

/-- The expertise of a user with `c` complex queries, `s` simple ones and `e` errors among `n`
interactions. -/
def emLevel (c s e n : Nat) : Nat :=
  if s < c ∧ e * 10 < n then 3
  else if s ≤ c ∧ 0 < c ∧ e * 5 < n then 2
  else if n * 2 < e * 5 then 0
  else 1

/-- The expertise the interactions show. -/
def emExpertise (xs : List EmInt) : Nat :=
  emLevel ((emQueries xs).count 2) ((emQueries xs).count 0) (emErrs xs).length xs.length

/-- The navigation preferences: each destination gone to at least twice, with how often. -/
def emNavPrefs (xs : List EmInt) : List (Nat × Nat) :=
  ((emDedup (emDests xs)).filter fun d => decide (2 ≤ (emDests xs).count d)).map
    fun d => (d, (emDests xs).count d)

/-- The first of a list with the greatest score. -/
def emBest (score : Nat → Nat) : List Nat → Option Nat
  | [] => none
  | x :: xs =>
    match emBest score xs with
    | none => some x
    | some y => if score y ≤ score x then some x else some y

/-- The complexity asked most often, the first seen among equals. -/
def emCxPref (xs : List EmInt) : Option Nat :=
  emBest (fun c => (emQueries xs).count c) (emDedup (emQueries xs))

/-- A goal: learning or exploring, how far it is out of 5, and how many interactions are behind it. -/
structure EmGoal where
  learn : Bool
  progress : Nat
  related : Nat
  deriving DecidableEq, Repr

/-- `[x]` when `c` holds, nothing otherwise. -/
def emWhen {α : Type} (c : Prop) [Decidable c] (x : α) : List α := if c then [x] else []

/-- The goals: exploring with three different destinations, learning with two complex queries. -/
def emGoals (xs : List EmInt) : List EmGoal :=
  emWhen (3 ≤ (emDedup (emDests xs)).length)
      ⟨false, min (emDedup (emDests xs)).length 5, (emDests xs).length⟩
  ++ emWhen (2 ≤ (emQueries xs).count 2) ⟨true, min ((emQueries xs).count 2) 5, (emQueries xs).count 2⟩

/-- A frustration: its source (an error type, or `none` for negative feedback), how often, how
severe, and when last. -/
structure EmFr where
  src : Option Nat
  n : Nat
  sev : Nat
  last : Nat
  deriving DecidableEq, Repr

/-- The severity of an error type met `n` times. -/
def emErrSev (n : Nat) : Nat := if 4 ≤ n then 3 else if 3 ≤ n then 2 else 1

/-- The severity of `n` negative feedbacks. -/
def emFbSev (n : Nat) : Nat := if 3 ≤ n then 3 else if 2 ≤ n then 2 else 1

/-- The frustrations: each error type met at least twice, then the negative feedback when there is any. -/
def emFrustrations (xs : List EmInt) : List EmFr :=
  (((emDedup (emErrs xs)).filter fun t => decide (2 ≤ (emErrs xs).count t)).map fun t =>
      ⟨some t, (emErrs xs).count t, emErrSev ((emErrs xs).count t), (emErrTimes xs t).foldl max 0⟩)
  ++ emWhen (1 ≤ (emNegTimes xs).length)
      ⟨none, (emNegTimes xs).length, emFbSev (emNegTimes xs).length, (emNegTimes xs).foldl max 0⟩

/-- A need: its kind (0 guidance, 1 recovery, 2 advanced, 3 simplification), its confidence in
tenths, and the frustration it answers when it is a recovery. -/
structure EmNeed where
  kind : Nat
  conf : Nat
  fr : Option EmFr
  deriving DecidableEq, Repr

/-- The needs in the order they are found. -/
def emRaw (xs : List EmInt) : List EmNeed :=
  emWhen (emExpertise xs = 0) ⟨0, 9, none⟩
  ++ ((emFrustrations xs).filter fun f => decide (2 ≤ f.sev)).map
      (fun f => ⟨1, if 3 ≤ f.sev then 9 else 7, some f⟩)
  ++ emWhen (2 ≤ emExpertise xs ∧ 2 ≤ (emQueries xs).count 2) ⟨2, 8, none⟩
  ++ emWhen (emExpertise xs = 1 ∧ 3 ≤ (emQueries xs).count 0) ⟨3, 6, none⟩

/-- Put `x` before the first with a smaller key. -/
def emInsert {α : Type} (key : α → Nat) (x : α) : List α → List α
  | [] => [x]
  | y :: ys => if key x > key y then x :: y :: ys else y :: emInsert key x ys

/-- The greatest key first, those of one key in the order they came. -/
def emSort {α : Type} (key : α → Nat) (xs : List α) : List α :=
  xs.foldl (fun acc x => emInsert key x acc) []

/-- The needs, most certain first. -/
def emNeeds (xs : List EmInt) : List EmNeed := emSort (·.conf) (emRaw xs)

/-- The needs a recommendation is made for: the `cap` most certain. -/
def emRecs (cap : Nat) (xs : List EmInt) : List EmNeed := (emNeeds xs).take cap

/-- The priority of a confidence: 0 low, 1 medium, 2 high, 3 critical. -/
def emPriority (conf : Nat) : Nat := if 9 ≤ conf then 3 else if 7 ≤ conf then 2 else if 5 ≤ conf then 1 else 0

/-- When a user was seen first: the least time of the interactions (0 when there is none). -/
def emFirst (xs : List EmInt) : Nat :=
  match xs.map (·.ts) with
  | [] => 0
  | t :: ts => ts.foldl min t

/-- When a user was seen last: the greatest time of the interactions. -/
def emLast (xs : List EmInt) : Nat := (xs.map (·.ts)).foldl max 0

/-- The users, in the order they were first seen. -/
def emUsers (obs : List (Nat × EmInt)) : List Nat := emDedup (obs.map (·.1))

/-- The users that have a profile: those with at least `th` interactions kept. -/
def emProfiled (depth th : Nat) (obs : List (Nat × EmInt)) : List Nat :=
  (emUsers obs).filter fun u => decide (th ≤ (emOf depth obs u).length)

/-- The profiles, the user seen last first; equals in the order they were first seen. -/
def emProfiles (depth th : Nat) (obs : List (Nat × EmInt)) : List Nat :=
  emSort (fun u => emLast (emOf depth obs u)) (emProfiled depth th obs)

/-! ### What is kept -/

/-- No more interactions are kept of a user than the depth. -/
theorem empathy_kept_bounded (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat) :
    (emOf depth obs u).length ≤ depth := by
  simp only [emOf, emKeep, List.length_drop]; omega

/-- The interactions kept of a user are the newest observed of that user, in their order. -/
theorem empathy_kept_are_newest (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat) :
    ∃ old, old ++ emOf depth obs u = (obs.filter fun o => o.1 == u).map (·.2) :=
  ⟨_, List.take_append_drop _ _⟩

/-- While a user has no more interactions than the depth, all are kept. -/
theorem empathy_kept_all_when_room (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat)
    (h : ((obs.filter fun o => o.1 == u).map (·.2)).length ≤ depth) :
    emOf depth obs u = (obs.filter fun o => o.1 == u).map (·.2) := by
  simp only [emOf, emKeep]
  rw [show ((obs.filter fun o => o.1 == u).map (·.2)).length - depth = 0 by omega]
  rfl

/-- An interaction just observed is kept, and is the newest of its user. -/
theorem empathy_observed_is_newest (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat) (i : EmInt)
    (h : 0 < depth) : (emOf depth (obs ++ [(u, i)]) u).getLast? = some i := by
  simp only [emOf, emKeep, List.filter_append, List.map_append, List.getLast?_drop, List.length_append]
  simp only [List.filter_cons, List.filter_nil, beq_self_eq_true, if_true, List.map_cons, List.map_nil,
    List.length_cons, List.length_nil]
  rw [if_neg (by omega)]; simp

/-- What is observed of one user changes nothing of what is kept of another. -/
theorem empathy_users_apart (depth : Nat) (obs : List (Nat × EmInt)) (u v : Nat) (i : EmInt)
    (h : v ≠ u) : emOf depth (obs ++ [(v, i)]) u = emOf depth obs u := by
  simp [emOf, List.filter_append, h]

/-! ### Expertise -/

/-- A user is expert exactly when the complex queries outnumber the simple ones and the errors
are under a tenth of the interactions. -/
theorem empathy_expert_iff (xs : List EmInt) : emExpertise xs = 3 ↔
    (emQueries xs).count 0 < (emQueries xs).count 2 ∧ (emErrs xs).length * 10 < xs.length := by
  simp only [emExpertise, emLevel]
  split
  · simp [*]
  · split
    · simp [*]
    · split <;> simp [*]

/-- A user is novice exactly when the errors are over two fifths of the interactions. -/
theorem empathy_novice_iff (xs : List EmInt) : emExpertise xs = 0 ↔
    xs.length * 2 < (emErrs xs).length * 5 := by
  simp only [emExpertise, emLevel]
  split
  · omega
  · split
    · omega
    · split <;> simp [*]

/-- A user is advanced exactly when not expert, the complex queries are at least one and no fewer
than the simple ones, and the errors are under a fifth of the interactions. -/
theorem empathy_advanced_iff (xs : List EmInt) : emExpertise xs = 2 ↔
    ¬ ((emQueries xs).count 0 < (emQueries xs).count 2 ∧ (emErrs xs).length * 10 < xs.length) ∧
      (emQueries xs).count 0 ≤ (emQueries xs).count 2 ∧ 0 < (emQueries xs).count 2 ∧
      (emErrs xs).length * 5 < xs.length := by
  simp only [emExpertise, emLevel]
  split
  · omega
  · split
    · omega
    · split <;> omega

/-- The expertise is one of the four levels. -/
theorem empathy_expertise_bounded (xs : List EmInt) : emExpertise xs ≤ 3 := by
  simp only [emExpertise, emLevel]
  split
  · omega
  · split
    · omega
    · split <;> omega

/-- Without a complex query nobody is advanced or expert: there is nothing to show it. -/
theorem empathy_no_complex_query_not_advanced (xs : List EmInt) (h : (emQueries xs).count 2 = 0) :
    emExpertise xs ≤ 1 := by
  simp only [emExpertise, emLevel, h]
  split
  · omega
  · split
    · omega
    · split <;> omega

/-! ### Preferences -/

theorem em_dedup_mem : ∀ (xs : List Nat) (y : Nat), y ∈ emDedup xs ↔ y ∈ xs
  | [], y => by simp [emDedup]
  | x :: xs, y => by
    simp only [emDedup, List.mem_cons, List.mem_filter, em_dedup_mem xs y]
    by_cases h : y = x <;> simp [h]

theorem em_dedup_nodup : ∀ xs : List Nat, (emDedup xs).Nodup
  | [] => by simp [emDedup]
  | x :: xs => by
    simp only [emDedup]
    exact List.nodup_cons.2 ⟨by simp, (em_dedup_nodup xs).sublist List.filter_sublist⟩

theorem em_dedup_length : ∀ xs : List Nat, (emDedup xs).length ≤ xs.length
  | [] => by simp [emDedup]
  | x :: xs => by
    have h1 := List.length_filter_le (· != x) (emDedup xs)
    have h2 := em_dedup_length xs
    simp only [emDedup, List.length_cons]; omega

/-- A destination is a navigation preference exactly when the user went there at least twice,
and the preference says how often. -/
theorem empathy_navigation_preference_exact (xs : List EmInt) (d k : Nat) :
    (d, k) ∈ emNavPrefs xs ↔ k = (emDests xs).count d ∧ 2 ≤ k := by
  simp only [emNavPrefs, List.mem_map, List.mem_filter, em_dedup_mem, decide_eq_true_eq, Prod.mk.injEq]
  constructor
  · rintro ⟨a, ⟨_, h2⟩, rfl, rfl⟩
    exact ⟨rfl, h2⟩
  · rintro ⟨rfl, h2⟩
    exact ⟨d, ⟨List.count_pos_iff.1 (by omega), h2⟩, rfl, rfl⟩

/-- No destination is a preference twice. -/
theorem empathy_navigation_preference_once (xs : List EmInt) : ((emNavPrefs xs).map (·.1)).Nodup := by
  have h : (emNavPrefs xs).map (·.1) =
      (emDedup (emDests xs)).filter fun d => decide (2 ≤ (emDests xs).count d) := by
    simp [emNavPrefs, List.map_map, Function.comp_def]
  rw [h]
  exact (em_dedup_nodup _).sublist List.filter_sublist

/-- A destination is counted no more often than there are navigations: the confidence of a
navigation preference is at most 1. -/
theorem empathy_navigation_confidence_bounded (xs : List EmInt) (d k : Nat) (h : (d, k) ∈ emNavPrefs xs) :
    k ≤ (emDests xs).length := by
  rw [((empathy_navigation_preference_exact xs d k).1 h).1]
  exact List.count_le_length

theorem em_best_spec (score : Nat → Nat) : ∀ (l : List Nat) (x : Nat), emBest score l = some x →
    x ∈ l ∧ ∀ y ∈ l, score y ≤ score x
  | [], x, h => by simp [emBest] at h
  | z :: zs, x, h => by
    simp only [emBest] at h
    cases hb : emBest score zs with
    | none =>
      rw [hb] at h
      simp only [Option.some.injEq] at h
      subst h
      cases zs with
      | nil => simp
      | cons w ws =>
        simp only [emBest] at hb
        split at hb
        · simp at hb
        · split at hb <;> simp at hb
    | some y =>
      rw [hb] at h
      obtain ⟨hy, hall⟩ := em_best_spec score zs y hb
      by_cases hc : score y ≤ score z
      · simp only [hc, if_true, Option.some.injEq] at h
        subst h
        refine ⟨by simp, fun w hw => ?_⟩
        rcases List.mem_cons.1 hw with rfl | hw
        · exact Nat.le_refl _
        · exact Nat.le_trans (hall w hw) hc
      · simp only [hc, if_false, Option.some.injEq] at h
        subst h
        refine ⟨List.mem_cons_of_mem _ hy, fun w hw => ?_⟩
        rcases List.mem_cons.1 hw with rfl | hw
        · omega
        · exact hall w hw

theorem em_best_none (score : Nat → Nat) : ∀ l : List Nat, emBest score l = none ↔ l = []
  | [] => by simp [emBest]
  | z :: zs => by
    simp only [emBest]
    cases emBest score zs with
    | none => simp
    | some y => by_cases hc : score y ≤ score z <;> simp [hc]

/-- The preferred complexity is one the user asked, and none was asked more often. -/
theorem empathy_complexity_is_most_asked (xs : List EmInt) (c : Nat) (h : emCxPref xs = some c) :
    c ∈ emQueries xs ∧ ∀ c', (emQueries xs).count c' ≤ (emQueries xs).count c := by
  obtain ⟨hc, hall⟩ := em_best_spec _ _ c h
  refine ⟨(em_dedup_mem _ c).1 hc, fun c' => ?_⟩
  by_cases hm : c' ∈ emQueries xs
  · exact hall c' ((em_dedup_mem _ c').2 hm)
  · rw [List.count_eq_zero.2 hm]; omega

/-- There is a preferred complexity exactly when the user asked something. -/
theorem empathy_complexity_none_iff (xs : List EmInt) : emCxPref xs = none ↔ emQueries xs = [] := by
  simp only [emCxPref, em_best_none]
  cases emQueries xs with
  | nil => simp [emDedup]
  | cons q qs => simp [emDedup]

/-! ### Goals -/

theorem em_when_mem {α : Type} (c : Prop) [Decidable c] (x y : α) : y ∈ emWhen c x ↔ c ∧ y = x := by
  simp only [emWhen]
  split <;> simp [*]

/-- There is an exploring goal exactly when the user went to three different destinations. -/
theorem empathy_explore_goal_iff (xs : List EmInt) :
    (∃ g ∈ emGoals xs, g.learn = false) ↔ 3 ≤ (emDedup (emDests xs)).length := by
  simp only [emGoals, List.mem_append, em_when_mem]
  constructor
  · rintro ⟨g, (⟨h, _⟩ | ⟨_, rfl⟩), hg⟩
    · exact h
    · simp at hg
  · intro h
    exact ⟨_, Or.inl ⟨h, rfl⟩, rfl⟩

/-- There is a learning goal exactly when the user asked two complex queries. -/
theorem empathy_learn_goal_iff (xs : List EmInt) :
    (∃ g ∈ emGoals xs, g.learn = true) ↔ 2 ≤ (emQueries xs).count 2 := by
  simp only [emGoals, List.mem_append, em_when_mem]
  constructor
  · rintro ⟨g, (⟨_, rfl⟩ | ⟨h, _⟩), hg⟩
    · simp at hg
    · exact h
  · intro h
    exact ⟨_, Or.inr ⟨h, rfl⟩, rfl⟩

/-- A goal is from two to five fifths done, and never further than the interactions behind it. -/
theorem empathy_goal_progress_in_range (xs : List EmInt) (g : EmGoal) (h : g ∈ emGoals xs) :
    2 ≤ g.progress ∧ g.progress ≤ 5 ∧ g.progress ≤ g.related := by
  simp only [emGoals, List.mem_append, em_when_mem] at h
  have hd := em_dedup_length (emDests xs)
  rcases h with ⟨h, rfl⟩ | ⟨h, rfl⟩
  · simp only; omega
  · simp only; omega

/-! ### Frustrations -/

/-- An error type is a frustration exactly when the user met it at least twice. -/
theorem empathy_error_frustration_iff (xs : List EmInt) (t : Nat) :
    (∃ f ∈ emFrustrations xs, f.src = some t) ↔ 2 ≤ (emErrs xs).count t := by
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_dedup_mem,
    decide_eq_true_eq, em_when_mem]
  constructor
  · rintro ⟨f, (⟨a, ⟨_, h2⟩, rfl⟩ | ⟨_, rfl⟩), hf⟩
    · simp only [Option.some.injEq] at hf
      subst hf
      exact h2
    · simp at hf
  · intro h
    exact ⟨_, Or.inl ⟨t, ⟨List.count_pos_iff.1 (by omega), h⟩, rfl⟩, rfl⟩

/-- The frustration of an error type says how often the type was met, and is high from four
times, medium at three, low at two. -/
theorem empathy_error_frustration_counts (xs : List EmInt) (f : EmFr) (t : Nat)
    (h : f ∈ emFrustrations xs) (ht : f.src = some t) :
    f.n = (emErrs xs).count t ∧ f.sev = emErrSev f.n ∧ 2 ≤ f.n := by
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_dedup_mem,
    decide_eq_true_eq, em_when_mem] at h
  rcases h with ⟨a, ⟨_, h2⟩, rfl⟩ | ⟨_, rfl⟩
  · simp only [Option.some.injEq] at ht
    subst ht
    exact ⟨rfl, rfl, h2⟩
  · simp at ht

/-- Negative feedback is a frustration exactly when there is any. -/
theorem empathy_feedback_frustration_iff (xs : List EmInt) :
    (∃ f ∈ emFrustrations xs, f.src = none) ↔ 1 ≤ (emNegTimes xs).length := by
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_dedup_mem,
    decide_eq_true_eq, em_when_mem]
  constructor
  · rintro ⟨f, (⟨a, _, rfl⟩ | ⟨h, _⟩), hf⟩
    · simp at hf
    · exact h
  · intro h
    exact ⟨_, Or.inr ⟨h, rfl⟩, rfl⟩

/-- The frustration of negative feedback says how many there were, and is high from three,
medium at two, low at one. -/
theorem empathy_feedback_frustration_counts (xs : List EmInt) (f : EmFr)
    (h : f ∈ emFrustrations xs) (ht : f.src = none) :
    f.n = (emNegTimes xs).length ∧ f.sev = emFbSev f.n ∧ 1 ≤ f.n := by
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_dedup_mem,
    decide_eq_true_eq, em_when_mem] at h
  rcases h with ⟨a, _, rfl⟩ | ⟨h, rfl⟩
  · simp at ht
  · exact ⟨rfl, rfl, h⟩

/-- More of the same never makes a frustration less severe. -/
theorem empathy_severity_monotone (a b : Nat) (h : a ≤ b) :
    emErrSev a ≤ emErrSev b ∧ emFbSev a ≤ emFbSev b := by
  simp only [emErrSev, emFbSev]
  constructor <;> (split <;> split <;> (try split) <;> (try split) <;> omega)

/-- A severity is low, medium or high. -/
theorem empathy_severity_in_range (xs : List EmInt) (f : EmFr) (h : f ∈ emFrustrations xs) :
    1 ≤ f.sev ∧ f.sev ≤ 3 := by
  have he : ∀ n, 1 ≤ emErrSev n ∧ emErrSev n ≤ 3 := by
    intro n; simp only [emErrSev]; split <;> (try split) <;> omega
  have hf : ∀ n, 1 ≤ emFbSev n ∧ emFbSev n ≤ 3 := by
    intro n; simp only [emFbSev]; split <;> (try split) <;> omega
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_when_mem] at h
  rcases h with ⟨a, _, rfl⟩ | ⟨_, rfl⟩
  · exact he _
  · exact hf _

/-- No error type is a frustration twice, and the negative feedback is one frustration. -/
theorem empathy_one_frustration_per_source (xs : List EmInt) :
    ((emFrustrations xs).map (·.src)).Nodup := by
  simp only [emFrustrations, List.map_append, List.map_map]
  refine List.nodup_append.2 ⟨?_, ?_, ?_⟩
  · have hn : ((emDedup (emErrs xs)).filter fun t => decide (2 ≤ (emErrs xs).count t)).Nodup :=
      (em_dedup_nodup _).sublist List.filter_sublist
    exact List.Pairwise.map _ (fun a b hab => by simpa using hab) hn
  · simp only [emWhen]
    split <;> simp
  · intro a ha b hb
    simp only [List.mem_map, Function.comp_apply] at ha
    obtain ⟨t, _, rfl⟩ := ha
    simp only [emWhen] at hb
    split at hb
    · simp only [List.map_cons, List.map_nil, List.mem_cons, List.not_mem_nil, or_false] at hb
      subst hb
      simp
    · simp at hb

/-! ### Needs and recommendations -/

theorem em_insert_perm {α : Type} (key : α → Nat) (x : α) : ∀ ys : List α, (emInsert key x ys).Perm (x :: ys)
  | [] => by simp [emInsert]
  | y :: ys => by
    simp only [emInsert]
    split
    · exact List.Perm.refl _
    · exact ((em_insert_perm key x ys).cons y).trans (List.Perm.swap x y ys)

theorem em_fold_perm {α : Type} (key : α → Nat) : ∀ (xs acc : List α),
    (xs.foldl (fun acc x => emInsert key x acc) acc).Perm (xs ++ acc)
  | [], acc => by simp
  | x :: xs, acc => by
    simp only [List.foldl_cons, List.cons_append]
    exact (em_fold_perm key xs (emInsert key x acc)).trans
      (((em_insert_perm key x acc).append_left xs).trans List.perm_middle)

theorem em_sort_perm {α : Type} (key : α → Nat) (xs : List α) : (emSort key xs).Perm xs := by
  have h := em_fold_perm key xs []
  simpa [emSort] using h

theorem em_insert_sorted {α : Type} (key : α → Nat) (x : α) : ∀ ys : List α,
    ys.Pairwise (fun a b => key a ≥ key b) → (emInsert key x ys).Pairwise (fun a b => key a ≥ key b)
  | [], _ => by simp [emInsert]
  | y :: ys, h => by
    simp only [emInsert]
    obtain ⟨hy, hys⟩ := List.pairwise_cons.mp h
    split
    · refine List.pairwise_cons.mpr ⟨fun z hz => ?_, h⟩
      rcases List.mem_cons.mp hz with rfl | hz
      · omega
      · have := hy z hz; omega
    · refine List.pairwise_cons.mpr ⟨fun z hz => ?_, em_insert_sorted key x ys hys⟩
      rcases List.mem_cons.mp ((em_insert_perm key x ys).mem_iff.1 hz) with rfl | hz
      · omega
      · exact hy z hz

theorem em_fold_sorted {α : Type} (key : α → Nat) : ∀ (xs acc : List α),
    acc.Pairwise (fun a b => key a ≥ key b) →
    (xs.foldl (fun acc x => emInsert key x acc) acc).Pairwise (fun a b => key a ≥ key b)
  | [], _, h => by simpa using h
  | x :: xs, acc, h => by
    simp only [List.foldl_cons]
    exact em_fold_sorted key xs _ (em_insert_sorted key x acc h)

theorem em_sort_sorted {α : Type} (key : α → Nat) (xs : List α) :
    (emSort key xs).Pairwise (fun a b => key a ≥ key b) :=
  em_fold_sorted key xs [] List.Pairwise.nil

theorem em_raw_mem (xs : List EmInt) (n : EmNeed) : n ∈ emRaw xs ↔
    (emExpertise xs = 0 ∧ n = ⟨0, 9, none⟩) ∨
    (∃ f ∈ emFrustrations xs, 2 ≤ f.sev ∧ n = ⟨1, if 3 ≤ f.sev then 9 else 7, some f⟩) ∨
    ((2 ≤ emExpertise xs ∧ 2 ≤ (emQueries xs).count 2) ∧ n = ⟨2, 8, none⟩) ∨
    ((emExpertise xs = 1 ∧ 3 ≤ (emQueries xs).count 0) ∧ n = ⟨3, 6, none⟩) := by
  simp only [emRaw, List.mem_append, em_when_mem, List.mem_map, List.mem_filter, decide_eq_true_eq]
  constructor
  · rintro (((h | ⟨f, ⟨hf, hs⟩, rfl⟩) | h) | h)
    · exact Or.inl h
    · exact Or.inr (Or.inl ⟨f, hf, hs, rfl⟩)
    · exact Or.inr (Or.inr (Or.inl h))
    · exact Or.inr (Or.inr (Or.inr h))
  · rintro (h | ⟨f, hf, hs, rfl⟩ | h | h)
    · exact Or.inl (Or.inl (Or.inl h))
    · exact Or.inl (Or.inl (Or.inr ⟨f, ⟨hf, hs⟩, rfl⟩))
    · exact Or.inl (Or.inr h)
    · exact Or.inr h

theorem em_needs_mem (xs : List EmInt) (n : EmNeed) : n ∈ emNeeds xs ↔ n ∈ emRaw xs :=
  (em_sort_perm _ _).mem_iff

/-- The needs come most certain first. -/
theorem empathy_needs_ranked (xs : List EmInt) : (emNeeds xs).Pairwise (fun a b => a.conf ≥ b.conf) :=
  em_sort_sorted _ _

/-- Guidance is a need exactly when the user is a novice. -/
theorem empathy_guidance_iff_novice (xs : List EmInt) :
    (∃ n ∈ emNeeds xs, n.kind = 0) ↔ emExpertise xs = 0 := by
  simp only [em_needs_mem, em_raw_mem]
  constructor
  · rintro ⟨n, (⟨h, _⟩ | ⟨f, _, _, rfl⟩ | ⟨_, rfl⟩ | ⟨_, rfl⟩), hk⟩
    · exact h
    · simp at hk
    · simp at hk
    · simp at hk
  · intro h
    exact ⟨_, Or.inl ⟨h, rfl⟩, rfl⟩

/-- A frustration gets a recovery need exactly when it is medium or high: a low one gets none. -/
theorem empathy_recovery_exact (xs : List EmInt) (f : EmFr) :
    (∃ n ∈ emNeeds xs, n.fr = some f) ↔ f ∈ emFrustrations xs ∧ 2 ≤ f.sev := by
  simp only [em_needs_mem, em_raw_mem]
  constructor
  · rintro ⟨n, (⟨_, rfl⟩ | ⟨g, hg, hs, rfl⟩ | ⟨_, rfl⟩ | ⟨_, rfl⟩), hk⟩
    · simp at hk
    · simp only [Option.some.injEq] at hk
      subst hk
      exact ⟨hg, hs⟩
    · simp at hk
    · simp at hk
  · rintro ⟨hf, hs⟩
    exact ⟨_, Or.inr (Or.inl ⟨f, hf, hs, rfl⟩), rfl⟩

/-- A recovery need is as certain as its frustration is severe: nine tenths for a high one, seven
for a medium one. No other need answers a frustration. -/
theorem empathy_recovery_confidence (xs : List EmInt) (n : EmNeed) (f : EmFr) (h : n ∈ emNeeds xs)
    (hf : n.fr = some f) : n.kind = 1 ∧ n.conf = if 3 ≤ f.sev then 9 else 7 := by
  rw [em_needs_mem, em_raw_mem] at h
  rcases h with ⟨_, rfl⟩ | ⟨g, _, _, rfl⟩ | ⟨_, rfl⟩ | ⟨_, rfl⟩
  · simp at hf
  · simp only [Option.some.injEq] at hf
    subst hf
    exact ⟨rfl, rfl⟩
  · simp at hf
  · simp at hf

/-- Advanced tools are a need exactly when the user is advanced or expert and asked two complex queries. -/
theorem empathy_advanced_need_iff (xs : List EmInt) :
    (∃ n ∈ emNeeds xs, n.kind = 2) ↔ 2 ≤ emExpertise xs ∧ 2 ≤ (emQueries xs).count 2 := by
  simp only [em_needs_mem, em_raw_mem]
  constructor
  · rintro ⟨n, (⟨_, rfl⟩ | ⟨f, _, _, rfl⟩ | ⟨h, _⟩ | ⟨_, rfl⟩), hk⟩
    · simp at hk
    · simp at hk
    · exact h
    · simp at hk
  · intro h
    exact ⟨_, Or.inr (Or.inr (Or.inl ⟨h, rfl⟩)), rfl⟩

/-- Simplification is a need exactly when the user is intermediate and asked three simple queries. -/
theorem empathy_simplification_need_iff (xs : List EmInt) :
    (∃ n ∈ emNeeds xs, n.kind = 3) ↔ emExpertise xs = 1 ∧ 3 ≤ (emQueries xs).count 0 := by
  simp only [em_needs_mem, em_raw_mem]
  constructor
  · rintro ⟨n, (⟨_, rfl⟩ | ⟨f, _, _, rfl⟩ | ⟨_, rfl⟩ | ⟨h, _⟩), hk⟩
    · simp at hk
    · simp at hk
    · simp at hk
    · exact h
  · intro h
    exact ⟨_, Or.inr (Or.inr (Or.inr ⟨h, rfl⟩)), rfl⟩

/-- Guidance, advanced tools and simplification never come together: each is for another expertise. -/
theorem empathy_one_need_from_expertise (xs : List EmInt) (a b : EmNeed) (ha : a ∈ emNeeds xs)
    (hb : b ∈ emNeeds xs) (hak : a.kind ≠ 1) (hbk : b.kind ≠ 1) : a = b := by
  rw [em_needs_mem, em_raw_mem] at ha hb
  rcases ha with ⟨h1, rfl⟩ | ⟨f, _, _, rfl⟩ | ⟨⟨h1, _⟩, rfl⟩ | ⟨⟨h1, _⟩, rfl⟩ <;>
    rcases hb with ⟨h2, rfl⟩ | ⟨g, _, _, rfl⟩ | ⟨⟨h2, _⟩, rfl⟩ | ⟨⟨h2, _⟩, rfl⟩ <;>
    first
      | rfl
      | exact absurd rfl hak
      | exact absurd rfl hbk
      | omega

/-- A confidence is from six to nine tenths. -/
theorem empathy_confidence_in_range (xs : List EmInt) (n : EmNeed) (h : n ∈ emNeeds xs) :
    6 ≤ n.conf ∧ n.conf ≤ 9 := by
  rw [em_needs_mem, em_raw_mem] at h
  rcases h with ⟨_, rfl⟩ | ⟨f, _, _, rfl⟩ | ⟨_, rfl⟩ | ⟨_, rfl⟩
  · simp
  · simp only; split <;> omega
  · simp
  · simp

/-- A more certain need never has a lower priority. -/
theorem empathy_priority_monotone (a b : Nat) (h : a ≤ b) : emPriority a ≤ emPriority b := by
  simp only [emPriority]
  split <;> split <;> (try split) <;> (try split) <;> (try split) <;> (try split) <;> omega

/-- No need has the priority low: the least certain need is of medium priority. -/
theorem empathy_priority_never_low (xs : List EmInt) (n : EmNeed) (h : n ∈ emNeeds xs) :
    1 ≤ emPriority n.conf := by
  have hr := empathy_confidence_in_range xs n h
  simp only [emPriority]
  split
  · omega
  · split
    · omega
    · split <;> omega

/-- No more recommendations are made than the cap. -/
theorem empathy_recommendations_capped (cap : Nat) (xs : List EmInt) : (emRecs cap xs).length ≤ cap := by
  simp only [emRecs, List.length_take]; omega

/-- The recommendations come most certain first. -/
theorem empathy_recommendations_ranked (cap : Nat) (xs : List EmInt) :
    (emRecs cap xs).Pairwise (fun a b => a.conf ≥ b.conf) :=
  (empathy_needs_ranked xs).sublist (List.take_sublist _ _)

/-- Every recommendation is made for a need. -/
theorem empathy_recommendations_are_needs (cap : Nat) (xs : List EmInt) (n : EmNeed)
    (h : n ∈ emRecs cap xs) : n ∈ emNeeds xs :=
  List.mem_of_mem_take h

/-- A need left without a recommendation is no more certain than any need that has one. -/
theorem empathy_recommendations_keep_most_certain (cap : Nat) (xs : List EmInt) (c : EmNeed)
    (hc : c ∈ emNeeds xs) (hout : c ∉ emRecs cap xs) : ∀ n ∈ emRecs cap xs, c.conf ≤ n.conf := by
  intro n hn
  have hsorted := empathy_needs_ranked xs
  rw [← List.take_append_drop cap (emNeeds xs)] at hc hsorted
  rcases List.mem_append.1 hc with h | h
  · exact absurd h hout
  · exact (List.pairwise_append.1 hsorted).2.2 n hn c h

/-- When the needs fit in the cap, each gets a recommendation. -/
theorem empathy_recommendations_all_when_room (cap : Nat) (xs : List EmInt)
    (h : (emNeeds xs).length ≤ cap) : emRecs cap xs = emNeeds xs := by
  simp only [emRecs]
  exact List.take_of_length_le h

/-! ### Seen first and last, and the profiles -/

theorem em_foldl_max_le : ∀ (xs : List Nat) (m k : Nat), xs.foldl max m ≤ k ↔ m ≤ k ∧ ∀ x ∈ xs, x ≤ k
  | [], m, k => by simp
  | y :: ys, m, k => by
    simp only [List.foldl_cons, em_foldl_max_le ys (max m y) k, List.mem_cons, forall_eq_or_imp,
      Nat.max_le, and_assoc]

theorem em_foldl_max_mem : ∀ (xs : List Nat) (m : Nat), xs.foldl max m = m ∨ xs.foldl max m ∈ xs
  | [], m => by simp
  | y :: ys, m => by
    simp only [List.foldl_cons, List.mem_cons]
    rcases em_foldl_max_mem ys (max m y) with h | h
    · rw [h]; omega
    · exact Or.inr (Or.inr h)

theorem em_foldl_min_le : ∀ (xs : List Nat) (m k : Nat), k ≤ xs.foldl min m ↔ k ≤ m ∧ ∀ x ∈ xs, k ≤ x
  | [], m, k => by simp
  | y :: ys, m, k => by
    simp only [List.foldl_cons, em_foldl_min_le ys (min m y) k, List.mem_cons, forall_eq_or_imp,
      Nat.le_min, and_assoc]

/-- No interaction of a user is later than when the user was seen last. -/
theorem empathy_last_seen_is_upper (xs : List EmInt) (i : EmInt) (h : i ∈ xs) : i.ts ≤ emLast xs :=
  ((em_foldl_max_le (xs.map (·.ts)) 0 (emLast xs)).1 (Nat.le_refl _)).2 i.ts (List.mem_map_of_mem h)

/-- When a user was seen last is the time of one of the interactions. -/
theorem empathy_last_seen_is_one (xs : List EmInt) (h : xs ≠ []) : ∃ i ∈ xs, i.ts = emLast xs := by
  rcases em_foldl_max_mem (xs.map (·.ts)) 0 with h0 | h0
  · cases xs with
    | nil => exact absurd rfl h
    | cons y ys =>
      have hy := empathy_last_seen_is_upper (y :: ys) y (by simp)
      refine ⟨y, by simp, ?_⟩
      simp only [emLast] at hy ⊢
      omega
  · obtain ⟨i, hi, he⟩ := List.mem_map.1 h0
    exact ⟨i, hi, he⟩

/-- No interaction of a user is earlier than when the user was seen first. -/
theorem empathy_first_seen_is_lower (xs : List EmInt) (i : EmInt) (h : i ∈ xs) : emFirst xs ≤ i.ts := by
  cases xs with
  | nil => simp at h
  | cons y ys =>
    have hm := (em_foldl_min_le (ys.map (·.ts)) y.ts (emFirst (y :: ys))).1 (by simp [emFirst])
    rcases List.mem_cons.1 h with rfl | h
    · exact hm.1
    · exact hm.2 i.ts (List.mem_map_of_mem h)

/-- A frustration was last seen no later than its user. -/
theorem empathy_frustration_seen_before_user (xs : List EmInt) (f : EmFr) (h : f ∈ emFrustrations xs) :
    f.last ≤ emLast xs := by
  have hu : ∀ i ∈ xs, i.ts ≤ emLast xs := empathy_last_seen_is_upper xs
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_when_mem] at h
  rcases h with ⟨t, _, rfl⟩ | ⟨_, rfl⟩
  · refine (em_foldl_max_le _ 0 _).2 ⟨Nat.zero_le _, fun x hx => ?_⟩
    simp only [emErrTimes, List.mem_filterMap] at hx
    obtain ⟨i, hi, he⟩ := hx
    split at he
    · split at he
      · simp only [Option.some.injEq] at he; subst he; exact hu i hi
      · simp at he
    · simp at he
  · refine (em_foldl_max_le _ 0 _).2 ⟨Nat.zero_le _, fun x hx => ?_⟩
    simp only [emNegTimes, List.mem_filterMap] at hx
    obtain ⟨i, hi, he⟩ := hx
    split at he
    · simp only [Option.some.injEq] at he; subst he; exact hu i hi
    · simp at he

/-- A user has a profile exactly when the user was observed and at least `th` interactions are kept. -/
theorem empathy_profiles_exact (depth th : Nat) (obs : List (Nat × EmInt)) (u : Nat) :
    u ∈ emProfiles depth th obs ↔ u ∈ obs.map (·.1) ∧ th ≤ (emOf depth obs u).length := by
  simp only [emProfiles, (em_sort_perm _ _).mem_iff, emProfiled, List.mem_filter, emUsers, em_dedup_mem,
    decide_eq_true_eq]

/-- No user has two profiles. -/
theorem empathy_one_profile_per_user (depth th : Nat) (obs : List (Nat × EmInt)) :
    (emProfiles depth th obs).Nodup :=
  (em_sort_perm _ _).nodup_iff.2 ((em_dedup_nodup _).sublist List.filter_sublist)

/-- The profiles come the user seen last first. -/
theorem empathy_profiles_ranked (depth th : Nat) (obs : List (Nat × EmInt)) :
    (emProfiles depth th obs).Pairwise
      (fun a b => emLast (emOf depth obs a) ≥ emLast (emOf depth obs b)) :=
  em_sort_sorted _ _

/-- A user never observed has nothing kept, and with a threshold of at least one, no profile. -/
theorem empathy_unseen_has_no_profile (depth th : Nat) (obs : List (Nat × EmInt)) (u : Nat)
    (h : u ∉ obs.map (·.1)) : emOf depth obs u = [] ∧ u ∉ emProfiles depth th obs := by
  refine ⟨?_, fun hp => h ((empathy_profiles_exact depth th obs u).1 hp).1⟩
  have hf : (obs.filter fun o => o.1 == u) = [] := by
    refine List.filter_eq_nil_iff.2 fun o ho => ?_
    intro he
    exact h (List.mem_map.2 ⟨o, ho, by simpa using he⟩)
  simp [emOf, emKeep, hf]

end empathy

-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)

/-! ## narrative: to be written -/

section narrative

end narrative

end Uncode.L10
