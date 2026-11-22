/-!
# uncode.it, level 3, started: gate

An action runs only when its rule allows it. A rule may demand an approval from someone other
than the requester. The code keeps every request in a level 2 record log and replays it; one
request's life is independent of the others, so the model here is one request and the events
that name it.
-/

namespace Uncode.L3

universe u
variable {A : Type u} [DecidableEq A]

inductive Status where
  | waiting | allowed | denied | done
  deriving DecidableEq, Repr

/-- One request: who asked, whether its rule needs an approval, who may approve
(`may`; the requester is excluded separately), where it stands, and who approved it. -/
structure Req (A : Type u) where
  who : A
  needs : Bool
  may : A → Bool
  status : Status
  approvedBy : Option A

inductive Ev (A : Type u) where
  | approve (a : A)
  | deny (a : A)
  | done (a : A)

/-- A fresh request: waiting when its rule needs an approval, allowed otherwise. -/
def openReq (who : A) (needs : Bool) (may : A → Bool) : Req A :=
  ⟨who, needs, may, if needs then .waiting else .allowed, none⟩

/-- One event. `none` means the gate refuses it. -/
def step (r : Req A) : Ev A → Option (Req A)
  | .approve a =>
    if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true
    then some { r with status := .allowed, approvedBy := some a } else none
  | .deny a =>
    if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true
    then some { r with status := .denied } else none
  | .done a =>
    if r.status = .allowed ∧ a = r.who then some { r with status := .done } else none

/-- A whole history: every event must be accepted. -/
def run (r : Req A) : List (Ev A) → Option (Req A)
  | [] => some r
  | e :: es => match step r e with
    | none => none
    | some r' => run r' es

/-- What must hold of a request that is allowed or done under a rule that needs approval:
someone approved it, that someone is not the requester, and was permitted to approve. -/
def Backed (r : Req A) : Prop :=
  r.needs = true → (r.status = .allowed ∨ r.status = .done) →
    ∃ a, r.approvedBy = some a ∧ a ≠ r.who ∧ r.may a = true

omit [DecidableEq A] in
theorem gate_open_backed (who : A) (needs : Bool) (may : A → Bool) : Backed (openReq who needs may) := by
  intro hn hs
  have hn' : needs = true := hn
  subst hn'
  simp [openReq] at hs

theorem gate_step_keeps_backed (r r' : Req A) (e : Ev A) (hb : Backed r) (h : step r e = some r') :
    Backed r' := by
  cases e with
  | approve a =>
    simp only [step] at h
    split at h
    · rename_i hc
      cases Option.some.inj h
      intro _ _
      exact ⟨a, rfl, hc.2.2.1, hc.2.2.2⟩
    · cases h
  | deny a =>
    simp only [step] at h
    split at h
    · cases Option.some.inj h
      intro _ hs
      simp at hs
    · cases h
  | done a =>
    simp only [step] at h
    split at h
    · rename_i hc
      cases Option.some.inj h
      intro hn _
      exact hb hn (Or.inl hc.1)
    · cases h

theorem gate_run_keeps_backed (r r' : Req A) (es : List (Ev A)) (hb : Backed r) (h : run r es = some r') :
    Backed r' := by
  induction es generalizing r with
  | nil => cases Option.some.inj h; exact hb
  | cons e es ih =>
    simp only [run] at h
    split at h
    · cases h
    · rename_i r1 hs
      exact ih r1 (gate_step_keeps_backed r r1 e hb hs) h

/-- The point of the gate. Whatever events arrive, in whatever order: if a request under a rule
that needs approval ends up done, then someone other than the requester, permitted to approve,
approved it. -/
theorem gate_done_needs_approval (who : A) (may : A → Bool) (es : List (Ev A)) (r : Req A)
    (h : run (openReq who true may) es = some r) (hd : r.status = .done) :
    ∃ a, r.approvedBy = some a ∧ a ≠ r.who ∧ r.may a = true :=
  gate_run_keeps_backed _ r es (gate_open_backed who true may) h
    (by
      have : ∀ (q q' : Req A) (l : List (Ev A)), run q l = some q' → q'.needs = q.needs := by
        intro q q' l
        induction l generalizing q with
        | nil => intro h; cases Option.some.inj h; rfl
        | cons e l ih =>
          intro h
          simp only [run] at h
          split at h
          · cases h
          · rename_i q1 hs
            have h1 : q1.needs = q.needs := by
              cases e <;> simp only [step] at hs <;> split at hs <;>
                first | (cases Option.some.inj hs; rfl) | cases hs
            rw [ih q1 h, h1]
      rw [this _ r es h]; rfl)
    (Or.inr hd)

/-- Nobody approves their own request. -/
theorem gate_no_self_approval (r : Req A) : step r (.approve r.who) = none := by
  simp [step]

/-- A waiting request cannot run. -/
theorem gate_waiting_cannot_run (r : Req A) (a : A) (h : r.status = .waiting) : step r (.done a) = none := by
  simp [step, h]

/-- Denied and done are final: nothing is accepted after them. -/
theorem gate_final (r : Req A) (e : Ev A) (h : r.status = .denied ∨ r.status = .done) : step r e = none := by
  cases e <;> cases h <;> rename_i hs <;> simp [step, hs]

/-- A rule that needs no approval: the requester, and only the requester, can run it at once. -/
theorem gate_free_rule_runs (who : A) (may : A → Bool) :
    (step (openReq who false may) (.done who)).map (·.status) = some .done := by
  simp [step, openReq]

end Uncode.L3
