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

/-- If the decisions so far are numbered 1 to n, tracing one more numbers it n + 1: the numbers
stay 1, 2, 3 in the order traced, so no two share a number. -/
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

/-- A destination is counted no more often than there are navigations, so a confidence taken as
that count over the number of navigations is at most 1. -/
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

/-- A user never observed has nothing kept and no profile, whatever the threshold. -/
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

/-! ## narrative: the chapters of the events chronicled, cut where a shift comes; the arcs, each with
the words of its origin, its heading and its destination; the arcs that drift, whose heading has
more words outside the mission than the threshold allows, and since which events; and how much of
a period fits an arc. Events, arcs and words are numbers, a time is a number, and a deviation, a
coherence and the threshold are fractions. -/

section narrative

/-- An event: its id, its time, and whether it is a shift. -/
structure NaEvent where
  id : Nat
  time : Nat
  shift : Bool
deriving DecidableEq, Repr

/-- The events in the order of their time; those of the same time stay in the order given. -/
def naByTime (evs : List NaEvent) : List NaEvent := evs.mergeSort fun a b => decide (a.time ≤ b.time)

/-- The events cut into chapters, `cur` being the chapter still open: a shift starts a new chapter
when the open one has at least `min` events, and joins it otherwise. -/
def naSplit (min : Nat) : List NaEvent → List NaEvent → List (List NaEvent)
  | [], cur => if cur = [] then [] else [cur]
  | e :: rest, cur =>
    if e.shift = true ∧ cur ≠ [] ∧ min ≤ cur.length then cur :: naSplit min rest [e]
    else naSplit min rest (cur ++ [e])

/-- The chapters of the events chronicled, the oldest first. -/
def naChapters (min : Nat) (evs : List NaEvent) : List (List NaEvent) := naSplit min (naByTime evs) []

theorem na_split_flatten (min : Nat) : ∀ (evs cur : List NaEvent), (naSplit min evs cur).flatten = cur ++ evs
  | [], cur => by
    by_cases h : cur = [] <;> simp [naSplit, h]
  | e :: rest, cur => by
    unfold naSplit
    split
    · simp [na_split_flatten min rest [e]]
    · simp [na_split_flatten min rest (cur ++ [e])]

theorem na_split_no_empty (min : Nat) : ∀ (evs cur : List NaEvent), ∀ c ∈ naSplit min evs cur, c ≠ []
  | [], cur => by
    by_cases h : cur = [] <;> simp [naSplit, h]
  | e :: rest, cur => by
    unfold naSplit
    split
    · next h =>
      intro c hc
      rcases List.mem_cons.1 hc with rfl | hc
      · exact h.2.1
      · exact na_split_no_empty min rest [e] c hc
    · exact na_split_no_empty min rest (cur ++ [e])

theorem na_split_first (min : Nat) : ∀ (evs cur : List NaEvent), cur ≠ [] →
    ∃ f t, naSplit min evs cur = f :: t ∧ f.head? = cur.head?
  | [], cur, h => ⟨cur, [], by simp [naSplit, h], rfl⟩
  | e :: rest, cur, h => by
    unfold naSplit
    split
    · exact ⟨cur, _, rfl, rfl⟩
    · obtain ⟨f, t, h1, h2⟩ := na_split_first min rest (cur ++ [e]) (by simp)
      refine ⟨f, t, h1, ?_⟩
      rw [h2]
      cases cur with
      | nil => exact absurd rfl h
      | cons x xs => rfl

theorem na_split_later_start (min : Nat) : ∀ (evs cur : List NaEvent), ∀ c ∈ (naSplit min evs cur).tail,
    ∃ e r, c = e :: r ∧ e.shift = true
  | [], cur => by
    by_cases h : cur = [] <;> simp [naSplit, h]
  | e :: rest, cur => by
    unfold naSplit
    split
    · next h =>
      intro c hc
      obtain ⟨f, t, h1, h2⟩ := na_split_first min rest [e] (by simp)
      have ih := na_split_later_start min rest [e]
      rw [h1] at ih
      simp only [List.tail_cons] at hc ih
      rw [h1] at hc
      rcases List.mem_cons.1 hc with rfl | hc
      · cases c with
        | nil => simp at h2
        | cons x xs =>
          simp only [List.head?_cons, Option.some.injEq] at h2
          exact ⟨x, xs, rfl, h2 ▸ h.1⟩
      · exact ih c hc
    · exact na_split_later_start min rest (cur ++ [e])

theorem na_split_closed_long (min : Nat) : ∀ (evs cur : List NaEvent), ∀ c ∈ (naSplit min evs cur).dropLast,
    min ≤ c.length
  | [], cur => by
    by_cases h : cur = [] <;> simp [naSplit, h]
  | e :: rest, cur => by
    unfold naSplit
    split
    · next h =>
      intro c hc
      obtain ⟨f, t, h1, _⟩ := na_split_first min rest [e] (by simp)
      rw [List.dropLast_cons_of_ne_nil (by simp [h1])] at hc
      rcases List.mem_cons.1 hc with rfl | hc
      · exact h.2.2
      · exact na_split_closed_long min rest [e] c hc
    · exact na_split_closed_long min rest (cur ++ [e])

/-- No shift sits inside the list after at least `min` events. -/
def NaTight (min : Nat) (c : List NaEvent) : Prop :=
  ∀ pre e post, c = pre ++ e :: post → pre ≠ [] → e.shift = true → pre.length < min

theorem na_split_tight (min : Nat) : ∀ (evs cur : List NaEvent), NaTight min cur →
    ∀ c ∈ naSplit min evs cur, NaTight min c
  | [], cur, hg => by
    by_cases h : cur = []
    · simp [naSplit, h]
    · simp only [naSplit, h, if_false, List.mem_singleton]
      rintro c rfl
      exact hg
  | e :: rest, cur, hg => by
    unfold naSplit
    split
    · intro c hc
      rcases List.mem_cons.1 hc with rfl | hc
      · exact hg
      · refine na_split_tight min rest [e] ?_ c hc
        intro pre x post hx hpre _
        have hl := congrArg List.length hx
        cases pre with
        | nil => exact absurd rfl hpre
        | cons p ps => simp at hl
    · next hno =>
      refine na_split_tight min rest (cur ++ [e]) ?_
      intro pre x post hx hpre hshift
      rcases List.eq_nil_or_concat post with rfl | ⟨L, b, rfl⟩
      · have hx' : cur ++ [e] = pre ++ [x] := hx
        obtain ⟨h1, h2⟩ := List.append_inj' hx' rfl
        have h3 : e = x := by simpa using h2
        subst h1 h3
        exact Nat.lt_of_not_le fun hle => hno ⟨hshift, hpre, hle⟩
      · have hx' : cur ++ [e] = (pre ++ x :: L) ++ [b] := by simpa using hx
        obtain ⟨h1, _⟩ := List.append_inj' hx' rfl
        exact hg pre x L h1 hpre hshift

/-- The chapters, one after the other, are the events in the order of their time: no event is left
out and none is added. -/
theorem narrative_chapters_keep_every_event (min : Nat) (evs : List NaEvent) :
    (naChapters min evs).flatten = naByTime evs := by
  simp [naChapters, na_split_flatten]

/-- Every event chronicled is in the chapters as often as it was given: the chapters, read in
order, are the events rearranged. -/
theorem narrative_chapters_hold_the_events (min : Nat) (evs : List NaEvent) :
    (naChapters min evs).flatten.Perm evs := by
  rw [narrative_chapters_keep_every_event]
  exact List.mergeSort_perm _ _

/-- Read from the first chapter to the last, no event comes before an earlier one. -/
theorem narrative_chapters_in_time_order (min : Nat) (evs : List NaEvent) :
    (naChapters min evs).flatten.Pairwise fun a b => a.time ≤ b.time := by
  rw [narrative_chapters_keep_every_event]
  have h := List.pairwise_mergeSort (le := fun (a b : NaEvent) => decide (a.time ≤ b.time))
    (fun a b c hab hbc => by simp only [decide_eq_true_eq] at *; omega)
    (fun a b => by simp only [Bool.or_eq_true, decide_eq_true_eq]; omega) evs
  simpa [naByTime] using h

/-- No chapter is empty. -/
theorem narrative_no_empty_chapter (min : Nat) (evs : List NaEvent) : ∀ c ∈ naChapters min evs, c ≠ [] :=
  na_split_no_empty min _ []

/-- Every chapter after the first starts with a shift. -/
theorem narrative_later_chapter_starts_with_shift (min : Nat) (evs : List NaEvent) :
    ∀ c ∈ (naChapters min evs).tail, ∃ e r, c = e :: r ∧ e.shift = true :=
  na_split_later_start min _ []

/-- Every chapter but the last has at least `min` events. -/
theorem narrative_closed_chapter_long_enough (min : Nat) (evs : List NaEvent) :
    ∀ c ∈ (naChapters min evs).dropLast, min ≤ c.length :=
  na_split_closed_long min _ []

/-- A shift that is inside a chapter, not at its start, came when the chapter had fewer than `min`
events. So a shift that comes when the chapter has `min` events always starts a chapter. -/
theorem narrative_shift_inside_came_early (min : Nat) (evs : List NaEvent) (c pre post : List NaEvent)
    (e : NaEvent) (hc : c ∈ naChapters min evs) (h : c = pre ++ e :: post) (hpre : pre ≠ [])
    (hs : e.shift = true) : pre.length < min :=
  na_split_tight min _ [] (fun _ _ _ h _ _ => absurd h (by simp)) c hc pre e post h hpre hs

theorem na_split_no_shift (min : Nat) : ∀ (evs cur : List NaEvent), (∀ e ∈ evs, e.shift = false) →
    cur ++ evs ≠ [] → naSplit min evs cur = [cur ++ evs]
  | [], cur, _, hne => by
    have : cur ≠ [] := by simpa using hne
    simp [naSplit, this]
  | e :: rest, cur, h, _ => by
    have he : e.shift = false := h e (by simp)
    unfold naSplit
    rw [if_neg (by simp [he])]
    rw [na_split_no_shift min rest (cur ++ [e]) (fun x hx => h x (by simp [hx])) (by simp)]
    simp

/-- With no shift among the events, there is one chapter and it holds them all. -/
theorem narrative_no_shift_one_chapter (min : Nat) (evs : List NaEvent) (h : ∀ e ∈ evs, e.shift = false)
    (hne : evs ≠ []) : naChapters min evs = [naByTime evs] := by
  have hp : (naByTime evs).Perm evs := List.mergeSort_perm _ _
  have h1 : naSplit min (naByTime evs) [] = [[] ++ naByTime evs] :=
    na_split_no_shift min (naByTime evs) [] (fun e he => h e (hp.mem_iff.1 he))
      (by
        intro h0
        have h2 : naByTime evs = [] := by simpa using h0
        rw [h2] at hp
        exact hne hp.symm.eq_nil)
  simpa [naChapters] using h1

/-- With no event there is no chapter. -/
theorem narrative_no_event_no_chapter (min : Nat) : naChapters min [] = [] := by
  simp only [naChapters, naByTime, List.mergeSort_nil]
  simp [naSplit]

/-- Whether an arc is still followed, or closed as completed or as abandoned. -/
inductive NaStatus where
  | active
  | completed
  | abandoned
deriving DecidableEq, Repr

/-- An event put on an arc, with the words of where the arc was heading after it. -/
structure NaStep where
  event : Nat
  words : List Nat
deriving DecidableEq, Repr

/-- An arc: the words of its origin and of its destination, its steps and its status. -/
structure NaArc where
  id : Nat
  origin : List Nat
  destination : List Nat
  steps : List NaStep
  status : NaStatus
deriving DecidableEq, Repr

/-- The words of the mission of an arc: those of its origin and of its destination. -/
def naMission (a : NaArc) : List Nat := a.origin ++ a.destination

/-- The words of where the arc is heading: those of its last step, or of its origin. -/
def naHeading (a : NaArc) : List Nat :=
  match a.steps.getLast? with
  | some s => s.words
  | none => a.origin

/-- The words of `ws`, each once, that are not words of the mission. -/
def naStray (mission ws : List Nat) : List Nat := (L9.trDedup ws).filter fun w => !mission.contains w

/-- The deviation of `ws` from the mission, as a fraction: the stray words over all the words. -/
def naDev (mission ws : List Nat) : Nat × Nat := ((naStray mission ws).length, (L9.trDedup ws).length)

/-- Whether the fraction `x` is above the threshold `tn / td`. -/
def naOver (tn td : Nat) (x : Nat × Nat) : Bool := decide (tn * x.2 < x.1 * td)

/-- Whether the words `ws` are off the mission of the arc. -/
def naOff (tn td : Nat) (a : NaArc) (ws : List Nat) : Bool := naOver tn td (naDev (naMission a) ws)

/-- Whether the arc drifts: it is active and its heading is off its mission. -/
def naDrifting (tn td : Nat) (a : NaArc) : Bool := a.status == .active && naOff tn td a (naHeading a)

/-- The arcs that drift, in the order of the arcs. -/
def naDrifts (tn td : Nat) (arcs : List NaArc) : List NaArc := arcs.filter (naDrifting tn td)

/-- The last unbroken run of steps that are off the mission. -/
def naCauseSteps (tn td : Nat) (a : NaArc) : List NaStep :=
  (a.steps.reverse.takeWhile fun s => naOff tn td a s.words).reverse

/-- The events of that run: since when the arc is off its mission. -/
def naCauses (tn td : Nat) (a : NaArc) : List Nat := (naCauseSteps tn td a).map (·.event)

/-- The severity of a deviation: 2 (high) above 4/5, 1 (medium) above 3/5, else 0 (low). -/
def naSeverity (x : Nat × Nat) : Nat := if 4 * x.2 < 5 * x.1 then 2 else if 3 * x.2 < 5 * x.1 then 1 else 0

/-- A word is stray exactly when it is a word of the heading and not a word of the mission. -/
theorem narrative_stray_exact (mission ws : List Nat) (w : Nat) :
    w ∈ naStray mission ws ↔ w ∈ ws ∧ w ∉ mission := by
  simp [naStray, L9.tr_dedup_mem]

/-- No stray word is listed twice. -/
theorem narrative_stray_once (mission ws : List Nat) : (naStray mission ws).Nodup :=
  (L9.tr_dedup_nodup ws).sublist List.filter_sublist

/-- A deviation is from 0 to 1: the stray words are never more than the words. -/
theorem narrative_deviation_bounded (mission ws : List Nat) : (naDev mission ws).1 ≤ (naDev mission ws).2 := by
  simp only [naDev, naStray]
  exact List.length_filter_le _ _

/-- The deviation is 0 exactly when every word of the heading is a word of the mission. -/
theorem narrative_no_deviation_exact (mission ws : List Nat) :
    (naDev mission ws).1 = 0 ↔ ∀ w ∈ ws, w ∈ mission := by
  simp only [naDev, List.length_eq_zero_iff]
  constructor
  · intro h w hw
    apply Classical.byContradiction
    intro hn
    have : w ∈ naStray mission ws := (narrative_stray_exact mission ws w).2 ⟨hw, hn⟩
    rw [h] at this
    exact absurd this (by simp)
  · intro h
    apply List.eq_nil_iff_forall_not_mem.2
    intro w hw
    obtain ⟨h1, h2⟩ := (narrative_stray_exact mission ws w).1 hw
    exact h2 (h w h1)

theorem na_over_zero (tn td : Nat) (x : Nat × Nat) (h : x.1 = 0) : naOver tn td x = false := by
  simp [naOver, h]

/-- An arc whose heading has only words of its mission does not drift, whatever the threshold. -/
theorem narrative_on_mission_never_drifts (tn td : Nat) (a : NaArc)
    (h : ∀ w ∈ naHeading a, w ∈ naMission a) : naDrifting tn td a = false := by
  simp [naDrifting, naOff, na_over_zero tn td _ ((narrative_no_deviation_exact _ _).2 h)]

/-- An arc with no event on it does not drift: it is heading where it started. -/
theorem narrative_new_arc_does_not_drift (tn td : Nat) (a : NaArc) (h : a.steps = []) :
    naDrifting tn td a = false := by
  apply narrative_on_mission_never_drifts
  intro w hw
  simp only [naHeading, h, List.getLast?_nil] at hw
  simp [naMission, hw]

/-- The drifts are exactly the active arcs whose deviation is above the threshold. -/
theorem narrative_drift_exact (tn td : Nat) (arcs : List NaArc) (a : NaArc) :
    a ∈ naDrifts tn td arcs ↔ a ∈ arcs ∧ a.status = .active ∧
      tn * (naDev (naMission a) (naHeading a)).2 < (naDev (naMission a) (naHeading a)).1 * td := by
  simp [naDrifts, naDrifting, naOff, naOver]

/-- An arc that is completed or abandoned is never among the drifts. -/
theorem narrative_closed_arc_never_drifts (tn td : Nat) (arcs : List NaArc) (a : NaArc)
    (h : a.status ≠ .active) : a ∉ naDrifts tn td arcs := fun hm =>
  h ((narrative_drift_exact tn td arcs a).1 hm).2.1

/-- With a threshold of 1 or more, nothing drifts. -/
theorem narrative_threshold_one_no_drift (tn td : Nat) (arcs : List NaArc) (h : td ≤ tn) :
    naDrifts tn td arcs = [] := by
  apply List.eq_nil_iff_forall_not_mem.2
  intro a ha
  have h1 := ((narrative_drift_exact tn td arcs a).1 ha).2.2
  have h2 := narrative_deviation_bounded (naMission a) (naHeading a)
  have h3 : (naDev (naMission a) (naHeading a)).1 * td ≤ (naDev (naMission a) (naHeading a)).2 * tn :=
    Nat.mul_le_mul h2 h
  rw [Nat.mul_comm tn] at h1
  omega

/-- Under a lower threshold every drift is still a drift. -/
theorem narrative_lower_threshold_keeps_drifts (tn tn' td : Nat) (arcs : List NaArc) (a : NaArc)
    (h : tn' ≤ tn) (ha : a ∈ naDrifts tn td arcs) : a ∈ naDrifts tn' td arcs := by
  rw [narrative_drift_exact] at ha ⊢
  refine ⟨ha.1, ha.2.1, Nat.lt_of_le_of_lt (Nat.mul_le_mul_right _ h) ha.2.2⟩

theorem na_take_while_all (p : NaStep → Bool) : ∀ (l : List NaStep) (x : NaStep), x ∈ l.takeWhile p → p x = true
  | [], x, h => by simp at h
  | a :: l, x, h => by
    rw [List.takeWhile_cons] at h
    split at h
    · next hp =>
      rcases List.mem_cons.1 h with rfl | h
      · exact hp
      · exact na_take_while_all p l x h
    · simp at h

/-- Every cause is an event of the arc. -/
theorem narrative_causes_are_on_the_arc (tn td : Nat) (a : NaArc) :
    ∀ e ∈ naCauses tn td a, e ∈ a.steps.map (·.event) := by
  intro e he
  simp only [naCauses, naCauseSteps, List.mem_map, List.mem_reverse] at he ⊢
  obtain ⟨s, hs, rfl⟩ := he
  exact ⟨s, List.mem_reverse.1 ((List.takeWhile_sublist _).subset hs), rfl⟩

/-- Every step among the causes is off the mission. -/
theorem narrative_causes_are_all_off (tn td : Nat) (a : NaArc) :
    ∀ s ∈ naCauseSteps tn td a, naOff tn td a s.words = true := by
  intro s hs
  simp only [naCauseSteps, List.mem_reverse] at hs
  exact na_take_while_all _ _ s hs

/-- The causes are the end of the steps of the arc, and the step just before them, when there is
one, is on the mission: the run is whole. -/
theorem narrative_causes_are_the_whole_run (tn td : Nat) (a : NaArc) :
    ∃ pre, a.steps = pre ++ naCauseSteps tn td a ∧
      ∀ s, pre.getLast? = some s → naOff tn td a s.words = false := by
  refine ⟨(a.steps.reverse.dropWhile fun s => naOff tn td a s.words).reverse, ?_, ?_⟩
  · rw [naCauseSteps, ← List.reverse_append, List.takeWhile_append_dropWhile, List.reverse_reverse]
  · intro s hs
    rw [List.getLast?_reverse] at hs
    have h := List.head?_dropWhile_not (fun s => naOff tn td a s.words) a.steps.reverse
    rw [hs] at h
    simpa using h

/-- An arc that drifts has a cause: its last event is one. -/
theorem narrative_drift_has_a_cause (tn td : Nat) (a : NaArc) (h : naDrifting tn td a = true) :
    naCauses tn td a ≠ [] := by
  simp only [naDrifting, Bool.and_eq_true] at h
  rcases List.eq_nil_or_concat a.steps with h0 | ⟨L, s, hL⟩
  · have := narrative_new_arc_does_not_drift tn td a h0
    simp [naDrifting, h.1, h.2] at this
  · have hh : naHeading a = s.words := by simp [naHeading, hL]
    have hoff : naOff tn td a s.words = true := hh ▸ h.2
    simp [naCauses, naCauseSteps, hL, hoff]

/-- A severity is 0, 1 or 2, and it is 2 exactly when the deviation is above 4/5. -/
theorem narrative_severity_exact (x : Nat × Nat) :
    naSeverity x ≤ 2 ∧ (naSeverity x = 2 ↔ 4 * x.2 < 5 * x.1) ∧ (naSeverity x = 0 ↔ 5 * x.1 ≤ 3 * x.2) := by
  unfold naSeverity
  split
  · omega
  · split <;> omega

/-- What the narrative holds: the events chronicled, the arcs, and the number of the next arc. -/
structure NaState where
  events : List NaEvent
  arcs : List NaArc
  next : Nat

/-- A call that changes the narrative. -/
inductive NaOp where
  | chronicle (e : NaEvent)
  | track (origin destination : List Nat)
  | advance (arc event : Nat) (words : List Nat)
  | complete (arc : Nat)
  | abandon (arc : Nat)

/-- Whether an event of this id was chronicled. -/
def naKnown (s : NaState) (id : Nat) : Bool := s.events.any (·.id == id)

/-- Put the event on the arc `arc`, when that arc is active and does not have it. -/
def naPut (arc event : Nat) (words : List Nat) (a : NaArc) : NaArc :=
  if a.id = arc ∧ a.status = .active ∧ event ∉ a.steps.map (·.event) then
    { a with steps := a.steps ++ [⟨event, words⟩] }
  else a

/-- Close the arc `arc` with the status `st`, when it is active. -/
def naClose (arc : Nat) (st : NaStatus) (a : NaArc) : NaArc :=
  if a.id = arc ∧ a.status = .active then { a with status := st } else a

/-- One call. A call that is refused changes nothing. -/
def naStep (s : NaState) : NaOp → NaState
  | .chronicle e => if naKnown s e.id then s else { s with events := s.events ++ [e] }
  | .track o d => { s with arcs := s.arcs ++ [⟨s.next, o, d, [], .active⟩], next := s.next + 1 }
  | .advance arc event words => if naKnown s event then { s with arcs := s.arcs.map (naPut arc event words) } else s
  | .complete arc => { s with arcs := s.arcs.map (naClose arc .completed) }
  | .abandon arc => { s with arcs := s.arcs.map (naClose arc .abandoned) }

/-- The narrative after the calls, from an empty one. -/
def naRun (ops : List NaOp) : NaState := ops.foldl naStep ⟨[], [], 1⟩

/-- What holds of a narrative after any calls. -/
def NaOk (s : NaState) : Prop :=
  (s.events.map (·.id)).Nodup ∧ (s.arcs.map (·.id)).Nodup ∧ (∀ a ∈ s.arcs, a.id < s.next) ∧
  (∀ a ∈ s.arcs, (a.steps.map (·.event)).Nodup) ∧
  (∀ a ∈ s.arcs, ∀ st ∈ a.steps, st.event ∈ s.events.map (·.id))

theorem na_known_iff (s : NaState) (id : Nat) : naKnown s id = true ↔ id ∈ s.events.map (·.id) := by
  simp only [naKnown, List.any_eq_true, beq_iff_eq, List.mem_map]

theorem na_put_id (arc event : Nat) (words : List Nat) (a : NaArc) : (naPut arc event words a).id = a.id := by
  unfold naPut; split <;> rfl

theorem na_close_id (arc : Nat) (st : NaStatus) (a : NaArc) : (naClose arc st a).id = a.id := by
  unfold naClose; split <;> rfl

theorem na_close_steps (arc : Nat) (st : NaStatus) (a : NaArc) : (naClose arc st a).steps = a.steps := by
  unfold naClose; split <;> rfl

theorem na_map_ids (f : NaArc → NaArc) (hf : ∀ a, (f a).id = a.id) (arcs : List NaArc) :
    (arcs.map f).map (·.id) = arcs.map (·.id) := by
  induction arcs with
  | nil => rfl
  | cons a t ih => simp [hf a, ih]

theorem na_step_ok (s : NaState) (op : NaOp) (h : NaOk s) : NaOk (naStep s op) := by
  obtain ⟨h1, h2, h3, h4, h5⟩ := h
  cases op with
  | chronicle e =>
    simp only [naStep]
    split
    · exact ⟨h1, h2, h3, h4, h5⟩
    · next hk =>
      refine ⟨?_, h2, h3, h4, ?_⟩
      · have hk' : e.id ∉ s.events.map (·.id) := fun hm => hk ((na_known_iff s e.id).2 hm)
        rw [List.map_append, List.nodup_append]
        refine ⟨h1, by simp, ?_⟩
        intro a ha b hb
        simp only [List.map_cons, List.map_nil, List.mem_singleton] at hb
        subst hb
        exact fun hab => hk' (hab ▸ ha)
      · intro a ha st hst
        simp only [List.map_append, List.mem_append]
        exact Or.inl (h5 a ha st hst)
  | track o d =>
    simp only [naStep]
    refine ⟨h1, ?_, ?_, ?_, ?_⟩
    · rw [List.map_append, List.nodup_append]
      refine ⟨h2, by simp, ?_⟩
      intro x hx y hy
      simp only [List.map_cons, List.map_nil, List.mem_singleton] at hy
      subst hy
      obtain ⟨a, ha, rfl⟩ := List.mem_map.1 hx
      exact Nat.ne_of_lt (h3 a ha)
    · intro a ha
      rcases List.mem_append.1 ha with ha | ha
      · exact Nat.lt_succ_of_lt (h3 a ha)
      · simp only [List.mem_singleton] at ha
        subst ha
        exact Nat.lt_succ_self _
    · intro a ha
      rcases List.mem_append.1 ha with ha | ha
      · exact h4 a ha
      · simp only [List.mem_singleton] at ha
        subst ha
        simp
    · intro a ha st hst
      rcases List.mem_append.1 ha with ha | ha
      · exact h5 a ha st hst
      · simp only [List.mem_singleton] at ha
        subst ha
        simp at hst
  | advance arc event words =>
    simp only [naStep]
    split
    · next hk =>
      have hk' := (na_known_iff s event).1 hk
      refine ⟨h1, ?_, ?_, ?_, ?_⟩
      · show ((s.arcs.map (naPut arc event words)).map (·.id)).Nodup
        rw [na_map_ids _ (na_put_id arc event words)]
        exact h2
      · intro a ha
        obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
        rw [na_put_id]
        exact h3 b hb
      · intro a ha
        obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
        unfold naPut
        split
        · next hc =>
          show ((b.steps ++ [NaStep.mk event words]).map NaStep.event).Nodup
          rw [List.map_append, List.nodup_append]
          refine ⟨h4 b hb, by simp, ?_⟩
          intro x hx y hy
          simp only [List.map_cons, List.map_nil, List.mem_singleton] at hy
          subst hy
          exact fun hxy => hc.2.2 (hxy ▸ hx)
        · exact h4 b hb
      · intro a ha st hst
        obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
        unfold naPut at hst
        split at hst
        · have hst' : st ∈ b.steps ++ [NaStep.mk event words] := hst
          rcases List.mem_append.1 hst' with hst' | hst'
          · exact h5 b hb st hst'
          · simp only [List.mem_singleton] at hst'
            subst hst'
            exact hk'
        · exact h5 b hb st hst
    · exact ⟨h1, h2, h3, h4, h5⟩
  | complete arc =>
    simp only [naStep]
    refine ⟨h1, ?_, ?_, ?_, ?_⟩
    · show ((s.arcs.map (naClose arc .completed)).map (·.id)).Nodup
      rw [na_map_ids _ (na_close_id arc .completed)]
      exact h2
    · intro a ha
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_id]
      exact h3 b hb
    · intro a ha
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_steps]
      exact h4 b hb
    · intro a ha st hst
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_steps] at hst
      exact h5 b hb st hst
  | abandon arc =>
    simp only [naStep]
    refine ⟨h1, ?_, ?_, ?_, ?_⟩
    · show ((s.arcs.map (naClose arc .abandoned)).map (·.id)).Nodup
      rw [na_map_ids _ (na_close_id arc .abandoned)]
      exact h2
    · intro a ha
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_id]
      exact h3 b hb
    · intro a ha
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_steps]
      exact h4 b hb
    · intro a ha st hst
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_steps] at hst
      exact h5 b hb st hst

theorem na_run_ok (ops : List NaOp) : NaOk (naRun ops) := by
  have : ∀ (ops : List NaOp) (s : NaState), NaOk s → NaOk (ops.foldl naStep s) := by
    intro ops
    induction ops with
    | nil => exact fun s h => h
    | cons op t ih => exact fun s h => ih _ (na_step_ok s op h)
  exact this ops _ ⟨by simp, by simp, by simp, by simp, by simp⟩

/-- After any calls, no two events chronicled have the same id. -/
theorem narrative_event_ids_unique (ops : List NaOp) : ((naRun ops).events.map (·.id)).Nodup :=
  (na_run_ok ops).1

/-- After any calls, no two arcs have the same id. -/
theorem narrative_arc_ids_unique (ops : List NaOp) : ((naRun ops).arcs.map (·.id)).Nodup :=
  (na_run_ok ops).2.1

/-- After any calls, no event is on one arc twice. -/
theorem narrative_arc_holds_event_once (ops : List NaOp) :
    ∀ a ∈ (naRun ops).arcs, (a.steps.map (·.event)).Nodup :=
  (na_run_ok ops).2.2.2.1

/-- After any calls, every event on an arc was chronicled. -/
theorem narrative_arc_events_were_chronicled (ops : List NaOp) :
    ∀ a ∈ (naRun ops).arcs, ∀ st ∈ a.steps, st.event ∈ (naRun ops).events.map (·.id) :=
  (na_run_ok ops).2.2.2.2

/-- No call takes an event away or changes the order: what was chronicled stays as the start of
what is chronicled. -/
theorem narrative_events_stay (s : NaState) (op : NaOp) : s.events <+: (naStep s op).events := by
  cases op with
  | chronicle e =>
    simp only [naStep]
    split
    · exact List.prefix_refl _
    · exact List.prefix_append _ _
  | track o d => exact List.prefix_refl _
  | advance arc event words =>
    simp only [naStep]
    split <;> exact List.prefix_refl _
  | complete arc => exact List.prefix_refl _
  | abandon arc => exact List.prefix_refl _

/-- An arc that is completed or abandoned is changed by no call. -/
theorem narrative_closed_arc_stays (s : NaState) (op : NaOp) (a : NaArc) (ha : a ∈ s.arcs)
    (hc : a.status ≠ .active) : a ∈ (naStep s op).arcs := by
  have hput : ∀ arc event words, naPut arc event words a = a := by
    intro arc event words
    unfold naPut
    rw [if_neg (fun h => hc h.2.1)]
  have hclose : ∀ arc st, naClose arc st a = a := by
    intro arc st
    unfold naClose
    rw [if_neg (fun h => hc h.2)]
  cases op with
  | chronicle e =>
    simp only [naStep]
    split <;> exact ha
  | track o d => exact List.mem_append_left _ ha
  | advance arc event words =>
    simp only [naStep]
    split
    · exact List.mem_map.2 ⟨a, ha, hput arc event words⟩
    · exact ha
  | complete arc => exact List.mem_map.2 ⟨a, ha, hclose arc _⟩
  | abandon arc => exact List.mem_map.2 ⟨a, ha, hclose arc _⟩

/-- A call that puts on an arc an event that was not chronicled changes nothing. -/
theorem narrative_unknown_event_changes_nothing (s : NaState) (arc event : Nat) (words : List Nat)
    (h : event ∉ s.events.map (·.id)) : naStep s (.advance arc event words) = s := by
  have hk : naKnown s event = false := by
    cases hb : naKnown s event with
    | false => rfl
    | true => exact absurd ((na_known_iff s event).1 hb) h
  simp [naStep, hk]

/-- The events of the period: those from `lo` to `hi`, both counted, in the order chronicled. -/
def naPeriod (lo hi : Nat) (evs : List NaEvent) : List NaEvent :=
  evs.filter fun e => decide (lo ≤ e.time) && decide (e.time ≤ hi)

/-- Whether the event is on an arc that is not abandoned. -/
def naOnArc (arcs : List NaArc) (id : Nat) : Bool :=
  arcs.any fun a => a.status != .abandoned && a.steps.any (·.event == id)

/-- The events that are on an arc, and those that are on none. -/
def naAligned (arcs : List NaArc) (evs : List NaEvent) : List NaEvent := evs.filter fun e => naOnArc arcs e.id
def naUnaligned (arcs : List NaArc) (evs : List NaEvent) : List NaEvent := evs.filter fun e => !naOnArc arcs e.id

/-- The coherence of the events, as a fraction: those on an arc over all. -/
def naCoherence (arcs : List NaArc) (evs : List NaEvent) : Nat × Nat := ((naAligned arcs evs).length, evs.length)

/-- The value: 0 (unknown) with no event, 3 (high) from 7/10, 2 (moderate) from 4/10, else 1 (low). -/
def naValue (x : Nat × Nat) : Nat :=
  if x.2 = 0 then 0 else if 7 * x.2 ≤ 10 * x.1 then 3 else if 4 * x.2 ≤ 10 * x.1 then 2 else 1

/-- The chapters that are wholly inside the period. -/
def naWithin (lo hi : Nat) (chapters : List (List NaEvent)) : List (List NaEvent) :=
  chapters.filter fun c => c.all fun e => decide (lo ≤ e.time) && decide (e.time ≤ hi)

/-- The events of a period are exactly the events chronicled whose time is in it. -/
theorem narrative_period_exact (lo hi : Nat) (evs : List NaEvent) (e : NaEvent) :
    e ∈ naPeriod lo hi evs ↔ e ∈ evs ∧ lo ≤ e.time ∧ e.time ≤ hi := by
  simp [naPeriod]

/-- An event is aligned exactly when some arc that is not abandoned has it. -/
theorem narrative_aligned_exact (arcs : List NaArc) (evs : List NaEvent) (e : NaEvent) :
    e ∈ naAligned arcs evs ↔ e ∈ evs ∧ ∃ a ∈ arcs, a.status ≠ .abandoned ∧ e.id ∈ a.steps.map (·.event) := by
  simp only [naAligned, naOnArc, List.mem_filter, List.any_eq_true, Bool.and_eq_true, bne_iff_ne, ne_eq,
    beq_iff_eq, List.mem_map]

/-- Every event of the period is aligned or unaligned, and never both. -/
theorem narrative_aligned_or_not (arcs : List NaArc) (evs : List NaEvent) (e : NaEvent) (he : e ∈ evs) :
    (e ∈ naAligned arcs evs ∨ e ∈ naUnaligned arcs evs) ∧ ¬ (e ∈ naAligned arcs evs ∧ e ∈ naUnaligned arcs evs) := by
  simp only [naAligned, naUnaligned, List.mem_filter, he, true_and]
  cases naOnArc arcs e.id <;> simp

/-- The aligned and the unaligned together are as many as the events. -/
theorem narrative_aligned_and_not_count (arcs : List NaArc) (evs : List NaEvent) :
    (naAligned arcs evs).length + (naUnaligned arcs evs).length = evs.length := by
  induction evs with
  | nil => rfl
  | cons e t ih =>
    simp only [naAligned, naUnaligned, List.filter_cons] at ih ⊢
    cases naOnArc arcs e.id
    · simp only [Bool.false_eq_true, if_false, Bool.not_false, if_true, List.length_cons]
      omega
    · simp only [if_true, Bool.not_true, Bool.false_eq_true, if_false, List.length_cons]
      omega

/-- A coherence is from 0 to 1. -/
theorem narrative_coherence_bounded (arcs : List NaArc) (evs : List NaEvent) :
    (naCoherence arcs evs).1 ≤ (naCoherence arcs evs).2 := by
  simp only [naCoherence, naAligned]
  exact List.length_filter_le _ _

/-- The coherence is 1 exactly when no event is unaligned. -/
theorem narrative_fully_coherent_exact (arcs : List NaArc) (evs : List NaEvent) :
    (naCoherence arcs evs).1 = (naCoherence arcs evs).2 ↔ naUnaligned arcs evs = [] := by
  have h := narrative_aligned_and_not_count arcs evs
  simp only [naCoherence]
  rw [← List.length_eq_zero_iff]
  omega

/-- The value is unknown exactly when the period has no event. -/
theorem narrative_value_unknown_exact (arcs : List NaArc) (evs : List NaEvent) :
    naValue (naCoherence arcs evs) = 0 ↔ evs = [] := by
  simp only [naValue, naCoherence]
  rw [← List.length_eq_zero_iff]
  by_cases h0 : evs.length = 0
  · simp [h0]
  · by_cases h7 : 7 * evs.length ≤ 10 * (naAligned arcs evs).length
    · simp [h0, h7]
    · by_cases h4 : 4 * evs.length ≤ 10 * (naAligned arcs evs).length <;> simp [h0, h7, h4]

/-- When the period has an event and none is unaligned, the value is high. -/
theorem narrative_all_aligned_is_high (arcs : List NaArc) (evs : List NaEvent) (hne : evs ≠ [])
    (h : naUnaligned arcs evs = []) : naValue (naCoherence arcs evs) = 3 := by
  have h1 := (narrative_fully_coherent_exact arcs evs).2 h
  have h2 : evs.length ≠ 0 := fun h0 => hne (List.length_eq_zero_iff.1 h0)
  simp only [naCoherence] at h1
  simp only [naValue, naCoherence, h1]
  rw [if_neg h2, if_pos (by omega)]

/-- When the period has an event and none is aligned, the value is low. -/
theorem narrative_none_aligned_is_low (arcs : List NaArc) (evs : List NaEvent) (hne : evs ≠ [])
    (h : naAligned arcs evs = []) : naValue (naCoherence arcs evs) = 1 := by
  have h2 : evs.length ≠ 0 := fun h0 => hne (List.length_eq_zero_iff.1 h0)
  simp only [naValue, naCoherence, h, List.length_nil]
  rw [if_neg h2, if_neg (by omega), if_neg (by omega)]

/-- An abandoned arc aligns nothing: with only abandoned arcs, no event is aligned. -/
theorem narrative_abandoned_arcs_align_nothing (arcs : List NaArc) (evs : List NaEvent)
    (h : ∀ a ∈ arcs, a.status = .abandoned) : naAligned arcs evs = [] := by
  apply List.eq_nil_iff_forall_not_mem.2
  intro e he
  obtain ⟨_, a, ha, hs, _⟩ := (narrative_aligned_exact arcs evs e).1 he
  exact hs (h a ha)

/-- A chapter is counted in a report exactly when every one of its events is in the period. -/
theorem narrative_chapter_within_exact (lo hi : Nat) (chapters : List (List NaEvent)) (c : List NaEvent) :
    c ∈ naWithin lo hi chapters ↔ c ∈ chapters ∧ ∀ e ∈ c, lo ≤ e.time ∧ e.time ≤ hi := by
  simp [naWithin]

end narrative

end Uncode.L10
