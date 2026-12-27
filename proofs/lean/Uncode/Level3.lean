import Uncode.Level1
import Uncode.Level2

/-!
# uncode.it, level 3, started: gate

An action runs only when its rule allows it. A rule may demand an approval from someone other
than the requester. The code keeps every request in a level 2 record log and replays it; one
request's life is independent of the others (`gate_a_request_in_a_log_goes_its_own_way`, below),
so the model here is one request and the events that name it.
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
the number of approvers reaches `need`. One denial is final, and it is taken until the action starts
(27 Dec 2026): a no takes back a yes. -/
def step (r : Req A) : Ev A → Option (Req A)
  | .approve a =>
    if r.needs = true ∧ r.status = .waiting ∧ a ≠ r.who ∧ r.may a = true ∧ a ∉ r.approvedBy
        ∧ (r.needsCheck = true → r.checkedBy.isSome = true)
    then some { r with approvedBy := a :: r.approvedBy,
                       status := if r.need ≤ r.approvedBy.length + 1 then .allowed else .waiting }
    else none
  | .deny a =>
    if r.needs = true ∧ (r.status = .waiting ∨ r.status = .allowed) ∧ a ≠ r.who ∧ r.may a = true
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
that needs `need` approvals has gone past approval (started, done or failed), then at least `need`
different people approved it, none of them the requester, each of them permitted to approve. -/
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

/-- With "two approvers": when a request is done, there are two different people other than the
requester who are permitted to approve. That they are the ones who approved is not stated here;
`gate_past_needs_approval` says it. -/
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

/-- Nobody denies their own request. -/
theorem gate_deny_requester_refused (r : Req A) : step r (.deny r.who) = none := by
  simp [step]

/-- Someone who is not permitted cannot approve. -/
theorem gate_no_unpermitted_approval (r : Req A) (a : A) (h : r.may a = false) : step r (.approve a) = none := by
  simp [step, h]

/-- Someone who is not permitted cannot deny. -/
theorem gate_no_unpermitted_denial (r : Req A) (a : A) (h : r.may a = false) : step r (.deny a) = none := by
  simp [step, h]

/-- Only the requester can start the action. -/
theorem gate_only_requester_starts (r : Req A) (a : A) (h : a ≠ r.who) : step r (.start a) = none := by
  simp [step, h]

/-- The same person cannot approve twice. -/
theorem gate_no_double_approval (r : Req A) (a : A) (h : a ∈ r.approvedBy) : step r (.approve a) = none := by
  simp [step, h]

/-- A waiting request cannot be marked done. -/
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

/-- A rule that needs no approval: the requester can run it at once. -/
theorem gate_free_rule_runs (who : A) (need : Nat) (may : A → Bool) :
    (step (openReq who false need may) (.done who)).map (·.status) = some .done := by
  simp [step, openReq]

/-- The gate is not a wall: two different permitted approvers, neither of them the requester,
open a request that needs two approvals. -/
theorem gate_two_approvals_allow (who a b : A) (may : A → Bool) (hab : a ≠ b) (ha : a ≠ who)
    (hb : b ≠ who) (hma : may a = true) (hmb : may b = true) :
    (run (openReq who true 2 may) [.approve a, .approve b]).map (·.status) = some .allowed := by
  simp [run, step, openReq, ha, hb, hma, hmb, Ne.symm hab]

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

/-- A rule that wants only a check: one passing check, by a permitted person other than the
requester, opens the request. -/
theorem gate_passing_check_opens (who a : A) (need : Nat) (may mayCheck : A → Bool)
    (ha : a ≠ who) (hm : mayCheck a = true) :
    (step (openChecked who false need may mayCheck) (.check a true)).map (·.status) = some .allowed := by
  simp [step, openChecked, ha, hm]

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

/-! ## Signatures and records: who approved, and when

Two more links of the trust column. A **signature** ties an approval to a person: each event in
the log comes with a signature, checked against the key of the person the event names. A
**record** ties the log to time: entries are dated and time never goes backwards.

What a signature scheme is assumed to give, and what cannot be proved here: a signature that
checks out under a person's key was made by that person (`hsound`). That is "nobody can forge a
signature", which rests on mathematics outside these proofs, as the collision-free seal does.
-/

section signedAndDated

/-- Who an event says did it. -/
def Ev.actor : Ev A → A
  | .approve a => a
  | .deny a => a
  | .check a _ => a
  | .start a => a
  | .done a => a
  | .fail a => a

/-- Every approver of a request that started with none appears in the events as an approval:
the gate invents no approver. -/
theorem gate_approvers_are_in_the_events (es : List (Ev A)) :
    ∀ (r r' : Req A), run r es = some r' →
      ∀ a ∈ r'.approvedBy, a ∈ r.approvedBy ∨ Ev.approve a ∈ es := by
  induction es with
  | nil =>
    intro r r' h a ha
    simp only [run, Option.some.injEq] at h
    subst h
    exact Or.inl ha
  | cons e es ih =>
    intro r r' h a ha
    simp only [run] at h
    cases hs : step r e with
    | none => simp [hs] at h
    | some r1 =>
      simp only [hs] at h
      rcases ih r1 r' h a ha with h1 | h1
      · -- a was already an approver of r1: either it was one of r, or this very event added it
        cases e with
        | approve b =>
          simp only [step] at hs
          split at hs
          · simp only [Option.some.injEq] at hs
            subst hs
            rcases List.mem_cons.mp h1 with rfl | h2
            · exact Or.inr (List.mem_cons_self ..)
            · exact Or.inl h2
          · cases hs
        | deny b =>
          simp only [step] at hs
          split at hs
          · simp only [Option.some.injEq] at hs; subst hs; exact Or.inl h1
          · cases hs
        | check b passed =>
          simp only [step] at hs
          split at hs
          · simp only [Option.some.injEq] at hs; subst hs; exact Or.inl h1
          · cases hs
        | start b =>
          simp only [step] at hs
          split at hs
          · simp only [Option.some.injEq] at hs; subst hs; exact Or.inl h1
          · cases hs
        | done b =>
          simp only [step] at hs
          split at hs
          · simp only [Option.some.injEq] at hs; subst hs; exact Or.inl h1
          · cases hs
        | fail b =>
          simp only [step] at hs
          split at hs
          · simp only [Option.some.injEq] at hs; subst hs; exact Or.inl h1
          · cases hs
      · exact Or.inr (List.mem_cons_of_mem _ h1)

variable {K S : Type}

/-- A signed log: every event comes with a signature that checks out under the key of the person
the event names. -/
def WellSigned (keyOf : A → K) (verify : K → Ev A → S → Bool) (log : List (Ev A × S)) : Prop :=
  ∀ es ∈ log, verify (keyOf es.1.actor) es.1 es.2 = true

/-- Every approver of a request the log was accepted for really signed their approval. With signatures on the log,
"Ana approved" is no longer only a name in a record: it is Ana's own signature on that approval,
given that nobody can forge one (`hsound`). -/
theorem gate_every_approver_signed (keyOf : A → K) (verify : K → Ev A → S → Bool)
    (Signed : A → Ev A → Prop)
    (hsound : ∀ a e s, verify (keyOf a) e s = true → Signed a e)
    (who : A) (need : Nat) (may : A → Bool) (log : List (Ev A × S)) (r : Req A)
    (hw : WellSigned keyOf verify log)
    (hrun : run (openReq who true need may) (log.map Prod.fst) = some r) :
    ∀ a ∈ r.approvedBy, Signed a (.approve a) := by
  intro a ha
  rcases gate_approvers_are_in_the_events _ _ r hrun a ha with h | h
  · simp [openReq] at h
  · obtain ⟨⟨e, s⟩, hmem, he⟩ := List.mem_map.mp h
    simp only at he
    subst he
    exact hsound a _ s (hw _ hmem)

/-- The trust column with signatures: a signed log that replays to "done" under a rule asking for
`need` approvals shows at least `need` different people, none the requester, each permitted, and
each of them signed their own approval. -/
theorem gate_done_was_approved_and_signed (keyOf : A → K) (verify : K → Ev A → S → Bool)
    (Signed : A → Ev A → Prop)
    (hsound : ∀ a e s, verify (keyOf a) e s = true → Signed a e)
    (who : A) (need : Nat) (may : A → Bool) (log : List (Ev A × S)) (r : Req A)
    (hw : WellSigned keyOf verify log)
    (hrun : run (openReq who true need may) (log.map Prod.fst) = some r) (hd : r.status = .done) :
    r.approvedBy.Nodup ∧ need ≤ r.approvedBy.length
      ∧ ∀ a ∈ r.approvedBy, a ≠ who ∧ may a = true ∧ Signed a (.approve a) := by
  obtain ⟨hnd, hlen, hmem⟩ := gate_done_needs_approval who need may _ r hrun hd
  have hs := gate_every_approver_signed keyOf verify Signed hsound who need may log r hw hrun
  exact ⟨hnd, hlen, fun a ha => ⟨(hmem a ha).1, (hmem a ha).2, hs a ha⟩⟩

omit [DecidableEq A] in
/-- A signature made by someone else does not count: if the key under which an approval checks
out is not the named approver's, the log is not well signed for that entry, whatever else is in it. -/
theorem gate_a_wrong_signature_spoils_the_log (keyOf : A → K) (verify : K → Ev A → S → Bool)
    (log : List (Ev A × S)) (e : Ev A) (s : S) (hin : (e, s) ∈ log)
    (hbad : verify (keyOf e.actor) e s = false) : ¬ WellSigned keyOf verify log := by
  intro hw
  have := hw (e, s) hin
  simp only at this
  rw [hbad] at this
  cases this

/-! The record below the gate: the log is a list of dated entries, newest first, each added by the
level 2 record brick, which refuses anything that is not a good record or is dated before the
newest entry. -/

open Uncode.L2 (Good Ordered lastTime)

/-- In a log kept by the record brick nothing is dated after its newest entry; and when the gate,
replaying that log oldest first, shows the action as done, the approvals were there. So the whole
column holds of one object: a dated log, in order, that the gate accepts. -/
theorem gate_on_a_record_log {R : Type} (good : R → Bool) (time : R → Nat) (event : R → Ev A)
    (who : A) (need : Nat) (may : A → Bool) (log : List R) (r : Req A)
    (hg : Good good time log)
    (hrun : run (openReq who true need may) (log.reverse.map event) = some r) (hd : r.status = .done) :
    (∀ e ∈ log, good e = true ∧ time e ≤ lastTime time log)
      ∧ r.approvedBy.Nodup ∧ need ≤ r.approvedBy.length
      ∧ ∀ a ∈ r.approvedBy, a ≠ who ∧ may a = true ∧ ∃ e ∈ log, event e = .approve a := by
  obtain ⟨hnd, hlen, hmem⟩ := gate_done_needs_approval who need may _ r hrun hd
  refine ⟨fun e he => ⟨hg.1 e he, Uncode.L2.record_newest_is_latest time log hg.2 e he⟩, hnd, hlen, ?_⟩
  intro a ha
  refine ⟨(hmem a ha).1, (hmem a ha).2, ?_⟩
  rcases gate_approvers_are_in_the_events _ _ r hrun a ha with h | h
  · simp [openReq] at h
  · obtain ⟨e, he, hev⟩ := List.mem_map.mp h
    exact ⟨e, List.mem_reverse.mp he, hev⟩

end signedAndDated

/-! ## Signed requests: who asked, and that the asker is not the approver

Until 13 Dec 2026 an approval could be signed and a request could not: "who asked" was a name
typed into the record, and the rule that nobody approves their own request compared two names.
Two things are added. A request is signed by its asker **for one place in the log** (the seal of
the record before it), so a signature made for one place says nothing at another. And the gate
compares keys as well as names: an approval, a denial or a check from whoever holds the asker's
key is refused, under whatever name it is given. Since 25 Dec 2026 the approvers are compared with
each other in the same way: two names with one key are one party, and only the first approval
made with that key is taken.

As for approvals, what a signature scheme gives is assumed, not proved: a signature that checks
out under a person's key was made by that person (`hsound`).
-/

section signedRequests

variable {K : Type} [DecidableEq K]

/-- Who decides something about a request with this event: its approver, denier or checker. -/
def Ev.decider : Ev A → Option A
  | .approve a => some a
  | .deny a => some a
  | .check a _ => some a
  | .start _ => none
  | .done _ => none
  | .fail _ => none

/-- Whether an event is an approval made with a key that has approved already. -/
def Ev.keyUsed (keyOf : A → K) (r : Req A) : Ev A → Prop
  | .approve a => keyOf a ∈ r.approvedBy.map keyOf
  | _ => False

instance (keyOf : A → K) (r : Req A) (e : Ev A) : Decidable (e.keyUsed keyOf r) := by
  cases e <;> unfold Ev.keyUsed <;> infer_instance

/-- The gate's step where people hold keys: a decision made with the asker's own key is refused,
whatever name it comes under, and so is an approval made with a key that has approved already.
Everything else is the gate's step. -/
def stepKeyed (keyOf : A → K) (r : Req A) (e : Ev A) : Option (Req A) :=
  match e.decider with
  | some a => if keyOf a = keyOf r.who ∨ e.keyUsed keyOf r then none else step r e
  | none => step r e

/-- A whole history under keys: every event must be accepted. -/
def runKeyed (keyOf : A → K) (r : Req A) : List (Ev A) → Option (Req A)
  | [] => some r
  | e :: es => match stepKeyed keyOf r e with
    | none => none
    | some r' => runKeyed keyOf r' es

/-- Comparing keys only ever refuses more: what the keyed gate accepts, the gate accepts, with
the same result. So every theorem about `step` holds of the keyed gate too. -/
theorem gate_keyed_step_is_a_step (keyOf : A → K) (r r' : Req A) (e : Ev A)
    (h : stepKeyed keyOf r e = some r') : step r e = some r' := by
  unfold stepKeyed at h
  split at h
  · split at h
    · cases h
    · exact h
  · exact h

/-- The same for a whole history. -/
theorem gate_keyed_run_is_a_run (keyOf : A → K) (es : List (Ev A)) :
    ∀ (r r' : Req A), runKeyed keyOf r es = some r' → run r es = some r' := by
  induction es with
  | nil => intro r r' h; simpa [runKeyed, run] using h
  | cons e es ih =>
    intro r r' h
    simp only [runKeyed] at h
    cases hs : stepKeyed keyOf r e with
    | none => simp [hs] at h
    | some r1 =>
      simp only [hs] at h
      simp only [run, gate_keyed_step_is_a_step keyOf r r1 e hs]
      exact ih r1 r' h

/-- Nobody approves their own request under a second name: an approval from whoever holds the
asker's key is refused. -/
theorem gate_no_self_approval_by_key (keyOf : A → K) (r : Req A) (a : A)
    (h : keyOf a = keyOf r.who) : stepKeyed keyOf r (.approve a) = none := by
  simp [stepKeyed, Ev.decider, h]

/-- Nobody approves twice under a second name: an approval made with a key that has approved
already is refused. -/
theorem gate_no_second_approval_by_key (keyOf : A → K) (r : Req A) (a b : A) (hb : b ∈ r.approvedBy)
    (h : keyOf a = keyOf b) : stepKeyed keyOf r (.approve a) = none := by
  have : keyOf a ∈ r.approvedBy.map keyOf := by rw [h]; exact List.mem_map_of_mem hb
  simp only [stepKeyed, Ev.decider, Ev.keyUsed, this, or_true, if_true]

/-- Nor do they deny or check it under a second name. -/
theorem gate_no_self_decision_by_key (keyOf : A → K) (r : Req A) (a : A) (passed : Bool)
    (h : keyOf a = keyOf r.who) :
    stepKeyed keyOf r (.deny a) = none ∧ stepKeyed keyOf r (.check a passed) = none := by
  simp [stepKeyed, Ev.decider, h]

/-- One keyed step keeps this true: every approver holds a key that is not the asker's. -/
theorem gate_keyed_step_keeps_other_keys (keyOf : A → K) (r r' : Req A) (e : Ev A)
    (hk : ∀ a ∈ r.approvedBy, keyOf a ≠ keyOf r.who)
    (h : stepKeyed keyOf r e = some r') :
    ∀ a ∈ r'.approvedBy, keyOf a ≠ keyOf r'.who := by
  have hstep := gate_keyed_step_is_a_step keyOf r r' e h
  have hwho := (gate_step_keeps_rule r r' e hstep).1
  cases e with
  | approve b =>
    have hb : keyOf b ≠ keyOf r.who := by
      intro heq
      rw [gate_no_self_approval_by_key keyOf r b heq] at h
      cases h
    simp only [step] at hstep
    split at hstep
    · cases Option.some.inj hstep
      intro a ha
      rcases List.mem_cons.mp ha with rfl | h2
      · exact hb
      · exact hk a h2
    · cases hstep
  | deny b =>
    simp only [step] at hstep
    split at hstep
    · cases Option.some.inj hstep; exact hk
    · cases hstep
  | check b passed =>
    simp only [step] at hstep
    split at hstep
    · cases Option.some.inj hstep; exact hk
    · cases hstep
  | start b =>
    simp only [step] at hstep
    split at hstep
    · cases Option.some.inj hstep; exact hk
    · cases hstep
  | done b =>
    simp only [step] at hstep
    split at hstep
    · cases Option.some.inj hstep; exact hk
    · cases hstep
  | fail b =>
    simp only [step] at hstep
    split at hstep
    · cases Option.some.inj hstep; exact hk
    · cases hstep

/-- Whatever events arrive, in whatever order: every approver of a request the keyed gate has
handled holds a key that is not the asker's. -/
theorem gate_keyed_approvers_hold_another_key (keyOf : A → K) (es : List (Ev A)) :
    ∀ (r r' : Req A), (∀ a ∈ r.approvedBy, keyOf a ≠ keyOf r.who) →
      runKeyed keyOf r es = some r' → ∀ a ∈ r'.approvedBy, keyOf a ≠ keyOf r'.who := by
  induction es with
  | nil =>
    intro r r' hk h
    simp only [runKeyed, Option.some.injEq] at h
    subst h
    exact hk
  | cons e es ih =>
    intro r r' hk h
    simp only [runKeyed] at h
    cases hs : stepKeyed keyOf r e with
    | none => simp [hs] at h
    | some r1 =>
      simp only [hs] at h
      exact ih r1 r' (gate_keyed_step_keeps_other_keys keyOf r r1 e hk hs) h

/-- One keyed step keeps this true: the keys of the approvers are all different. -/
theorem gate_keyed_step_keeps_keys_different (keyOf : A → K) (r r' : Req A) (e : Ev A)
    (hk : (r.approvedBy.map keyOf).Nodup) (h : stepKeyed keyOf r e = some r') :
    (r'.approvedBy.map keyOf).Nodup := by
  have hstep := gate_keyed_step_is_a_step keyOf r r' e h
  cases e with
  | approve b =>
    simp only [stepKeyed, Ev.decider] at h
    split at h
    · cases h
    · rename_i hn
      have hnew : keyOf b ∉ r.approvedBy.map keyOf := fun hm => hn (Or.inr hm)
      simp only [step] at hstep
      split at hstep
      · cases Option.some.inj hstep
        exact List.nodup_cons.mpr ⟨hnew, hk⟩
      · cases hstep
  | _ =>
    simp only [step] at hstep
    split at hstep
    · cases Option.some.inj hstep; exact hk
    · cases hstep

/-- Whatever events arrive, in whatever order: the approvers of a request the keyed gate has
handled hold keys that are all different. So `need` approvals took `need` keys. -/
theorem gate_keyed_approvers_hold_different_keys (keyOf : A → K) (es : List (Ev A)) :
    ∀ (r r' : Req A), (r.approvedBy.map keyOf).Nodup →
      runKeyed keyOf r es = some r' → (r'.approvedBy.map keyOf).Nodup := by
  induction es with
  | nil =>
    intro r r' hk h
    simp only [runKeyed, Option.some.injEq] at h
    subst h
    exact hk
  | cons e es ih =>
    intro r r' hk h
    simp only [runKeyed] at h
    cases hs : stepKeyed keyOf r e with
    | none => simp [hs] at h
    | some r1 =>
      simp only [hs] at h
      exact ih r1 r' (gate_keyed_step_keeps_keys_different keyOf r r1 e hk hs) h

variable {S P C : Type}

omit [DecidableEq A] [DecidableEq K] in
/-- A request the gate took was signed by its asker, for the place it stands at. `place` is the
seal of the record before the request and `what` is everything the request says. Given that
nobody can forge a signature (`hsound`), "the agent asked" is the agent's own signature on this
request at this place, no longer a typed name. -/
theorem gate_request_was_signed_by_its_asker (keyOf : A → K) (verifyAsk : K → P × C → S → Bool)
    (SignedAsk : A → P × C → Prop)
    (hsound : ∀ a m s, verifyAsk (keyOf a) m s = true → SignedAsk a m)
    (who : A) (place : P) (what : C) (sig : S)
    (h : verifyAsk (keyOf who) (place, what) sig = true) : SignedAsk who (place, what) :=
  hsound who (place, what) sig h

omit [DecidableEq A] [DecidableEq K] in
/-- A signature made for one place opens no other. If the asker never signed this request for
`place`, no signature at all makes the gate take it there: a signed request copied to a second
place is refused. A place is the seal of the record before it, so two logs that begin with the same
records have the same places: this says nothing about a request copied with everything before it into
a new log. That is `gate_named_log_is_refused_under_another_name`. -/
theorem gate_a_request_is_signed_for_one_place (keyOf : A → K) (verifyAsk : K → P × C → S → Bool)
    (SignedAsk : A → P × C → Prop)
    (hsound : ∀ a m s, verifyAsk (keyOf a) m s = true → SignedAsk a m)
    (who : A) (place : P) (what : C) (hnot : ¬ SignedAsk who (place, what)) :
    ∀ sig, verifyAsk (keyOf who) (place, what) sig = false := by
  intro sig
  cases hv : verifyAsk (keyOf who) (place, what) sig with
  | false => rfl
  | true => exact absurd (hsound who (place, what) sig hv) hnot

/-- The trust column with keys on both sides. A request that the gate took at `place`, on a
signed log that the keyed gate replays to "done" under a rule asking for `need` approvals: the
asker signed the request for that place; at least `need` different people approved, each
permitted, each signing their own approval; each of them holds a key that is not the asker's, so
none of them is the asker under another name; and their keys are all different, so no two of
them are one party under two names. -/
theorem gate_done_was_asked_and_approved_under_different_keys
    (keyOf : A → K) (verifyAsk : K → P × C → S → Bool) (verify : K → Ev A → S → Bool)
    (SignedAsk : A → P × C → Prop) (Signed : A → Ev A → Prop)
    (hask : ∀ a m s, verifyAsk (keyOf a) m s = true → SignedAsk a m)
    (hsound : ∀ a e s, verify (keyOf a) e s = true → Signed a e)
    (who : A) (place : P) (what : C) (sig : S) (need : Nat) (may : A → Bool)
    (log : List (Ev A × S)) (r : Req A)
    (hreq : verifyAsk (keyOf who) (place, what) sig = true)
    (hw : WellSigned keyOf verify log)
    (hrun : runKeyed keyOf (openReq who true need may) (log.map Prod.fst) = some r)
    (hd : r.status = .done) :
    SignedAsk who (place, what) ∧ (r.approvedBy.map keyOf).Nodup ∧ need ≤ r.approvedBy.length
      ∧ ∀ a ∈ r.approvedBy, a ≠ who ∧ keyOf a ≠ keyOf who ∧ may a = true ∧ Signed a (.approve a) := by
  have hrun' := gate_keyed_run_is_a_run keyOf _ _ r hrun
  obtain ⟨_, hlen, hmem⟩ :=
    gate_done_was_approved_and_signed keyOf verify Signed hsound who need may log r hw hrun' hd
  have hwho : r.who = who :=
    (gate_run_keeps_backed _ r _ (gate_open_backed who true need may) hrun').2.1
  have hkeys := gate_keyed_approvers_hold_another_key keyOf _ _ r
    (by intro a ha; simp [openReq] at ha) hrun
  have hdiff := gate_keyed_approvers_hold_different_keys keyOf _ _ r (by simp [openReq]) hrun
  refine ⟨hask who (place, what) sig hreq, hdiff, hlen, fun a ha => ?_⟩
  obtain ⟨h1, h2, h3⟩ := hmem a ha
  exact ⟨h1, by simpa [hwho] using hkeys a ha, h2, h3⟩

end signedRequests

/-! ## A request names its rule (24 Dec 2026): the stamp of the rule it was asked under

Until now a log was judged by whatever rules the checker was handed, and nothing in a request
said which rule was in force when it was asked. A request may now carry a **stamp of its rule**,
and the gate takes it only when the stamp is the stamp of the rule it is being judged by.

The model: a rule is a value of any type; `stampOf` gives its stamp; `opening` says how a rule
opens a request. What a stamp gives is assumed, as for the chain (`hinj`): two different rules
never have the same stamp. No real hash is like that, so these theorems say that judging a
stamped log by another rule takes a collision, not that it cannot happen.
-/

section stampedRules

variable {R T : Type} [DecidableEq T]

/-- The gate takes a request that carries stamp `t` under rule `ρ` only when `t` is the stamp of `ρ`. -/
def takeStamped (stampOf : R → T) (opening : R → A → Req A) (ρ : R) (who : A) (t : T) :
    Option (Req A) :=
  if stampOf ρ = t then some (opening ρ who) else none

/-- A stamped request and its whole history, judged by rule `ρ`. -/
def runStamped (stampOf : R → T) (opening : R → A → Req A) (ρ : R) (who : A) (t : T)
    (es : List (Ev A)) : Option (Req A) :=
  match takeStamped stampOf opening ρ who t with
  | none => none
  | some r => run r es

omit [DecidableEq A] in
/-- A request the gate took carries the stamp of the rule it is judged by, and is opened as that
rule says. -/
theorem gate_stamped_request_matches_its_rule (stampOf : R → T) (opening : R → A → Req A)
    (ρ : R) (who : A) (t : T) (r : Req A)
    (h : takeStamped stampOf opening ρ who t = some r) :
    stampOf ρ = t ∧ r = opening ρ who := by
  unfold takeStamped at h
  split at h
  · rename_i hs; exact ⟨hs, (Option.some.inj h).symm⟩
  · cases h

omit [DecidableEq A] in
/-- A request stamped for another rule is refused. -/
theorem gate_wrong_stamp_is_refused (stampOf : R → T) (opening : R → A → Req A)
    (ρ : R) (who : A) (t : T) (h : stampOf ρ ≠ t) :
    takeStamped stampOf opening ρ who t = none := by
  simp [takeStamped, h]

/-- And nothing that follows it is taken either: the whole log is refused. -/
theorem gate_wrong_stamp_refuses_the_log (stampOf : R → T) (opening : R → A → Req A)
    (ρ : R) (who : A) (t : T) (es : List (Ev A)) (h : stampOf ρ ≠ t) :
    runStamped stampOf opening ρ who t es = none := by
  simp [runStamped, gate_wrong_stamp_is_refused stampOf opening ρ who t h]

omit [DecidableEq A] in
/-- One stamp, one rule: if two rules both take the same stamped request, they are the same rule. -/
theorem gate_one_stamp_one_rule (stampOf : R → T) (opening : R → A → Req A)
    (hinj : ∀ a b, stampOf a = stampOf b → a = b)
    (ρ ρ' : R) (who : A) (t : T) (r r' : Req A)
    (h : takeStamped stampOf opening ρ who t = some r)
    (h' : takeStamped stampOf opening ρ' who t = some r') : ρ = ρ' := by
  have h1 := (gate_stamped_request_matches_its_rule stampOf opening ρ who t r h).1
  have h2 := (gate_stamped_request_matches_its_rule stampOf opening ρ' who t r' h').1
  exact hinj ρ ρ' (h1.trans h2.symm)

/-- Two checkers that both accept a stamped log reach the same verdict, whatever rules each was
handed: they were handed the same rule. -/
theorem gate_stamped_log_has_one_verdict (stampOf : R → T) (opening : R → A → Req A)
    (hinj : ∀ a b, stampOf a = stampOf b → a = b)
    (ρ ρ' : R) (who : A) (t : T) (es : List (Ev A)) (r r' : Req A)
    (h : runStamped stampOf opening ρ who t es = some r)
    (h' : runStamped stampOf opening ρ' who t es = some r') : r = r' := by
  unfold runStamped at h h'
  cases ht : takeStamped stampOf opening ρ who t with
  | none => simp [ht] at h
  | some q =>
    cases ht' : takeStamped stampOf opening ρ' who t with
    | none => simp [ht'] at h'
    | some q' =>
      have hρ := gate_one_stamp_one_rule stampOf opening hinj ρ ρ' who t q q' ht ht'
      subst hρ
      rw [ht] at h h'
      simp only at h h'
      exact Option.some.inj (h.symm.trans h')

/-- A log accepted under one rule is refused under every other: handing the checker a changed
rule does not go unseen. -/
theorem gate_stamped_log_is_refused_under_another_rule (stampOf : R → T) (opening : R → A → Req A)
    (hinj : ∀ a b, stampOf a = stampOf b → a = b)
    (ρ ρ' : R) (who : A) (t : T) (es : List (Ev A)) (r : Req A)
    (hne : ρ ≠ ρ')
    (h : runStamped stampOf opening ρ who t es = some r) :
    runStamped stampOf opening ρ' who t es = none := by
  unfold runStamped at h
  cases ht : takeStamped stampOf opening ρ who t with
  | none => simp [ht] at h
  | some q =>
    have h1 := (gate_stamped_request_matches_its_rule stampOf opening ρ who t q ht).1
    apply gate_wrong_stamp_refuses_the_log
    intro h2
    exact hne (hinj ρ ρ' (h1.trans h2.symm))

/-- A log accepted under a rule that names one log is refused, whole, under the same rule naming
another. So the start of one log, copied into a new log of another name, is refused. A rule that
names the log it is for (25 Dec 2026) is a pair here: what the rule says, and the name. The copy is
taken as it is, its stamp `t` included. Nothing is claimed for two logs under one name, nor for a
copy with the other stamp written in: what refuses that one is the signature of the asker or the
approver, which covers the stamp. The request has no signature here, so that part is tested. -/
theorem gate_named_log_is_refused_under_another_name {B N : Type}
    (stampOf : B × N → T) (opening : B × N → A → Req A)
    (hinj : ∀ a b, stampOf a = stampOf b → a = b)
    (body : B) (name other : N) (who : A) (t : T) (es : List (Ev A)) (r : Req A)
    (hne : name ≠ other)
    (h : runStamped stampOf opening (body, name) who t es = some r) :
    runStamped stampOf opening (body, other) who t es = none :=
  gate_stamped_log_is_refused_under_another_rule stampOf opening hinj _ _ who t es r
    (fun heq => hne (congrArg Prod.snd heq)) h

end stampedRules

/-! ## A whole log: many requests, each under its own rule (25 Dec 2026)

The theorems above are about one request and the events that name it. A log holds many requests,
their records mixed, and each request is itself a record: its id is the seal of that record. This
part is about such a log. Read from the first record on, each request goes the way it would go
alone, so what the gate promises of one request it promises of every request in a log. And a rule
may ask for a check and for approvals at once; the theorems above take one or the other.
-/

section wholeLog

/-- A rule, as the gate reads it. -/
structure Rule (A : Type u) where
  approval : Bool
  needs : Nat
  may : A → Bool
  check : Bool
  mayCheck : A → Bool

/-- A fresh request under a rule: it waits when the rule wants an approval or a check. -/
def Rule.opens (ρ : Rule A) (who : A) : Req A :=
  ⟨who, ρ.approval, ρ.needs, ρ.may, if ρ.approval || ρ.check then .waiting else .allowed, [], ρ.check, ρ.mayCheck, none⟩

variable {H : Type} [DecidableEq H]

/-- A record of the gate's log: someone asks under a rule, or an event names a request by its id. -/
inductive GRec (A : Type u) (H : Type) where
  | ask (who : A) (ρ : Rule A)
  | on (id : H) (e : Ev A)

/-- What the gate has read: each request by its id. -/
abbrev GState (A : Type u) (H : Type) := H → Option (Req A)

def gPut (s : GState A H) (id : H) (r : Req A) : GState A H := fun j => if j = id then some r else s j

/-- One record on the state. `sealed` is the seal of the record: the id of the request, when it is one. -/
def gStep (s : GState A H) (sealed : H) : GRec A H → Option (GState A H)
  | .ask who ρ => some (gPut s sealed (ρ.opens who))
  | .on id e => match s id with
    | none => none
    | some r => match step r e with
      | none => none
      | some r' => some (gPut s id r')

/-- A whole log from the seal `p` on: every record must be accepted. -/
def gReplay (sealOf : H → GRec A H → H) : H → GState A H → List (GRec A H) → Option (GState A H)
  | _, s, [] => some s
  | p, s, x :: xs => match gStep s (sealOf p x) x with
    | none => none
    | some t => gReplay sealOf (sealOf p x) t xs

/-- The events of a list of records that name the request `id`. -/
def gEvents (id : H) : List (GRec A H) → List (Ev A)
  | [] => []
  | .on j e :: xs => if j = id then e :: gEvents id xs else gEvents id xs
  | .ask _ _ :: xs => gEvents id xs

omit [DecidableEq A] in
theorem gEvents_mem (id : H) (e : Ev A) : ∀ xs : List (GRec A H), e ∈ gEvents id xs → GRec.on id e ∈ xs := by
  intro xs
  induction xs with
  | nil => intro h; cases h
  | cons x xs ih =>
    intro h
    cases x with
    | ask who ρ => exact List.mem_cons_of_mem _ (ih h)
    | on j f =>
      simp only [gEvents] at h
      split at h
      · next hj =>
        subst hj
        rcases List.mem_cons.mp h with rfl | h
        · exact List.mem_cons_self
        · exact List.mem_cons_of_mem _ (ih h)
      · exact List.mem_cons_of_mem _ (ih h)

open Uncode.L1 (chainHead chainBuild chainValid Link)

/-- Each request in a log goes its own way: where a request stands after a whole log is where it
stands after its own events alone, from the record that asked for it, whatever stands between
them. Nothing is assumed of the seal. -/
theorem gate_a_request_in_a_log_goes_its_own_way (sealOf : H → GRec A H → H) (xs : List (GRec A H)) :
    ∀ (p : H) (s t : GState A H) (id : H) (r : Req A), gReplay sealOf p s xs = some t → t id = some r →
      (∃ r0, s id = some r0 ∧ run r0 (gEvents id xs) = some r) ∨
      (∃ before who ρ after, xs = before ++ .ask who ρ :: after ∧
        id = chainHead sealOf p (before ++ [.ask who ρ]) ∧ run (ρ.opens who) (gEvents id after) = some r) := by
  induction xs with
  | nil =>
    intro p s t id r h ht
    simp only [gReplay, Option.some.injEq] at h
    subst h
    exact Or.inl ⟨r, ht, rfl⟩
  | cons x xs ih =>
    intro p s t id r h ht
    simp only [gReplay] at h
    cases hs : gStep s (sealOf p x) x with
    | none => simp [hs] at h
    | some s1 =>
      simp only [hs] at h
      rcases ih _ s1 t id r h ht with ⟨r0, h0, hrun⟩ | ⟨before, who, ρ, after, hx, hid, hrun⟩
      · cases x with
        | ask who ρ =>
          simp only [gStep, Option.some.injEq] at hs
          subst hs
          simp only [gPut] at h0
          split at h0
          · next hj =>
            cases Option.some.inj h0
            exact Or.inr ⟨[], who, ρ, xs, rfl, by simpa [chainHead] using hj, hrun⟩
          · exact Or.inl ⟨r0, h0, hrun⟩
        | on j e =>
          left
          simp only [gStep] at hs
          cases hj : s j with
          | none => simp [hj] at hs
          | some q =>
            cases hq : step q e with
            | none => simp [hj, hq] at hs
            | some q' =>
              simp only [hj, hq, Option.some.injEq] at hs
              subst hs
              simp only [gPut] at h0
              by_cases hji : id = j
              · subst hji
                simp only [if_true, Option.some.injEq] at h0
                subst h0
                exact ⟨q, hj, by simp [gEvents, run, hq, hrun]⟩
              · simp only [hji, if_false] at h0
                exact ⟨r0, h0, by simp [gEvents, Ne.symm hji, hrun]⟩
      · refine Or.inr ⟨x :: before, who, ρ, after, by rw [hx]; rfl, ?_, hrun⟩
        simpa [chainHead] using hid

/-- What a log must hold for a request that got past waiting without being denied: the approvals
its rule asks for, by different people, none the asker, each permitted; and a passing check when
its rule asks for one, by someone else who may check. Each of them is a record of this log. -/
def Earned (xs : List (GRec A H)) (id : H) (who : A) (ρ : Rule A) : Prop :=
  (ρ.approval = true → ∃ people : List A, people.Nodup ∧ ρ.needs ≤ people.length ∧
    ∀ a ∈ people, a ≠ who ∧ ρ.may a = true ∧ GRec.on id (.approve a) ∈ xs) ∧
  (ρ.check = true → ∃ c, c ≠ who ∧ ρ.mayCheck c = true ∧ GRec.on id (.check c true) ∈ xs)

/-- The last passing check of a request that had none is in its events. -/
theorem gate_the_checker_is_in_the_events (es : List (Ev A)) :
    ∀ (r r' : Req A), run r es = some r' →
      ∀ c, r'.checkedBy = some c → r.checkedBy = some c ∨ Ev.check c true ∈ es := by
  induction es with
  | nil =>
    intro r r' h c hc
    simp only [run, Option.some.injEq] at h
    subst h
    exact Or.inl hc
  | cons e es ih =>
    intro r r' h c hc
    simp only [run] at h
    cases hs : step r e with
    | none => simp [hs] at h
    | some r1 =>
      simp only [hs] at h
      rcases ih r1 r' h c hc with h1 | h1
      · cases e with
        | check b passed =>
          simp only [step] at hs
          split at hs
          · simp only [Option.some.injEq] at hs
            subst hs
            cases passed
            · simp at h1
            · simp only [if_true, Option.some.injEq] at h1
              subst h1
              exact Or.inr List.mem_cons_self
          · cases hs
        | _ =>
          simp only [step] at hs
          split at hs
          · simp only [Option.some.injEq] at hs; subst hs; exact Or.inl h1
          · cases hs
      · exact Or.inr (List.mem_cons_of_mem _ h1)

/-- The gate's promise for a whole log. A log of any number of requests, their records mixed, is
accepted from nothing, and a request stands in it as allowed, started, done or failed. Then the
log holds the record that asked for it, under a rule `ρ`, and after it everything `ρ` asks for:
the approvals, the check, or both. -/
theorem gate_in_a_whole_log_nothing_runs_unearned (sealOf : H → GRec A H → H) (g : H) (xs : List (GRec A H))
    (t : GState A H) (id : H) (r : Req A) (h : gReplay sealOf g (fun _ => none) xs = some t)
    (ht : t id = some r) (hs : r.status = .allowed ∨ Past r.status) :
    ∃ before ρ after, xs = before ++ .ask r.who ρ :: after ∧
      id = chainHead sealOf g (before ++ [.ask r.who ρ]) ∧ Earned after id r.who ρ := by
  rcases gate_a_request_in_a_log_goes_its_own_way sealOf xs g _ t id r h ht with ⟨r0, h0, _⟩ | ⟨before, who, ρ, after, hx, hid, hrun⟩
  · cases h0
  have hb0 : Backed (ρ.opens who) := by
    refine ⟨List.nodup_nil, fun a ha => absurd ha List.not_mem_nil, ?_⟩
    intro hn hst
    have hn' : ρ.approval = true := hn
    simp [Rule.opens, hn', Past] at hst
  have hc0 : Checked (ρ.opens who) := by
    refine ⟨fun a ha => by simp [Rule.opens] at ha, ?_⟩
    intro hn hst
    have hn' : ρ.check = true := hn
    simp [Rule.opens, hn', Past] at hst
  obtain ⟨⟨hnd, hmem, hcount⟩, hw, hn, hk, hm⟩ := gate_run_keeps_backed _ r _ hb0 hrun
  obtain ⟨⟨hby, hneed⟩, _, hnc, hmc⟩ := gate_run_keeps_checked _ r _ hc0 hrun
  have hw' : r.who = who := hw
  subst hw'
  refine ⟨before, ρ, after, hx, hid, ?_, ?_⟩
  · intro hρ
    refine ⟨r.approvedBy, hnd, ?_, ?_⟩
    · have := hcount (hn.trans hρ) hs
      rw [hk] at this
      exact this
    · intro a ha
      have h1 := hmem a ha
      rw [hm] at h1
      refine ⟨h1.1, h1.2, gEvents_mem id _ after ?_⟩
      rcases gate_approvers_are_in_the_events _ _ r hrun a ha with h2 | h2
      · simp [Rule.opens] at h2
      · exact h2
  · intro hρ
    obtain ⟨c, hc⟩ := Option.isSome_iff_exists.mp (hneed (hnc.trans hρ) hs)
    have h1 := hby c hc
    rw [hmc] at h1
    refine ⟨c, h1.1, h1.2, gEvents_mem id _ after ?_⟩
    rcases gate_the_checker_is_in_the_events _ _ r hrun c hc with h2 | h2
    · simp [Rule.opens] at h2
    · exact h2

/-- The same for whoever holds the head. Someone presents a log of links that verifies and ends in
the head that was kept, and it shows a request as allowed, started, done or failed. Then the log is the true one,
link for link, and that request earned it by the records of the true log. Here a record that asks holds its
whole rule, so the seal covers the rule; in the code that is so only for a stamped rule. -/
theorem gate_a_whole_pinned_log_shows_only_what_was_earned (sealOf : H → GRec A H → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (true_ : List (GRec A H)) (c : List (Link H (GRec A H))) (hv : chainValid sealOf g c)
    (hhead : chainHead sealOf g (c.map Link.entry) = chainHead sealOf g true_)
    (t : GState A H) (id : H) (r : Req A) (h : gReplay sealOf g (fun _ => none) (c.map Link.entry) = some t)
    (ht : t id = some r) (hs : r.status = .allowed ∨ Past r.status) :
    c = chainBuild sealOf g true_ ∧
      ∃ before ρ after, true_ = before ++ .ask r.who ρ :: after ∧ Earned after id r.who ρ := by
  have hsame := Uncode.L1.chain_head_injective sealOf hinj g hg _ true_ hhead
  refine ⟨by rw [Uncode.L1.chain_valid_is_build sealOf g c hv, hsame], ?_⟩
  rw [hsame] at h
  obtain ⟨before, ρ, after, hx, _, he⟩ := gate_in_a_whole_log_nothing_runs_unearned sealOf g true_ t id r h ht hs
  exact ⟨before, ρ, after, hx, he⟩

omit [DecidableEq A] [DecidableEq H] in
/-- An id names one request: two records of a log that ask have the same seal only when they stand
at the same place. So no request takes the place of another. -/
theorem gate_an_id_names_one_request (sealOf : H → GRec A H → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (xs before before' after after' : List (GRec A H)) (x x' : GRec A H)
    (h : xs = before ++ x :: after) (h' : xs = before' ++ x' :: after')
    (hid : chainHead sealOf g (before ++ [x]) = chainHead sealOf g (before' ++ [x'])) :
    before = before' ∧ x = x' ∧ after = after' := by
  have e := Uncode.L1.chain_head_injective sealOf hinj g hg _ _ hid
  obtain ⟨e1, e2⟩ := List.append_inj' e rfl
  cases e2
  subst e1
  rw [h] at h'
  exact ⟨rfl, rfl, by simpa using h'⟩

end wholeLog

/-! ## Approvals that end: the last time a yes is good, and a no that takes it back (27 Dec 2026)

Above, an approval stands for good. An approver may now sign an end with it: the last time at which it
is good. Before each record about a request the gate takes out the approvals whose end is before the time
of that record (`lapse`), and then takes the step proved above. A request that was allowed and is left
with too few waits again, and whoever approved it may approve it again. What has started stays.

`stepHeld` is that step, and the one the checker in `verify/lean` runs. In a log where no approval has an
end it is the step above (`gate_without_ends_nothing_lapses`), so what is proved there holds as it stands. -/

section approvalsThatEnd

variable {K : Type} [DecidableEq K]

/-- Take out the approvals that are over, as long as the request has not started. -/
def lapse (over : A → Bool) (r : Req A) : Req A :=
  if r.status = .waiting ∨ r.status = .allowed then
    { r with approvedBy := r.approvedBy.filter fun a => !over a,
             status := if r.needs = true ∧ (r.approvedBy.filter fun a => !over a).length < r.need then .waiting else r.status }
  else r

/-- An event with its time and, for an approval signed with an end, that end. -/
structure Dated (A : Type u) where
  time : Nat
  ev : Ev A
  ends : Option Nat

/-- A request with the end of each approval, the newest first; none for one without an end. -/
structure Held (A : Type u) where
  req : Req A
  ends : List (A × Option Nat)

/-- Whether this person's approval is over at a time: it is good up to its end, and at it. -/
def Held.over (h : Held A) (t : Nat) (a : A) : Bool := (h.ends.lookup a).join.any (· < t)

/-- The request as it stands at a time. -/
def Held.at (h : Held A) (t : Nat) : Req A := lapse (h.over t) h.req

def stepHeld (keyOf : A → K) (h : Held A) (x : Dated A) : Option (Held A) :=
  (stepKeyed keyOf (h.at x.time) x.ev).map fun r => ⟨r, match x.ev with | .approve a => (a, x.ends) :: h.ends | _ => h.ends⟩

def runHeld (keyOf : A → K) (h : Held A) : List (Dated A) → Option (Held A)
  | [] => some h
  | x :: xs => match stepHeld keyOf h x with
    | none => none
    | some h' => runHeld keyOf h' xs

/-- What holds of a request at every point of such a log, when it was opened as `r0`: `P` holds of each
approval that still counts and of its end, and `C` of whoever made the last passing check. -/
structure Holds (keyOf : A → K) (P : A → Option Nat → Prop) (C : A → Prop) (r0 : Req A) (r : Req A) (ends : List (A × Option Nat)) : Prop where
  backed : Backed r
  checked : Checked r
  rule : r.who = r0.who ∧ r.needs = r0.needs ∧ r.need = r0.need ∧ r.may = r0.may ∧ r.needsCheck = r0.needsCheck ∧ r.mayCheck = r0.mayCheck
  keys : (r.approvedBy.map keyOf).Nodup
  said : ∀ a ∈ r.approvedBy, keyOf a ≠ keyOf r0.who ∧ ∃ u, ends.lookup a = some u ∧ P a u
  seen : ∀ c, r.checkedBy = some c → keyOf c ≠ keyOf r0.who ∧ C c

variable {keyOf : A → K} {P : A → Option Nat → Prop} {C : A → Prop} {r0 : Req A}

omit [DecidableEq K] in
/-- Taking out approvals keeps all of that. -/
theorem gate_lapse_keeps_what_holds {r : Req A} {ends : List (A × Option Nat)} (over : A → Bool)
    (h : Holds keyOf P C r0 r ends) : Holds keyOf P C r0 (lapse over r) ends := by
  unfold lapse
  split
  · next hs =>
    have hsub : ((r.approvedBy.filter fun a => !over a).map keyOf).Sublist (r.approvedBy.map keyOf) := List.filter_sublist.map keyOf
    refine ⟨⟨h.backed.1.sublist List.filter_sublist, fun a ha => h.backed.2.1 a (List.mem_filter.mp ha).1, ?_⟩, ⟨h.checked.1, ?_⟩,
      h.rule, h.keys.sublist hsub, fun a ha => h.said a (List.mem_filter.mp ha).1, h.seen⟩
    · intro hn hst
      have hn : r.needs = true := hn
      dsimp only at hst ⊢
      split at hst
      · simp [Past] at hst
      · next hc => simp only [hn, true_and] at hc; omega
    · intro hn hst
      dsimp only at hst
      split at hst
      · simp [Past] at hst
      · exact h.checked.2 hn hst
  · exact h

/-- And so does an accepted record, when `P` or `C` holds of what it says. -/
theorem gate_held_step_keeps_what_holds {h h' : Held A} {x : Dated A} (hh : Holds keyOf P C r0 h.req h.ends)
    (hP : ∀ a, x.ev = .approve a → P a x.ends) (hC : ∀ a, x.ev = .check a true → C a)
    (hs : stepHeld keyOf h x = some h') : Holds keyOf P C r0 h'.req h'.ends := by
  have hl := gate_lapse_keeps_what_holds (h.over x.time) hh
  unfold stepHeld at hs
  obtain ⟨r, hr, rfl⟩ := Option.map_eq_some_iff.mp hs
  unfold Held.at at hr
  generalize lapse (h.over x.time) h.req = q at hl hr
  have hstep := gate_keyed_step_is_a_step _ _ _ _ hr
  have hb := gate_step_keeps_backed _ _ _ hl.backed hstep
  have hc := gate_step_keeps_checked _ _ _ hl.checked hstep
  have hu := gate_step_keeps_rule _ _ _ hstep
  refine ⟨hb, hc.1, ⟨hc.2.1.trans hl.rule.1, hu.2.1.trans hl.rule.2.1, hu.2.2.1.trans hl.rule.2.2.1, hu.2.2.2.trans hl.rule.2.2.2.1,
    hc.2.2.1.trans hl.rule.2.2.2.2.1, hc.2.2.2.trans hl.rule.2.2.2.2.2⟩, gate_keyed_step_keeps_keys_different _ _ _ _ hl.keys hr, ?_, ?_⟩
  · have hk := gate_keyed_step_keeps_other_keys keyOf q r x.ev (fun a ha => by rw [hl.rule.1]; exact (hl.said a ha).1) hr
    intro a ha
    refine ⟨by have := hk a ha; rwa [hu.1, hl.rule.1] at this, ?_⟩
    cases hx : x.ev with
    | approve b =>
      dsimp only
      by_cases hab : a = b
      · subst hab; exact ⟨x.ends, by simp, hP a hx⟩
      · have hne : (a == b) = false := by simpa using hab
        simp only [hx, step] at hstep
        split at hstep
        · cases Option.some.inj hstep
          rcases List.mem_cons.mp ha with rfl | ha
          · exact absurd rfl hab
          · obtain ⟨u, h1, h2⟩ := (hl.said a ha).2
            exact ⟨u, by simpa [List.lookup, hne] using h1, h2⟩
        · cases hstep
    | _ =>
      simp only [hx, step] at hstep
      split at hstep
      · cases Option.some.inj hstep; exact (hl.said a ha).2
      · cases hstep
  · intro c hcb
    cases hx : x.ev with
    | check b passed =>
      simp only [hx, stepKeyed, Ev.decider] at hr
      split at hr
      · cases hr
      · next hn =>
        simp only [hx, step] at hstep
        split at hstep
        · cases Option.some.inj hstep
          cases passed with
          | true =>
            simp only [if_true, Option.some.injEq] at hcb
            subst hcb
            exact ⟨fun he => hn (Or.inl (by rw [hl.rule.1]; exact he)), hC b hx⟩
          | false => simp at hcb
        · cases hstep
    | _ =>
      simp only [hx, step] at hstep
      split at hstep
      · cases Option.some.inj hstep; exact hl.seen c hcb
      · cases hstep

theorem gate_held_run_keeps_what_holds (xs : List (Dated A)) : ∀ h h' : Held A, Holds keyOf P C r0 h.req h.ends →
    (∀ x ∈ xs, ∀ a, x.ev = .approve a → P a x.ends) → (∀ x ∈ xs, ∀ a, x.ev = .check a true → C a) →
    runHeld keyOf h xs = some h' → Holds keyOf P C r0 h'.req h'.ends := by
  induction xs with
  | nil => intro h h' hh _ _ hr; simp only [runHeld, Option.some.injEq] at hr; subst hr; exact hh
  | cons x xs ih =>
    intro h h' hh hP hC hr
    simp only [runHeld] at hr
    split at hr
    · cases hr
    · next h1 hs =>
      exact ih h1 h' (gate_held_step_keeps_what_holds hh (hP x List.mem_cons_self) (hC x List.mem_cons_self) hs)
        (fun y hy => hP y (List.mem_cons_of_mem _ hy)) (fun y hy => hC y (List.mem_cons_of_mem _ hy)) hr

omit [DecidableEq K] in
/-- An approval that counts at a time, on a request that has not started, is good at that time. -/
theorem gate_what_counts_is_good {h : Held A} (hh : Holds keyOf P C r0 h.req h.ends) (t : Nat) (hs : (h.at t).status = .allowed) :
    ∀ a ∈ (h.at t).approvedBy, ∃ u, P a u ∧ ∀ e, u = some e → t ≤ e := by
  intro a ha
  unfold Held.at lapse at hs ha
  split at ha
  · obtain ⟨ha, hgood⟩ := List.mem_filter.mp ha
    obtain ⟨u, hu, hp⟩ := (hh.said a ha).2
    refine ⟨u, hp, fun e he => ?_⟩
    subst he
    simp only [Held.over, hu, Option.join_some, Option.any_some, Bool.not_eq_true', decide_eq_false_iff_not] at hgood
    omega
  · next hn => rw [if_neg hn] at hs; exact absurd (Or.inr hs) hn

omit [DecidableEq K] in
/-- A fresh request, before any record about it. -/
theorem gate_open_holds (keyOf : A → K) (P : A → Option Nat → Prop) (C : A → Prop) (ρ : Rule A) (who : A) :
    Holds keyOf P C (ρ.opens who) (ρ.opens who) [] := by
  refine ⟨⟨List.nodup_nil, fun a ha => absurd ha List.not_mem_nil, ?_⟩, ⟨fun a ha => by simp [Rule.opens] at ha, ?_⟩,
    ⟨rfl, rfl, rfl, rfl, rfl, rfl⟩, List.nodup_nil, fun a ha => absurd ha List.not_mem_nil, fun a ha => by simp [Rule.opens] at ha⟩
  · intro hn hst
    have hn' : ρ.approval = true := hn
    simp [Rule.opens, hn', Past] at hst
  · intro hn hst
    have hn' : ρ.check = true := hn
    simp [Rule.opens, hn', Past] at hst

/-- When a start is recorded at time `t`, the approvals it rests on are good at `t`. There are as many as the
rule asks for, by different people under different keys, none of them the asker or under the asker's key,
each permitted, and each stands in the log with an end that is not before `t`, or with none. -/
theorem gate_a_start_rests_on_approvals_that_are_good (keyOf : A → K) (ρ : Rule A) (hρ : ρ.approval = true) (who a : A)
    (xs : List (Dated A)) (h h' : Held A) (t : Nat) (u : Option Nat)
    (hrun : runHeld keyOf ⟨ρ.opens who, []⟩ xs = some h) (hs : stepHeld keyOf h ⟨t, .start a, u⟩ = some h') :
    a = who ∧ ∃ people : List A, people.Nodup ∧ (people.map keyOf).Nodup ∧ ρ.needs ≤ people.length ∧
      ∀ p ∈ people, p ≠ who ∧ keyOf p ≠ keyOf who ∧ ρ.may p = true ∧
        ∃ x ∈ xs, x.ev = .approve p ∧ ∀ e, x.ends = some e → t ≤ e := by
  have hh := gate_held_run_keeps_what_holds (P := fun a u => ∃ x ∈ xs, x.ev = .approve a ∧ x.ends = u) (C := fun _ => True) xs _ h
    (gate_open_holds keyOf _ _ ρ who) (fun x hx a ha => ⟨x, hx, ha, rfl⟩) (fun _ _ _ _ => trivial) hrun
  have hl := gate_lapse_keeps_what_holds (h.over t) hh
  obtain ⟨r, hr, _⟩ := Option.map_eq_some_iff.mp hs
  have hstep := gate_keyed_step_is_a_step _ _ _ _ hr
  simp only [step] at hstep
  split at hstep
  · next hc =>
    obtain ⟨hall, hwho⟩ := hc
    refine ⟨hwho.trans hl.rule.1, (h.at t).approvedBy, hl.backed.1, hl.keys, ?_, fun p hp => ?_⟩
    · have := hl.backed.2.2 (hl.rule.2.1.trans hρ) (Or.inl hall)
      rwa [hl.rule.2.2.1] at this
    · obtain ⟨v, ⟨x, hx, hxa, hxe⟩, hgood⟩ := gate_what_counts_is_good hh t hall p hp
      have h1 := hl.backed.2.1 p hp
      rw [hl.rule.1, hl.rule.2.2.2.1] at h1
      exact ⟨h1.1, (hl.said p hp).1, h1.2, x, hx, hxa, fun e he => hgood e (hxe ▸ he)⟩
  · cases hstep

omit [DecidableEq K] in
/-- A no takes a yes back: someone who may approve can deny a request that is already allowed. -/
theorem gate_a_no_takes_back_a_yes (r : Req A) (a : A) (hn : r.needs = true) (hs : r.status = .allowed) (ha : a ≠ r.who)
    (hm : r.may a = true) : step r (.deny a) = some { r with status := .denied } := by
  simp [step, hn, hs, ha, hm]

/-- What has started stays started, whatever comes to an end later, and does not start again. -/
theorem gate_held_past_stays {h h' : Held A} {x : Dated A} (hp : Past h.req.status) (hs : stepHeld keyOf h x = some h') :
    Past h'.req.status ∧ isStart x.ev = false := by
  have hat : h.at x.time = h.req := by rcases hp with hp | hp | hp <;> simp [Held.at, lapse, hp]
  obtain ⟨r, hr, rfl⟩ := Option.map_eq_some_iff.mp hs
  rw [hat] at hr
  exact gate_past_stays _ _ _ hp (gate_keyed_step_is_a_step _ _ _ _ hr)

omit [DecidableEq A] in
theorem gate_lapse_keeps_who (over : A → Bool) (r : Req A) : (lapse over r).who = r.who := by unfold lapse; split <;> rfl

/-- Only the asker's own start or done begins an action, on a request that is allowed at that time. -/
theorem gate_held_begins {h h' : Held A} {x : Dated A} (hs : stepHeld keyOf h x = some h') (hn : ¬ Past h.req.status)
    (hp : Past h'.req.status) : (x.ev = .start h.req.who ∨ x.ev = .done h.req.who) ∧ (h.at x.time).status = .allowed := by
  have hat : ¬ Past (h.at x.time).status := by
    unfold Held.at lapse
    split
    · dsimp only; split
      · simp [Past]
      · exact hn
    · exact hn
  have hwho : (h.at x.time).who = h.req.who := gate_lapse_keeps_who _ _
  obtain ⟨r, hr, rfl⟩ := Option.map_eq_some_iff.mp hs
  have hstep := gate_keyed_step_is_a_step _ _ _ _ hr
  generalize h.at x.time = q at hat hstep hwho
  rw [← hwho]
  cases hx : x.ev <;> simp only [hx, step] at hstep <;> split at hstep <;> first | cases hstep | cases Option.some.inj hstep
  · dsimp only at hp; split at hp <;> simp [Past] at hp
  · simp [Past] at hp
  · dsimp only at hp; split at hp
    · simp [Past] at hp
    · exact absurd hp hat
  · next hc => exact ⟨Or.inl (by rw [hc.2]), hc.1⟩
  · next hc =>
    rcases hc.1 with h1 | h1
    · exact ⟨Or.inr (by rw [hc.2]), h1⟩
    · exact absurd (Or.inl h1) hat
  · next hc => exact absurd (Or.inl hc.1) hat

/-- A record of a start, of its end or of its failure is the asker's, and leaves the request started or ended. -/
theorem gate_held_acts {h h' : Held A} {x : Dated A} {a : A} (hs : stepHeld keyOf h x = some h')
    (hx : x.ev = .start a ∨ x.ev = .done a ∨ x.ev = .fail a) : a = h.req.who ∧ Past h'.req.status := by
  have hwho : (h.at x.time).who = h.req.who := gate_lapse_keeps_who _ _
  obtain ⟨r, hr, rfl⟩ := Option.map_eq_some_iff.mp hs
  have hstep := gate_keyed_step_is_a_step _ _ _ _ hr
  rw [← hwho]
  rcases hx with hx | hx | hx <;> simp only [hx, step] at hstep <;> split at hstep <;> first | cases hstep | cases Option.some.inj hstep
  · next hc => exact ⟨hc.2, Or.inl rfl⟩
  · next hc => exact ⟨hc.2, Or.inr (Or.inl rfl)⟩
  · next hc => exact ⟨hc.2, Or.inr (Or.inr rfl)⟩

/-- And after a no nothing happens to the request, whenever it comes. -/
theorem gate_after_a_no_nothing_runs (keyOf : A → K) (h : Held A) (hd : h.req.status = .denied) (x : Dated A) : stepHeld keyOf h x = none := by
  have : h.at x.time = h.req := by simp [Held.at, lapse, hd]
  cases hs : stepKeyed keyOf h.req x.ev with
  | none => simp [stepHeld, this, hs]
  | some r => have := gate_keyed_step_is_a_step _ _ _ _ hs; rw [gate_final _ _ (Or.inl hd)] at this; cases this

/-- Up to the end of each approval, and at it, a request stands as it stood: nothing lapses too early. -/
theorem gate_a_yes_counts_up_to_its_end (h : Held A) (t : Nat) (hb : Backed h.req)
    (hg : ∀ a ∈ h.req.approvedBy, ∀ e, (h.ends.lookup a).join = some e → t ≤ e) : h.at t = h.req := by
  have hf : (h.req.approvedBy.filter fun a => !h.over t a) = h.req.approvedBy :=
    List.filter_eq_self.mpr fun a ha => by
      unfold Held.over
      cases he : (h.ends.lookup a).join with
      | none => rfl
      | some e => have := hg a ha e he; simp; omega
  unfold Held.at lapse
  split
  · next hs =>
    rw [hf]
    have : (if h.req.needs = true ∧ h.req.approvedBy.length < h.req.need then Status.waiting else h.req.status) = h.req.status := by
      split
      · next hc =>
        rcases hs with hs | hs
        · exact hs.symm
        · have := hb.2.2 hc.1 (Or.inl hs); omega
      · rfl
    rw [this]
  · rfl

/-- Where no approval has an end, this is the step the theorems above are about. -/
theorem gate_without_ends_nothing_lapses (keyOf : A → K) (h : Held A) (x : Dated A) (hb : Backed h.req)
    (hno : ∀ a ∈ h.req.approvedBy, (h.ends.lookup a).join = none) :
    (stepHeld keyOf h x).map (·.req) = stepKeyed keyOf h.req x.ev := by
  have := gate_a_yes_counts_up_to_its_end h x.time hb fun a ha e he => by rw [hno a ha] at he; cases he
  simp [stepHeld, this, Option.map_map, Function.comp_def]

end approvalsThatEnd

/-! ## state-machine: only the allowed moves happen

A machine is in one state at a time and carries some data, its context. A table says, for each
state and event, where the machine goes, under which condition (the guard) and what it does to the
context on the way (the action). Leaving a state and entering one can change the context too.
The model is that table. Effects on the outside world, listeners, and effects that fail halfway
are outside it.
-/

section stateMachine

variable {σ ε κ : Type}

/-- One arrow of the table: where to, under which condition, and what it does to the context. -/
structure Move (σ κ : Type) where
  target : σ
  guard : κ → Bool
  action : κ → κ

/-- A machine's description: the table, and what leaving and entering each state does to the context. -/
structure Table (σ ε κ : Type) where
  on : σ → ε → Option (Move σ κ)
  exit : σ → κ → κ
  entry : σ → κ → κ

/-- Send an event. `none` means refused: no arrow for this event here, or the guard said no. -/
def mSend (t : Table σ ε κ) (m : σ × κ) (e : ε) : Option (σ × κ) :=
  match t.on m.1 e with
  | none => none
  | some mv => if mv.guard m.2 then some (mv.target, t.entry mv.target (mv.action (t.exit m.1 m.2))) else none

/-- Whether an event would be accepted now. -/
def mCan (t : Table σ ε κ) (m : σ × κ) (e : ε) : Bool :=
  match t.on m.1 e with
  | none => false
  | some mv => mv.guard m.2

/-- The machine after an event: moved if accepted, exactly as it was if refused. -/
def mAfter (t : Table σ ε κ) (m : σ × κ) (e : ε) : σ × κ := (mSend t m e).getD m

/-- The machine after a list of events, refused ones changing nothing. -/
def mRun (t : Table σ ε κ) (m : σ × κ) (es : List ε) : σ × κ := es.foldl (mAfter t) m

/-- The notices given out along the way: one `(from, to, event)` for each accepted event. -/
def mNotices (t : Table σ ε κ) : σ × κ → List ε → List (σ × σ × ε)
  | _, [] => []
  | m, e :: es =>
    match mSend t m e with
    | none => mNotices t m es
    | some m' => (m.1, m'.1, e) :: mNotices t m' es

/-- `can` and `send` never disagree: an event is accepted exactly when `can` says so. -/
theorem machine_can_agrees_with_send (t : Table σ ε κ) (m : σ × κ) (e : ε) :
    mCan t m e = true ↔ (mSend t m e).isSome = true := by
  simp only [mCan, mSend]
  cases t.on m.1 e with
  | none => simp
  | some mv => by_cases h : mv.guard m.2 = true <;> simp [h]

/-- A refused event changes nothing: not the state, not the context. -/
theorem machine_refused_changes_nothing (t : Table σ ε κ) (m : σ × κ) (e : ε)
    (h : mCan t m e = false) : mAfter t m e = m := by
  have hn : mSend t m e = none := by
    cases hs : mSend t m e with
    | none => rfl
    | some m' =>
      have := (machine_can_agrees_with_send t m e).mpr (by simp [hs])
      rw [h] at this; cases this
  simp [mAfter, hn]

/-- Only arrows of the table are taken: an accepted event has an arrow from the current state,
its guard passed, and the machine is now at that arrow's target. -/
theorem machine_only_defined_moves (t : Table σ ε κ) (m m' : σ × κ) (e : ε)
    (h : mSend t m e = some m') :
    ∃ mv, t.on m.1 e = some mv ∧ mv.guard m.2 = true ∧ m'.1 = mv.target := by
  simp only [mSend] at h
  cases hon : t.on m.1 e with
  | none => simp [hon] at h
  | some mv =>
    simp only [hon] at h
    by_cases hg : mv.guard m.2 = true
    · simp only [hg, if_true, Option.some.injEq] at h
      exact ⟨mv, rfl, hg, by rw [← h]⟩
    · simp [hg] at h

/-- On an accepted event the context is changed in this order: leave the old state, do the
arrow's action, enter the new state. -/
theorem machine_exit_then_action_then_entry (t : Table σ ε κ) (m : σ × κ) (e : ε) (mv : Move σ κ)
    (hon : t.on m.1 e = some mv) (hg : mv.guard m.2 = true) :
    mSend t m e = some (mv.target, t.entry mv.target (mv.action (t.exit m.1 m.2))) := by
  simp [mSend, hon, hg]

/-- If every arrow of the table points at a known state, a machine that starts in a known state
is in a known state after any events whatever. -/
theorem machine_stays_in_known_states (t : Table σ ε κ) (known : σ → Prop)
    (hwf : ∀ s e mv, t.on s e = some mv → known mv.target) (es : List ε) :
    ∀ m : σ × κ, known m.1 → known (mRun t m es).1 := by
  induction es with
  | nil => intro m hm; exact hm
  | cons e es ih =>
    intro m hm
    simp only [mRun, List.foldl_cons]
    apply ih
    simp only [mAfter]
    cases hs : mSend t m e with
    | none => simpa using hm
    | some m' =>
      obtain ⟨mv, hon, _, htar⟩ := machine_only_defined_moves t m m' e hs
      simp only [Option.getD_some]
      rw [htar]
      exact hwf m.1 e mv hon

/-- Running two lists of events one after the other is running them joined: a machine can be
stopped and picked up again at any point without changing where it ends. -/
theorem machine_run_can_be_resumed (t : Table σ ε κ) (m : σ × κ) (first second : List ε) :
    mRun t m (first ++ second) = mRun t (mRun t m first) second := by
  simp [mRun, List.foldl_append]

/-- A state with no arrows out is final: the machine stays there, context and all, whatever is sent. -/
theorem machine_no_way_out_is_final (t : Table σ ε κ) (m : σ × κ) (h : ∀ e, t.on m.1 e = none)
    (es : List ε) : mRun t m es = m := by
  induction es with
  | nil => rfl
  | cons e es ih =>
    have : mAfter t m e = m := by simp [mAfter, mSend, h e]
    simp only [mRun, List.foldl_cons, this]
    exact ih

/-- Every notice is an arrow of the table that was really taken, and there is never more than one
notice per event sent. -/
theorem machine_every_notice_is_a_move (t : Table σ ε κ) (es : List ε) :
    ∀ m : σ × κ, (mNotices t m es).length ≤ es.length
      ∧ ∀ n ∈ mNotices t m es, ∃ mv, t.on n.1 n.2.2 = some mv ∧ mv.target = n.2.1 := by
  induction es with
  | nil => intro m; simp [mNotices]
  | cons e es ih =>
    intro m
    simp only [mNotices]
    cases hs : mSend t m e with
    | none =>
      obtain ⟨hl, hm⟩ := ih m
      exact ⟨by simp only [List.length_cons]; omega, hm⟩
    | some m' =>
      obtain ⟨hl, hm⟩ := ih m'
      obtain ⟨mv, hon, _, htar⟩ := machine_only_defined_moves t m m' e hs
      refine ⟨by simp only [List.length_cons]; omega, ?_⟩
      intro n hn
      rcases List.mem_cons.mp hn with rfl | hn'
      · exact ⟨mv, hon, htar.symm⟩
      · exact hm n hn'

/-- With no guards, where the machine goes does not depend on the context: the states it passes
through are decided by the events alone. -/
theorem machine_without_guards_ignores_the_context (t : Table σ ε κ)
    (hng : ∀ s e mv, t.on s e = some mv → ∀ c, mv.guard c = true) (es : List ε) :
    ∀ (s : σ) (c c' : κ), (mRun t (s, c) es).1 = (mRun t (s, c') es).1 := by
  induction es with
  | nil => intro s c c'; rfl
  | cons e es ih =>
    intro s c c'
    simp only [mRun, List.foldl_cons, mAfter, mSend]
    cases hon : t.on s e with
    | none => simpa [mRun] using ih s c c'
    | some mv =>
      simp only [hng s e mv hon c, hng s e mv hon c', if_true, Option.getD_some]
      simpa [mRun] using ih mv.target _ _

/-! Effects that can fail. Above, leaving a state, the arrow's action and entering a state always
work. In the code they are the caller's functions and can fail halfway. Here each gives a new
context or nothing, and a move happens whole or not at all. What an effect did to the outside
world before failing is outside the model. -/

/-- An arrow whose action can fail. -/
structure FMove (σ κ : Type) where
  target : σ
  guard : κ → Bool
  action : κ → Option κ

/-- A table whose effects can fail. -/
structure FTable (σ ε κ : Type) where
  on : σ → ε → Option (FMove σ κ)
  exit : σ → κ → Option κ
  entry : σ → κ → Option κ

/-- Send an event: the machine after the whole move, or nothing when the event is refused or any
of the three effects fails. -/
def fSend (t : FTable σ ε κ) (m : σ × κ) (e : ε) : Option (σ × κ) :=
  match t.on m.1 e with
  | none => none
  | some mv =>
      if mv.guard m.2 then
        (t.exit m.1 m.2).bind fun c1 =>
          (mv.action c1).bind fun c2 =>
            (t.entry mv.target c2).map fun c3 => (mv.target, c3)
      else none

/-- The machine after an event: moved, or exactly as it was. -/
def fAfter (t : FTable σ ε κ) (m : σ × κ) (e : ε) : σ × κ := (fSend t m e).getD m

/-- A table whose effects never fail, seen as one whose effects can. -/
def fLift (t : Table σ ε κ) : FTable σ ε κ where
  on := fun s e => (t.on s e).map fun mv => ⟨mv.target, mv.guard, fun c => some (mv.action c)⟩
  exit := fun s c => some (t.exit s c)
  entry := fun s c => some (t.entry s c)

/-- A move happens whole or not at all: after an event the machine is exactly as it was, or it is
at the arrow's target with all three effects done, in order. There is no half of a move. -/
theorem machine_whole_move_or_none (t : FTable σ ε κ) (m : σ × κ) (e : ε) :
    fAfter t m e = m ∨
      ∃ mv c1 c2 c3, t.on m.1 e = some mv ∧ mv.guard m.2 = true ∧ t.exit m.1 m.2 = some c1
        ∧ mv.action c1 = some c2 ∧ t.entry mv.target c2 = some c3 ∧ fAfter t m e = (mv.target, c3) := by
  unfold fAfter fSend
  cases hon : t.on m.1 e with
  | none => exact Or.inl rfl
  | some mv =>
      cases hg : mv.guard m.2 with
      | false => exact Or.inl (by simp [hg])
      | true =>
          cases h1 : t.exit m.1 m.2 with
          | none => exact Or.inl (by simp [hg])
          | some c1 =>
              cases h2 : mv.action c1 with
              | none => exact Or.inl (by simp [hg, h2])
              | some c2 =>
                  cases h3 : t.entry mv.target c2 with
                  | none => exact Or.inl (by simp [hg, h2, h3])
                  | some c3 => exact Or.inr ⟨mv, c1, c2, c3, rfl, hg, rfl, h2, h3, by simp [hg, h2, h3]⟩

/-- An effect that fails changes nothing: whichever of leaving, the action or entering fails, the
machine is in the state it was in, with the context it had. -/
theorem machine_a_failed_effect_changes_nothing (t : FTable σ ε κ) (m : σ × κ) (e : ε) (mv : FMove σ κ)
    (hon : t.on m.1 e = some mv)
    (h : t.exit m.1 m.2 = none
      ∨ (∃ c1, t.exit m.1 m.2 = some c1 ∧ mv.action c1 = none)
      ∨ (∃ c1 c2, t.exit m.1 m.2 = some c1 ∧ mv.action c1 = some c2 ∧ t.entry mv.target c2 = none)) :
    fAfter t m e = m := by
  unfold fAfter fSend
  rw [hon]
  cases hg : mv.guard m.2 with
  | false => simp [hg]
  | true =>
      rcases h with h | ⟨c1, h1, h2⟩ | ⟨c1, c2, h1, h2, h3⟩
      · simp [hg, h]
      · simp [hg, h1, h2]
      · simp [hg, h1, h2, h3]

/-- When no effect ever fails this is the machine of the rules above: nothing was added but the
way out for a failure. -/
theorem machine_effects_that_never_fail_are_send (t : Table σ ε κ) (m : σ × κ) (e : ε) :
    fSend (fLift t) m e = mSend t m e := by
  cases hon : t.on m.1 e with
  | none => simp [fSend, mSend, fLift, hon]
  | some mv =>
      cases hg : mv.guard m.2 <;> simp [fSend, mSend, fLift, hon, hg]

end stateMachine

/-! ## queue: a work buffer where nothing is lost and nothing is done twice

Messages wait in line. Each is handed to a handler; if the handler fails the message is tried
again, up to `maxRetries` more times, and after that it is set aside as a dead letter. Handling
one message is the level 1 `retry` with `maxRetries + 1` attempts, so these rules are taken from
the retry theorems. The model handles one message at a time, in order; time, several consumers
taking turns, pause and clear are outside it.
-/

section queue

variable {μ ε : Type}

open Uncode.L1 (retryRun)

/-- Handling one message: the outcome of the last attempt and how many attempts were made.
`handle m k` is how attempt number `k` (from 1) on message `m` goes. -/
def qOne (maxRetries : Nat) (handle : μ → Nat → Except ε Unit) (m : μ) : Except ε Unit × Nat :=
  retryRun (maxRetries + 1) (fun _ _ => true) (handle m)

/-- Whether a message ends up consumed. -/
def qDone (maxRetries : Nat) (handle : μ → Nat → Except ε Unit) (m : μ) : Bool :=
  match (qOne maxRetries handle m).1 with
  | .ok _ => true
  | .error _ => false

/-- Work through the line: the messages consumed and the dead letters, each in the order they came. -/
def qProcess (maxRetries : Nat) (handle : μ → Nat → Except ε Unit) (ms : List μ) : List μ × List μ :=
  (ms.filter (qDone maxRetries handle), ms.filter (fun m => !qDone maxRetries handle m))

/-- All attempts made on a line of messages. -/
def qAttempts (maxRetries : Nat) (handle : μ → Nat → Except ε Unit) (ms : List μ) : Nat :=
  (ms.map (fun m => (qOne maxRetries handle m).2)).sum

/-- Nothing is lost and nothing is handled to the end twice: every message ends up either
consumed or a dead letter, and never both. -/
theorem queue_every_message_ends_in_one_place (maxRetries : Nat) (handle : μ → Nat → Except ε Unit)
    (ms : List μ) :
    ((qProcess maxRetries handle ms).1 ++ (qProcess maxRetries handle ms).2).Perm ms
      ∧ ∀ m, m ∈ (qProcess maxRetries handle ms).1 → m ∈ (qProcess maxRetries handle ms).2 → False := by
  refine ⟨List.filter_append_perm _ ms, ?_⟩
  intro m h1 h2
  simp only [qProcess, List.mem_filter] at h1 h2
  have := h2.2
  simp [h1.2] at this

/-- First in, first out: the consumed messages keep the order they came in, and so do the dead letters. -/
theorem queue_keeps_the_order (maxRetries : Nat) (handle : μ → Nat → Except ε Unit) (ms : List μ) :
    (qProcess maxRetries handle ms).1.Sublist ms ∧ (qProcess maxRetries handle ms).2.Sublist ms :=
  ⟨List.filter_sublist, List.filter_sublist⟩

/-- Every message is tried at least once and at most `maxRetries + 1` times. -/
theorem queue_attempts_per_message (maxRetries : Nat) (handle : μ → Nat → Except ε Unit) (m : μ) :
    1 ≤ (qOne maxRetries handle m).2 ∧ (qOne maxRetries handle m).2 ≤ maxRetries + 1 := by
  have h := Uncode.L1.retry_attempts_bounds (maxRetries + 1) (fun _ _ => true) (handle m)
  exact ⟨h.1, h.2 (by omega)⟩

/-- A consumed message was consumed by its last attempt: the handler really succeeded on it. -/
theorem queue_consumed_means_the_handler_succeeded (maxRetries : Nat) (handle : μ → Nat → Except ε Unit)
    (m : μ) (h : qDone maxRetries handle m = true) :
    handle m (qOne maxRetries handle m).2 = .ok () := by
  have hl := Uncode.L1.retry_result_is_last (maxRetries + 1) (fun _ _ => true) (handle m)
  simp only [qDone] at h
  simp only [qOne] at h ⊢
  rw [← hl]
  cases hr : (retryRun (maxRetries + 1) (fun _ _ => true) (handle m)).1 with
  | ok u => cases u; rfl
  | error e => simp [hr] at h

/-- A dead letter was tried every time it could be, `maxRetries + 1` times, and its last attempt failed. -/
theorem queue_dead_letter_was_tried_every_time (maxRetries : Nat) (handle : μ → Nat → Except ε Unit)
    (m : μ) (h : qDone maxRetries handle m = false) :
    (qOne maxRetries handle m).2 = maxRetries + 1
      ∧ ∃ e, handle m (maxRetries + 1) = .error e := by
  simp only [qDone] at h
  cases hr : (qOne maxRetries handle m).1 with
  | ok u => simp [hr] at h
  | error e =>
    have hreason := Uncode.L1.retryFrom_error_reason (fun _ _ => true) (handle m) maxRetries 1 e
      (by simpa [qOne, retryRun] using hr)
    have hn : (qOne maxRetries handle m).2 = maxRetries + 1 := by
      rcases hreason with h1 | h1
      · simp only [qOne, retryRun, Nat.add_sub_cancel]; omega
      · simp at h1
    refine ⟨hn, e, ?_⟩
    have hl := Uncode.L1.retry_result_is_last (maxRetries + 1) (fun _ _ => true) (handle m)
    simp only [qOne] at hr hn
    rw [hn] at hl
    rw [← hl, hr]

/-- A message whose first attempt succeeds is consumed after exactly one attempt. -/
theorem queue_first_success_is_one_attempt (maxRetries : Nat) (handle : μ → Nat → Except ε Unit)
    (m : μ) (h : handle m 1 = .ok ()) :
    qDone maxRetries handle m = true ∧ (qOne maxRetries handle m).2 = 1 := by
  have := Uncode.L1.retry_first_success (maxRetries + 1) (fun _ _ => true) (handle m) () h
  simp [qDone, qOne, this]

/-- When no handler ever fails, every message is consumed, in the order it came, with one attempt each. -/
theorem queue_nothing_fails (maxRetries : Nat) (handle : μ → Nat → Except ε Unit) (ms : List μ)
    (h : ∀ m ∈ ms, handle m 1 = .ok ()) :
    qProcess maxRetries handle ms = (ms, []) ∧ qAttempts maxRetries handle ms = ms.length := by
  have hd : ∀ m ∈ ms, qDone maxRetries handle m = true :=
    fun m hm => (queue_first_success_is_one_attempt maxRetries handle m (h m hm)).1
  constructor
  · simp only [qProcess, Prod.mk.injEq]
    constructor
    · exact List.filter_eq_self.mpr hd
    · apply List.filter_eq_nil_iff.mpr
      intro m hm; simp [hd m hm]
  · simp only [qAttempts]
    induction ms with
    | nil => rfl
    | cons m rest ih =>
      have h1 := (queue_first_success_is_one_attempt maxRetries handle m (h m (List.mem_cons_self ..))).2
      have ih' := ih (fun x hx => h x (List.mem_cons_of_mem _ hx))
        (fun x hx => hd x (List.mem_cons_of_mem _ hx))
      simp only [List.map_cons, List.sum_cons, List.length_cons, h1, ih']
      omega

/-- The handler is never called more than `maxRetries + 1` times per message, nor fewer than once:
the work done is bounded by the length of the line. -/
theorem queue_total_attempts_are_bounded (maxRetries : Nat) (handle : μ → Nat → Except ε Unit) (ms : List μ) :
    ms.length ≤ qAttempts maxRetries handle ms ∧ qAttempts maxRetries handle ms ≤ ms.length * (maxRetries + 1) := by
  induction ms with
  | nil => simp [qAttempts]
  | cons m rest ih =>
    have hb := queue_attempts_per_message maxRetries handle m
    simp only [qAttempts, List.map_cons, List.sum_cons, List.length_cons] at ih ⊢
    constructor
    · omega
    · rw [Nat.succ_mul]; omega

/-- Messages pushed later change nothing for those already in line: working through two batches
one after the other is working through them joined. This is what pause, resume and "new pushes
extend the drain" rest on. -/
theorem queue_later_pushes_change_nothing_earlier (maxRetries : Nat) (handle : μ → Nat → Except ε Unit)
    (first later : List μ) :
    qProcess maxRetries handle (first ++ later) =
      ((qProcess maxRetries handle first).1 ++ (qProcess maxRetries handle later).1,
       (qProcess maxRetries handle first).2 ++ (qProcess maxRetries handle later).2) := by
  simp [qProcess, List.filter_append]

/-! The queue as a machine. The rules above work through a line that is given. These are about
what the reading of the code found and no rule covered: messages pushed while others are out,
`drain`, `clear`, a size limit, and a batch. One message at a time is out (taken off the line,
being handled or waiting for its retry). Time is still outside the model. -/

/-- A queue: the line (each message with the attempts already made on it), the message that is
out, what was consumed, the dead letters, and two counts: messages accepted and messages dropped
by `clear`. -/
structure QM (μ : Type) where
  line : List (μ × Nat)
  out : Option (μ × Nat)
  consumed : List μ
  dead : List μ
  accepted : Nat
  dropped : Nat

/-- What can happen to it. `ok` and `fail` are how the handling of the message that is out ends. -/
inductive QEv (μ : Type) where
  | push (m : μ)
  | batch (ms : List μ)
  | take
  | ok
  | fail
  | clear

/-- An empty queue. -/
def qmNew : QM μ := ⟨[], none, [], [], 0, 0⟩

/-- One if a message is out, else nothing. -/
def qmOut (s : QM μ) : Nat := if s.out.isSome then 1 else 0

/-- One event. `cap` is the size limit of the line, `retries` how often a message is tried again. -/
def qmStep (cap retries : Nat) (s : QM μ) : QEv μ → QM μ
  | .push m =>
      if s.line.length + 1 ≤ cap then { s with line := s.line ++ [(m, 0)], accepted := s.accepted + 1 } else s
  | .batch ms =>
      if s.line.length + ms.length ≤ cap then
        { s with line := s.line ++ ms.map (fun m => (m, 0)), accepted := s.accepted + ms.length }
      else s
  | .take =>
      match s.out, s.line with
      | none, x :: rest => { s with line := rest, out := some x }
      | _, _ => s
  | .ok =>
      match s.out with
      | some (m, _) => { s with out := none, consumed := s.consumed ++ [m] }
      | none => s
  | .fail =>
      match s.out with
      | some (m, k) =>
          if k < retries then { s with out := none, line := (m, k + 1) :: s.line }
          else { s with out := none, dead := s.dead ++ [m] }
      | none => s
  | .clear => { s with line := [], out := none, dropped := s.dropped + s.line.length + qmOut s }

/-- A run of events. -/
def qmRun (cap retries : Nat) (s : QM μ) (evs : List (QEv μ)) : QM μ := evs.foldl (qmStep cap retries) s

/-- What `drain` waits for: nothing in the line and nothing out. -/
def qmDrained (s : QM μ) : Bool := s.line.isEmpty && s.out.isNone

theorem qmRun_keeps (cap retries : Nat) (P : QM μ → Prop)
    (h : ∀ s e, P s → P (qmStep cap retries s e)) (evs : List (QEv μ)) (s : QM μ) (hs : P s) :
    P (qmRun cap retries s evs) := by
  induction evs generalizing s with
  | nil => exact hs
  | cons e rest ih => exact ih (qmStep cap retries s e) (h s e hs)

/-- Drained means nothing waiting and nothing out. A message that was taken off the line and is
being handled, or is waiting to be tried again, is not consumed yet. -/
theorem queue_drained_means_nothing_waiting_and_nothing_out (s : QM μ) :
    qmDrained s = true ↔ s.line = [] ∧ s.out = none := by
  cases hl : s.line <;> cases ho : s.out <;> simp [qmDrained, hl, ho]

/-- While a message is out the queue is not drained, and pushing, batching or taking does not
change that: only the end of its handling does, or a clear. -/
theorem queue_not_drained_while_a_message_is_out (cap retries : Nat) (s : QM μ) (x : μ × Nat)
    (h : s.out = some x) (e : QEv μ) (he : e ≠ .ok ∧ e ≠ .fail ∧ e ≠ .clear) :
    qmDrained s = false ∧ (qmStep cap retries s e).out = some x := by
  refine ⟨by simp [qmDrained, h], ?_⟩
  cases e with
  | push m => simp only [qmStep]; split <;> exact h
  | batch ms => simp only [qmStep]; split <;> exact h
  | take => simp only [qmStep, h]
  | ok => exact absurd rfl he.1
  | fail => exact absurd rfl he.2.1
  | clear => exact absurd rfl he.2.2

/-- Clear leaves the queue drained, and takes nothing back: what was consumed and the dead
letters stay as they were. -/
theorem queue_clear_leaves_it_drained (cap retries : Nat) (s : QM μ) :
    qmDrained (qmStep cap retries s .clear) = true
      ∧ (qmStep cap retries s .clear).consumed = s.consumed
      ∧ (qmStep cap retries s .clear).dead = s.dead := by
  simp [qmStep, qmDrained]

/-- A message that was out when the queue was cleared never comes back: however its handling
ends afterwards, nothing is consumed, nothing becomes a dead letter and nothing is retried. -/
theorem queue_cleared_message_never_comes_back (cap retries : Nat) (s : QM μ) (ends : List Bool) :
    let c := qmStep cap retries s .clear
    qmRun cap retries c (ends.map (fun ok => if ok then QEv.ok else QEv.fail)) = c := by
  intro c
  have hc : c.out = none := rfl
  induction ends with
  | nil => rfl
  | cons b rest ih =>
      show qmRun cap retries (qmStep cap retries c (if b then QEv.ok else QEv.fail)) _ = c
      have : qmStep cap retries c (if b then QEv.ok else QEv.fail) = c := by
        cases b <;> simp [qmStep, hc]
      rw [this]; exact ih

/-- A batch goes in whole or not at all: after it the line is the old line with every message of
the batch at the end, or exactly the old queue. -/
theorem queue_batch_is_all_or_nothing (cap retries : Nat) (s : QM μ) (ms : List μ) :
    (qmStep cap retries s (.batch ms)).line = s.line ++ ms.map (fun m => (m, 0))
      ∨ qmStep cap retries s (.batch ms) = s := by
  simp only [qmStep]; split
  · exact Or.inl rfl
  · exact Or.inr rfl

/-- A message that failed and may be tried again goes back to the front: it is the next one taken,
with one more attempt counted. -/
theorem queue_retried_message_keeps_its_place (cap retries : Nat) (s : QM μ) (m : μ) (k : Nat)
    (h : s.out = some (m, k)) (hk : k < retries) :
    (qmStep cap retries (qmStep cap retries s .fail) .take).out = some (m, k + 1) := by
  simp [qmStep, h, hk]

/-- Nothing is lost when messages are pushed, cleared and handled in any order: the messages
accepted are exactly those in the line, out, consumed, dead letters, or dropped by a clear. -/
theorem queue_machine_loses_nothing (cap retries : Nat) (evs : List (QEv μ)) :
    let s := qmRun cap retries (qmNew : QM μ) evs
    s.accepted = s.line.length + qmOut s + s.consumed.length + s.dead.length + s.dropped := by
  refine qmRun_keeps cap retries
    (fun s => s.accepted = s.line.length + qmOut s + s.consumed.length + s.dead.length + s.dropped)
    ?_ evs qmNew (by simp [qmNew, qmOut])
  intro s e hs
  obtain ⟨line, out, consumed, dead, accepted, dropped⟩ := s
  simp only [qmOut] at hs
  cases e with
  | push m => simp only [qmStep]; split <;> simp_all [qmOut] <;> omega
  | batch ms => simp only [qmStep]; split <;> simp_all [qmOut] <;> omega
  | take =>
      cases out <;> cases line <;> simp_all [qmStep, qmOut] <;> omega
  | ok =>
      cases out with
      | none => simpa [qmStep, qmOut] using hs
      | some x => obtain ⟨m, k⟩ := x; simp_all [qmStep, qmOut]; omega
  | fail =>
      cases out with
      | none => simpa [qmStep, qmOut] using hs
      | some x =>
          obtain ⟨m, k⟩ := x
          simp only [qmStep]; split <;> simp_all [qmOut] <;> omega
  | clear => simp_all [qmStep, qmOut]; omega

/-- The size limit holds up to one: the line, with the message that is out, never holds more
than `cap + 1` messages. -/
theorem queue_at_most_one_over_the_limit (cap retries : Nat) (evs : List (QEv μ)) :
    let s := qmRun cap retries (qmNew : QM μ) evs
    s.line.length + qmOut s ≤ cap + 1 := by
  refine qmRun_keeps cap retries (fun s => s.line.length + qmOut s ≤ cap + 1) ?_ evs qmNew
    (by simp [qmNew, qmOut])
  intro s e hs
  obtain ⟨line, out, consumed, dead, accepted, dropped⟩ := s
  simp only [qmOut] at hs
  cases e with
  | push m => simp only [qmStep]; split <;> simp_all [qmOut] <;> (try split) <;> omega
  | batch ms => simp only [qmStep]; split <;> simp_all [qmOut] <;> (try split) <;> omega
  | take => cases out <;> cases line <;> simp_all [qmStep, qmOut] <;> omega
  | ok =>
      cases out with
      | none => simpa [qmStep, qmOut] using hs
      | some x => obtain ⟨m, k⟩ := x; simp_all [qmStep, qmOut]; omega
  | fail =>
      cases out with
      | none => simpa [qmStep, qmOut] using hs
      | some x =>
          obtain ⟨m, k⟩ := x
          simp only [qmStep]; split <;> simp_all [qmOut] <;> omega
  | clear => simp [qmStep, qmOut]

/-- And one over does happen: with a limit of one, take the message, push another into the free
place, and let the first fail. Both are now in the line. The limit is checked when a message is
pushed, not when one comes back for its retry. -/
theorem queue_one_over_the_limit_can_happen :
    (qmRun 1 1 (qmNew : QM Nat) [.push 7, .take, .push 8, .fail]).line.length = 2 := by decide

/-- No message is tried more often than allowed: the attempts counted on every message in the
line, and on the one that is out, never exceed `retries`. -/
theorem queue_machine_attempts_stay_bounded (cap retries : Nat) (evs : List (QEv μ)) :
    let s := qmRun cap retries (qmNew : QM μ) evs
    (∀ x ∈ s.line, x.2 ≤ retries) ∧ (∀ x, s.out = some x → x.2 ≤ retries) := by
  refine qmRun_keeps cap retries
    (fun s => (∀ x ∈ s.line, x.2 ≤ retries) ∧ (∀ x, s.out = some x → x.2 ≤ retries))
    ?_ evs qmNew (by simp [qmNew])
  intro s e ⟨hl, ho⟩
  obtain ⟨line, out, consumed, dead, accepted, dropped⟩ := s
  simp only at hl ho
  cases e with
  | push m =>
      simp only [qmStep]; split
      · refine ⟨?_, ho⟩
        intro x hx
        rcases List.mem_append.mp hx with h | h
        · exact hl x h
        · simp at h; subst h; exact Nat.zero_le _
      · exact ⟨hl, ho⟩
  | batch ms =>
      simp only [qmStep]; split
      · refine ⟨?_, ho⟩
        intro x hx
        rcases List.mem_append.mp hx with h | h
        · exact hl x h
        · simp at h; obtain ⟨m, _, rfl⟩ := h; exact Nat.zero_le _
      · exact ⟨hl, ho⟩
  | take =>
      cases out with
      | some y => exact ⟨hl, ho⟩
      | none =>
          cases line with
          | nil => exact ⟨hl, ho⟩
          | cons y rest =>
              simp only [qmStep]
              exact ⟨fun x hx => hl x (List.mem_cons_of_mem _ hx),
                     fun x hx => by cases hx; exact hl _ (by simp)⟩
  | ok =>
      cases out with
      | none => exact ⟨hl, ho⟩
      | some y => obtain ⟨m, k⟩ := y; exact ⟨hl, by simp [qmStep]⟩
  | fail =>
      cases out with
      | none => exact ⟨hl, ho⟩
      | some y =>
          obtain ⟨m, k⟩ := y
          simp only [qmStep]; split
          · rename_i hk
            refine ⟨?_, by simp⟩
            intro x hx
            rcases List.mem_cons.mp hx with h | h
            · subst h; exact hk
            · exact hl x h
          · exact ⟨hl, by simp⟩
  | clear => exact ⟨by simp [qmStep], by simp [qmStep]⟩

end queue

/-! ## worker: a background job runner that starts, stops and never loses a task

A worker takes tasks, runs up to `limit` of them at once, and can be stopped (finish what is
running, turn away what is waiting) or killed (drop everything, for good). The model is a small
machine driven by events: start, stop, kill, a task is submitted, a waiting task begins, a
running task finishes. Running tasks are counted, not named. One task is the level 1 `retry`
with `retries + 1` attempts. Time, timeouts and what a task does are outside the model.
-/

section worker

/-- Where a worker is in its life. `killed` is shown to the outside as stopped, but is final. -/
inductive WStatus where
  | idle | running | stopping | stopped | killed
  deriving DecidableEq, Repr

/-- A worker: its status, the tasks waiting (in order), how many are running, and what became of
the others. -/
structure Worker where
  status : WStatus
  queue : List Nat
  active : Nat
  completed : Nat
  failed : Nat
  rejected : Nat

/-- What can happen to a worker. -/
inductive WEvent where
  | start | stop | kill
  | submit (task : Nat)
  | begin
  | finish (ok : Bool)

/-- A new worker: idle, nothing waiting, nothing running. -/
def wNew : Worker := ⟨.idle, [], 0, 0, 0, 0⟩

/-- A stopping worker with nothing running is stopped, and turns away what was waiting. -/
def wSettle (w : Worker) : Worker :=
  if w.status = .stopping ∧ w.active = 0 then
    { w with status := .stopped, queue := [], rejected := w.rejected + w.queue.length }
  else w

/-- One event. -/
def wStep (limit : Nat) (w : Worker) : WEvent → Worker
  | .start => if w.status = .idle ∨ w.status = .stopped then { w with status := .running } else w
  | .stop =>
      if w.status = .idle ∨ w.status = .running then wSettle { w with status := .stopping } else w
  | .kill =>
      { w with status := .killed, queue := [], active := 0,
               rejected := w.rejected + w.queue.length + w.active }
  | .submit t =>
      if w.status = .stopped ∨ w.status = .killed then { w with rejected := w.rejected + 1 }
      else { w with queue := w.queue ++ [t] }
  | .begin =>
      match w.queue with
      | [] => w
      | _ :: rest =>
          if w.status = .running ∧ w.active < limit then
            { w with queue := rest, active := w.active + 1 }
          else w
  | .finish ok =>
      if 0 < w.active then
        wSettle { w with active := w.active - 1,
                         completed := w.completed + (if ok then 1 else 0),
                         failed := w.failed + (if ok then 0 else 1) }
      else w

/-- A run of events. -/
def wRun (limit : Nat) (w : Worker) (evs : List WEvent) : Worker := evs.foldl (wStep limit) w

/-- Every task the worker knows of: waiting, running, completed, failed or turned away. -/
def wTotal (w : Worker) : Nat := w.queue.length + w.active + w.completed + w.failed + w.rejected

/-- How many tasks were submitted in a run of events. -/
def wSubmitted : List WEvent → Nat
  | [] => 0
  | .submit _ :: rest => wSubmitted rest + 1
  | _ :: rest => wSubmitted rest

/-- What holds at the start and is kept by every event holds after any run. -/
theorem wRun_keeps (limit : Nat) (P : Worker → Prop) (h : ∀ w e, P w → P (wStep limit w e))
    (evs : List WEvent) (w : Worker) (hw : P w) : P (wRun limit w evs) := by
  induction evs generalizing w with
  | nil => exact hw
  | cons e rest ih => exact ih (wStep limit w e) (h w e hw)

theorem wSettle_active (w : Worker) : (wSettle w).active = w.active := by
  unfold wSettle; split <;> rfl

theorem wSettle_total (w : Worker) : wTotal (wSettle w) = wTotal w := by
  unfold wSettle; split
  · simp [wTotal]; omega
  · rfl

/-- Never more than `limit` tasks run at once, whatever happens. -/
theorem worker_never_over_the_limit (limit : Nat) (evs : List WEvent) :
    (wRun limit wNew evs).active ≤ limit := by
  refine wRun_keeps limit (fun w => w.active ≤ limit) ?_ evs wNew (Nat.zero_le _)
  intro w e hw
  cases e <;> simp only [wStep]
  · split <;> exact hw
  · split
    · rw [wSettle_active]; exact hw
    · exact hw
  · exact Nat.zero_le _
  · split <;> exact hw
  · split
    · exact hw
    · split
      · rename_i h; show w.active + 1 ≤ limit; omega
      · exact hw
  · split
    · rw [wSettle_active]; show w.active - 1 ≤ limit; omega
    · exact hw

theorem wStep_total (limit : Nat) (w : Worker) (e : WEvent) :
    wTotal (wStep limit w e) = wTotal w + wSubmitted [e] := by
  cases e <;> simp only [wStep, wSubmitted]
  · split <;> rfl
  · split
    · rw [wSettle_total]; rfl
    · rfl
  · simp [wTotal]; omega
  · split <;> simp [wTotal] <;> omega
  · split
    · rfl
    · rename_i hq
      split
      · simp [wTotal, hq]; omega
      · rfl
  · split
    · rename_i ok h
      rw [wSettle_total]
      cases ok <;> simp [wTotal] <;> omega
    · rfl

theorem wSubmitted_cons (e : WEvent) (rest : List WEvent) :
    wSubmitted (e :: rest) = wSubmitted [e] + wSubmitted rest := by
  cases e <;> simp [wSubmitted] <;> omega

/-- No task is lost and none is counted twice: after any run, the tasks waiting, running,
completed, failed and turned away add up to exactly the tasks submitted. -/
theorem worker_every_task_is_in_one_place (limit : Nat) (evs : List WEvent) :
    wTotal (wRun limit wNew evs) = wSubmitted evs := by
  have h : ∀ (evs : List WEvent) (w : Worker), wTotal (wRun limit w evs) = wTotal w + wSubmitted evs := by
    intro evs
    induction evs with
    | nil => intro w; rfl
    | cons e rest ih =>
        intro w
        show wTotal (wRun limit (wStep limit w e) rest) = _
        rw [ih, wStep_total, wSubmitted_cons e rest]; omega
  simpa [wTotal, wNew] using h evs wNew

/-- So the counts a worker reports never claim more than was asked of it. -/
theorem worker_counts_never_exceed_submitted (limit : Nat) (evs : List WEvent) :
    (wRun limit wNew evs).completed + (wRun limit wNew evs).failed ≤ wSubmitted evs := by
  have h := worker_every_task_is_in_one_place limit evs
  simp only [wTotal] at h; omega

/-- A waiting task begins only while the worker is running: not before start, not while it is
stopping, not after. -/
theorem worker_nothing_begins_unless_running (limit : Nat) (w : Worker) (h : w.status ≠ .running) :
    wStep limit w .begin = w := by
  simp only [wStep]; split
  · rfl
  · simp [h]

/-- Tasks begin in the order they were submitted: the one that begins is the one at the front. -/
theorem worker_first_in_first_begun (limit : Nat) (w : Worker) (t : Nat) (rest : List Nat)
    (hq : w.queue = t :: rest) (hr : w.status = .running) (hl : w.active < limit) :
    (wStep limit w .begin).queue = rest ∧ (wStep limit w .begin).active = w.active + 1 := by
  simp [wStep, hq, hr, hl]

/-- A stopped worker has nothing running and nothing waiting: stop does not come back early. -/
theorem worker_stopped_means_nothing_left (limit : Nat) (evs : List WEvent) :
    (wRun limit wNew evs).status = .stopped →
      (wRun limit wNew evs).active = 0 ∧ (wRun limit wNew evs).queue = [] := by
  refine wRun_keeps limit (fun w => w.status = .stopped → w.active = 0 ∧ w.queue = []) ?_ evs wNew
    (by intro h; cases h)
  intro w e hw
  have settle : ∀ v : Worker, v.status ≠ .stopped →
      (wSettle v).status = .stopped → (wSettle v).active = 0 ∧ (wSettle v).queue = [] := by
    intro v hv
    unfold wSettle; split
    · rename_i h; intro _; exact ⟨h.2, rfl⟩
    · intro h; exact absurd h hv
  cases e <;> simp only [wStep]
  · split
    · intro h; cases h
    · exact hw
  · split
    · exact settle _ (by simp)
    · exact hw
  · intro h; cases h
  · split
    · rename_i h
      intro hs
      rcases h with h | h
      · exact hw h
      · rw [h] at hs; cases hs
    · rename_i h
      intro hs
      exact absurd hs (fun hs' => h (Or.inl hs'))
  · split
    · exact hw
    · split
      · rename_i h; intro hs; rw [h.1] at hs; cases hs
      · exact hw
  · split
    · rename_i h
      intro hs
      by_cases hst : w.status = .stopped
      · have := (hw hst).1; omega
      · exact settle _ (by simpa using hst) hs
    · exact hw

/-- Stop finishes what is running: a stopping worker becomes stopped exactly when its last
running task finishes, however that task ends. -/
theorem worker_stop_waits_for_the_last_task (limit : Nat) (w : Worker) (ok : Bool)
    (hs : w.status = .stopping) (ha : 0 < w.active) :
    ((wStep limit w (.finish ok)).status = .stopped ↔ w.active = 1) := by
  simp only [wStep, ha, if_true, wSettle, hs, true_and]
  by_cases h : w.active - 1 = 0
  · rw [if_pos h]; constructor
    · intro _; omega
    · intro _; rfl
  · rw [if_neg h]; constructor
    · intro hst; cases hst
    · intro h1; omega

/-- A worker that was stopped can be started again. -/
theorem worker_restarts_after_stop (limit : Nat) (w : Worker) (h : w.status = .stopped) :
    (wStep limit w .start).status = .running := by
  simp [wStep, h]

/-- Kill is for good: nothing is left running or waiting, and afterwards no event starts the
worker again, runs a task or changes what it completed or failed. -/
theorem worker_killed_is_final (limit : Nat) (w : Worker) (evs : List WEvent) :
    let k := wStep limit w .kill
    k.status = .killed ∧ k.active = 0 ∧ k.queue = [] ∧
      (wRun limit k evs).status = .killed ∧ (wRun limit k evs).active = 0 ∧
      (wRun limit k evs).queue = [] ∧ (wRun limit k evs).completed = w.completed ∧
      (wRun limit k evs).failed = w.failed := by
  intro k
  have hk : k.status = .killed ∧ k.active = 0 ∧ k.queue = [] ∧ k.completed = w.completed ∧
      k.failed = w.failed := ⟨rfl, rfl, rfl, rfl, rfl⟩
  have keep := wRun_keeps limit
    (fun v => v.status = .killed ∧ v.active = 0 ∧ v.queue = [] ∧ v.completed = w.completed ∧
      v.failed = w.failed) ?_ evs k hk
  · exact ⟨hk.1, hk.2.1, hk.2.2.1, keep.1, keep.2.1, keep.2.2.1, keep.2.2.2.1, keep.2.2.2.2⟩
  · intro v e ⟨h1, h2, h3, h4, h5⟩
    cases e <;> simp only [wStep]
    · simp [h1, h2, h3, h4, h5]
    · simp [h1, h2, h3, h4, h5]
    · simp [h4, h5]
    · simp [h1, h2, h3, h4, h5]
    · simp [h1, h2, h3, h4, h5]
    · simp [h1, h2, h3, h4, h5]

/-! What reading the worker's code found and no rule above said outright: a stop that disturbed
running tasks, calls in an unexpected order that left a submitter waiting for ever, and a limit
of zero. -/

/-- A stop always ends: from a worker that is idle or running, after `stop` and the end of each
running task, however each ends, the worker is stopped. Nobody waits on `stop` for ever. -/
theorem worker_stop_always_ends (limit : Nat) (w : Worker) (ends : List Bool)
    (hs : w.status = .idle ∨ w.status = .running) (hn : ends.length = w.active) :
    (wRun limit (wStep limit w .stop) (ends.map WEvent.finish)).status = .stopped := by
  have going : ∀ (ends : List Bool) (v : Worker), v.status = .stopping → 0 < v.active →
      ends.length = v.active → (wRun limit v (ends.map WEvent.finish)).status = .stopped := by
    intro ends
    induction ends with
    | nil => intro v _ ha hl; simp at hl; omega
    | cons b rest ih =>
        intro v hv ha hl
        show (wRun limit (wStep limit v (.finish b)) (rest.map WEvent.finish)).status = .stopped
        simp only [wStep, ha, if_true, wSettle, hv, true_and]
        simp only [List.length_cons] at hl
        by_cases h1 : v.active - 1 = 0
        · rw [if_pos h1]
          have : rest = [] := List.eq_nil_of_length_eq_zero (by omega)
          subst this; rfl
        · rw [if_neg h1]
          exact ih _ rfl (by show 0 < v.active - 1; omega) (by show rest.length = v.active - 1; omega)
  have hstop : wStep limit w .stop = wSettle { w with status := .stopping } := by
    simp only [wStep]; rw [if_pos hs]
  rw [hstop]
  by_cases h0 : w.active = 0
  · have : ends = [] := List.eq_nil_of_length_eq_zero (by omega)
    subst this
    simp [wSettle, h0, wRun]
  · have : wSettle { w with status := .stopping } = { w with status := .stopping } := by
      simp [wSettle, h0]
    rw [this]
    exact going ends _ rfl (by show 0 < w.active; omega) hn

/-- A stop does not disturb what is running: the count of running tasks and what was completed
and failed are as they were, and a task that finishes well while the worker is stopping still
counts as completed. -/
theorem worker_stop_disturbs_nothing_running (limit : Nat) (w : Worker) :
    (wStep limit w .stop).active = w.active
      ∧ (wStep limit w .stop).completed = w.completed
      ∧ (wStep limit w .stop).failed = w.failed
      ∧ (w.status = .stopping → 0 < w.active →
          (wStep limit w (.finish true)).completed = w.completed + 1) := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · simp only [wStep]; split
    · rw [wSettle_active]
    · rfl
  · simp only [wStep, wSettle]; split
    · split <;> rfl
    · rfl
  · simp only [wStep, wSettle]; split
    · split <;> rfl
    · rfl
  · intro _ ha
    simp only [wStep, ha, if_true, wSettle]
    split <;> simp

/-- A killed worker has nothing running and nothing waiting, like a stopped one. -/
theorem worker_killed_means_nothing_left (limit : Nat) (evs : List WEvent) :
    (wRun limit wNew evs).status = .killed →
      (wRun limit wNew evs).active = 0 ∧ (wRun limit wNew evs).queue = [] := by
  refine wRun_keeps limit (fun w => w.status = .killed → w.active = 0 ∧ w.queue = []) ?_ evs wNew
    (by intro h; cases h)
  intro w e hw
  cases e <;> simp only [wStep]
  · split
    · intro h; cases h
    · exact hw
  · split
    · simp only [wSettle]; split
      · intro h; cases h
      · intro h; cases h
    · exact hw
  · intro _; simp
  · split
    · exact hw
    · rename_i h
      intro hs
      exact absurd (Or.inr hs) h
  · split
    · exact hw
    · split
      · rename_i h; intro hs; rw [h.1] at hs; cases hs
      · exact hw
  · split
    · rename_i h
      simp only [wSettle]; split
      · intro hs; cases hs
      · intro hs
        have := (hw hs).1
        omega
    · exact hw

/-- Everyone is answered in the end: once the worker is stopped or killed, every task that was
ever submitted was completed, failed or turned away. None is left waiting, in whatever order
start, stop, kill and submit were called. -/
theorem worker_everyone_is_answered_in_the_end (limit : Nat) (evs : List WEvent)
    (h : (wRun limit wNew evs).status = .stopped ∨ (wRun limit wNew evs).status = .killed) :
    (wRun limit wNew evs).completed + (wRun limit wNew evs).failed + (wRun limit wNew evs).rejected
      = wSubmitted evs := by
  have total := worker_every_task_is_in_one_place limit evs
  have left : (wRun limit wNew evs).active = 0 ∧ (wRun limit wNew evs).queue = [] := by
    rcases h with h | h
    · exact worker_stopped_means_nothing_left limit evs h
    · exact worker_killed_means_nothing_left limit evs h
  simp only [wTotal, left.1, left.2, List.length_nil] at total
  omega

/-- A limit of zero runs nothing, ever: no task begins, none completes, none fails. This is why
the code treats a limit below one as one. -/
theorem worker_a_limit_of_zero_runs_nothing (evs : List WEvent) :
    (wRun 0 wNew evs).active = 0 ∧ (wRun 0 wNew evs).completed = 0 ∧ (wRun 0 wNew evs).failed = 0 := by
  refine wRun_keeps 0 (fun w => w.active = 0 ∧ w.completed = 0 ∧ w.failed = 0) ?_ evs wNew
    ⟨rfl, rfl, rfl⟩
  intro w e ⟨ha, hc, hf⟩
  cases e <;> simp only [wStep]
  · split <;> exact ⟨ha, hc, hf⟩
  · split
    · simp only [wSettle]; split <;> exact ⟨ha, hc, hf⟩
    · exact ⟨ha, hc, hf⟩
  · simp [hc, hf]
  · split <;> exact ⟨ha, hc, hf⟩
  · split
    · exact ⟨ha, hc, hf⟩
    · split
      · rename_i h; exact absurd h.2 (Nat.not_lt_zero _)
      · exact ⟨ha, hc, hf⟩
  · rw [if_neg (by omega)]; exact ⟨ha, hc, hf⟩

/-- One task is tried at least once and at most `retries + 1` times. -/
theorem worker_task_attempts {α ε : Type} (retries : Nat) (outs : Nat → Except ε α) :
    1 ≤ (Uncode.L1.retryRun (retries + 1) (fun _ _ => true) outs).2
      ∧ (Uncode.L1.retryRun (retries + 1) (fun _ _ => true) outs).2 ≤ retries + 1 := by
  have h := Uncode.L1.retry_attempts_bounds (retries + 1) (fun _ _ => true) outs
  exact ⟨h.1, h.2 (by omega)⟩

end worker

/-! ## cache: remember with expiry, and forget the least recently used

A cache holds entries in the order they were last used, the least recently used first. An entry
has a key, a value and maybe a time after which it has expired; time is a number given with every
operation. Setting a key that is there updates it and makes it the most recent; setting a new key
on a full cache forgets the least recently used one. A get of an entry that has expired misses and
forgets it. Written from the spec and the code; where the spec was silent the code was followed:
`has` does not count as a use, `size` counts entries not yet found expired, and `delete` says
whether the key was there, expired or not.
-/

section cache

/-- One entry: key, value, and the last time it is still good (none: never expires). -/
structure CEntry where
  key : Nat
  value : Nat
  exp : Option Nat
  deriving DecidableEq, Repr

/-- Whether an entry is still good at time `now`: it expires once `now` is past its time. -/
def cLive (now : Nat) (e : CEntry) : Bool :=
  match e.exp with
  | none => true
  | some u => decide (now ≤ u)

def cFind (s : List CEntry) (k : Nat) : Option CEntry := s.find? (·.key == k)

def cDrop (s : List CEntry) (k : Nat) : List CEntry := s.filter (·.key != k)

/-- `get`: the value of a good entry, which becomes the most recent; an expired one is forgotten. -/
def cGet (now : Nat) (s : List CEntry) (k : Nat) : List CEntry × Option Nat :=
  match cFind s k with
  | none => (s, none)
  | some e => if cLive now e then (cDrop s k ++ [e], some e.value) else (cDrop s k, none)

/-- `set`: the entry becomes the most recent; a new key on a full cache forgets the least recent. -/
def cSet (cap : Nat) (s : List CEntry) (k v : Nat) (exp : Option Nat) : List CEntry :=
  match cFind s k with
  | some _ => cDrop s k ++ [⟨k, v, exp⟩]
  | none => let s' := s ++ [⟨k, v, exp⟩]; if s'.length > cap then s'.drop 1 else s'

/-- `has`: whether a good entry is there; an expired one is forgotten. Not a use. -/
def cHas (now : Nat) (s : List CEntry) (k : Nat) : List CEntry × Bool :=
  match cFind s k with
  | none => (s, false)
  | some e => if cLive now e then (s, true) else (cDrop s k, false)

/-- `delete`: forgets the key, and says whether it was there. -/
def cDelete (s : List CEntry) (k : Nat) : List CEntry × Bool := (cDrop s k, (cFind s k).isSome)

/-- What can be done to a cache, with the time it is done at. -/
inductive COp where
  | get (now k : Nat)
  | set (k v : Nat) (exp : Option Nat)
  | has (now k : Nat)
  | delete (k : Nat)
  | clear

def cStep (cap : Nat) (s : List CEntry) : COp → List CEntry
  | .get now k => (cGet now s k).1
  | .set k v u => cSet cap s k v u
  | .has now k => (cHas now s k).1
  | .delete k => (cDelete s k).1
  | .clear => []

def cRun (cap : Nat) (s : List CEntry) (ops : List COp) : List CEntry := ops.foldl (cStep cap) s

theorem cDrop_length_le (s : List CEntry) (k : Nat) : (cDrop s k).length ≤ s.length := List.length_filter_le _ _

theorem cFind_some_drop_lt (s : List CEntry) (k : Nat) (e : CEntry) (h : cFind s k = some e) :
    (cDrop s k).length + 1 ≤ s.length := by
  have hm : e ∈ s := List.mem_of_find?_eq_some (by simpa [cFind] using h)
  have hk : (e.key == k) = true := List.find?_some (p := fun x : CEntry => x.key == k) (by simpa [cFind] using h)
  unfold cDrop
  have : (s.filter (·.key != k)).length < s.length := by
    apply List.length_filter_lt_length_iff_exists.mpr
    exact ⟨e, hm, by simp_all⟩
  omega

/-- A cache never holds more than its size, whatever is done to it. -/
theorem cache_never_over_the_limit (cap : Nat) (ops : List COp) (s : List CEntry) (h : s.length ≤ cap) :
    (cRun cap s ops).length ≤ cap := by
  induction ops generalizing s with
  | nil => exact h
  | cons op rest ih =>
    apply ih
    cases op with
    | get now k =>
      show (cGet now s k).1.length ≤ cap
      unfold cGet; split
      · exact h
      · next e he => split
                     · simp; have := cFind_some_drop_lt s k e he; omega
                     · exact Nat.le_trans (cDrop_length_le s k) h
    | set k v u =>
      show (cSet cap s k v u).length ≤ cap
      unfold cSet; split
      · next e he => simp; have := cFind_some_drop_lt s k e he; omega
      · simp only; split
        · simp; omega
        · simp_all
    | has now k =>
      show (cHas now s k).1.length ≤ cap
      unfold cHas; split
      · exact h
      · split
        · exact h
        · exact Nat.le_trans (cDrop_length_le s k) h
    | delete k => exact Nat.le_trans (cDrop_length_le s k) h
    | clear => exact Nat.zero_le _

/-- A value that has expired is never given: a get gives a value only from an entry still good. -/
theorem cache_expired_is_never_given (now : Nat) (s : List CEntry) (k v : Nat) (h : (cGet now s k).2 = some v) :
    ∃ e, cFind s k = some e ∧ cLive now e = true ∧ e.value = v := by
  unfold cGet at h
  split at h
  · simp at h
  · next e he =>
    split at h
    · next hl => exact ⟨e, he, hl, by simpa using h⟩
    · simp at h

theorem cFind_drop_self (s : List CEntry) (k : Nat) : cFind (cDrop s k) k = none := by
  unfold cFind cDrop
  rw [List.find?_eq_none]
  intro x hx
  have := (List.mem_filter.mp hx).2
  simp_all

/-- What was just set is there: a get right after a set, while the entry is good, gives the value set
(for a cache of size at least one). -/
theorem cache_get_after_set (cap now : Nat) (hc : 1 ≤ cap) (s : List CEntry) (k v : Nat) (u : Option Nat)
    (hl : cLive now ⟨k, v, u⟩ = true) : (cGet now (cSet cap s k v u) k).2 = some v := by
  have last : ∀ (t : List CEntry), cFind (t ++ [⟨k, v, u⟩]) k = some ⟨k, v, u⟩ ∨ (∃ e, cFind t k = some e) := by
    intro t
    unfold cFind
    rw [List.find?_append]
    cases h : t.find? (·.key == k) with
    | some e => exact Or.inr ⟨e, rfl⟩
    | none => left; simp
  unfold cSet
  split
  · have hf : cFind (cDrop s k ++ [⟨k, v, u⟩]) k = some ⟨k, v, u⟩ := by
      rcases last (cDrop s k) with h | ⟨e, he⟩
      · exact h
      · rw [cFind_drop_self] at he; cases he
    unfold cGet; rw [hf]; simp [hl]
  · next hn =>
    simp only
    have hf : cFind (s ++ [⟨k, v, u⟩]) k = some ⟨k, v, u⟩ := by
      rcases last s with h | ⟨e, he⟩
      · exact h
      · rw [hn] at he; cases he
    split
    · next hlen =>
      have hne : s ≠ [] := by intro e; simp [e] at hlen; omega
      obtain ⟨x, xs, rfl⟩ := List.exists_cons_of_ne_nil hne
      have hfx : cFind (xs ++ [⟨k, v, u⟩]) k = some ⟨k, v, u⟩ := by
        unfold cFind at hn ⊢
        simp only [List.find?_cons] at hn
        split at hn
        · cases hn
        · rw [List.find?_append]; simp [hn]
      simp only [List.cons_append, List.drop_succ_cons, List.drop_zero]
      unfold cGet; rw [hfx]; simp [hl]
    · unfold cGet; rw [hf]; simp [hl]

/-- After a delete the key misses, whatever it held. -/
theorem cache_deleted_misses (now : Nat) (s : List CEntry) (k : Nat) : (cGet now (cDelete s k).1 k).2 = none := by
  unfold cGet cDelete; rw [cFind_drop_self]

/-- Each key is in the cache at most once. -/
theorem cache_keys_are_unique (cap : Nat) (ops : List COp) (s : List CEntry) (h : (s.map (·.key)).Nodup) :
    ((cRun cap s ops).map (·.key)).Nodup := by
  have dropNodup : ∀ (t : List CEntry) (k : Nat), (t.map (·.key)).Nodup → ((cDrop t k).map (·.key)).Nodup :=
    fun t k ht => by unfold cDrop; exact ((List.filter_sublist (p := fun x => x.key != k) (l := t)).map (·.key)).nodup ht
  have notIn : ∀ (t : List CEntry) (k : Nat), k ∉ (cDrop t k).map (·.key) := by
    intro t k hk
    obtain ⟨x, hx, rfl⟩ := List.mem_map.mp hk
    have := (List.mem_filter.mp hx).2; simp at this
  have addEnd : ∀ (t : List CEntry) (e : CEntry), (t.map (·.key)).Nodup → e.key ∉ t.map (·.key) →
      ((t ++ [e]).map (·.key)).Nodup := by
    intro t e ht hn
    rw [List.map_append, List.nodup_append]
    exact ⟨ht, by simp, by intro a ha b hb; simp at hb; subst hb; intro heq; exact hn (heq ▸ ha)⟩
  induction ops generalizing s with
  | nil => exact h
  | cons op rest ih =>
    apply ih
    cases op with
    | get now k =>
      show ((cGet now s k).1.map (·.key)).Nodup
      unfold cGet; split
      · exact h
      · next e he =>
        have hek : e.key = k := by have := List.find?_some (p := fun x : CEntry => x.key == k) (by simpa [cFind] using he); simpa using this
        split
        · exact addEnd _ _ (dropNodup s k h) (hek ▸ notIn s k)
        · exact dropNodup s k h
    | set k v u =>
      show ((cSet cap s k v u).map (·.key)).Nodup
      unfold cSet; split
      · exact addEnd _ ⟨k, v, u⟩ (dropNodup s k h) (notIn s k)
      · next hn =>
        have hnot : k ∉ s.map (·.key) := by
          intro hk
          obtain ⟨x, hx, hxk⟩ := List.mem_map.mp hk
          unfold cFind at hn
          rw [List.find?_eq_none] at hn
          exact hn x hx (by simp [hxk])
        have full := addEnd s ⟨k, v, u⟩ h hnot
        simp only; split
        · rw [List.map_drop]; exact full.sublist (List.drop_sublist _ _)
        · exact full
    | has now k =>
      show ((cHas now s k).1.map (·.key)).Nodup
      unfold cHas; split
      · exact h
      · split
        · exact h
        · exact dropNodup s k h
    | delete k => exact dropNodup s k h
    | clear => exact List.nodup_nil

end cache

/-! ## store: one state, with undo and redo

A store keeps the states it has been in, oldest first, and where it is in them. Setting a state
forgets whatever could still be redone, adds the new state, and, when the history is longer than
its limit, forgets the oldest. Undo and redo move back and forth. Only the history is modelled;
subscribers, lenses and computed values are outside it.
-/

section store

structure SHist where
  past : List Nat
  idx : Nat

/-- A new store: its first state is the whole history. -/
def sNew (init : Nat) : SHist := ⟨[init], 0⟩

/-- The state the store is in. -/
def sState (h : SHist) : Nat := h.past.getD h.idx 0

def sSet (cap : Nat) (h : SHist) (v : Nat) : SHist :=
  let p := h.past.take (h.idx + 1) ++ [v]
  let p' := if p.length > cap then p.drop (p.length - cap) else p
  ⟨p', p'.length - 1⟩

def sUndo (h : SHist) : SHist := if 0 < h.idx then ⟨h.past, h.idx - 1⟩ else h

def sRedo (h : SHist) : SHist := if h.idx + 1 < h.past.length then ⟨h.past, h.idx + 1⟩ else h

inductive SOp where
  | set (v : Nat)
  | undo
  | redo

def sStep (cap : Nat) (h : SHist) : SOp → SHist
  | .set v => sSet cap h v
  | .undo => sUndo h
  | .redo => sRedo h

def sRun (cap : Nat) (h : SHist) (ops : List SOp) : SHist := ops.foldl (sStep cap) h

/-- What must always hold: the store is somewhere in its history, which is within its limit. -/
def sSound (cap : Nat) (h : SHist) : Prop := h.idx < h.past.length ∧ h.past.length ≤ cap

theorem sSet_length (cap : Nat) (hc : 1 ≤ cap) (h : SHist) (v : Nat) :
    0 < (sSet cap h v).past.length ∧ (sSet cap h v).past.length ≤ cap := by
  unfold sSet
  simp only
  split
  · next hl => simp only [List.length_drop]; omega
  · next hl => constructor
               · simp
               · omega

/-- Whatever is done, the store is somewhere in its history and the history stays within its limit. -/
theorem store_stays_sound (cap : Nat) (hc : 1 ≤ cap) (ops : List SOp) (h : SHist) (hs : sSound cap h) :
    sSound cap (sRun cap h ops) := by
  induction ops generalizing h with
  | nil => exact hs
  | cons op rest ih =>
    apply ih
    cases op with
    | set v =>
      show sSound cap (sSet cap h v)
      have := sSet_length cap hc h v
      exact ⟨by unfold sSet at *; simp only at *; omega, this.2⟩
    | undo =>
      show sSound cap (sUndo h)
      unfold sUndo; split
      · exact ⟨by have := hs.1; simp; omega, hs.2⟩
      · exact hs
    | redo =>
      show sSound cap (sRedo h)
      unfold sRedo; split
      · next hr => exact ⟨by simpa using hr, hs.2⟩
      · exact hs

/-- A new store is sound when its limit is at least one. -/
theorem store_starts_sound (cap init : Nat) (hc : 1 ≤ cap) : sSound cap (sNew init) := ⟨by simp [sNew], by simp [sNew]; omega⟩

/-- After a set the store is in the state set. -/
theorem store_set_is_the_state (cap : Nat) (hc : 1 ≤ cap) (h : SHist) (v : Nat) : sState (sSet cap h v) = v := by
  unfold sState sSet
  simp only
  generalize h.past.take (h.idx + 1) = l
  have last : ∀ m : List Nat, (m ++ [v]).getD ((m ++ [v]).length - 1) 0 = v := by
    intro m; simp [List.getD_eq_getElem?_getD]
  split
  · next hl =>
    simp only [List.length_append, List.length_singleton] at hl ⊢
    rw [List.drop_append_of_le_length (by omega)]
    exact last _
  · exact last l

/-- A set forgets what could be redone: a redo right after it changes nothing. -/
theorem store_set_forgets_the_redo (cap : Nat) (hc : 1 ≤ cap) (h : SHist) (v : Nat) :
    sRedo (sSet cap h v) = sSet cap h v := by
  have hl := (sSet_length cap hc h v).1
  unfold sRedo
  split
  · next hr => unfold sSet at hr ⊢; simp only at hr ⊢; omega
  · rfl

/-- An undo that moves is taken back by a redo: the store is where it was. -/
theorem store_redo_takes_back_undo (h : SHist) (hs : h.idx < h.past.length) (hm : 0 < h.idx) :
    sRedo (sUndo h) = h := by
  unfold sUndo sRedo
  simp only [hm, ↓reduceIte]
  have : h.idx - 1 + 1 < h.past.length := by omega
  simp only [this, ↓reduceIte]
  have : h.idx - 1 + 1 = h.idx := by omega
  rw [this]

/-- A set followed by an undo is back in the state before it, when the history keeps at least two. -/
theorem store_undo_after_set (cap : Nat) (hc : 2 ≤ cap) (h : SHist) (v : Nat) (hs : h.idx < h.past.length) :
    sState (sUndo (sSet cap h v)) = sState h := by
  unfold sSet
  simp only
  have htake : (h.past.take (h.idx + 1)).length = h.idx + 1 := by simp; omega
  split
  · next hl =>
    unfold sUndo sState
    simp only [List.length_drop, List.length_append, htake, List.length_singleton] at hl ⊢
    have hpos : 0 < h.idx + 1 + 1 - (h.idx + 1 + 1 - cap) - 1 := by omega
    simp only [hpos, ↓reduceIte, List.getD_eq_getElem?_getD, List.getElem?_drop]
    have : h.idx + 1 + 1 - cap + (h.idx + 1 + 1 - (h.idx + 1 + 1 - cap) - 1 - 1) = h.idx := by omega
    rw [this, List.getElem?_append_left (by omega)]
    simp
  · unfold sUndo sState
    simp only [List.length_append, htake, List.length_singleton]
    have : 0 < h.idx + 1 + 1 - 1 := by omega
    simp only [this, ↓reduceIte, List.getD_eq_getElem?_getD]
    have : h.idx + 1 + 1 - 1 - 1 = h.idx := by omega
    rw [this, List.getElem?_append_left (by omega)]
    simp

end store

/-! ## middleware: layers around a handler, each before and after the next

A chain is a list of layers, outermost first; the innermost answer is the input itself. Each layer
does one of four things: passes on (changing the input on the way in and the output on the way
out), stops and answers by itself without calling the next, fails before calling the next, or
calls the next and then fails. The model records which layers were entered and which were left
normally, and the answer: a number, or none for an error.
-/

section middleware

inductive MPlan where
  | pass (a b : Nat)
  | stop (v : Nat)
  | failBefore
  | failAfter (a : Nat)

inductive MMark where
  | enter (k : Nat)
  | leave (k : Nat)
  deriving DecidableEq, Repr

/-- Run layers numbered from `k` on input `x`: the answer and what happened, in order. -/
def mwRun : List MPlan → Nat → Nat → Option Nat × List MMark
  | [], _, x => (some x, [])
  | .pass a b :: rest, k, x =>
      let r := mwRun rest (k + 1) (x + a)
      match r.1 with
      | some y => (some (y + b), [.enter k] ++ r.2 ++ [.leave k])
      | none => (none, [.enter k] ++ r.2)
  | .stop v :: _, k, _ => (some v, [.enter k, .leave k])
  | .failBefore :: _, k, _ => (none, [.enter k])
  | .failAfter a :: rest, k, x => (none, [.enter k] ++ (mwRun rest (k + 1) (x + a)).2)

/-- A layer that stops answers by itself: what comes after it is never run and changes nothing. -/
theorem middleware_stop_runs_nothing_after (v k x : Nat) (rest rest' : List MPlan) :
    mwRun (.stop v :: rest) k x = mwRun (.stop v :: rest') k x := rfl

/-- A layer that fails before calling the next: what comes after it is never run. -/
theorem middleware_failure_runs_nothing_after (k x : Nat) (rest rest' : List MPlan) :
    mwRun (.failBefore :: rest) k x = mwRun (.failBefore :: rest') k x := rfl

def mAllPass : List MPlan → Prop
  | [] => True
  | .pass _ _ :: rest => mAllPass rest
  | _ :: _ => False

def mSumA : List MPlan → Nat
  | .pass a _ :: rest => a + mSumA rest
  | _ => 0

def mSumB : List MPlan → Nat
  | .pass _ b :: rest => b + mSumB rest
  | _ => 0

/-- The onion: when every layer passes on, each is entered in order and left in the reverse order,
and the answer is the input with every change on the way in and on the way out. -/
theorem middleware_onion (ps : List MPlan) (hp : mAllPass ps) (k x : Nat) :
    mwRun ps k x = (some (x + mSumA ps + mSumB ps),
                   (List.range ps.length).map (fun i => MMark.enter (k + i)) ++
                   ((List.range ps.length).map (fun i => MMark.leave (k + i))).reverse) := by
  induction ps generalizing k x with
  | nil => simp [mwRun, mSumA, mSumB]
  | cons p rest ih =>
    cases p with
    | pass a b =>
      have ih' := ih hp (k + 1) (x + a)
      simp only [mwRun, ih', mSumA, mSumB, List.length_cons]
      refine Prod.ext ?_ ?_
      · simp only; congr 1; omega
      · simp only [List.range_succ_eq_map, List.map_cons, List.map_map, List.reverse_cons, List.cons_append,
          List.append_assoc]
        have e : ∀ i, k + 1 + i = k + (i + 1) := fun i => by omega
        simp [Function.comp_def, e]
    | stop v => exact absurd hp (by simp [mAllPass])
    | failBefore => exact absurd hp (by simp [mAllPass])
    | failAfter a => exact absurd hp (by simp [mAllPass])

/-- An error inside comes out as an error: a layer that passes on answers none when the next does,
and is not left normally. -/
theorem middleware_error_comes_out (a b k x : Nat) (rest : List MPlan) (h : (mwRun rest (k + 1) (x + a)).1 = none) :
    (mwRun (.pass a b :: rest) k x).1 = none ∧ MMark.leave k ∉ (mwRun (.pass a b :: rest) k x).2 := by
  simp only [mwRun, h]
  refine ⟨trivial, ?_⟩
  simp only [List.mem_append, List.mem_singleton, reduceCtorEq, false_or]
  intro hm
  -- the marks of the layers inside are numbered from k + 1
  have inside : ∀ (ps : List MPlan) (j y : Nat), ∀ m ∈ (mwRun ps j y).2, ∀ i, (m = .enter i ∨ m = .leave i) → j ≤ i := by
    intro ps
    induction ps with
    | nil => intro j y m hm; simp [mwRun] at hm
    | cons q qs ihq =>
      intro j y m hm i hi
      cases q with
      | pass a' b' =>
        simp only [mwRun] at hm
        split at hm
        · simp only [List.mem_append, List.mem_singleton] at hm
          rcases hm with (rfl | hm) | rfl
          · rcases hi with h | h <;> cases h; omega
          · have := ihq (j + 1) (y + a') m hm i hi; omega
          · rcases hi with h | h <;> cases h; omega
        · simp only [List.mem_append, List.mem_singleton] at hm
          rcases hm with rfl | hm
          · rcases hi with h | h <;> cases h; omega
          · have := ihq (j + 1) (y + a') m hm i hi; omega
      | stop v => simp only [mwRun, List.mem_cons, List.not_mem_nil, or_false] at hm
                  rcases hm with rfl | rfl <;> rcases hi with h | h <;> cases h <;> omega
      | failBefore => simp only [mwRun, List.mem_cons, List.not_mem_nil, or_false] at hm
                      subst hm; rcases hi with h | h <;> cases h; omega
      | failAfter a' =>
        simp only [mwRun, List.mem_append, List.mem_singleton] at hm
        rcases hm with rfl | hm
        · rcases hi with h | h <;> cases h; omega
        · have := ihq (j + 1) (y + a') m hm i hi; omega
  have := inside rest (k + 1) (x + a) _ hm k (Or.inr rfl)
  omega

end middleware

/-! ## pipeline: stages in order, retries, validation, rollback of what was done

A pipeline is a list of stages numbered from 0, each given the previous stage's output. A stage
adds `add` to its input; its function fails `fails` times before it succeeds, and it may be tried
`retry` times more after the first; its validation passes or not; it has a rollback or not. The
model records, in order, when a stage started, each try of its function, when it completed and when
its rollback ran, and the result: the output, or the failing stage with the input it was given.
-/

section pipeline

structure PStage where
  fails : Nat
  add : Nat
  retry : Nat
  valid : Bool
  rb : Bool

inductive PMark where
  | start (i : Nat)
  | try_ (i : Nat)
  | done (i : Nat)
  | undo (i : Nat)
  deriving DecidableEq, Repr

inductive PResult where
  | ok (v : Nat)
  | err (stage input : Nat)
  deriving DecidableEq, Repr

/-- Roll back the completed stages, newest first, those that have a rollback. -/
def pUndo : List (Nat × Bool) → List PMark
  | [] => []
  | (i, true) :: rest => .undo i :: pUndo rest
  | (_, false) :: rest => pUndo rest

/-- Run stages numbered from `i` on input `x`; `done` holds the completed stages, newest first. -/
def pRun : List PStage → Nat → Nat → List (Nat × Bool) → PResult × List PMark
  | [], _, x, _ => (.ok x, [])
  | s :: rest, i, x, done =>
    if s.valid = false then (.err i x, .start i :: pUndo done)
    else if s.fails ≤ s.retry then
      let r := pRun rest (i + 1) (x + s.add) ((i, s.rb) :: done)
      (r.1, .start i :: List.replicate (s.fails + 1) (.try_ i) ++ .done i :: r.2)
    else (.err i x, .start i :: List.replicate (s.retry + 1) (.try_ i) ++ pUndo done)

/-- A stage whose validation fails is never tried: the pipeline stops there, names the stage and
the input it was given, and rolls back what was done. -/
theorem pipeline_invalid_never_runs (s : PStage) (h : s.valid = false) (rest : List PStage) (i x : Nat) (done) :
    pRun (s :: rest) i x done = (.err i x, .start i :: pUndo done) := by
  simp [pRun, h]

/-- A stage that fails more times than it may be retried is tried exactly `retry + 1` times, and
the pipeline stops there with that stage and its input. -/
theorem pipeline_retry_bounded (s : PStage) (hv : s.valid = true) (hf : s.retry < s.fails) (rest : List PStage) (i x : Nat) (done) :
    pRun (s :: rest) i x done = (.err i x, .start i :: List.replicate (s.retry + 1) (.try_ i) ++ pUndo done) := by
  have : ¬ s.fails ≤ s.retry := by omega
  simp [pRun, hv, this]

def pGood : List PStage → Prop
  | [] => True
  | s :: ps => s.valid = true ∧ s.fails ≤ s.retry ∧ pGood ps

def pSum : List PStage → Nat
  | [] => 0
  | s :: ps => s.add + pSum ps

def pMarks : List PStage → Nat → List PMark
  | [], _ => []
  | s :: ps, i => .start i :: List.replicate (s.fails + 1) (.try_ i) ++ .done i :: pMarks ps (i + 1)

def pStack : List PStage → Nat → List (Nat × Bool) → List (Nat × Bool)
  | [], _, d => d
  | s :: ps, i, d => pStack ps (i + 1) ((i, s.rb) :: d)

/-- When every stage passes, each runs once in order on the previous output, and nothing is
rolled back. -/
theorem pipeline_all_pass (ps : List PStage) (hp : pGood ps) (i x : Nat) (done) :
    pRun ps i x done = (.ok (x + pSum ps), pMarks ps i) := by
  induction ps generalizing i x done with
  | nil => simp [pRun, pSum, pMarks]
  | cons s ps ih =>
    obtain ⟨hv, hf, hr⟩ := hp
    simp only [pRun, hv, hf, ih hr, pSum, pMarks]
    simp; omega

def pTail (f : PStage) (j : Nat) : List PMark :=
  .start j :: (if f.valid then List.replicate (f.retry + 1) (.try_ j) else [])

/-- A failure after some stages passed: the result names the failing stage and the input it was
given, nothing after it starts, and the completed stages are rolled back (in reverse order, by
`pipeline_rollback_reverse`). -/
theorem pipeline_failure (ps : List PStage) (hp : pGood ps) (f : PStage)
    (hf : f.valid = false ∨ f.retry < f.fails) (rest : List PStage) (i x : Nat) (done) :
    pRun (ps ++ f :: rest) i x done =
      (.err (i + ps.length) (x + pSum ps),
       pMarks ps i ++ pTail f (i + ps.length) ++ pUndo (pStack ps i done)) := by
  induction ps generalizing i x done with
  | nil =>
    rcases hf with hv | hr
    · simp [pRun, hv, pMarks, pStack, pSum, pTail]
    · by_cases hv : f.valid = false
      · simp [pRun, hv, pMarks, pStack, pSum, pTail]
      · have hv' : f.valid = true := by simpa using hv
        have : ¬ f.fails ≤ f.retry := by omega
        simp [pRun, hv', this, pMarks, pStack, pSum, pTail]
  | cons s ps ih =>
    obtain ⟨hv, hs, hr⟩ := hp
    have e1 : i + 1 + ps.length = i + (s :: ps).length := by simp; omega
    have e2 : x + s.add + pSum ps = x + pSum (s :: ps) := by simp [pSum]; omega
    simp only [List.cons_append, pRun, hv, hs, ih hr (i + 1) (x + s.add) ((i, s.rb) :: done),
      pMarks, pStack, e1, e2]
    simp

def pUndoFwd : List PStage → Nat → List PMark
  | [], _ => []
  | s :: ps, i => (if s.rb then [PMark.undo i] else []) ++ pUndoFwd ps (i + 1)

/-- Rollback runs in the reverse order of completion, only for completed stages that have one. -/
theorem pipeline_rollback_reverse (ps : List PStage) (i : Nat) (done) :
    pUndo (pStack ps i done) = (pUndoFwd ps i).reverse ++ pUndo done := by
  induction ps generalizing i done with
  | nil => simp [pStack, pUndoFwd]
  | cons s ps ih =>
    simp only [pStack, ih, pUndoFwd, List.reverse_append, List.append_assoc]
    cases h : s.rb <;> simp [pUndo]

end pipeline

/-! ## router: the first route that fits the input, a fallback, routers mounted in routers

A path is the list of its segments after the first `/`: `/users/42` is `["users", "42"]`, `/` is
`[""]`. A path pattern is a list of segments, each a literal or a named parameter with a check; a
parameter fits one segment that is not empty and passes its check. A route is a path pattern with a
handler (a number here), or a router mounted at a prefix: an input under the prefix is given to it
with the prefix taken off (the prefix itself as `/`). The model gives the handler and the
parameters, or none.
-/

section router

inductive RSeg where
  | lit (s : String)
  | par (name : String) (ok : String → Bool)

abbrev RParams := List (String × String)

inductive RRoute where
  | path (segs : List RSeg) (h : Nat)
  | mount (pre : List String) (sub : List String → Option (Nat × RParams))

/-- Does a pattern fit a path, and with which parameters. -/
def rSegs : List RSeg → List String → Option RParams
  | [], [] => some []
  | .lit s :: ps, x :: xs => if s = x then rSegs ps xs else none
  | .par n ok :: ps, x :: xs => if x ≠ "" ∧ ok x = true then (rSegs ps xs).map ((n, x) :: ·) else none
  | _, _ => none

/-- What a mounted router is given: the rest of the path, `/` when nothing is left. -/
def rRest (x : List String) : List String := if x = [] then [""] else x

def rMatch : List RRoute → Option Nat → List String → Option (Nat × RParams)
  | [], fb, _ => fb.map (·, [])
  | .path segs h :: rs, fb, x =>
    match rSegs segs x with
    | some ps => some (h, ps)
    | none => rMatch rs fb x
  | .mount pre sub :: rs, fb, x =>
    if pre <+: x then
      match sub (rRest (x.drop pre.length)) with
      | some m => some m
      | none => rMatch rs fb x
    else rMatch rs fb x

/-- The first route that fits wins, whatever comes after it. -/
theorem router_first_match_wins (segs : List RSeg) (h : Nat) (rs : List RRoute) (fb : Option Nat)
    (x : List String) (ps : RParams) (hm : rSegs segs x = some ps) :
    rMatch (.path segs h :: rs) fb x = some (h, ps) := by
  simp [rMatch, hm]

/-- A route that does not fit is passed over: the answer is that of the routes after it. -/
theorem router_skips_what_does_not_fit (segs : List RSeg) (h : Nat) (rs : List RRoute) (fb : Option Nat)
    (x : List String) (hm : rSegs segs x = none) :
    rMatch (.path segs h :: rs) fb x = rMatch rs fb x := by
  simp [rMatch, hm]

/-- No route fits the input: every path route misses, every mounted router whose prefix fits
answers none. -/
def rMisses : List RRoute → List String → Prop
  | [], _ => True
  | .path segs _ :: rs, x => rSegs segs x = none ∧ rMisses rs x
  | .mount pre sub :: rs, x => (pre <+: x → sub (rRest (x.drop pre.length)) = none) ∧ rMisses rs x

/-- When no route fits, the fallback answers, with no parameters; with no fallback, nothing does
(the router gives an error). -/
theorem router_fallback (rs : List RRoute) (fb : Option Nat) (x : List String) (hm : rMisses rs x) :
    rMatch rs fb x = fb.map (·, []) := by
  induction rs with
  | nil => simp [rMatch]
  | cons r rs ih =>
    cases r with
    | path segs h => obtain ⟨h1, h2⟩ := hm; simp [rMatch, h1, ih h2]
    | mount pre sub =>
      obtain ⟨h1, h2⟩ := hm
      by_cases hp : pre <+: x
      · simp [rMatch, hp, h1 hp, ih h2]
      · simp [rMatch, hp, ih h2]

/-- A pattern of literals only fits exactly its own path, with no parameters. -/
theorem router_exact (p x : List String) : rSegs (p.map .lit) x = some [] ↔ x = p := by
  induction p generalizing x with
  | nil => cases x <;> simp [rSegs]
  | cons s p ih =>
    cases x with
    | nil => simp [rSegs]
    | cons y ys =>
      simp only [List.map_cons, rSegs]
      by_cases e : s = y
      · subst e; simp [ih]
      · simp [e, Ne.symm e]

def rPars : List RSeg → List (String × (String → Bool))
  | [] => []
  | .lit _ :: ps => rPars ps
  | .par n ok :: ps => (n, ok) :: rPars ps

/-- Each parameter, in order, is named as in the pattern, and its value is a segment of `x` that is
not empty and passed that parameter's check. -/
def rChecked (x : List String) : List (String × (String → Bool)) → RParams → Prop
  | [], [] => True
  | d :: ds, q :: qs => d.1 = q.1 ∧ d.2 q.2 = true ∧ q.2 ≠ "" ∧ q.2 ∈ x ∧ rChecked x ds qs
  | _, _ => False

theorem rChecked_wider (x : List String) (y : String) : ∀ ds qs, rChecked x ds qs → rChecked (y :: x) ds qs
  | [], [], _ => trivial
  | _ :: ds, _ :: qs, ⟨a, b, c, d, e⟩ => ⟨a, b, c, List.mem_cons_of_mem _ d, rChecked_wider x y ds qs e⟩
  | [], _ :: _, h => h.elim
  | _ :: _, [], h => h.elim

/-- The parameters are the pattern's, in order: each is named as in the pattern, and its value is a
segment of the input that is not empty and passed that parameter's check. -/
theorem router_params_checked (segs : List RSeg) (x : List String) (ps : RParams) (hm : rSegs segs x = some ps) :
    rChecked x (rPars segs) ps := by
  induction segs generalizing x ps with
  | nil => cases x <;> simp [rSegs] at hm; subst hm; simp [rPars, rChecked]
  | cons s segs ih =>
    cases x with
    | nil => cases s <;> simp [rSegs] at hm
    | cons y ys =>
      cases s with
      | lit l =>
        simp only [rSegs] at hm
        split at hm
        · simp only [rPars]; exact rChecked_wider ys y _ _ (ih ys ps hm)
        · simp at hm
      | par n ok =>
        simp only [rSegs] at hm
        split at hm
        · rename_i hc
          cases hr : rSegs segs ys with
          | none => simp [hr] at hm
          | some qs =>
            simp [hr] at hm
            subst hm
            exact ⟨rfl, hc.2, hc.1, List.mem_cons_self, rChecked_wider ys y _ _ (ih ys qs hr)⟩
        · simp at hm

/-- A mounted router answers for every input under its prefix, given the rest of the path; what it
answers is the answer. -/
theorem router_mount (pre x : List String) (sub : List String → Option (Nat × RParams)) (rs : List RRoute)
    (fb : Option Nat) (m : Nat × RParams) (hm : sub (rRest x) = some m) :
    rMatch (.mount pre sub :: rs) fb (pre ++ x) = some m := by
  simp [rMatch, hm]

/-- An input outside the prefix never reaches the mounted router. -/
theorem router_mount_outside (pre x : List String) (sub : List String → Option (Nat × RParams)) (rs : List RRoute)
    (fb : Option Nat) (hp : ¬ pre <+: x) :
    rMatch (.mount pre sub :: rs) fb x = rMatch rs fb x := by
  simp [rMatch, hp]

theorem rMatch_fallback_some (rs : List RRoute) (h : Nat) (x : List String) : (rMatch rs (some h) x).isSome := by
  induction rs with
  | nil => simp [rMatch]
  | cons r rs ih =>
    cases r with
    | path segs h' => simp only [rMatch]; split <;> simp_all
    | mount pre sub =>
      simp only [rMatch]
      split
      · split <;> simp_all
      · exact ih

/-- A mounted router with a fallback keeps everything under its prefix: the routes after it never
see those inputs. -/
theorem router_mounted_fallback_keeps_its_prefix (pre x : List String) (sr : List RRoute) (h : Nat)
    (rs rs' : List RRoute) (fb fb' : Option Nat) :
    rMatch (.mount pre (rMatch sr (some h)) :: rs) fb (pre ++ x) =
    rMatch (.mount pre (rMatch sr (some h)) :: rs') fb' (pre ++ x) := by
  obtain ⟨m, hm⟩ := Option.isSome_iff_exists.mp (rMatch_fallback_some sr h (rRest x))
  rw [router_mount _ _ _ _ _ _ hm, router_mount _ _ _ _ _ _ hm]

end router

/-! ## monitor: readings, thresholds, alerts with a cooldown, recovery, status, a window

Each reading is taken at a time `t` and is a value or a failure. Each threshold has a check (true
when breached) and is critical or not. A threshold alerts when a reading breaches it and it was not
already breached, unless it alerted less than the cooldown ago; it recovers when a reading no
longer breaches it after it was breached. A failed reading emits an error, changes no threshold,
and makes the status critical until the next good reading. The history keeps the last `w` readings,
failures included.
-/

section monitor

structure MTh where
  check : Nat → Bool
  crit : Bool

inductive MObs where
  | ok (t v : Nat)
  | fail (t : Nat)
  deriving DecidableEq, Repr

inductive MEv where
  | reading (t : Nat)
  | alert (i t : Nat)
  | recovery (i : Nat)
  | error (t : Nat)
  deriving DecidableEq, Repr

/-- One threshold's state: breached now or not, and when it last alerted. -/
structure MTS where
  active : Bool
  last : Option Nat

/-- One threshold on one reading: its new state, whether it alerted, whether it recovered. -/
def mTh1 (cd t : Nat) (b : Bool) (s : MTS) : MTS × Bool × Bool :=
  if b then
    if s.active then (s, false, false)
    else match s.last with
      | some l => if cd ≤ t - l then (⟨true, some t⟩, true, false) else (⟨true, some l⟩, false, false)
      | none => (⟨true, some t⟩, true, false)
  else if s.active then (⟨false, s.last⟩, false, true) else (s, false, false)

/-- A threshold alerts only on a new breach: the reading breaches it and it was not breached. -/
theorem monitor_alert_needs_a_new_breach (cd t : Nat) (b : Bool) (s s' : MTS) (r : Bool)
    (h : mTh1 cd t b s = (s', true, r)) : b = true ∧ s.active = false ∧ s'.active = true := by
  rcases s with ⟨act, last⟩
  unfold mTh1 at h
  cases b <;> cases act <;> simp at h
  · cases last with
    | none => simp at h; obtain ⟨rfl, -⟩ := h; simp
    | some l => simp at h; split at h <;> simp_all; obtain ⟨rfl, -⟩ := h; simp

/-- A threshold recovers only when a reading no longer breaches it after it was breached. -/
theorem monitor_recovery_needs_a_breach (cd t : Nat) (b : Bool) (s s' : MTS) (a : Bool)
    (h : mTh1 cd t b s = (s', a, true)) : b = false ∧ s.active = true ∧ s'.active = false := by
  rcases s with ⟨act, last⟩
  unfold mTh1 at h
  cases b <;> cases act <;> simp at h
  · obtain ⟨rfl, -⟩ := h; simp
  · cases last with
    | none => simp at h
    | some l => simp at h; split at h <;> simp_all

/-- One threshold over readings `(time, breached)`: the times it alerted. -/
def mOne (cd : Nat) : MTS → List (Nat × Bool) → List Nat
  | _, [] => []
  | s, (t, b) :: rest =>
    let r := mTh1 cd t b s
    (if r.2.1 then [t] else []) ++ mOne cd r.1 rest

/-- Alert times, each at least the cooldown after the one before (and after `prev`). -/
def mSpaced (cd : Nat) : Option Nat → List Nat → Prop
  | _, [] => True
  | prev, t :: ts => (∀ l, prev = some l → cd ≤ t - l) ∧ mSpaced cd (some t) ts

theorem mTh1_last (cd t : Nat) (b : Bool) (s : MTS) :
    ((mTh1 cd t b s).2.1 = true → (∀ l, s.last = some l → cd ≤ t - l) ∧ (mTh1 cd t b s).1.last = some t) ∧
    ((mTh1 cd t b s).2.1 = false → (mTh1 cd t b s).1.last = s.last) := by
  unfold mTh1
  cases b <;> cases s.active <;> simp
  cases hl : s.last with
  | none => simp
  | some l => by_cases hc : cd ≤ t - l <;> simp [hc]

/-- The cooldown: two alerts of the same threshold are never closer than the cooldown, even when
it recovers and breaches again in between. -/
theorem monitor_cooldown (cd : Nat) (s : MTS) (xs : List (Nat × Bool)) : mSpaced cd s.last (mOne cd s xs) := by
  induction xs generalizing s with
  | nil => simp [mOne, mSpaced]
  | cons x xs ih =>
    obtain ⟨t, b⟩ := x
    have hl := mTh1_last cd t b s
    simp only [mOne]
    cases ha : (mTh1 cd t b s).2.1
    · simp only [Bool.false_eq_true, if_false, List.nil_append]
      have := ih (mTh1 cd t b s).1
      rwa [hl.2 ha] at this
    · simp only [if_true, List.singleton_append, mSpaced]
      refine ⟨(hl.1 ha).1, ?_⟩
      have := ih (mTh1 cd t b s).1
      rwa [(hl.1 ha).2] at this

/-- Every threshold on one reading, numbered from `i`: new states and events, in threshold order. -/
def mEval (cd t v : Nat) : Nat → List MTh → List MTS → List MTS × List MEv
  | i, th :: ths, s :: ss =>
    let r := mTh1 cd t (th.check v) s
    let rest := mEval cd t v (i + 1) ths ss
    (r.1 :: rest.1, (if r.2.1 then [MEv.alert i t] else []) ++ (if r.2.2 then [MEv.recovery i] else []) ++ rest.2)
  | _, _, ss => (ss, [])

structure MSt where
  ts : List MTS
  failed : Bool
  hist : List MObs

/-- The last `w` of a list. -/
def keepLast (w : Nat) (xs : List MObs) : List MObs := (xs.reverse.take w).reverse

def mStep (ths : List MTh) (cd w : Nat) (st : MSt) : MObs → MSt × List MEv
  | .ok t v =>
    let r := mEval cd t v 0 ths st.ts
    (⟨r.1, false, keepLast w (st.hist ++ [.ok t v])⟩, .reading t :: r.2)
  | .fail t => (⟨st.ts, true, keepLast w (st.hist ++ [.fail t])⟩, [.error t])

def mnRun (ths : List MTh) (cd w : Nat) : MSt → List MObs → MSt × List MEv
  | st, [] => (st, [])
  | st, o :: os =>
    let r := mStep ths cd w st o
    let rest := mnRun ths cd w r.1 os
    (rest.1, r.2 ++ rest.2)

inductive MStatus where
  | healthy | degraded | critical
  deriving DecidableEq, Repr

def mAny : List MTh → List MTS → (MTh → Bool) → Bool
  | th :: ths, s :: ss, p => (s.active && p th) || mAny ths ss p
  | _, _, _ => false

/-- The status: critical after a failed reading or with a critical threshold breached, degraded
with any other breached, healthy otherwise. -/
def mStatus (ths : List MTh) (st : MSt) : MStatus :=
  if st.failed || mAny ths st.ts (·.crit) then .critical
  else if mAny ths st.ts (fun _ => true) then .degraded else .healthy

/-- A failed reading: an error, no threshold changes, and the status is critical. -/
theorem monitor_failure (ths : List MTh) (cd w t : Nat) (st : MSt) :
    (mStep ths cd w st (.fail t)).2 = [.error t] ∧ (mStep ths cd w st (.fail t)).1.ts = st.ts ∧
    mStatus ths (mStep ths cd w st (.fail t)).1 = .critical := by
  simp [mStep, mStatus]

theorem take_append_take {α} (b : List α) : ∀ (a : List α) (n m : Nat), n ≤ a.length + m →
    (a ++ b.take m).take n = (a ++ b).take n
  | [], n, m, h => by
    simp only [List.nil_append, List.take_take]
    rw [Nat.min_eq_left (by simpa using h)]
  | x :: a, 0, m, _ => by simp
  | x :: a, k + 1, m, h => by
    simp only [List.cons_append, List.take_succ_cons]
    rw [take_append_take b a k m (by simp at h; omega)]

theorem keepLast_append (w : Nat) (xs ys : List MObs) : keepLast w (keepLast w xs ++ ys) = keepLast w (xs ++ ys) := by
  simp only [keepLast, List.reverse_append, List.reverse_reverse]
  rw [take_append_take _ _ w w (by omega)]

/-- The history is the last `w` readings, failures included, in order. -/
theorem monitor_history_window (ths : List MTh) (cd w : Nat) (st : MSt) (hw : st.hist = keepLast w st.hist)
    (os : List MObs) : (mnRun ths cd w st os).1.hist = keepLast w (st.hist ++ os) := by
  induction os generalizing st with
  | nil => simpa [mnRun] using hw
  | cons o os ih =>
    have step : (mStep ths cd w st o).1.hist = keepLast w (st.hist ++ [o]) := by cases o <;> rfl
    have hw' : (mStep ths cd w st o).1.hist = keepLast w (mStep ths cd w st o).1.hist := by
      have e := keepLast_append w (st.hist ++ [o]) []
      simp only [List.append_nil] at e
      rw [step, e]
    simp only [mnRun]
    rw [ih _ hw', step, keepLast_append]
    simp

/-- The history is never longer than the window. -/
theorem monitor_history_bounded (w : Nat) (xs : List MObs) : (keepLast w xs).length ≤ w := by
  simp [keepLast]; omega

end monitor

/-! ## api-client: retries, the circuit breaker, joining a URL

A call is tried up to `retries + 1` times; each try gets an answer from the service: a success, a
client error (4xx), or a transient failure (5xx, network, timeout). A success or a client error
ends the call at once; a transient failure is tried again while tries are left. The circuit
breaker (on when its threshold `k` is above 0) counts transient failures in a row across calls and
tries, a success or a client error setting the count back to 0; with `k` of them in a row it is
open, and a try is refused without reaching the service. The answers come from a list, in order.
-/

section apiclient

inductive AOut where
  | ok | c4 | s5 | net | tmo
  deriving DecidableEq, Repr

def AOut.transient : AOut → Bool
  | .s5 | .net | .tmo => true
  | _ => false

inductive AResult where
  | ok
  | client
  | failed (last : AOut)
  | refused
  deriving DecidableEq, Repr

/-- One call: tries left after this one `left`, failures in a row `f`. The result, the failures in
a row after it, the answers not used, and the tries that reached the service. -/
def aCall (k : Nat) : Nat → Nat → List AOut → AResult × Nat × List AOut × Nat
  | left, f, outs =>
    if 0 < k ∧ k ≤ f then (.refused, f, outs, 0)
    else match outs with
      | [] => (.ok, 0, [], 1)
      | .ok :: os => (.ok, 0, os, 1)
      | .c4 :: os => (.client, 0, os, 1)
      | o :: os =>
        match left with
        | 0 => (.failed o, f + 1, os, 1)
        | l + 1 =>
          let r := aCall k l (f + 1) os
          (r.1, r.2.1, r.2.2.1, r.2.2.2 + 1)

/-- A client error is not tried again: one try, and the breaker's count goes back to 0. -/
theorem api_no_retry_on_client_error (k left f : Nat) (os : List AOut) (h : ¬ (0 < k ∧ k ≤ f)) :
    aCall k left f (.c4 :: os) = (.client, 0, os, 1) := by
  unfold aCall; simp [h]

/-- A call never reaches the service more than `retries + 1` times. -/
theorem api_tries_bounded (k : Nat) : ∀ (left f : Nat) (outs : List AOut), (aCall k left f outs).2.2.2 ≤ left + 1
  | left, f, outs => by
    unfold aCall
    split
    · simp
    · split
      · simp
      · simp
      · simp
      · rename_i o os _ _
        split
        · simp
        · rename_i l
          have := api_tries_bounded k l (f + 1) os
          simp only; omega

/-- With the breaker open, a call is refused at once: no try reaches the service, nothing changes. -/
theorem api_open_refuses (k left f : Nat) (outs : List AOut) (hk : 0 < k) (hf : k ≤ f) :
    aCall k left f outs = (.refused, f, outs, 0) := by
  unfold aCall; simp [hk, hf]

def aTransients : List AOut → Prop
  | [] => True
  | o :: os => o.transient = true ∧ aTransients os

/-- Transient failures are tried again: after `n` of them, with tries enough and the breaker not
reaching its threshold, a success is the result, after `n + 1` tries, and the count is back to 0. -/
theorem api_retry_until_success (k : Nat) : ∀ (bad : List AOut) (left f : Nat) (rest : List AOut),
    aTransients bad → bad.length ≤ left → (k = 0 ∨ f + bad.length < k) →
    aCall k left f (bad ++ .ok :: rest) = (.ok, 0, rest, bad.length + 1)
  | [], left, f, rest, _, _, hk => by
    unfold aCall
    have : ¬ (0 < k ∧ k ≤ f) := by omega
    simp [this]
  | o :: bad, left, f, rest, ⟨ho, hb⟩, hl, hk => by
    obtain ⟨l, rfl⟩ : ∃ l, left = l + 1 := ⟨left - 1, by simp at hl; omega⟩
    have hk' : k = 0 ∨ f + 1 + bad.length < k := by simp at hk; omega
    have ih := api_retry_until_success k bad l (f + 1) rest hb (by simp at hl; omega) hk'
    have : ¬ (0 < k ∧ k ≤ f) := by simp at hk; omega
    unfold aCall
    cases o <;> simp [AOut.transient] at ho <;> simp [this, ih]

/-- When every try fails, the call gives the last failure, and the breaker counted each try. -/
theorem api_failure_counts_every_try (k : Nat) : ∀ (left f : Nat) (outs : List AOut),
    (aCall k left f outs).1 = .failed (.s5) ∨ (aCall k left f outs).1 = .failed .net ∨
      (aCall k left f outs).1 = .failed .tmo → (aCall k left f outs).2.1 = f + (aCall k left f outs).2.2.2
  | left, f, outs => by
    unfold aCall
    split
    · simp
    · split
      · simp
      · simp
      · simp
      · rename_i o os _ _
        split
        · simp
        · rename_i l
          intro h
          have := api_failure_counts_every_try k l (f + 1) os h
          simp only at this ⊢; omega

/-- Joining a base URL and a path: the base's trailing `/` and the path's leading `/` are dropped
and one `/` put between them. -/
def aJoin (base path : List Char) : List Char :=
  (base.reverse.dropWhile (· = '/')).reverse ++ '/' :: path.dropWhile (· = '/')

/-- However many slashes either side has, the result is the same: exactly one at the seam. -/
theorem api_join_one_slash (base path : List Char) (i j : Nat) :
    aJoin (base ++ List.replicate i '/') (List.replicate j '/' ++ path) = aJoin base path := by
  unfold aJoin
  congr 1
  · rw [List.reverse_append, List.reverse_replicate]
    congr 1
    induction i with
    | zero => rfl
    | succ n ih => simp [List.replicate_succ, ih]
  · congr 1
    induction j with
    | zero => rfl
    | succ n ih => simp [List.replicate_succ, ih]

/-- The path is kept as it is after its leading slashes. -/
theorem api_join_keeps_the_path (base path : List Char) (h : path.head? ≠ some '/') :
    aJoin base path = (base.reverse.dropWhile (· = '/')).reverse ++ '/' :: path := by
  unfold aJoin
  cases path with
  | nil => rfl
  | cons c cs => simp at h; simp [h]

end apiclient

end Uncode.L3
