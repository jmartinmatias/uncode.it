import Uncode.Level7

/-!
# Level 8: observer and governor

The rules of the bricks of level 8, proved on small models. Started 29 Nov 2026 with the observer, then the governor's cascade check.
-/

namespace Uncode.L8

/-! ## observer: a pattern is a pair that enough contexts compose from, most frequent first; merge
candidates are frequent patterns that share a tag; deprecation candidates are little used; a score
is an outlier past two standard deviations

The observed primitives are a list, the ecosystems one after the other; each is a context. A pair
of two different names is a pattern when at least the threshold of contexts compose from both, and
its frequency is how many do. A merge candidate is a pattern seen in more than twice the threshold
whose two primitives share a tag. A deprecation candidate is a live primitive used by fewer
contexts than its threshold. A score is an outlier when it is more than two standard deviations
from the mean of at least three scores, compared exactly in integers.
-/

section observer

/-- An observed primitive: the ecosystem it is in, its name, what it composes from, its tags, its
score (in hundredths, when it has one) and whether it is deprecated. Each one is a context. -/
structure ObPrim where
  eco : Nat
  name : Nat
  deps : List Nat
  tags : List Nat
  score : Option Int
  deprecated : Bool

/-- How many contexts compose from both `a` and `b`. -/
def obFreq (pool : List ObPrim) (a b : Nat) : Nat :=
  (pool.filter fun p => p.deps.contains a && p.deps.contains b).length

/-- The pairs that could be patterns: two different names something composes from, smaller first. -/
def obPairs (pool : List ObPrim) : List (Nat × Nat) :=
  let ns := ((pool.flatMap (·.deps)).eraseDups).mergeSort (· ≤ ·)
  ns.flatMap fun a => (ns.filter (a < ·)).map (a, ·)

/-- Insert keeping the frequencies going down, after those of the same frequency. -/
def obInsert (pool : List ObPrim) (x : Nat × Nat) : List (Nat × Nat) → List (Nat × Nat)
  | [] => [x]
  | y :: ys => if obFreq pool x.1 x.2 > obFreq pool y.1 y.2 then x :: y :: ys else y :: obInsert pool x ys

/-- The patterns: the pairs seen in at least `th` contexts, most frequent first, ties in the order
of the names. -/
def obPatterns (th : Nat) (pool : List ObPrim) : List (Nat × Nat) :=
  ((obPairs pool).filter fun x => th ≤ obFreq pool x.1 x.2).foldl (fun acc x => obInsert pool x acc) []

/-- Whether some primitive named `a` and some named `b` share a tag. -/
def obOverlap (pool : List ObPrim) (a b : Nat) : Bool :=
  pool.any fun p => p.name == a && pool.any fun q => q.name == b && p.tags.any q.tags.contains

/-- Merge candidates: patterns seen in more than twice `th` contexts whose primitives share a tag. -/
def obMerge (th : Nat) (pool : List ObPrim) : List (Nat × Nat) :=
  (obPatterns th pool).filter fun x => decide (2 * th < obFreq pool x.1 x.2) && obOverlap pool x.1 x.2

/-- How many contexts compose from `n`. -/
def obUsage (pool : List ObPrim) (n : Nat) : Nat := (pool.filter (·.deps.contains n)).length

/-- Deprecation candidates: the primitives, not deprecated, used by fewer than `th` contexts. -/
def obDeprecation (th : Nat) (pool : List ObPrim) : List Nat :=
  (((pool.filter (!·.deprecated)).map (·.name)).eraseDups.mergeSort (· ≤ ·)).filter fun n => decide (obUsage pool n < th)

/-- Score outliers: more than two standard deviations from the mean, among at least three scores,
in integers: `(n x - S)² > 4 (n Q - S²)` with `S` the sum and `Q` the sum of squares. -/
def obOutlier (xs : List Int) (x : Int) : Bool :=
  let n : Int := xs.length
  let s := xs.sum
  let q := (xs.map (· ^ 2)).sum
  decide (3 ≤ xs.length) && decide (0 < n * q - s ^ 2) && decide ((n * x - s) ^ 2 > 4 * (n * q - s ^ 2))

theorem ob_insert_mem (pool : List ObPrim) (x : Nat × Nat) : ∀ (ys : List (Nat × Nat)) (y : Nat × Nat),
    y ∈ obInsert pool x ys ↔ y = x ∨ y ∈ ys
  | [], y => by simp [obInsert]
  | z :: zs, y => by
    simp only [obInsert]
    split
    · simp
    · simp only [List.mem_cons, ob_insert_mem pool x zs y]
      constructor
      · rintro (h | h | h) <;> simp [h]
      · rintro (h | h | h) <;> simp [h]

theorem ob_fold_mem (pool : List ObPrim) : ∀ (xs acc : List (Nat × Nat)) (y : Nat × Nat),
    y ∈ xs.foldl (fun acc x => obInsert pool x acc) acc ↔ y ∈ xs ∨ y ∈ acc
  | [], acc, y => by simp
  | x :: xs, acc, y => by
    simp only [List.foldl_cons, ob_fold_mem pool xs _ y, ob_insert_mem, List.mem_cons]
    constructor
    · rintro (h | h | h) <;> simp [h]
    · rintro ((h | h) | h) <;> simp [h]

theorem ob_insert_sorted (pool : List ObPrim) (x : Nat × Nat) : ∀ ys : List (Nat × Nat),
    ys.Pairwise (fun a b => obFreq pool a.1 a.2 ≥ obFreq pool b.1 b.2) →
    (obInsert pool x ys).Pairwise (fun a b => obFreq pool a.1 a.2 ≥ obFreq pool b.1 b.2)
  | [], _ => by simp [obInsert]
  | y :: ys, h => by
    simp only [obInsert]
    obtain ⟨hy, hys⟩ := List.pairwise_cons.mp h
    split
    · rename_i hgt
      refine List.pairwise_cons.mpr ⟨fun z hz => ?_, h⟩
      rcases List.mem_cons.mp hz with rfl | hz
      · omega
      · have := hy z hz; omega
    · rename_i hle
      refine List.pairwise_cons.mpr ⟨fun z hz => ?_, ob_insert_sorted pool x ys hys⟩
      rcases (ob_insert_mem pool x ys z).mp hz with rfl | hz
      · omega
      · exact hy z hz

theorem ob_fold_sorted (pool : List ObPrim) : ∀ (xs acc : List (Nat × Nat)),
    acc.Pairwise (fun a b => obFreq pool a.1 a.2 ≥ obFreq pool b.1 b.2) →
    (xs.foldl (fun acc x => obInsert pool x acc) acc).Pairwise (fun a b => obFreq pool a.1 a.2 ≥ obFreq pool b.1 b.2)
  | [], _, h => h
  | x :: xs, acc, h => ob_fold_sorted pool xs _ (ob_insert_sorted pool x acc h)

/-- A pattern is exactly a pair of two different names, the smaller first, that at least `th`
contexts compose from. -/
theorem observer_pattern_exact (th : Nat) (pool : List ObPrim) (a b : Nat) :
    (a, b) ∈ obPatterns th pool ↔
      a < b ∧ (∃ p ∈ pool, a ∈ p.deps) ∧ (∃ p ∈ pool, b ∈ p.deps) ∧ th ≤ obFreq pool a b := by
  simp only [obPatterns, ob_fold_mem, List.mem_filter, obPairs, List.mem_flatMap, List.mem_map,
    List.mem_mergeSort, List.mem_eraseDups, List.not_mem_nil, or_false]
  constructor
  · rintro ⟨⟨x, hx, y, hy, he⟩, ht⟩
    simp at he; obtain ⟨rfl, rfl⟩ := he
    simp at hx hy ht
    exact ⟨hy.2, hx, hy.1, ht⟩
  · rintro ⟨hab, ha, hb, ht⟩
    refine ⟨⟨a, ?_, b, ?_, rfl⟩, by simpa using ht⟩
    · simpa using ha
    · simp; exact ⟨hb, hab⟩

/-- The patterns come most frequent first. -/
theorem observer_patterns_ranked (th : Nat) (pool : List ObPrim) :
    (obPatterns th pool).Pairwise (fun a b => obFreq pool a.1 a.2 ≥ obFreq pool b.1 b.2) :=
  ob_fold_sorted pool _ [] List.Pairwise.nil

/-- A pattern's frequency is the number of contexts that compose from both. -/
theorem observer_frequency_counts (pool : List ObPrim) (a b : Nat) :
    obFreq pool a b = (pool.filter fun p => a ∈ p.deps ∧ b ∈ p.deps).length := by
  simp [obFreq]

/-- A merge candidate is a pattern seen in more than twice `th` contexts whose two primitives share
a tag. -/
theorem observer_merge_exact (th : Nat) (pool : List ObPrim) (a b : Nat) :
    (a, b) ∈ obMerge th pool ↔ (a, b) ∈ obPatterns th pool ∧ 2 * th < obFreq pool a b ∧
      ∃ p ∈ pool, p.name = a ∧ ∃ q ∈ pool, q.name = b ∧ ∃ t ∈ p.tags, t ∈ q.tags := by
  simp [obMerge, obOverlap]

/-- A deprecation candidate is exactly the name of a live primitive used by fewer than `th`
contexts. -/
theorem observer_deprecation_exact (th : Nat) (pool : List ObPrim) (n : Nat) :
    n ∈ obDeprecation th pool ↔ (∃ p ∈ pool, p.name = n ∧ p.deprecated = false) ∧ obUsage pool n < th := by
  simp only [obDeprecation, List.mem_filter, List.mem_mergeSort, List.mem_eraseDups, List.mem_map, decide_eq_true_eq]
  constructor
  · rintro ⟨⟨p, hp, rfl⟩, hu⟩; simp at hp; exact ⟨⟨p, hp.1, rfl, hp.2⟩, hu⟩
  · rintro ⟨⟨p, hp, rfl, hd⟩, hu⟩; exact ⟨⟨p, by simp [hp, hd], rfl⟩, hu⟩

theorem ob_sum_shift (c : Int) : ∀ xs : List Int, (xs.map (· + c)).sum = xs.sum + xs.length * c
  | [] => by simp
  | x :: xs => by
    have := ob_sum_shift c xs
    simp only [List.map_cons, List.sum_cons, List.length_cons, this]
    push_cast; grind

theorem ob_sq_shift (c : Int) : ∀ xs : List Int,
    ((xs.map (· + c)).map (· ^ 2)).sum = (xs.map (· ^ 2)).sum + 2 * c * xs.sum + xs.length * c ^ 2
  | [] => by simp
  | x :: xs => by
    have := ob_sq_shift c xs
    simp only [List.map_cons, List.sum_cons, List.length_cons, this]
    push_cast; grind

/-- The outliers do not change when every score moves by the same amount. -/
theorem observer_outlier_shift (xs : List Int) (x c : Int) :
    obOutlier (xs.map (· + c)) (x + c) = obOutlier xs x := by
  simp only [obOutlier, List.length_map, ob_sum_shift, ob_sq_shift]
  have h1 : (xs.length : Int) * ((xs.map (· ^ 2)).sum + 2 * c * xs.sum + xs.length * c ^ 2) - (xs.sum + xs.length * c) ^ 2
      = xs.length * (xs.map (· ^ 2)).sum - xs.sum ^ 2 := by grind
  have h2 : (xs.length : Int) * (x + c) - (xs.sum + xs.length * c) = xs.length * x - xs.sum := by grind
  rw [h1, h2]

theorem ob_rep_sum (v : Int) : ∀ n : Nat, (List.replicate n v).sum = n * v
  | 0 => by simp
  | n + 1 => by simp only [List.replicate_succ, List.sum_cons, ob_rep_sum v n]; push_cast; grind

theorem ob_rep_sq (v : Int) : ∀ n : Nat, ((List.replicate n v).map (· ^ 2)).sum = n * v ^ 2
  | 0 => by simp
  | n + 1 => by simp only [List.replicate_succ, List.map_cons, List.sum_cons, ob_rep_sq v n]; push_cast; grind

/-- When every score is the same there is no outlier. -/
theorem observer_no_outlier_when_equal (n : Nat) (v x : Int) : obOutlier (List.replicate n v) x = false := by
  simp only [obOutlier, List.length_replicate, ob_rep_sum, ob_rep_sq]
  have : (n : Int) * (n * v ^ 2) - (n * v) ^ 2 = 0 := by grind
  simp [this]

end observer

/-! ## discoverer: a gap is a pattern nothing is dedicated to; one proposal for each gap; a decided
proposal stays decided

The discoverer looks at the primitives of its registries. A gap is a pattern of the observer (two
different primitives that at least the threshold of primitives compose from) for which no primitive
composes from exactly those two, and whose joined name is free. The gaps come most frequent first.
Each gap gets one proposal, a draft; a council's verdict makes a draft accepted or rejected, and
that is final. Names are numbers here, and the joined name of a pair is any function of the two. -/

section discoverer

/-- A primitive as the discoverer sees it: its name, its level and what it composes from. -/
structure DsPrim where
  name : Nat
  level : Nat
  deps : List Nat

/-- The same primitives as the observer's contexts. -/
def dsOb (pool : List DsPrim) : List ObPrim := pool.map fun p => ⟨0, p.name, p.deps, [], none, false⟩

/-- How many primitives compose from both `a` and `b`. -/
def dsFreq (pool : List DsPrim) (a b : Nat) : Nat :=
  (pool.filter fun p => p.deps.contains a && p.deps.contains b).length

/-- Whether some primitive composes from `a` and `b` and from nothing else. -/
def dsCovered (pool : List DsPrim) (a b : Nat) : Bool :=
  pool.any fun p => p.deps.contains a && p.deps.contains b && p.deps.all fun d => d == a || d == b

/-- Whether a primitive of that name is there. -/
def dsTaken (pool : List DsPrim) (n : Nat) : Bool := pool.any (·.name == n)

/-- The gaps: the patterns nothing is dedicated to and whose joined name is free. -/
def dsGaps (th : Nat) (join : Nat → Nat → Nat) (pool : List DsPrim) : List (Nat × Nat) :=
  (obPatterns th (dsOb pool)).filter fun x => !dsCovered pool x.1 x.2 && !dsTaken pool (join x.1 x.2)

/-- The level suggested for a gap: one above the highest primitive named `a` or `b`, 1 when none is. -/
def dsLevel (pool : List DsPrim) (a b : Nat) : Nat :=
  ((pool.filter fun p => p.name == a || p.name == b).map (·.level)).foldl max 0 + 1

theorem ds_freq (pool : List DsPrim) (a b : Nat) : obFreq (dsOb pool) a b = dsFreq pool a b := by
  simp [obFreq, dsFreq, dsOb, List.filter_map, Function.comp_def]

/-- A gap is exactly a pair of two different names, the smaller first, that at least `th` primitives
compose from, that no primitive composes from alone, and whose joined name no primitive has. -/
theorem discoverer_gap_exact (th : Nat) (join : Nat → Nat → Nat) (pool : List DsPrim) (a b : Nat) :
    (a, b) ∈ dsGaps th join pool ↔
      a < b ∧ (∃ p ∈ pool, a ∈ p.deps) ∧ (∃ p ∈ pool, b ∈ p.deps) ∧ th ≤ dsFreq pool a b ∧
        dsCovered pool a b = false ∧ dsTaken pool (join a b) = false := by
  simp only [dsGaps, List.mem_filter, observer_pattern_exact, ds_freq, Bool.and_eq_true,
    Bool.not_eq_true']
  simp only [dsOb, List.mem_map]
  constructor
  · rintro ⟨⟨h1, ⟨_, ⟨p, hp, rfl⟩, ha⟩, ⟨_, ⟨q, hq, rfl⟩, hb⟩, h4⟩, h5, h6⟩
    exact ⟨h1, ⟨p, hp, ha⟩, ⟨q, hq, hb⟩, h4, h5, h6⟩
  · rintro ⟨h1, ⟨p, hp, ha⟩, ⟨q, hq, hb⟩, h4, h5, h6⟩
    exact ⟨⟨h1, ⟨_, ⟨p, hp, rfl⟩, ha⟩, ⟨_, ⟨q, hq, rfl⟩, hb⟩, h4⟩, h5, h6⟩

/-- The gaps come most frequent first. -/
theorem discoverer_gaps_ranked (th : Nat) (join : Nat → Nat → Nat) (pool : List DsPrim) :
    (dsGaps th join pool).Pairwise (fun x y => dsFreq pool x.1 x.2 ≥ dsFreq pool y.1 y.2) := by
  have h := observer_patterns_ranked th (dsOb pool)
  simp only [ds_freq] at h
  exact h.sublist List.filter_sublist

/-- A pair that some primitive composes from, and from nothing else, is not a gap, however often
the pair is seen. -/
theorem discoverer_covered_is_no_gap (th : Nat) (join : Nat → Nat → Nat) (pool : List DsPrim) (a b : Nat)
    (p : DsPrim) (hp : p ∈ pool) (ha : a ∈ p.deps) (hb : b ∈ p.deps) (hall : ∀ d ∈ p.deps, d = a ∨ d = b) :
    (a, b) ∉ dsGaps th join pool := by
  intro h
  have hc := ((discoverer_gap_exact th join pool a b).1 h).2.2.2.2.1
  have : dsCovered pool a b = true := by
    simp only [dsCovered, List.any_eq_true]
    exact ⟨p, hp, by simpa [ha, hb] using hall⟩
  simp [this] at hc

/-- A pair whose joined name a primitive already has is not a gap. -/
theorem discoverer_taken_name_is_no_gap (th : Nat) (join : Nat → Nat → Nat) (pool : List DsPrim) (a b : Nat)
    (p : DsPrim) (hp : p ∈ pool) (hn : p.name = join a b) : (a, b) ∉ dsGaps th join pool := by
  intro h
  have ht := ((discoverer_gap_exact th join pool a b).1 h).2.2.2.2.2
  have : dsTaken pool (join a b) = true := by
    simp only [dsTaken, List.any_eq_true]
    exact ⟨p, hp, by simp [hn]⟩
  simp [this] at ht

theorem ds_foldl_max_ge : ∀ (xs : List Nat) (m : Nat), m ≤ xs.foldl max m ∧ ∀ x ∈ xs, x ≤ xs.foldl max m
  | [], m => by simp
  | y :: ys, m => by
    have h := ds_foldl_max_ge ys (max m y)
    simp only [List.foldl_cons, List.mem_cons]
    refine ⟨Nat.le_trans (Nat.le_max_left m y) h.1, ?_⟩
    rintro x (rfl | hx)
    · exact Nat.le_trans (Nat.le_max_right m x) h.1
    · exact h.2 x hx

/-- The suggested level is above every primitive that has one of the two names. -/
theorem discoverer_level_is_above (pool : List DsPrim) (a b : Nat) (p : DsPrim) (hp : p ∈ pool)
    (hn : p.name = a ∨ p.name = b) : p.level < dsLevel pool a b := by
  have h := (ds_foldl_max_ge ((pool.filter fun p => p.name == a || p.name == b).map (·.level)) 0).2 p.level
    (by simp only [List.mem_map, List.mem_filter]; exact ⟨p, ⟨hp, by simpa using hn⟩, rfl⟩)
  simp only [dsLevel]; omega

/-- With no primitive of either name the suggested level is 1. -/
theorem discoverer_level_of_unknown (pool : List DsPrim) (a b : Nat)
    (h : ∀ p ∈ pool, p.name ≠ a ∧ p.name ≠ b) : dsLevel pool a b = 1 := by
  have : (pool.filter fun p => p.name == a || p.name == b) = [] := by
    simp only [List.filter_eq_nil_iff]
    intro p hp; have := h p hp; simp [this.1, this.2]
  simp [dsLevel, this]

/-- Where a proposal is: a draft, or decided by a council. -/
inductive DsStatus where
  | draft | accepted | rejected
  deriving DecidableEq, Repr

/-- A proposal: the gap it is for, and where it is. -/
structure DsProp where
  pair : Nat × Nat
  status : DsStatus

/-- Propose: a draft for each gap that has no proposal yet, after the proposals there are. -/
def dsPropose (gaps : List (Nat × Nat)) (ps : List DsProp) : List DsProp :=
  gaps.foldl (fun acc g => if acc.any (·.pair == g) then acc else acc ++ [⟨g, .draft⟩]) ps

/-- Submit the proposal at place `i` with a council's verdict: a draft becomes accepted or rejected;
anything else, or no such proposal, changes nothing (the code refuses). -/
def dsSubmit (i : Nat) (ok : Bool) (ps : List DsProp) : List DsProp :=
  match ps[i]? with
  | some p => if p.status = .draft then ps.set i { p with status := if ok then .accepted else .rejected } else ps
  | none => ps

theorem ds_propose_spec : ∀ (gaps : List (Nat × Nat)) (ps : List DsProp),
    (∃ extra, dsPropose gaps ps = ps ++ extra ∧ (∀ q ∈ extra, q.status = .draft ∧ q.pair ∈ gaps)) ∧
    (∀ g ∈ gaps, ∃ q ∈ dsPropose gaps ps, q.pair = g) ∧
    ((ps.map (·.pair)).Nodup → ((dsPropose gaps ps).map (·.pair)).Nodup)
  | [], ps => by simp [dsPropose]
  | g :: gs, ps => by
    simp only [dsPropose, List.foldl_cons]
    by_cases hg : ps.any (·.pair == g) = true
    · have ih := ds_propose_spec gs ps
      simp only [dsPropose] at ih
      rw [if_pos hg]
      obtain ⟨⟨extra, he, hd⟩, hall, hnd⟩ := ih
      refine ⟨⟨extra, he, fun q hq => ⟨(hd q hq).1, List.mem_cons_of_mem _ (hd q hq).2⟩⟩, ?_, hnd⟩
      intro x hx
      rcases List.mem_cons.1 hx with rfl | hx
      · obtain ⟨q, hq, hqe⟩ := List.any_eq_true.1 hg
        exact ⟨q, by rw [he]; exact List.mem_append_left _ hq, by simpa using hqe⟩
      · exact hall x hx
    · have ih := ds_propose_spec gs (ps ++ [⟨g, .draft⟩])
      simp only [dsPropose] at ih
      rw [if_neg hg]
      obtain ⟨⟨extra, he, hd⟩, hall, hnd⟩ := ih
      refine ⟨⟨⟨g, .draft⟩ :: extra, by rw [he]; simp, ?_⟩, ?_, ?_⟩
      · intro q hq
        rcases List.mem_cons.1 hq with rfl | hq
        · exact ⟨rfl, List.mem_cons_self⟩
        · exact ⟨(hd q hq).1, List.mem_cons_of_mem _ (hd q hq).2⟩
      · intro x hx
        rcases List.mem_cons.1 hx with rfl | hx
        · exact ⟨⟨x, .draft⟩, by rw [he]; simp, rfl⟩
        · exact hall x hx
      · intro h
        apply hnd
        simp only [List.map_append, List.map_cons, List.map_nil]
        refine List.nodup_append.2 ⟨h, by simp, ?_⟩
        intro x hx y hy
        simp only [List.mem_singleton] at hy
        subst hy
        rintro rfl
        obtain ⟨q, hq, rfl⟩ := List.mem_map.1 hx
        exact hg (List.any_eq_true.2 ⟨q, hq, by simp⟩)

/-- Proposing leaves every proposal there is as it was, and adds only drafts, for gaps. -/
theorem discoverer_propose_adds_drafts (gaps : List (Nat × Nat)) (ps : List DsProp) :
    ∃ extra, dsPropose gaps ps = ps ++ extra ∧ ∀ q ∈ extra, q.status = .draft ∧ q.pair ∈ gaps :=
  (ds_propose_spec gaps ps).1

/-- After proposing, every gap has a proposal. -/
theorem discoverer_every_gap_proposed (gaps : List (Nat × Nat)) (ps : List DsProp) (g : Nat × Nat)
    (hg : g ∈ gaps) : ∃ q ∈ dsPropose gaps ps, q.pair = g :=
  (ds_propose_spec gaps ps).2.1 g hg

/-- No gap gets two proposals, however often the discoverer proposes. -/
theorem discoverer_one_proposal_per_gap (gaps : List (Nat × Nat)) (ps : List DsProp)
    (h : (ps.map (·.pair)).Nodup) : ((dsPropose gaps ps).map (·.pair)).Nodup :=
  (ds_propose_spec gaps ps).2.2 h

/-- Submitting never adds, removes or renames a proposal. -/
theorem discoverer_submit_keeps_pairs (i : Nat) (ok : Bool) (ps : List DsProp) :
    (dsSubmit i ok ps).map (·.pair) = ps.map (·.pair) := by
  unfold dsSubmit
  cases h : ps[i]? with
  | none => rfl
  | some p =>
    by_cases hd : p.status = .draft
    · simp only [hd, if_true]
      apply List.ext_getElem? ; intro j
      by_cases hj : i = j
      · subst hj; simp [List.getElem?_set', h]
      · simp [hj]
    · simp [hd]

/-- A draft that is submitted is accepted when the verdict is yes and rejected when it is no. -/
theorem discoverer_submit_decides (i : Nat) (ok : Bool) (ps : List DsProp) (p : DsProp)
    (h : ps[i]? = some p) (hd : p.status = .draft) :
    (dsSubmit i ok ps)[i]? = some { p with status := if ok then .accepted else .rejected } := by
  have hi : i < ps.length := by
    cases Nat.lt_or_ge i ps.length with
    | inl h' => exact h'
    | inr h' => simp [List.getElem?_eq_none h'] at h
  simp only [dsSubmit, h]
  rw [if_pos hd]
  simp [hi]

/-- A proposal that is not a draft is never changed by a submit: accepted and rejected are final,
and a second submit of the same proposal does nothing. -/
theorem discoverer_decided_is_final (i j : Nat) (ok : Bool) (ps : List DsProp) (p : DsProp)
    (h : ps[j]? = some p) (hd : p.status ≠ .draft) : (dsSubmit i ok ps)[j]? = some p := by
  unfold dsSubmit
  cases hi : ps[i]? with
  | none => simpa using h
  | some q =>
    by_cases hq : q.status = .draft
    · simp only [hq, if_true]
      by_cases hj : i = j
      · subst hj; rw [h] at hi; cases hi; exact absurd hq hd
      · simp [hj, h]
    · simpa [hq] using h

/-- A submit changes no proposal but the one it names. -/
theorem discoverer_submit_touches_one (i j : Nat) (ok : Bool) (ps : List DsProp) (hij : i ≠ j) :
    (dsSubmit i ok ps)[j]? = ps[j]? := by
  unfold dsSubmit
  cases hi : ps[i]? with
  | none => rfl
  | some q =>
    by_cases hq : q.status = .draft
    · simp [hq, hij]
    · simp [hq]

/-- The status adds up: every proposal is a draft, accepted or rejected, exactly one of them. -/
theorem discoverer_status_adds_up (ps : List DsProp) :
    (ps.filter (·.status = .draft)).length + (ps.filter (·.status = .accepted)).length +
      (ps.filter (·.status = .rejected)).length = ps.length := by
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    cases hs : p.status <;> simp [hs] <;> omega

end discoverer

/-! ## governor: a change reaches exactly what a path of dependents reaches within the depth, at its
shortest distance, and never the changed primitive itself

A graph is a list of primitives, each with what it composes from. A change to a primitive can break
the ones that compose from it, then the ones that compose from those, and so on. The cascade within
a depth is every primitive so reached in 1 to depth steps, other than the changed one, each with the
fewest steps it takes.
-/

section governor

/-- A primitive of the governed graph: its name and what it composes from. -/
structure GvPrim where
  name : Nat
  deps : List Nat

/-- The primitives that compose from `n`: a change to `n` can break them. -/
def gvDependents (g : List GvPrim) (n : Nat) : List Nat :=
  ((g.filter (·.deps.contains n)).map (·.name)).eraseDups

/-- What a change to `root` reaches in at most `k` steps (`root` itself at 0 steps). -/
def gvSeen (g : List GvPrim) (root : Nat) : Nat → List Nat
  | 0 => [root]
  | k + 1 =>
    let s := gvSeen g root k
    s ++ ((s.flatMap (gvDependents g)).eraseDups.filter (fun m => !s.contains m))

/-- `m` is reached in exactly `k` steps along "is composed from by". -/
inductive GvReach (g : List GvPrim) (root : Nat) : Nat → Nat → Prop
  | here : GvReach g root 0 root
  | step {k x m : Nat} : GvReach g root k x → (∃ p ∈ g, p.name = m ∧ x ∈ p.deps) → GvReach g root (k + 1) m

theorem gv_mem_dependents (g : List GvPrim) (x m : Nat) :
    m ∈ gvDependents g x ↔ ∃ p ∈ g, p.name = m ∧ x ∈ p.deps := by
  simp [gvDependents, List.mem_eraseDups]
  constructor
  · rintro ⟨p, ⟨hp, hx⟩, rfl⟩; exact ⟨p, hp, rfl, hx⟩
  · rintro ⟨p, hp, rfl, hx⟩; exact ⟨p, ⟨hp, hx⟩, rfl⟩

/-- What a change reaches in at most `k` steps is exactly what some path of at most `k` steps
reaches. -/
theorem governor_seen_exact (g : List GvPrim) (root : Nat) :
    ∀ (k m : Nat), m ∈ gvSeen g root k ↔ ∃ j ≤ k, GvReach g root j m
  | 0, m => by
    simp only [gvSeen, List.mem_singleton]
    constructor
    · rintro rfl; exact ⟨0, Nat.le_refl _, GvReach.here⟩
    · rintro ⟨j, hj, h⟩
      have : j = 0 := by omega
      subst this
      cases h; rfl
  | k + 1, m => by
    have ih := governor_seen_exact g root k
    simp only [gvSeen, List.mem_append, List.mem_filter, List.mem_eraseDups, List.mem_flatMap,
      gv_mem_dependents]
    constructor
    · rintro (h | ⟨⟨x, hx, hd⟩, _⟩)
      · obtain ⟨j, hj, hr⟩ := (ih m).mp h; exact ⟨j, by omega, hr⟩
      · obtain ⟨j, hj, hr⟩ := (ih x).mp hx; exact ⟨j + 1, by omega, GvReach.step hr hd⟩
    · rintro ⟨j, hj, hr⟩
      by_cases hin : m ∈ gvSeen g root k
      · exact Or.inl hin
      · right
        refine ⟨?_, by simpa using hin⟩
        cases hr with
        | here => exact absurd ((ih _).mpr ⟨0, Nat.zero_le _, GvReach.here⟩) hin
        | step hr' hd =>
          rename_i j' x
          by_cases hj' : j' + 1 ≤ k
          · exact absurd ((ih m).mpr ⟨j' + 1, hj', GvReach.step hr' hd⟩) hin
          · exact ⟨x, (ih x).mpr ⟨j', by omega, hr'⟩, hd⟩

/-- The cascade of a change to `root` within `depth` steps: each primitive it reaches, other than
`root`, with the fewest steps it takes. -/
def gvCascade (g : List GvPrim) (root depth : Nat) : List (Nat × Nat) :=
  (List.range depth).flatMap fun k =>
    ((gvSeen g root (k + 1)).filter fun m => !(gvSeen g root k).contains m).map (·, k + 1)

/-- A primitive is in the cascade exactly when it is not the changed one and a path of at most
`depth` steps reaches it; its distance is the fewest steps of any such path. -/
theorem governor_cascade_exact (g : List GvPrim) (root depth m d : Nat) :
    (m, d) ∈ gvCascade g root depth ↔
      1 ≤ d ∧ d ≤ depth ∧ GvReach g root d m ∧ ∀ j < d, ¬ GvReach g root j m := by
  simp only [gvCascade, List.mem_flatMap, List.mem_range, List.mem_map, List.mem_filter, Prod.mk.injEq]
  constructor
  · rintro ⟨k, hk, x, ⟨hx, hn⟩, rfl, rfl⟩
    simp at hn
    obtain ⟨j, hj, hr⟩ := (governor_seen_exact g root (k + 1) x).mp hx
    have hj' : j = k + 1 := by
      rcases Nat.lt_or_ge j (k + 1) with hlt | hge
      · exact absurd ((governor_seen_exact g root k x).mpr ⟨j, by omega, hr⟩) hn
      · omega
    subst hj'
    refine ⟨by omega, by omega, hr, fun j hj hr' => hn ((governor_seen_exact g root k x).mpr ⟨j, by omega, hr'⟩)⟩
  · rintro ⟨h1, h2, hr, hmin⟩
    refine ⟨d - 1, by omega, m, ⟨(governor_seen_exact g root (d - 1 + 1) m).mpr ⟨d, by omega, hr⟩, ?_⟩, rfl, by omega⟩
    simp only [Bool.not_eq_true']
    cases hc : (gvSeen g root (d - 1)).contains m with
    | false => rfl
    | true =>
    have hin : m ∈ gvSeen g root (d - 1) := by simpa using hc
    obtain ⟨j, hj, hr'⟩ := (governor_seen_exact g root (d - 1) m).mp hin
    exact absurd hr' (hmin j (by omega))

/-- The changed primitive is never in its own cascade, even when the graph loops back to it. -/
theorem governor_root_not_affected (g : List GvPrim) (root depth d : Nat) :
    (root, d) ∉ gvCascade g root depth := by
  intro h
  obtain ⟨h1, _, _, hmin⟩ := (governor_cascade_exact g root depth root d).mp h
  exact hmin 0 (by omega) GvReach.here

/-- A deeper look never loses what a shallower one found, and finds it at the same distance. -/
theorem governor_cascade_monotone (g : List GvPrim) (root d1 d2 m d : Nat) (h12 : d1 ≤ d2)
    (h : (m, d) ∈ gvCascade g root d1) : (m, d) ∈ gvCascade g root d2 := by
  obtain ⟨a, b, c, e⟩ := (governor_cascade_exact g root d1 m d).mp h
  exact (governor_cascade_exact g root d2 m d).mpr ⟨a, by omega, c, e⟩

end governor

end Uncode.L8
