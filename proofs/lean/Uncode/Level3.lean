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
  | waiting | allowed | denied | started | done | failed
  deriving DecidableEq, Repr

/-- One request: who asked, whether its rule needs approval and from how many different people
(`need`), who may approve (`may`; the requester is excluded separately), where it stands, and who
has approved so far. -/
structure Req (A : Type u) where
  who : A
  needs : Bool
  need : Nat
  may : A → Bool
  status : Status
  approvedBy : List A

inductive Ev (A : Type u) where
  | approve (a : A)
  | deny (a : A)
  | start (a : A)
  | done (a : A)
  | fail (a : A)

/-- A fresh request: waiting when its rule needs an approval, allowed otherwise. -/
def openReq (who : A) (needs : Bool) (need : Nat) (may : A → Bool) : Req A :=
  ⟨who, needs, need, may, if needs then .waiting else .allowed, []⟩

/-- One event. `none` means the gate refuses it. An approval is refused from the requester, from
someone not permitted, and from someone who already approved. The request becomes allowed when
the number of approvers reaches `need`. One denial is final. -/
def step (r : Req A) : Ev A → Option (Req A)
  | .approve a =>
    if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy
    then some { r with approvedBy := a :: r.approvedBy,
                       status := if r.need ≤ r.approvedBy.length + 1 then .allowed else .waiting }
    else none
  | .deny a =>
    if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true
    then some { r with status := .denied } else none
  | .start a =>
    if r.status = .allowed ∧ a = r.who then some { r with status := .started } else none
  | .done a =>
    if (r.status = .allowed ∨ r.status = .started) ∧ a = r.who then some { r with status := .done } else none
  | .fail a =>
    if r.status = .started ∧ a = r.who then some { r with status := .failed } else none

/-- A whole history: every event must be accepted. -/
def run (r : Req A) : List (Ev A) → Option (Req A)
  | [] => some r
  | e :: es => match step r e with
    | none => none
    | some r' => run r' es

/-- What holds of every request the gate has handled: the approvers are different people, none is
the requester, each was permitted, and if the request got past waiting without being denied, under
a rule that needs approval, there are at least `need` of them. -/
def Past (s : Status) : Prop := s = .started ∨ s = .done ∨ s = .failed

def Backed (r : Req A) : Prop :=
  r.approvedBy.Nodup ∧ (∀ a ∈ r.approvedBy, a ≠ r.who ∧ r.may a = true) ∧
  (r.needs = true → (r.status = .allowed ∨ Past r.status) → r.need ≤ r.approvedBy.length)

omit [DecidableEq A] in
theorem gate_open_backed (who : A) (needs : Bool) (need : Nat) (may : A → Bool) :
    Backed (openReq who needs need may) := by
  refine ⟨List.nodup_nil, fun a h => absurd h List.not_mem_nil, ?_⟩
  intro hn hs
  have hn' : needs = true := hn
  subst hn'
  simp [openReq, Past] at hs

theorem gate_step_keeps_backed (r r' : Req A) (e : Ev A) (hb : Backed r) (h : step r e = some r') :
    Backed r' := by
  obtain ⟨hnd, hmem, hcount⟩ := hb
  cases e with
  | approve a =>
    simp only [step] at h
    split at h
    · rename_i hc
      obtain ⟨_, _, hne, hmay, hnew⟩ := hc
      cases Option.some.inj h
      refine ⟨List.nodup_cons.mpr ⟨hnew, hnd⟩, ?_, ?_⟩
      · intro x hx
        cases hx with
        | head => exact ⟨hne, hmay⟩
        | tail _ hx => exact hmem x hx
      · intro _ hs
        by_cases hle : r.need ≤ r.approvedBy.length + 1
        · simpa using hle
        · simp [hle, Past] at hs
    · cases h
  | deny a =>
    simp only [step] at h
    split at h
    · cases Option.some.inj h
      refine ⟨hnd, hmem, ?_⟩
      intro _ hs
      simp [Past] at hs
    · cases h
  | start a =>
    simp only [step] at h
    split at h
    · rename_i hc
      cases Option.some.inj h
      exact ⟨hnd, hmem, fun hn _ => hcount hn (Or.inl hc.1)⟩
    · cases h
  | done a =>
    simp only [step] at h
    split at h
    · rename_i hc
      cases Option.some.inj h
      refine ⟨hnd, hmem, fun hn _ => hcount hn ?_⟩
      cases hc.1 with
      | inl h1 => exact Or.inl h1
      | inr h1 => exact Or.inr (Or.inl h1)
    · cases h
  | fail a =>
    simp only [step] at h
    split at h
    · rename_i hc
      cases Option.some.inj h
      exact ⟨hnd, hmem, fun hn _ => hcount hn (Or.inr (Or.inl hc.1))⟩
    · cases h

/-- A step never changes who asked, what the rule demands, or who may approve. -/
theorem gate_step_keeps_rule (r r' : Req A) (e : Ev A) (h : step r e = some r') :
    r'.who = r.who ∧ r'.needs = r.needs ∧ r'.need = r.need ∧ r'.may = r.may := by
  cases e <;> simp only [step] at h <;> split at h <;>
    first | (cases Option.some.inj h; exact ⟨rfl, rfl, rfl, rfl⟩) | cases h

theorem gate_run_keeps_backed (r r' : Req A) (es : List (Ev A)) (hb : Backed r) (h : run r es = some r') :
    Backed r' ∧ r'.who = r.who ∧ r'.needs = r.needs ∧ r'.need = r.need ∧ r'.may = r.may := by
  induction es generalizing r with
  | nil => cases Option.some.inj h; exact ⟨hb, rfl, rfl, rfl, rfl⟩
  | cons e es ih =>
    simp only [run] at h
    split at h
    · cases h
    · rename_i r1 hs
      obtain ⟨h1, h2, h3, h4⟩ := gate_step_keeps_rule r r1 e hs
      obtain ⟨hb', k1, k2, k3, k4⟩ := ih r1 (gate_step_keeps_backed r r1 e hb hs) h
      exact ⟨hb', k1.trans h1, k2.trans h2, k3.trans h3, k4.trans h4⟩

/-- The point of the gate. Whatever events arrive, in whatever order: if a request under a rule
that needs `need` approvals ends up done, then at least `need` different people approved it, none
of them the requester, each of them permitted to approve. -/
theorem gate_past_needs_approval (who : A) (need : Nat) (may : A → Bool) (es : List (Ev A)) (r : Req A)
    (h : run (openReq who true need may) es = some r) (hd : Past r.status) :
    r.approvedBy.Nodup ∧ need ≤ r.approvedBy.length ∧ ∀ a ∈ r.approvedBy, a ≠ who ∧ may a = true := by
  obtain ⟨⟨hnd, hmem, hcount⟩, hw, hn, hk, hm⟩ :=
    gate_run_keeps_backed _ r es (gate_open_backed who true need may) h
  have hw' : r.who = who := hw
  have hk' : r.need = need := hk
  have hm' : r.may = may := hm
  have hn' : r.needs = true := hn
  refine ⟨hnd, ?_, ?_⟩
  · rw [← hk']; exact hcount hn' (Or.inr hd)
  · intro a ha
    have := hmem a ha
    rw [hw', hm'] at this
    exact this

/-- The same, read for a finished action. -/
theorem gate_done_needs_approval (who : A) (need : Nat) (may : A → Bool) (es : List (Ev A)) (r : Req A)
    (h : run (openReq who true need may) es = some r) (hd : r.status = .done) :
    r.approvedBy.Nodup ∧ need ≤ r.approvedBy.length ∧ ∀ a ∈ r.approvedBy, a ≠ who ∧ may a = true :=
  gate_past_needs_approval who need may es r h (Or.inr (Or.inl hd))

/-- And for one that has only begun: nothing touches the outside world before the approvals are in. -/
theorem gate_start_needs_approval (who : A) (need : Nat) (may : A → Bool) (es : List (Ev A)) (r : Req A)
    (h : run (openReq who true need may) es = some r) (hd : r.status = .started) :
    r.approvedBy.Nodup ∧ need ≤ r.approvedBy.length ∧ ∀ a ∈ r.approvedBy, a ≠ who ∧ may a = true :=
  gate_past_needs_approval who need may es r h (Or.inl hd)

/-- With "two approvers": a done request was approved by two different people other than the requester. -/
theorem gate_two_approvers (who : A) (may : A → Bool) (es : List (Ev A)) (r : Req A)
    (h : run (openReq who true 2 may) es = some r) (hd : r.status = .done) :
    ∃ a b, a ≠ b ∧ a ≠ who ∧ b ≠ who ∧ may a = true ∧ may b = true := by
  obtain ⟨hnd, hlen, hmem⟩ := gate_done_needs_approval who 2 may es r h hd
  match hl : r.approvedBy, hnd, hlen, hmem with
  | a :: b :: rest, hnd, _, hmem =>
    have hab : a ≠ b := fun e => (List.nodup_cons.mp hnd).1 (by rw [e]; exact List.mem_cons_self)
    exact ⟨a, b, hab, (hmem a List.mem_cons_self).1, (hmem b (List.mem_cons_of_mem _ List.mem_cons_self)).1,
      (hmem a List.mem_cons_self).2, (hmem b (List.mem_cons_of_mem _ List.mem_cons_self)).2⟩
  | [], _, hlen, _ => simp at hlen
  | [_], _, hlen, _ => simp at hlen

/-- Nobody approves their own request. -/
theorem gate_no_self_approval (r : Req A) : step r (.approve r.who) = none := by
  simp [step]

/-- The same person cannot approve twice. -/
theorem gate_no_double_approval (r : Req A) (a : A) (h : a ∈ r.approvedBy) : step r (.approve a) = none := by
  simp [step, h]

/-- A waiting request cannot run. -/
theorem gate_waiting_cannot_run (r : Req A) (a : A) (h : r.status = .waiting) : step r (.done a) = none := by
  simp [step, h]

/-- Denied, done and failed are final: nothing is accepted after them. -/
theorem gate_final (r : Req A) (e : Ev A) (h : r.status = .denied ∨ r.status = .done ∨ r.status = .failed) :
    step r e = none := by
  cases e <;> rcases h with hs | hs | hs <;> simp [step, hs]

/-! ### Acting on the world: an action starts at most once -/

def isStart : Ev A → Bool
  | .start _ => true
  | _ => false

/-- How many times a history says "start". -/
def starts (es : List (Ev A)) : Nat := (es.filter isStart).length

/-- Once an action has started, every later event leaves it started, done or failed, and none of
them is another start. -/
theorem gate_past_stays (r r' : Req A) (e : Ev A) (hp : Past r.status) (h : step r e = some r') :
    Past r'.status ∧ isStart e = false := by
  cases e with
  | approve a =>
    simp only [step] at h
    split at h
    · rename_i hc
      rcases hp with hp | hp | hp <;> simp [hp] at hc
    · cases h
  | deny a =>
    simp only [step] at h
    split at h
    · rename_i hc
      rcases hp with hp | hp | hp <;> simp [hp] at hc
    · cases h
  | start a =>
    simp only [step] at h
    split at h
    · rename_i hc
      rcases hp with hp | hp | hp <;> simp [hp] at hc
    · cases h
  | done a =>
    simp only [step] at h
    split at h
    · cases Option.some.inj h
      exact ⟨Or.inr (Or.inl rfl), rfl⟩
    · cases h
  | fail a =>
    simp only [step] at h
    split at h
    · cases Option.some.inj h
      exact ⟨Or.inr (Or.inr rfl), rfl⟩
    · cases h

theorem gate_no_restart (r r' : Req A) (es : List (Ev A)) (hp : Past r.status) (h : run r es = some r') :
    starts es = 0 := by
  induction es generalizing r with
  | nil => rfl
  | cons e es ih =>
    simp only [run] at h
    split at h
    · cases h
    · rename_i r1 hs
      obtain ⟨hp1, he⟩ := gate_past_stays r r1 e hp hs
      have := ih r1 hp1 h
      simp [starts, List.filter, he] at this ⊢
      exact this

/-- Whatever events arrive, in whatever order, an accepted history holds at most one start:
the gate never lets the same action touch the outside world twice. -/
theorem gate_starts_at_most_once (r r' : Req A) (es : List (Ev A)) (h : run r es = some r') :
    starts es ≤ 1 := by
  induction es generalizing r with
  | nil => exact Nat.zero_le 1
  | cons e es ih =>
    simp only [run] at h
    split at h
    · cases h
    · rename_i r1 hs
      cases e with
      | start a =>
        have hst : r1.status = .started := by
          simp only [step] at hs
          split at hs
          · cases Option.some.inj hs; rfl
          · cases hs
        have h0 := gate_no_restart r1 r' es (Or.inl hst) h
        simp [starts, List.filter, isStart] at h0 ⊢
        omega
      | approve a => simpa [starts, List.filter, isStart] using ih r1 h
      | deny a => simpa [starts, List.filter, isStart] using ih r1 h
      | done a => simpa [starts, List.filter, isStart] using ih r1 h
      | fail a => simpa [starts, List.filter, isStart] using ih r1 h

/-- A rule that needs no approval: the requester, and only the requester, can run it at once. -/
theorem gate_free_rule_runs (who : A) (need : Nat) (may : A → Bool) :
    (step (openReq who false need may) (.done who)).map (·.status) = some .done := by
  simp [step, openReq]

end Uncode.L3
