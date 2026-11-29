import Uncode.Level5

/-!
# Level 6: council

The rules of the bricks of level 6, proved on small models. Started 29 Nov 2026 with the council.
-/

namespace Uncode.L6

/-! ## council: one score per member, kept between 0 and 1, a failed member scores 0, the weighted
average decides, weight 0 counts for nothing, the feedback names exactly the failing lenses

Scores are in hundredths. A member's evaluator gives a number, possibly out of range, or fails. Its
score is that number held between 0 and 100, and 0 when it failed. A member passes when its score
reaches its threshold. The council passes when the weighted average of the scores reaches the
aggregate threshold, or, when it asks for unanimity, when every member passes. A council whose
weights add up to 0 has an aggregate of 0. The feedback names the failing members, in order.
-/

section council

inductive CoRaw where
  | val (x : Int)
  | fail

structure CoMember where
  raw : CoRaw
  weight : Nat
  threshold : Nat

structure CoCfg where
  members : List CoMember
  aggThreshold : Nat
  unanimous : Bool

def coScore : CoRaw → Nat
  | .val x => min 100 x.toNat
  | .fail => 0

def coPass (m : CoMember) : Bool := decide (m.threshold ≤ coScore m.raw)

/-- The weighted sum of the scores, and the sum of the weights: the aggregate is their quotient. -/
def coNum : List CoMember → Nat
  | [] => 0
  | m :: ms => m.weight * coScore m.raw + coNum ms

def coDen : List CoMember → Nat
  | [] => 0
  | m :: ms => m.weight + coDen ms

def coOverall (c : CoCfg) : Bool :=
  if c.unanimous then c.members.all coPass
  else if coDen c.members = 0 then decide (c.aggThreshold = 0)
  else decide (c.aggThreshold * coDen c.members ≤ coNum c.members)

def coDefault : CoMember := ⟨.fail, 0, 0⟩

def coFailing (ms : List CoMember) : List Nat :=
  (List.range ms.length).filter fun i => !coPass (ms.getD i coDefault)

/-- A score is between 0 and 100, and a member that failed scores 0. -/
theorem council_score_in_range (r : CoRaw) : coScore r ≤ 100 ∧ (r = .fail → coScore r = 0) := by
  cases r with
  | val x => exact ⟨Nat.min_le_left _ _, fun h => by cases h⟩
  | fail => exact ⟨by simp [coScore], fun _ => rfl⟩

/-- The aggregate is between 0 and 1: the weighted sum is at most 100 times the weights. -/
theorem council_aggregate_in_range (ms : List CoMember) : coNum ms ≤ 100 * coDen ms := by
  induction ms with
  | nil => simp [coNum, coDen]
  | cons m ms ih =>
    simp only [coNum, coDen, Nat.mul_add]
    have := (council_score_in_range m.raw).1
    have : m.weight * coScore m.raw ≤ 100 * m.weight := by
      rw [Nat.mul_comm 100]; exact Nat.mul_le_mul_left _ this
    omega

theorem council_num_append (a b : List CoMember) : coNum (a ++ b) = coNum a + coNum b := by
  induction a with
  | nil => simp [coNum]
  | cons m ms ih => simp [coNum, ih]; omega

theorem council_den_append (a b : List CoMember) : coDen (a ++ b) = coDen a + coDen b := by
  induction a with
  | nil => simp [coDen]
  | cons m ms ih => simp [coDen, ih]; omega

/-- A member of weight 0 counts for nothing in the aggregate. -/
theorem council_zero_weight_no_effect (a b : List CoMember) (r : CoRaw) (t : Nat) :
    coNum (a ++ ⟨r, 0, t⟩ :: b) = coNum (a ++ b) ∧ coDen (a ++ ⟨r, 0, t⟩ :: b) = coDen (a ++ b) := by
  simp [council_num_append, council_den_append, coNum, coDen]

/-- A better score never turns a pass into a fail: raising one member's score keeps a passing
council passing, by the aggregate or by unanimity. -/
theorem council_better_score_keeps_pass (c : CoCfg) (a b : List CoMember) (m m' : CoMember)
    (hm : c.members = a ++ m :: b) (hw : m'.weight = m.weight) (ht : m'.threshold = m.threshold)
    (hs : coScore m.raw ≤ coScore m'.raw) (hp : coOverall c = true) :
    coOverall { c with members := a ++ m' :: b } = true := by
  unfold coOverall at hp ⊢
  have hpass : coPass m = true → coPass m' = true := by
    simp only [coPass, decide_eq_true_eq, ht]; omega
  have hden : coDen (a ++ m' :: b) = coDen (a ++ m :: b) := by
    simp [council_den_append, coDen, hw]
  have hnum : coNum (a ++ m :: b) ≤ coNum (a ++ m' :: b) := by
    simp only [council_num_append, coNum, hw]
    have := Nat.mul_le_mul_left m.weight hs
    omega
  rw [hm] at hp
  cases hu : c.unanimous with
  | true =>
    simp only [hu, if_true, List.all_append, List.all_cons, Bool.and_eq_true] at hp ⊢
    exact ⟨hp.1, hpass hp.2.1, hp.2.2⟩
  | false =>
    simp only [hu, Bool.false_eq_true, if_false] at hp ⊢
    rw [hden]
    by_cases h0 : coDen (a ++ m :: b) = 0
    · simp only [h0, if_true] at hp ⊢; exact hp
    · simp only [h0, if_false, decide_eq_true_eq] at hp ⊢
      omega

/-- By unanimity, the council passes exactly when every member does. -/
theorem council_unanimous (c : CoCfg) (h : c.unanimous = true) :
    coOverall c = true ↔ ∀ m ∈ c.members, coPass m = true := by
  simp [coOverall, h]

/-- The feedback names exactly the failing members. -/
theorem council_feedback_names_the_failing (ms : List CoMember) (i : Nat) :
    i ∈ coFailing ms ↔ i < ms.length ∧ coPass (ms.getD i coDefault) = false := by
  simp [coFailing]

end council


/-! ## factory: a locked brick is never built again, a build tries at most `maxRetries + 1` times and
locks at the first good score, it fails only when every try was used, levels go in order

A brick's build is a row of tries. A try makes the code and scores it, or fails; whether it fails,
and its score, are given, by the brick and by how many tries of it came before. A try that scores
at least the lock threshold locks the brick and ends the build; otherwise the next try starts, up
to `maxRetries + 1` tries; then the brick has failed. A locked brick is not built again. Building
everything goes level by level, and stops after a level that is not all locked.
-/

section factory

inductive FaTry where
  | error
  | score (s : Nat)

inductive FaState where
  | pending
  | locked
  | failed
  deriving DecidableEq

structure FaCfg where
  retries : Nat
  threshold : Nat
  outcome : Nat → Nat → FaTry

structure FaSt where
  state : Nat → FaState
  calls : Nat → Nat
  attempts : Nat → Nat

def faGood (c : FaCfg) : FaTry → Bool
  | .error => false
  | .score s => decide (c.threshold ≤ s)

def faSet {α} (f : Nat → α) (p : Nat) (v : α) : Nat → α := fun q => if q = p then v else f q

/-- The tries of brick `p`, `k` left, `n` made in this build. -/
def faTries (c : FaCfg) (p : Nat) : Nat → Nat → FaSt → FaSt
  | 0, n, st => { st with state := faSet st.state p .failed, attempts := faSet st.attempts p n }
  | k + 1, n, st =>
    if faGood c (c.outcome p (st.calls p)) then
      { st with state := faSet st.state p .locked, attempts := faSet st.attempts p (n + 1),
                calls := faSet st.calls p (st.calls p + 1) }
    else faTries c p k (n + 1) { st with calls := faSet st.calls p (st.calls p + 1) }

def faBuild (c : FaCfg) (st : FaSt) (p : Nat) : FaSt :=
  if st.state p = .locked then st else faTries c p (c.retries + 1) 0 st

/-- Build every brick of each level in turn; stop after a level that is not all locked. -/
def faBuildAll (c : FaCfg) : List (List Nat) → FaSt → FaSt
  | [], st => st
  | lv :: lvs, st =>
    let st' := lv.foldl (faBuild c) st
    if lv.all (fun p => st'.state p = .locked) then faBuildAll c lvs st' else st'

theorem fa_set_same {α} (f : Nat → α) (p : Nat) (v : α) : faSet f p v p = v := by simp [faSet]
theorem fa_set_other {α} (f : Nat → α) (p q : Nat) (v : α) (h : q ≠ p) : faSet f p v q = f q := by simp [faSet, h]

/-- A locked brick is not built again: nothing changes and nothing is called. -/
theorem factory_locked_is_skipped (c : FaCfg) (st : FaSt) (p : Nat) (h : st.state p = .locked) :
    faBuild c st p = st := by simp [faBuild, h]

theorem fa_tries_spec (c : FaCfg) (p : Nat) : ∀ (k n : Nat) (st : FaSt),
    (faTries c p k n st).calls p ≤ st.calls p + k ∧
    (∀ q, q ≠ p → (faTries c p k n st).calls q = st.calls q ∧ (faTries c p k n st).state q = st.state q) ∧
    ((faTries c p k n st).state p = .locked ∨ (faTries c p k n st).state p = .failed) ∧
    ((faTries c p k n st).state p = .failed → (faTries c p k n st).calls p = st.calls p + k ∧
      ∀ j, j < k → faGood c (c.outcome p (st.calls p + j)) = false) := by
  intro k
  induction k with
  | zero =>
    intro n st
    refine ⟨by simp [faTries], fun q hq => ?_, Or.inr (by simp [faTries, fa_set_same]), fun _ => ⟨by simp [faTries], fun j hj => absurd hj (by omega)⟩⟩
    simp [faTries, fa_set_other _ _ _ _ hq]
  | succ k ih =>
    intro n st
    unfold faTries
    split
    · rename_i hg
      refine ⟨by simp only [fa_set_same]; omega, fun q hq => by simp [fa_set_other _ _ _ _ hq], Or.inl (by simp [fa_set_same]),
        fun h => by simp [fa_set_same] at h⟩
    · rename_i hg
      obtain ⟨a, b, d, e⟩ := ih (n + 1) { st with calls := faSet st.calls p (st.calls p + 1) }
      simp only [fa_set_same] at a e
      refine ⟨by omega, fun q hq => ?_, d, fun h => ?_⟩
      · obtain ⟨b1, b2⟩ := b q hq
        exact ⟨by rw [b1]; exact fa_set_other _ _ _ _ hq, b2⟩
      · obtain ⟨e1, e2⟩ := e h
        refine ⟨by omega, fun j hj => ?_⟩
        cases j with
        | zero => simpa using hg
        | succ j => have := e2 j (by omega); rw [show st.calls p + 1 + j = st.calls p + (j + 1) by omega] at this; exact this

/-- A build tries at most `maxRetries + 1` times, touches no other brick, and ends locked or failed;
it fails only when every try was used and none reached the lock threshold. -/
theorem factory_build_bounded (c : FaCfg) (st : FaSt) (p : Nat) (h : st.state p ≠ .locked) :
    (faBuild c st p).calls p ≤ st.calls p + (c.retries + 1) ∧
    (∀ q, q ≠ p → (faBuild c st p).state q = st.state q) ∧
    ((faBuild c st p).state p = .locked ∨ (faBuild c st p).state p = .failed) ∧
    ((faBuild c st p).state p = .failed →
      ∀ j, j < c.retries + 1 → faGood c (c.outcome p (st.calls p + j)) = false) := by
  obtain ⟨a, b, d, e⟩ := fa_tries_spec c p (c.retries + 1) 0 st
  simp only [faBuild, h, if_false]
  exact ⟨a, fun q hq => (b q hq).2, d, fun hf => (e hf).2⟩

/-- A build locks at the first try that reaches the lock threshold: if the first try is good, the
brick is locked after one call. -/
theorem factory_locks_at_first_good (c : FaCfg) (st : FaSt) (p : Nat) (h : st.state p ≠ .locked)
    (hg : faGood c (c.outcome p (st.calls p)) = true) :
    (faBuild c st p).state p = .locked ∧ (faBuild c st p).calls p = st.calls p + 1 ∧ (faBuild c st p).attempts p = 1 := by
  simp [faBuild, h, faTries, hg, fa_set_same]

theorem fa_build_keeps_locked (c : FaCfg) (st : FaSt) (p q : Nat) (h : st.state q = .locked) :
    (faBuild c st p).state q = .locked := by
  by_cases hp : st.state p = .locked
  · simp [faBuild, hp, h]
  · by_cases hq : q = p
    · subst hq; exact absurd h hp
    · rw [(factory_build_bounded c st p hp).2.1 q hq]; exact h

theorem fa_fold_keeps_locked (c : FaCfg) : ∀ (ps : List Nat) (st : FaSt) (q : Nat), st.state q = .locked →
    (ps.foldl (faBuild c) st).state q = .locked := by
  intro ps
  induction ps with
  | nil => intro st q h; exact h
  | cons p ps ih => intro st q h; exact ih _ q (fa_build_keeps_locked c st p q h)

/-- A locked brick stays locked, whatever is built after. -/
theorem factory_locked_stays_locked (c : FaCfg) : ∀ (lvs : List (List Nat)) (st : FaSt) (q : Nat),
    st.state q = .locked → (faBuildAll c lvs st).state q = .locked := by
  intro lvs
  induction lvs with
  | nil => intro st q h; exact h
  | cons lv lvs ih =>
    intro st q h
    have := fa_fold_keeps_locked c lv st q h
    simp only [faBuildAll]
    split
    · exact ih _ q this
    · exact this

/-- Levels go in order: the bricks of a later level are built only when every brick of the levels
before is locked. Here: if the first level is not all locked, nothing of the others is called. -/
theorem factory_levels_in_order (c : FaCfg) (lv : List Nat) (lvs : List (List Nat)) (st : FaSt)
    (hn : lv.all (fun p => (lv.foldl (faBuild c) st).state p = .locked) = false) :
    faBuildAll c (lv :: lvs) st = lv.foldl (faBuild c) st := by
  simp [faBuildAll, hn]

end factory

end Uncode.L6
