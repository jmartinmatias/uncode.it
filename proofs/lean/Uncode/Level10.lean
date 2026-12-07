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

/-! ## empathy: to be written -/

section empathy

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
