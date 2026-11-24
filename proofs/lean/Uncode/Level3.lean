import Uncode.Level1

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
  /-- Whether the rule wants a passing check first, who may check, and who made the last passing check. -/
  needsCheck : Bool
  mayCheck : A → Bool
  checkedBy : Option A

inductive Ev (A : Type u) where
  | approve (a : A)
  | deny (a : A)
  | check (a : A) (passed : Bool)
  | start (a : A)
  | done (a : A)
  | fail (a : A)

/-- A fresh request: waiting when its rule needs an approval, allowed otherwise. -/
def openReq (who : A) (needs : Bool) (need : Nat) (may : A → Bool) : Req A :=
  ⟨who, needs, need, may, if needs then .waiting else .allowed, [], false, fun _ => false, none⟩

/-- A fresh request under a rule that also wants a passing check: it waits. -/
def openChecked (who : A) (needs : Bool) (need : Nat) (may mayCheck : A → Bool) : Req A :=
  ⟨who, needs, need, may, .waiting, [], true, mayCheck, none⟩

/-- One event. `none` means the gate refuses it. An approval is refused from the requester, from
someone not permitted, and from someone who already approved. The request becomes allowed when
the number of approvers reaches `need`. One denial is final. -/
def step (r : Req A) : Ev A → Option (Req A)
  | .approve a =>
    if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy
        ∧ (r.needsCheck = true → r.checkedBy.isSome = true)
    then some { r with approvedBy := a :: r.approvedBy,
                       status := if r.need ≤ r.approvedBy.length + 1 then .allowed else .waiting }
    else none
  | .deny a =>
    if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true
    then some { r with status := .denied } else none
  | .check a passed =>
    if r.needsCheck = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.mayCheck a = true
    then some { r with checkedBy := if passed then some a else none,
                       status := if passed = true ∧ r.needs = false then .allowed else r.status }
    else none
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
      obtain ⟨_, _, hne, hmay, hnew, _⟩ := hc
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
  | check a passed =>
    simp only [step] at h
    split at h
    · rename_i hc
      cases Option.some.inj h
      refine ⟨hnd, hmem, ?_⟩
      intro hn hs
      have hn' : r.needs = true := hn
      simp [hn', hc.2.1, Past] at hs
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
  | check a passed =>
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
      | check a p => simpa [starts, List.filter, isStart] using ih r1 h
      | done a => simpa [starts, List.filter, isStart] using ih r1 h
      | fail a => simpa [starts, List.filter, isStart] using ih r1 h

/-- A rule that needs no approval: the requester, and only the requester, can run it at once. -/
theorem gate_free_rule_runs (who : A) (need : Nat) (may : A → Bool) :
    (step (openReq who false need may) (.done who)).map (·.status) = some .done := by
  simp [step, openReq]

/-! ### Checks: nothing opens before someone else saw the check pass -/

/-- What holds of every request the gate has handled: whoever made the last passing check is not
the requester and was permitted to check, and if the rule wants a check and the request got past
waiting without being denied, such a check exists. -/
def Checked (r : Req A) : Prop :=
  (∀ a, r.checkedBy = some a → a ≠ r.who ∧ r.mayCheck a = true) ∧
  (r.needsCheck = true → (r.status = .allowed ∨ Past r.status) → r.checkedBy.isSome = true)

omit [DecidableEq A] in
theorem gate_open_checked (who : A) (needs : Bool) (need : Nat) (may mayCheck : A → Bool) :
    Checked (openChecked who needs need may mayCheck) := by
  refine ⟨fun a h => by simp [openChecked] at h, fun _ hs => by simp [openChecked, Past] at hs⟩

theorem gate_step_keeps_checked (r r' : Req A) (e : Ev A) (hc : Checked r) (h : step r e = some r') :
    Checked r' ∧ r'.who = r.who ∧ r'.needsCheck = r.needsCheck ∧ r'.mayCheck = r.mayCheck := by
  obtain ⟨hby, hneed⟩ := hc
  cases e with
  | approve a =>
    simp only [step] at h
    split at h
    · rename_i hcond
      cases Option.some.inj h
      exact ⟨⟨hby, fun hn _ => hcond.2.2.2.2.2 hn⟩, rfl, rfl, rfl⟩
    · cases h
  | deny a =>
    simp only [step] at h
    split at h
    · cases Option.some.inj h
      exact ⟨⟨hby, fun _ hs => by simp [Past] at hs⟩, rfl, rfl, rfl⟩
    · cases h
  | check a passed =>
    simp only [step] at h
    split at h
    · rename_i hcond
      obtain ⟨_, hw, hne, hmay⟩ := hcond
      cases Option.some.inj h
      refine ⟨⟨?_, ?_⟩, rfl, rfl, rfl⟩
      · intro x hx
        cases passed with
        | true => simp at hx; subst hx; exact ⟨hne, hmay⟩
        | false => simp at hx
      · intro _ hs
        cases passed with
        | true => simp
        | false => simp [hw, Past] at hs
    · cases h
  | start a =>
    simp only [step] at h
    split at h
    · rename_i hcond
      cases Option.some.inj h
      exact ⟨⟨hby, fun hn _ => hneed hn (Or.inl hcond.1)⟩, rfl, rfl, rfl⟩
    · cases h
  | done a =>
    simp only [step] at h
    split at h
    · rename_i hcond
      cases Option.some.inj h
      refine ⟨⟨hby, fun hn _ => hneed hn ?_⟩, rfl, rfl, rfl⟩
      cases hcond.1 with
      | inl h1 => exact Or.inl h1
      | inr h1 => exact Or.inr (Or.inl h1)
    · cases h
  | fail a =>
    simp only [step] at h
    split at h
    · rename_i hcond
      cases Option.some.inj h
      exact ⟨⟨hby, fun hn _ => hneed hn (Or.inr (Or.inl hcond.1))⟩, rfl, rfl, rfl⟩
    · cases h

theorem gate_run_keeps_checked (r r' : Req A) (es : List (Ev A)) (hc : Checked r) (h : run r es = some r') :
    Checked r' ∧ r'.who = r.who ∧ r'.needsCheck = r.needsCheck ∧ r'.mayCheck = r.mayCheck := by
  induction es generalizing r with
  | nil => cases Option.some.inj h; exact ⟨hc, rfl, rfl, rfl⟩
  | cons e es ih =>
    simp only [run] at h
    split at h
    · cases h
    · rename_i r1 hs
      obtain ⟨hc1, h1, h2, h3⟩ := gate_step_keeps_checked r r1 e hc hs
      obtain ⟨hc', k1, k2, k3⟩ := ih r1 hc1 h
      exact ⟨hc', k1.trans h1, k2.trans h2, k3.trans h3⟩

/-- Whatever events arrive, in whatever order: under a rule that wants a check, a request that is
allowed, started, done or failed has a passing check behind it, made by someone other than the
requester who was permitted to check. -/
theorem gate_open_needs_check (who : A) (needs : Bool) (need : Nat) (may mayCheck : A → Bool)
    (es : List (Ev A)) (r : Req A)
    (h : run (openChecked who needs need may mayCheck) es = some r) (hs : r.status = .allowed ∨ Past r.status) :
    ∃ a, r.checkedBy = some a ∧ a ≠ who ∧ mayCheck a = true := by
  obtain ⟨⟨hby, hneed⟩, hw, hn, hm⟩ :=
    gate_run_keeps_checked _ r es (gate_open_checked who needs need may mayCheck) h
  have hw' : r.who = who := hw
  have hn' : r.needsCheck = true := hn
  have hm' : r.mayCheck = mayCheck := hm
  have hsome := hneed hn' hs
  match hcb : r.checkedBy with
  | some a =>
    have := hby a hcb
    rw [hw', hm'] at this
    exact ⟨a, rfl, this⟩
  | none => simp [hcb] at hsome

/-- Nobody checks their own request. -/
theorem gate_no_self_check (r : Req A) (passed : Bool) : step r (.check r.who passed) = none := by
  simp [step]

/-- Under a rule that wants a check, no approval counts before a check has passed. -/
theorem gate_no_approval_unchecked (r : Req A) (a : A) (hn : r.needsCheck = true) (hc : r.checkedBy = none) :
    step r (.approve a) = none := by
  simp [step, hn, hc]

/-! ## The gate on the chain: the trust column, joined up

The gate's guarantees are about the list of events of a request. The chain (level 1) is what
keeps that list honest: every event is sealed onto the one before. The theorems here join the
two. They assume what the chain theorems assume and cannot be proved of a real hash such as
SHA-256: that the seal never gives the same result for two different inputs (`hinj`) and never
lands back on the starting value (`hg`). Given that, whoever holds the head of the log holds
the whole history, and so every gate guarantee holds of the log anyone can present for that head.
-/

section onTheChain

universe w
variable {H : Type w}

open Uncode.L1 (chainHead chainBuild chainValid Link)

/-- Two logs with the same head replay to the same gate state: the head pins down what the gate decided. -/
theorem gate_state_is_pinned_by_the_head (sealOf : H → Ev A → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (r : Req A) (es es' : List (Ev A)) (h : chainHead sealOf g es' = chainHead sealOf g es) :
    run r es' = run r es := by
  rw [Uncode.L1.chain_head_injective sealOf hinj g hg es' es h]

omit [DecidableEq A] in
/-- A chain of links that verifies and ends in the pinned head is the true log, link for link:
nobody can present a different history for that head. -/
theorem gate_presented_log_is_the_true_log (sealOf : H → Ev A → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (es : List (Ev A)) (c : List (Link H (Ev A))) (hv : chainValid sealOf g c)
    (hhead : chainHead sealOf g (c.map Link.entry) = chainHead sealOf g es) :
    c = chainBuild sealOf g es := by
  have hes := Uncode.L1.chain_head_injective sealOf hinj g hg _ es hhead
  rw [Uncode.L1.chain_valid_is_build sealOf g c hv, hes]

/-- The trust column in one statement. Someone presents a log that verifies and ends in the
pinned head, and replaying it shows a guarded action as done. Then the log is the true one, and
the action was approved by at least `need` different people, none of them the requester, each of
them permitted to approve. -/
theorem gate_done_on_a_pinned_log_was_approved (sealOf : H → Ev A → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (who : A) (need : Nat) (may : A → Bool) (es : List (Ev A)) (c : List (Link H (Ev A)))
    (hv : chainValid sealOf g c)
    (hhead : chainHead sealOf g (c.map Link.entry) = chainHead sealOf g es)
    (r : Req A) (hrun : run (openReq who true need may) (c.map Link.entry) = some r)
    (hd : r.status = .done) :
    c = chainBuild sealOf g es ∧ r.approvedBy.Nodup ∧ need ≤ r.approvedBy.length
      ∧ ∀ a ∈ r.approvedBy, a ≠ who ∧ may a = true :=
  ⟨gate_presented_log_is_the_true_log sealOf hinj g hg es c hv hhead,
    gate_done_needs_approval who need may _ r hrun hd⟩

omit [DecidableEq A] in
/-- Cutting the newest events off a log changes its head (unless nothing was cut): with the head
pinned, a shortened log is noticed. This is the limit the chain alone could not close. -/
theorem gate_a_cut_log_has_another_head (sealOf : H → Ev A → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (kept cut : List (Ev A)) (h : chainHead sealOf g kept = chainHead sealOf g (kept ++ cut)) :
    cut = [] := by
  have := Uncode.L1.chain_head_injective sealOf hinj g hg kept (kept ++ cut) h
  simpa using this.symm

end onTheChain

end Uncode.L3
