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

end Uncode.L6
