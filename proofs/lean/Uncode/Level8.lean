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

/-! ### governor: the life of a rule, conflicts, the rule audit and the counts (7 Dec 2026)

A governor keeps rules, conflicts and a count of audits. A rule is made active at version 1. An
active rule can evolve: it becomes superseded, and a new active rule is made with a new id and the
next version. An active rule can be deprecated. A rule that is deprecated or superseded never
changes again. A conflict is registered unresolved and can be resolved once. An audit runs every
active rule on every primitive it is given; a finding is one active rule that one primitive
breaks. A check that fails to run, or gives no verdict, counts as broken: here `fails` is true.
An operation that is refused changes nothing. Names, descriptions and severities are not modelled:
`ok` says whether the texts and the check an operation was given are acceptable. An id here is the
order of making within one governor (1, 2, 3); the code counts ids for the whole process, so the
comparison reads an id as the order of making.
-/

/-- Where a governance rule is in its life. -/
inductive GvStatus where
  | active
  | deprecated
  | superseded
  deriving DecidableEq

/-- A governance rule: its id, its version, its state, and its check, as whether a primitive
breaks it. -/
structure GvRule (P : Type) where
  id : Nat
  version : Nat
  status : GvStatus
  fails : P → Bool

/-- A registered conflict: its id and whether it is resolved. -/
structure GvConflict where
  id : Nat
  resolved : Bool

/-- What a governor keeps: its rules and its conflicts, each in the order they were made, and how
many audits it has run. -/
structure GvState (P : Type) where
  rules : List (GvRule P)
  conflicts : List GvConflict
  audits : Nat

/-- A new governor. -/
def gvEmpty (P : Type) : GvState P := ⟨[], [], 0⟩

/-- The rule with this id. -/
def gvFind {P : Type} (s : GvState P) (id : Nat) : Option (GvRule P) := s.rules.find? (·.id == id)

/-- Move the active rule with this id to another state. -/
def gvMark {P : Type} (rs : List (GvRule P)) (id : Nat) (st : GvStatus) : List (GvRule P) :=
  rs.map fun r => if r.id = id ∧ r.status = .active then { r with status := st } else r

/-- Add a rule: active, version 1, the next id. -/
def gvAdd {P : Type} (s : GvState P) (ok : Bool) (fails : P → Bool) : Option (GvState P) :=
  if ok then some { s with rules := s.rules ++ [⟨s.rules.length + 1, 1, .active, fails⟩] } else none

/-- Evolve an active rule: it becomes superseded, and a new active rule with the next id and the
next version is made. -/
def gvEvolve {P : Type} (s : GvState P) (id : Nat) (ok : Bool) (fails : P → Bool) : Option (GvState P) :=
  match gvFind s id with
  | some r =>
    if r.status = .active ∧ ok = true then
      some { s with rules := gvMark s.rules id .superseded ++ [⟨s.rules.length + 1, r.version + 1, .active, fails⟩] }
    else none
  | none => none

/-- Deprecate an active rule. -/
def gvDeprecate {P : Type} (s : GvState P) (id : Nat) : Option (GvState P) :=
  match gvFind s id with
  | some r => if r.status = .active then some { s with rules := gvMark s.rules id .deprecated } else none
  | none => none

/-- Register a conflict between at least two different primitives: unresolved, the next id. -/
def gvRegister {P : Type} (s : GvState P) (prims : List Nat) (ok : Bool) : Option (GvState P) :=
  if 2 ≤ prims.eraseDups.length ∧ ok = true then
    some { s with conflicts := s.conflicts ++ [⟨s.conflicts.length + 1, false⟩] }
  else none

/-- Resolve an unresolved conflict. -/
def gvResolve {P : Type} (s : GvState P) (id : Nat) (ok : Bool) : Option (GvState P) :=
  match s.conflicts.find? (·.id == id) with
  | some c =>
    if c.resolved = false ∧ ok = true then
      some { s with conflicts := s.conflicts.map fun c => if c.id = id then { c with resolved := true } else c }
    else none
  | none => none

/-- The active rules, in the order they were made. -/
def gvActive {P : Type} (s : GvState P) : List (GvRule P) := s.rules.filter (·.status = .active)

/-- What an audit finds: each active rule a primitive breaks, with that primitive; primitive by
primitive and, for each, rule by rule. -/
def gvFindings {P : Type} (s : GvState P) (prims : List P) : List (Nat × P) :=
  prims.flatMap fun p => ((gvActive s).filter (·.fails p)).map (·.id, p)

/-- How many checks of an audit passed. -/
def gvPassed {P : Type} (s : GvState P) (prims : List P) : Nat :=
  (prims.flatMap fun p => (gvActive s).filter fun r => !r.fails p).length

/-- An audit is counted; it changes no rule and no conflict. -/
def gvAudit {P : Type} (s : GvState P) : GvState P := { s with audits := s.audits + 1 }

/-- What can be asked of a governor. -/
inductive GvOp (P : Type) where
  | add (ok : Bool) (fails : P → Bool)
  | evolve (id : Nat) (ok : Bool) (fails : P → Bool)
  | deprecate (id : Nat)
  | register (prims : List Nat) (ok : Bool)
  | resolve (id : Nat) (ok : Bool)
  | audit (prims : List P)

/-- One operation: the new state, or nothing when it is refused. -/
def gvTry {P : Type} (s : GvState P) : GvOp P → Option (GvState P)
  | .add ok f => gvAdd s ok f
  | .evolve id ok f => gvEvolve s id ok f
  | .deprecate id => gvDeprecate s id
  | .register ps ok => gvRegister s ps ok
  | .resolve id ok => gvResolve s id ok
  | .audit _ => some (gvAudit s)

/-- One operation; a refused one changes nothing. -/
def gvStep {P : Type} (s : GvState P) (op : GvOp P) : GvState P := (gvTry s op).getD s

/-- Operations one after the other. -/
def gvRun {P : Type} (s : GvState P) (ops : List (GvOp P)) : GvState P := ops.foldl gvStep s

/-- What an operation announces: nothing when it is refused; an audit announces itself, then each
finding. -/
def gvHeard {P : Type} (s : GvState P) (op : GvOp P) : List String :=
  match gvTry s op with
  | none => []
  | some _ =>
    match op with
    | .add _ _ => ["rule:added"]
    | .evolve _ _ _ => ["rule:evolved"]
    | .deprecate _ => ["rule:deprecated"]
    | .register _ _ => ["conflict:registered"]
    | .resolve _ _ => ["conflict:resolved"]
    | .audit ps => "audit:completed" :: (gvFindings s ps).map fun _ => "audit:finding"

/-- How many rules are in a state. -/
def gvCount {P : Type} (s : GvState P) (st : GvStatus) : Nat := (s.rules.filter (·.status = st)).length

/-- The ids are 1, 2, 3 and so on, in the order the rules were made. -/
def GvIds {P : Type} (s : GvState P) : Prop := s.rules.map (·.id) = List.range' 1 s.rules.length

theorem gv_mark_keeps {P : Type} (rs : List (GvRule P)) (id : Nat) (st : GvStatus) (r : GvRule P)
    (h : r ∈ rs) (hn : r.status ≠ .active) : r ∈ gvMark rs id st := by
  simp only [gvMark, List.mem_map]
  exact ⟨r, h, by simp [hn]⟩

theorem gv_try_keeps {P : Type} (s s' : GvState P) (op : GvOp P) (r : GvRule P)
    (h : gvTry s op = some s') (hr : r ∈ s.rules) (hn : r.status ≠ .active) : r ∈ s'.rules := by
  cases op with
  | add ok f =>
    simp only [gvTry, gvAdd] at h
    split at h
    · cases h; simp [hr]
    · cases h
  | evolve id ok f =>
    simp only [gvTry, gvEvolve] at h
    split at h
    · split at h
      · cases h; simp [gv_mark_keeps _ id .superseded r hr hn]
      · cases h
    · cases h
  | deprecate id =>
    simp only [gvTry, gvDeprecate] at h
    split at h
    · split at h
      · cases h; exact gv_mark_keeps _ id .deprecated r hr hn
      · cases h
    · cases h
  | register ps ok =>
    simp only [gvTry, gvRegister] at h
    split at h
    · cases h; exact hr
    · cases h
  | resolve id ok =>
    simp only [gvTry, gvResolve] at h
    split at h
    · split at h
      · cases h; exact hr
      · cases h
    · cases h
  | audit ps =>
    simp only [gvTry, gvAudit] at h
    cases h; exact hr

/-- A rule that is deprecated or superseded is there for good, exactly as it is: nothing done
afterwards makes it active again, or changes it at all. -/
theorem governor_inactive_for_good {P : Type} (ops : List (GvOp P)) :
    ∀ (s : GvState P) (r : GvRule P), r ∈ s.rules → r.status ≠ .active → r ∈ (gvRun s ops).rules := by
  induction ops with
  | nil => intro s r hr _; exact hr
  | cons op ops ih =>
    intro s r hr hn
    refine ih (gvStep s op) r ?_ hn
    simp only [gvStep]
    cases h : gvTry s op with
    | none => exact hr
    | some s' => exact gv_try_keeps s s' op r h hr hn

/-- An audit finds a rule with a primitive exactly when the primitive is one it was given and an
active rule with that id fails on it. -/
theorem governor_audit_exact {P : Type} (s : GvState P) (prims : List P) (i : Nat) (p : P) :
    (i, p) ∈ gvFindings s prims ↔
      p ∈ prims ∧ ∃ r ∈ s.rules, r.id = i ∧ r.status = .active ∧ r.fails p = true := by
  simp only [gvFindings, gvActive, List.mem_flatMap, List.mem_map, List.mem_filter, Prod.mk.injEq,
    decide_eq_true_eq]
  constructor
  · rintro ⟨q, hq, r, ⟨⟨hr, ha⟩, hf⟩, rfl, rfl⟩
    exact ⟨hq, r, hr, rfl, ha, hf⟩
  · rintro ⟨hp, r, hr, rfl, ha, hf⟩
    exact ⟨p, hp, r, ⟨⟨hr, ha⟩, hf⟩, rfl, rfl⟩

theorem gv_split {α : Type} (f : α → Bool) : ∀ l : List α,
    (l.filter fun x => !f x).length + (l.filter f).length = l.length
  | [] => rfl
  | x :: xs => by
    have ih := gv_split f xs
    cases hx : f x <;> simp [hx] <;> omega

/-- In an audit every active rule is checked on every primitive: the checks that passed and the
findings together are the primitives times the active rules. -/
theorem governor_audit_counts {P : Type} (s : GvState P) : ∀ prims : List P,
    gvPassed s prims + (gvFindings s prims).length = prims.length * (gvActive s).length
  | [] => by simp [gvPassed, gvFindings]
  | p :: ps => by
    have ih := governor_audit_counts s ps
    have hp := gv_split (fun r : GvRule P => r.fails p) (gvActive s)
    simp only [gvPassed, gvFindings, List.flatMap_cons, List.length_append, List.length_map,
      List.length_cons, Nat.succ_mul] at ih ⊢
    omega

theorem gv_mark_ids {P : Type} (rs : List (GvRule P)) (id : Nat) (st : GvStatus) :
    (gvMark rs id st).map (·.id) = rs.map (·.id) := by
  simp only [gvMark, List.map_map]
  apply List.map_congr_left
  intro r _
  simp only [Function.comp]
  split <;> rfl

theorem gv_mark_length {P : Type} (rs : List (GvRule P)) (id : Nat) (st : GvStatus) :
    (gvMark rs id st).length = rs.length := by
  simp [gvMark]

theorem gv_range_snoc (n : Nat) : List.range' 1 n ++ [n + 1] = List.range' 1 (n + 1) := by
  rw [List.range'_concat]; simp [Nat.add_comm]

theorem gv_try_ids {P : Type} (s s' : GvState P) (op : GvOp P) (hi : GvIds s)
    (h : gvTry s op = some s') : GvIds s' := by
  unfold GvIds at hi ⊢
  cases op with
  | add ok f =>
    simp only [gvTry, gvAdd] at h
    split at h
    · cases h; simp [hi, gv_range_snoc]
    · cases h
  | evolve id ok f =>
    simp only [gvTry, gvEvolve] at h
    split at h
    · split at h
      · cases h; simp [hi, gv_mark_ids, gv_mark_length, gv_range_snoc]
      · cases h
    · cases h
  | deprecate id =>
    simp only [gvTry, gvDeprecate] at h
    split at h
    · split at h
      · cases h; simp [hi, gv_mark_ids, gv_mark_length]
      · cases h
    · cases h
  | register ps ok =>
    simp only [gvTry, gvRegister] at h
    split at h
    · cases h; exact hi
    · cases h
  | resolve id ok =>
    simp only [gvTry, gvResolve] at h
    split at h
    · split at h
      · cases h; exact hi
      · cases h
    · cases h
  | audit ps =>
    simp only [gvTry, gvAudit] at h
    cases h; exact hi

theorem gv_run_ids {P : Type} (ops : List (GvOp P)) : ∀ s : GvState P, GvIds s → GvIds (gvRun s ops) := by
  induction ops with
  | nil => intro s hi; exact hi
  | cons op ops ih =>
    intro s hi
    refine ih (gvStep s op) ?_
    simp only [gvStep]
    cases h : gvTry s op with
    | none => exact hi
    | some s' => exact gv_try_ids s s' op hi h

/-- Whatever a new governor is asked, the ids of its rules are 1, 2, 3 and so on in the order the
rules were made: no two rules share an id. -/
theorem governor_ids_in_order {P : Type} (ops : List (GvOp P)) : GvIds (gvRun (gvEmpty P) ops) :=
  gv_run_ids ops (gvEmpty P) rfl

theorem gv_inj {α : Type} (f : α → Nat) : ∀ l : List α, (l.map f).Nodup →
    ∀ a b, a ∈ l → b ∈ l → f a = f b → a = b
  | [], _, _, _, ha, _, _ => by cases ha
  | x :: xs, hn, a, b, ha, hb, hab => by
    simp only [List.map_cons, List.nodup_cons, List.mem_map, not_exists, not_and] at hn
    rcases List.mem_cons.mp ha with rfl | ha' <;> rcases List.mem_cons.mp hb with rfl | hb'
    · rfl
    · exact absurd hab.symm (hn.1 b hb')
    · exact absurd hab (hn.1 a ha')
    · exact gv_inj f xs hn.2 a b ha' hb' hab

theorem gv_ids_nodup {P : Type} (s : GvState P) (hi : GvIds s) : (s.rules.map (·.id)).Nodup := by
  rw [hi]; exact List.nodup_range'

/-- A rule that is deprecated or superseded is not applied by an audit: no finding carries its
id. -/
theorem governor_inactive_never_applied {P : Type} (s : GvState P) (hi : GvIds s) (r : GvRule P)
    (hr : r ∈ s.rules) (hn : r.status ≠ .active) (prims : List P) (p : P) :
    (r.id, p) ∉ gvFindings s prims := by
  intro h
  obtain ⟨_, r', hr', hid, ha, _⟩ := (governor_audit_exact s prims r.id p).mp h
  have := gv_inj (·.id) s.rules (gv_ids_nodup s hi) r' r hr' hr hid
  exact hn (this ▸ ha)

theorem gv_find_some {P : Type} (s : GvState P) (id : Nat) (r : GvRule P) (h : gvFind s id = some r) :
    r ∈ s.rules ∧ r.id = id := by
  unfold gvFind at h
  exact ⟨List.mem_of_find?_eq_some h, by simpa using List.find?_some h⟩

/-- Evolving succeeds only on an active rule. That rule stays, superseded, with its id and its
version; the new rule is last, active, with the next id and the version raised by one. -/
theorem governor_evolve_next_version {P : Type} (s s' : GvState P) (id : Nat) (ok : Bool) (f : P → Bool)
    (h : gvEvolve s id ok f = some s') :
    ∃ r ∈ s.rules, r.id = id ∧ r.status = .active ∧
      { r with status := .superseded } ∈ s'.rules ∧
      s'.rules.getLast? = some ⟨s.rules.length + 1, r.version + 1, .active, f⟩ := by
  simp only [gvEvolve] at h
  split at h
  · rename_i r hf
    obtain ⟨hr, hid⟩ := gv_find_some s id r hf
    split at h
    · rename_i hc
      cases h
      refine ⟨r, hr, hid, hc.1, ?_, by simp⟩
      simp only [List.mem_append, gvMark, List.mem_map]
      exact Or.inl ⟨r, hr, by simp [hid, hc.1]⟩
    · cases h
  · cases h

theorem gv_mark_none {P : Type} (id : Nat) (st : GvStatus) : ∀ rs : List (GvRule P),
    (∀ y ∈ rs, y.id ≠ id) → gvMark rs id st = rs
  | [], _ => rfl
  | x :: xs, h => by
    have hx := h x (by simp)
    have ih := gv_mark_none id st xs (fun y hy => h y (by simp [hy]))
    simp only [gvMark, List.map_cons] at ih ⊢
    rw [ih]; simp [hx]

theorem gv_mark_count {P : Type} (st : GvStatus) (hst : st ≠ .active) (r : GvRule P) (ha : r.status = .active) :
    ∀ rs : List (GvRule P), (rs.map (·.id)).Nodup → r ∈ rs →
      ((gvMark rs r.id st).filter (·.status = .active)).length + 1 = (rs.filter (·.status = .active)).length
  | [], _, hr => by cases hr
  | x :: xs, hn, hr => by
    simp only [List.map_cons, List.nodup_cons, List.mem_map, not_exists, not_and] at hn
    rcases List.mem_cons.mp hr with rfl | hr'
    · have hnone := gv_mark_none r.id st xs (fun y hy hyid => hn.1 y hy hyid)
      simp only [gvMark, List.map_cons] at hnone ⊢
      rw [hnone]
      simp [ha, hst]
    · have hx : x.id ≠ r.id := fun hxr => hn.1 r hr' hxr.symm
      have ih := gv_mark_count st hst r ha xs hn.2 hr'
      simp only [gvMark, List.map_cons] at ih ⊢
      simp only [hx, false_and, if_false, List.filter_cons]
      split
      · simp only [List.length_cons]; omega
      · exact ih

/-- Adding a rule makes one more rule and one more active rule. -/
theorem governor_add_counts {P : Type} (s s' : GvState P) (ok : Bool) (f : P → Bool)
    (h : gvAdd s ok f = some s') :
    s'.rules.length = s.rules.length + 1 ∧ gvCount s' .active = gvCount s .active + 1 := by
  simp only [gvAdd] at h
  split at h
  · cases h; simp [gvCount, List.filter_append]
  · cases h

/-- Evolving a rule makes one more rule and leaves the number of active rules as it was: one
version takes the place of the other. -/
theorem governor_evolve_counts {P : Type} (s s' : GvState P) (hi : GvIds s) (id : Nat) (ok : Bool)
    (f : P → Bool) (h : gvEvolve s id ok f = some s') :
    s'.rules.length = s.rules.length + 1 ∧ gvCount s' .active = gvCount s .active := by
  simp only [gvEvolve] at h
  split at h
  · rename_i r hf
    obtain ⟨hr, hid⟩ := gv_find_some s id r hf
    split at h
    · rename_i hc
      cases h
      have := gv_mark_count .superseded (by decide) r hc.1 s.rules (gv_ids_nodup s hi) hr
      subst hid
      simp only [gvCount, List.filter_append, List.length_append, gv_mark_length]
      simp
      omega
    · cases h
  · cases h

/-- Deprecating a rule leaves the number of rules as it was and makes one active rule fewer. -/
theorem governor_deprecate_counts {P : Type} (s s' : GvState P) (hi : GvIds s) (id : Nat)
    (h : gvDeprecate s id = some s') :
    s'.rules.length = s.rules.length ∧ gvCount s' .active + 1 = gvCount s .active := by
  simp only [gvDeprecate] at h
  split at h
  · rename_i r hf
    obtain ⟨hr, hid⟩ := gv_find_some s id r hf
    split at h
    · rename_i hc
      cases h
      have := gv_mark_count .deprecated (by decide) r hc s.rules (gv_ids_nodup s hi) hr
      subst hid
      exact ⟨gv_mark_length _ _ _, this⟩
    · cases h
  · cases h

/-- The counts of a status add up: every rule is active, deprecated or superseded, and only one of
the three. -/
theorem governor_status_rules_add_up {P : Type} (s : GvState P) :
    gvCount s .active + gvCount s .deprecated + gvCount s .superseded = s.rules.length := by
  simp only [gvCount]
  induction s.rules with
  | nil => rfl
  | cons r rs ih =>
    cases hr : r.status <;> simp [hr] <;> omega

/-- The resolved conflicts and the unresolved ones together are all the conflicts. -/
theorem governor_status_conflicts_add_up {P : Type} (s : GvState P) :
    (s.conflicts.filter (·.resolved)).length + (s.conflicts.filter (!·.resolved)).length = s.conflicts.length := by
  have := gv_split (fun c : GvConflict => c.resolved) s.conflicts
  omega

/-- The audits a status counts are the audits that were asked for: nothing else changes the count. -/
theorem governor_audits_counted {P : Type} (ops : List (GvOp P)) : ∀ s : GvState P,
    (gvRun s ops).audits = s.audits + (ops.filter fun op => match op with | .audit _ => true | _ => false).length := by
  induction ops with
  | nil => intro s; rfl
  | cons op ops ih =>
    intro s
    have hstep : (gvStep s op).audits = s.audits + (match op with | .audit _ => 1 | _ => 0) := by
      cases op with
      | add ok f => simp only [gvStep, gvTry, gvAdd]; split <;> rfl
      | evolve id ok f =>
        simp only [gvStep, gvTry, gvEvolve]
        split
        · split <;> rfl
        · rfl
      | deprecate id =>
        simp only [gvStep, gvTry, gvDeprecate]
        split
        · split <;> rfl
        · rfl
      | register ps ok => simp only [gvStep, gvTry, gvRegister]; split <;> rfl
      | resolve id ok =>
        simp only [gvStep, gvTry, gvResolve]
        split
        · split <;> rfl
        · rfl
      | audit ps => rfl
    have := ih (gvStep s op)
    simp only [gvRun, List.foldl_cons] at this ⊢
    rw [this, hstep]
    cases op <;> simp <;> omega

/-- Whether the conflict with this id is there and resolved. -/
def GvDone {P : Type} (s : GvState P) (id : Nat) : Prop :=
  ∃ c, s.conflicts.find? (·.id == id) = some c ∧ c.resolved = true

theorem gv_resolve_fun (i id : Nat) :
    ((fun x : GvConflict => x.id == id) ∘ fun c : GvConflict => if c.id = i then { c with resolved := true } else c)
      = fun x : GvConflict => x.id == id := by
  funext x; simp only [Function.comp]; split <;> rfl

theorem gv_try_done {P : Type} (s s' : GvState P) (op : GvOp P) (id : Nat) (hd : GvDone s id)
    (h : gvTry s op = some s') : GvDone s' id := by
  obtain ⟨c, hc, hres⟩ := hd
  cases op with
  | add ok f =>
    simp only [gvTry, gvAdd] at h
    split at h
    · cases h; exact ⟨c, hc, hres⟩
    · cases h
  | evolve i ok f =>
    simp only [gvTry, gvEvolve] at h
    split at h
    · split at h
      · cases h; exact ⟨c, hc, hres⟩
      · cases h
    · cases h
  | deprecate i =>
    simp only [gvTry, gvDeprecate] at h
    split at h
    · split at h
      · cases h; exact ⟨c, hc, hres⟩
      · cases h
    · cases h
  | register ps ok =>
    simp only [gvTry, gvRegister] at h
    split at h
    · cases h; exact ⟨c, by simp [List.find?_append, hc], hres⟩
    · cases h
  | resolve i ok =>
    simp only [gvTry, gvResolve] at h
    split at h
    · split at h
      · cases h
        refine ⟨if c.id = i then { c with resolved := true } else c, ?_, by split <;> simp [hres]⟩
        simp only [List.find?_map]
        rw [gv_resolve_fun, hc]; rfl
      · cases h
    · cases h
  | audit ps =>
    simp only [gvTry, gvAudit] at h
    cases h; exact ⟨c, hc, hres⟩

theorem gv_run_done {P : Type} (ops : List (GvOp P)) (id : Nat) :
    ∀ s : GvState P, GvDone s id → GvDone (gvRun s ops) id := by
  induction ops with
  | nil => intro s hd; exact hd
  | cons op ops ih =>
    intro s hd
    refine ih (gvStep s op) ?_
    simp only [gvStep]
    cases h : gvTry s op with
    | none => exact hd
    | some s' => exact gv_try_done s s' op id hd h

/-- Resolving a conflict is final: once it has been resolved, whatever is done afterwards, resolving
it again is refused. -/
theorem governor_resolve_final {P : Type} (s s' : GvState P) (id : Nat) (ok : Bool)
    (h : gvResolve s id ok = some s') (ops : List (GvOp P)) (ok' : Bool) :
    gvResolve (gvRun s' ops) id ok' = none := by
  have hd : GvDone s' id := by
    simp only [gvResolve] at h
    split at h
    · rename_i c hc
      split at h
      · cases h
        have hid : c.id = id := by simpa using List.find?_some hc
        refine ⟨{ c with resolved := true }, ?_, rfl⟩
        simp only [List.find?_map]
        rw [gv_resolve_fun, hc]; simp [hid]
      · cases h
    · cases h
  obtain ⟨c, hc, hres⟩ := gv_run_done ops id s' hd
  simp [gvResolve, hc, hres]

/-- An operation that is refused changes nothing. -/
theorem governor_refused_changes_nothing {P : Type} (s : GvState P) (op : GvOp P) (h : gvTry s op = none) :
    gvStep s op = s := by
  simp [gvStep, h]

/-- An operation that is refused announces nothing. -/
theorem governor_refused_is_silent {P : Type} (s : GvState P) (op : GvOp P) (h : gvTry s op = none) :
    gvHeard s op = [] := by
  simp [gvHeard, h]

/-- An audit announces itself once, then each of its findings once. -/
theorem governor_audit_announces {P : Type} (s : GvState P) (prims : List P) :
    gvHeard s (.audit prims) = "audit:completed" :: List.replicate (gvFindings s prims).length "audit:finding" := by
  simp [gvHeard, gvTry, List.map_const']

end governor

end Uncode.L8
