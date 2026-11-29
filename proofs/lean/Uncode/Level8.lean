import Uncode.Level7

/-!
# Level 8: observer

The rules of the bricks of level 8, proved on small models. Started 29 Nov 2026 with the observer.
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

end Uncode.L8
