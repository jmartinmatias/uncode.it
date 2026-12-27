import Verify.Judge

/-!
# What is proved of `judge`

`judge` is the function `Main.lean` runs. When it accepts a log, by any rules file and in any number
of files, then:

- `judge_ok_the_files_hold`: every stamp of every file is the one worked out from its record and the
  stamp before it, every entry is a record, and in no file does time go back.
- `judge_ok_nothing_ran_unearned`: each record that says a request was started, done or failed comes
  after the record that asked for it, was written under the name of the one who asked, and between the
  two stands everything the rule asks for.
- `judge_ok_starts_once`: no request is recorded as started twice.

Nothing is assumed of SHA-256 or of Ed25519: "the stamp" is what `sealOf` gives and "signed" is what
`signed` says, and that those are the real ones is tested (`Verify/Read.lean`), not proved.
-/

namespace Uncode.Verify
open Uncode.L1 (Link chainValid)
open Uncode.L2 (Good)
open Uncode.L3

variable {law : Law}

/-- The record says `e` about the request `id`, which was asked under `rule`, and is signed as that rule asks. -/
def Says (law : Law) (c : Clause) (rule id : String) (e : Ev String) (l : Link String Json) : Prop :=
  ∃ r, reading law l.entry = .ok (.on r id e) ∧ vouched c r id e = true ∧ fits rule r e = true

/-- The records `log` hold the record that asked for `id`, signed and stamped as its rule asks, and after it
everything that rule asks for: enough approvals, by different people under different keys, none of them the asker or
under the asker's key, each one permitted; and a passing check by someone else who may check. Each signed as the rule asks. -/
def Earned (law : Law) (log : List (Link String Json)) (id who : String) : Prop :=
  ∃ before l after r c, log = before ++ l :: after ∧ l.sealed = id ∧ reading law l.entry = .ok (.ask r c) ∧ r.who = who ∧
    c.sound = true ∧ askVouched c l.prev r = true ∧ stampFits c r = true ∧
    (c.approval = true → ∃ people : List String, people.Nodup ∧ (people.map (c.keyOf who)).Nodup ∧ c.needs ≤ people.length ∧
      ∀ a ∈ people, a ≠ who ∧ c.keyOf who a ≠ c.keyOf who who ∧ c.rule.may a = true ∧ ∃ l' ∈ after, Says law c r.rule id (.approve a) l') ∧
    (c.check = true → ∃ a, a ≠ who ∧ c.keyOf who a ≠ c.keyOf who who ∧ c.rule.mayCheck a = true ∧ ∃ l' ∈ after, Says law c r.rule id (.check a true) l')

/-! ## Where a request stands is what the proved gate makes of its events -/

def events (law : Law) (id : String) : List (Link String Json) → List (Ev String)
  | [] => []
  | l :: ls => match reading law l.entry with
    | .ok (.on _ j e) => if j = id then e :: events law id ls else events law id ls
    | _ => events law id ls

def Stands (law : Law) (log : List (Link String Json)) (id : String) (row : Row) : Prop :=
  ∃ before l after, log = before ++ l :: after ∧ l.sealed = id ∧ reading law l.entry = .ok (.ask row.asked row.clause) ∧
    row.clause.sound = true ∧ askVouched row.clause l.prev row.asked = true ∧ stampFits row.clause row.asked = true ∧
    runKeyed (row.clause.keyOf row.asked.who) (row.clause.rule.opens row.asked.who) (events law id after) = some row.req ∧
    ∀ e ∈ events law id after, ∃ l' ∈ after, Says law row.clause row.asked.rule id e l'

def AllStand (law : Law) (log : List (Link String Json)) (rows : Rows) : Prop :=
  ∀ id row, rows[id]? = some row → Stands law log id row

theorem events_append (id : String) (xs ys : List (Link String Json)) : events law id (xs ++ ys) = events law id xs ++ events law id ys := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.cons_append, events]
    split
    · split <;> simp [ih]
    · exact ih

theorem runKeyed_append {K : Type} [DecidableEq K] (keyOf : String → K) (xs ys : List (Ev String)) :
    ∀ r : Req String, runKeyed keyOf r (xs ++ ys) = (runKeyed keyOf r xs).bind (runKeyed keyOf · ys) := by
  induction xs with
  | nil => intro r; rfl
  | cons x xs ih =>
    intro r
    simp only [List.cons_append, runKeyed]
    cases stepKeyed keyOf r x with
    | none => rfl
    | some r1 => exact ih r1

theorem Stands.who {log : List (Link String Json)} {id : String} {row : Row} (h : Stands law log id row) : row.req.who = row.asked.who := by
  obtain ⟨_, _, _, _, _, _, _, _, _, hrun, _⟩ := h
  have := gate_keyed_run_is_a_run _ _ _ _ hrun
  clear hrun
  generalize events law id _ = es at this
  suffices ∀ (es : List (Ev String)) (r r' : Req String), run r es = some r' → r'.who = r.who from this es _ _ ‹_›
  intro es
  induction es with
  | nil => intro r r' h; simp only [run, Option.some.injEq] at h; rw [h]
  | cons e es ih =>
    intro r r' h
    simp only [run] at h
    cases hs : step r e with
    | none => simp [hs] at h
    | some r1 => simp only [hs] at h; rw [ih r1 r' h, (gate_step_keeps_rule r r1 e hs).1]

/-- A record that does not name the request leaves it where it is. -/
theorem Stands.longer {log : List (Link String Json)} {id : String} {row : Row} (h : Stands law log id row) (l : Link String Json)
    (hl : events law id [l] = []) : Stands law (log ++ [l]) id row := by
  obtain ⟨before, a, after, hx, hid, hr, hs, hv, hf, hrun, hsays⟩ := h
  refine ⟨before, a, after ++ [l], by simp [hx], hid, hr, hs, hv, hf, ?_, ?_⟩
  · rw [events_append, hl, List.append_nil]; exact hrun
  · intro e he
    rw [events_append, hl, List.append_nil] at he
    obtain ⟨l', hl', hsay⟩ := hsays e he
    exact ⟨l', List.mem_append_left _ hl', hsay⟩

/-- What `one` does when it takes a record: a request is opened, or the proved step is taken. -/
theorem one_ok {rows rows' : Rows} {l : Link String Json} (h : one law rows l = .ok rows') :
    (∃ r c, reading law l.entry = .ok (.ask r c) ∧ c.sound = true ∧ askVouched c l.prev r = true ∧ stampFits c r = true ∧
      rows[l.sealed]? = none ∧ rows' = rows.insert l.sealed ⟨c.rule.opens r.who, c, r, none⟩) ∨
    (∃ r id e row req checked, reading law l.entry = .ok (.on r id e) ∧ rows[id]? = some row ∧ vouched row.clause r id e = true ∧ fits row.asked.rule r e = true ∧
      stepKeyed (row.clause.keyOf row.req.who) row.req e = some req ∧ rows' = rows.insert id { row with req, checked }) := by
  unfold one at h
  split at h
  · cases h
  · next r c hr =>
    dsimp only at h
    split at h
    · next hc =>
      obtain ⟨h1, h2, h3, h4, _⟩ := hc
      exact Or.inl ⟨r, c, hr, h1, h2, h3, Option.isNone_iff_eq_none.mp h4, (Except.ok.inj h).symm⟩
    · cases h
  · next r id e hr =>
    split at h
    · cases h
    · next row hrow =>
      split at h
      · next req hreq =>
        dsimp only at h
        split at h
        · next hc => exact Or.inr ⟨r, id, e, row, req, _, hr, hrow, hc.1, hc.2.1, hreq, (Except.ok.inj h).symm⟩
        · cases h
      · cases h

theorem one_keeps {log : List (Link String Json)} {rows rows' : Rows} {l : Link String Json}
    (hall : AllStand law log rows) (h : one law rows l = .ok rows') : AllStand law (log ++ [l]) rows' := by
  intro id row hrow
  rcases one_ok h with ⟨r, c, hr, hs, hv, hf, _, rfl⟩ | ⟨r, j, e, old, req, checked, hr, hold, hv, hfit, hstep, rfl⟩
  · rw [Std.HashMap.getElem?_insert] at hrow
    split at hrow
    · next hj =>
      cases Option.some.inj hrow
      exact ⟨log, l, [], rfl, by simpa using hj, hr, hs, hv, hf, rfl, by simp [events]⟩
    · exact (hall id row hrow).longer l (by simp [events, hr])
  · rw [Std.HashMap.getElem?_insert] at hrow
    split at hrow
    · next hj =>
      have hj : j = id := by simpa using hj
      subst hj
      cases Option.some.inj hrow
      have hst := hall j old hold
      have hwho := hst.who
      obtain ⟨before, a, after, hx, hid, ha, hs, hav, hf, hrun, hsays⟩ := hst
      have hev : events law j [l] = [e] := by simp [events, hr]
      refine ⟨before, a, after ++ [l], by simp [hx], hid, ha, hs, hav, hf, ?_, ?_⟩
      · rw [events_append, hev, runKeyed_append]
        show (runKeyed _ _ _).bind _ = _
        rw [hrun]
        rw [hwho] at hstep
        simp [runKeyed, hstep]
      · intro e' he'
        rw [events_append, hev] at he'
        rcases List.mem_append.mp he' with he' | he'
        · obtain ⟨l', hl', hsay⟩ := hsays e' he'
          exact ⟨l', List.mem_append_left _ hl', hsay⟩
        · cases List.mem_singleton.mp he'
          exact ⟨l, List.mem_append_right _ List.mem_cons_self, r, hr, hv, hfit⟩
    · next hj =>
      have hj : ¬ j = id := by simpa using hj
      exact (hall id row hrow).longer l (by simp [events, hr, hj])

/-! ## Reading on -/

theorem replay_keeps (ls : List (Link String Json)) : ∀ (log : List (Link String Json)) (rows rows' : Rows) (i : Nat),
    AllStand law log rows → replay law rows i ls = .ok rows' → AllStand law (log ++ ls) rows' := by
  induction ls with
  | nil => intro log rows rows' i hall h; cases Except.ok.inj h; simpa using hall
  | cons l ls ih =>
    intro log rows rows' i hall h
    simp only [replay] at h
    split at h
    · cases h
    · next rows1 h1 => have := ih (log ++ [l]) rows1 rows' _ (one_keeps hall h1) h; simpa using this

theorem replay_split (xs ys : List (Link String Json)) : ∀ (rows t : Rows) (i : Nat), replay law rows i (xs ++ ys) = .ok t →
    ∃ s, replay law rows i xs = .ok s ∧ ∃ j, replay law s j ys = .ok t := by
  induction xs with
  | nil => intro rows t i h; exact ⟨rows, rfl, i, h⟩
  | cons x xs ih =>
    intro rows t i h
    simp only [List.cons_append, replay] at h ⊢
    split at h
    · cases h
    · next rows1 h1 => exact ih rows1 t _ h

theorem replay_join (xs ys : List (Link String Json)) : ∀ (rows s t : Rows) (i j : Nat), replay law rows i xs = .ok s →
    replay law s j ys = .ok t → replay law rows i (xs ++ ys) = .ok t := by
  induction xs with
  | nil =>
    intro rows s t i j h1 h2
    cases Except.ok.inj h1
    induction ys generalizing rows i j with
    | nil => simpa [replay] using h2
    | cons y ys ih =>
      simp only [List.nil_append, replay] at h2 ⊢
      split at h2
      · cases h2
      · next rows1 h1 => exact ih rows1 (i + 1) (j + 1) rfl h2
  | cons x xs ih =>
    intro rows s t i j h1 h2
    simp only [List.cons_append, replay] at h1 ⊢
    split at h1
    · cases h1
    · next rows1 hx => exact ih rows1 s t _ j h1 h2

/-- A log in several files is accepted only when its history is, as one log. -/
theorem goOn_ok (fs : List File) : ∀ (rows t : Rows) (n b : Nat) (old : List (Link String Json)) (ids : List String),
    goOn law rows n b old ids fs = .ok t → ∃ i, replay law rows i (fs.flatMap (·.links.drop 1)) = .ok t := by
  induction fs with
  | nil => intro rows t n b old ids h; exact ⟨0, by simpa [goOn, replay] using h⟩
  | cons f fs ih =>
    intro rows t n b old ids h
    simp only [goOn] at h
    split at h
    · cases h
    · split at h
      · cases h
      · split at h
        · cases h
        · next rows1 h1 =>
          obtain ⟨j, hj⟩ := ih _ _ _ _ _ _ h
          exact ⟨1, by simpa [List.flatMap_cons] using replay_join _ _ _ _ _ _ _ h1 hj⟩

theorem judge_ok_the_history (files : List File) (rows : Rows) (h : judge law files = .ok rows) :
    replay law {} 0 (history files) = .ok rows := by
  cases files with
  | nil => simpa [judge, history, replay] using h
  | cons f fs =>
    simp only [judge] at h
    split at h
    · cases h
    · split at h
      · cases h
      · next rows1 h1 =>
        obtain ⟨j, hj⟩ := goOn_ok _ _ _ _ _ _ _ h
        exact replay_join _ _ _ _ _ _ _ h1 hj

theorem none_stand : AllStand law [] {} := by
  intro id row h
  simp at h

/-! ## The stamps -/

theorem stamps_ok (ls : List (Link String Json)) : ∀ (before : String) (log log' : List Json) (i : Nat), Good isRecord time log →
    stamps before log i ls = .ok log' → chainValid sealOf before ls ∧ Good isRecord time log' ∧ log' = (ls.map (·.entry)).reverse ++ log := by
  induction ls with
  | nil => intro before log log' i hg h; cases Except.ok.inj h; exact ⟨trivial, hg, rfl⟩
  | cons l ls ih =>
    intro before log log' i hg h
    simp only [stamps] at h
    split at h
    · next hl =>
      split at h
      · next log1 h1 =>
        obtain ⟨h2, h3, h4⟩ := ih _ _ _ _ (Uncode.L2.record_add_keeps_good _ _ _ _ _ hg h1) h
        refine ⟨⟨hl.1, hl.2, h2⟩, h3, ?_⟩
        have : log1 = l.entry :: log := Uncode.L2.record_add_appends _ _ _ _ _ h1
        simp [h4, this]
      · cases h
    · cases h

theorem goOn_files (fs : List File) : ∀ (rows t : Rows) (n b : Nat) (old : List (Link String Json)) (ids : List String),
    goOn law rows n b old ids fs = .ok t → ∀ f ∈ fs, ∃ log, stamps genesis [] 0 f.links = .ok log := by
  induction fs with
  | nil => intro _ _ _ _ _ _ _ f hf; cases hf
  | cons g fs ih =>
    intro rows t n b old ids h f hf
    simp only [goOn] at h
    split at h
    · cases h
    · next log hlog =>
      split at h
      · cases h
      · split at h
        · cases h
        · rcases List.mem_cons.mp hf with rfl | hf
          · exact ⟨log, hlog⟩
          · exact ih _ _ _ _ _ _ h f hf

/-- An accepted log: in every file each stamp is worked out right, each entry is a record and time does not go back
(the list is newest first). -/
theorem judge_ok_the_files_hold (files : List File) (rows : Rows) (h : judge law files = .ok rows) (f : File) (hf : f ∈ files) :
    chainValid sealOf genesis f.links ∧ Good isRecord time (f.links.map (·.entry)).reverse := by
  have : ∃ log, stamps genesis [] 0 f.links = .ok log := by
    cases files with
    | nil => cases hf
    | cons g fs =>
      simp only [judge] at h
      split at h
      · cases h
      · next log hlog =>
        split at h
        · cases h
        · rcases List.mem_cons.mp hf with rfl | hf
          · exact ⟨log, hlog⟩
          · exact goOn_files _ _ _ _ _ _ _ h f hf
  obtain ⟨log, hlog⟩ := this
  obtain ⟨h1, h2, h3⟩ := stamps_ok _ _ _ _ _ (Uncode.L2.record_empty_good _ _) hlog
  exact ⟨h1, by simpa [h3] using h2⟩

/-! ## Nothing runs unearned -/

/-- Whoever decided holds another key than the one who asked. -/
theorem deciders_hold_another_key {K : Type} [DecidableEq K] (keyOf : String → K) (es : List (Ev String)) :
    ∀ r r' : Req String, runKeyed keyOf r es = some r' → ∀ e ∈ es, ∀ a, e.decider = some a → keyOf a ≠ keyOf r.who := by
  induction es with
  | nil => intro _ _ _ e he; cases he
  | cons x es ih =>
    intro r r' h e he a ha
    simp only [runKeyed] at h
    cases hs : stepKeyed keyOf r x with
    | none => simp [hs] at h
    | some r1 =>
      simp only [hs] at h
      rcases List.mem_cons.mp he with rfl | he
      · intro heq
        simp [stepKeyed, ha, heq] at hs
      · rw [← (gate_step_keeps_rule r r1 x (gate_keyed_step_is_a_step keyOf r r1 x hs)).1]
        exact ih r1 r' h e he a ha

theorem Stands.earned {log : List (Link String Json)} {id : String} {row : Row} (h : Stands law log id row)
    (hs : row.req.status = .allowed ∨ Past row.req.status) : Earned law log id row.req.who := by
  have hwho := h.who
  obtain ⟨before, l, after, hx, hid, hr, hsound, hv, hf, hkeyed, hsays⟩ := h
  have hrun := gate_keyed_run_is_a_run _ _ _ _ hkeyed
  have hb0 : Backed (row.clause.rule.opens row.asked.who) := by
    refine ⟨List.nodup_nil, fun a ha => absurd ha List.not_mem_nil, ?_⟩
    intro hn hst
    have hn' : row.clause.rule.approval = true := hn
    simp [Rule.opens, hn', Past] at hst
  have hc0 : Checked (row.clause.rule.opens row.asked.who) := by
    refine ⟨fun a ha => by simp [Rule.opens] at ha, ?_⟩
    intro hn hst
    have hn' : row.clause.rule.check = true := hn
    simp [Rule.opens, hn', Past] at hst
  obtain ⟨⟨hnd, hmem, hcount⟩, _, hn, hk, hm⟩ := gate_run_keeps_backed _ _ _ hb0 hrun
  obtain ⟨⟨hby, hneed⟩, _, hnc, hmc⟩ := gate_run_keeps_checked _ _ _ hc0 hrun
  have hother := deciders_hold_another_key _ _ _ _ hkeyed
  rw [hwho]
  refine ⟨before, l, after, row.asked, row.clause, hx, hid, hr, rfl, hsound, hv, hf, ?_, ?_⟩
  · intro hρ
    refine ⟨row.req.approvedBy, hnd, gate_keyed_approvers_hold_different_keys _ _ _ _ (by simp [Rule.opens]) hkeyed, ?_, ?_⟩
    · have := hcount (hn.trans hρ) hs
      rw [hk] at this
      exact this
    · intro a ha
      have h1 := hmem a ha
      rw [hm, hwho] at h1
      rcases gate_approvers_are_in_the_events _ _ _ hrun a ha with h2 | h2
      · simp [Rule.opens] at h2
      · exact ⟨h1.1, hother _ h2 a rfl, h1.2, hsays _ h2⟩
  · intro hρ
    obtain ⟨a, ha⟩ := Option.isSome_iff_exists.mp (hneed (hnc.trans hρ) hs)
    have h1 := hby a ha
    rw [hmc, hwho] at h1
    rcases gate_the_checker_is_in_the_events _ _ _ hrun a ha with h2 | h2
    · simp [Rule.opens] at h2
    · exact ⟨a, h1.1, hother _ h2 a rfl, h1.2, hsays _ h2⟩

/-- An accepted log lets nothing run unearned: when a record says that `a` started, ended or failed the request `id`, then
`a` is who asked for it, and the records before that one hold all that its rule asks for. -/
theorem judge_ok_nothing_ran_unearned (files : List File) (rows : Rows) (h : judge law files = .ok rows)
    (before after : List (Link String Json)) (l : Link String Json) (hl : history files = before ++ l :: after)
    (r : Rec) (id a : String) (e : Ev String) (hr : reading law l.entry = .ok (.on r id e)) (he : e = .start a ∨ e = .done a ∨ e = .fail a) :
    Earned law before id a := by
  have hreplay := judge_ok_the_history files rows h
  rw [hl] at hreplay
  obtain ⟨s, hs, j, hj⟩ := replay_split _ _ _ _ _ hreplay
  have hall : AllStand law before s := by simpa using replay_keeps _ _ _ _ _ none_stand hs
  simp only [replay] at hj
  split at hj
  · cases hj
  next s1 h1 =>
    rcases one_ok h1 with ⟨_, _, hr', _⟩ | ⟨r', id', e', row, req, _, hr', hrow, _, _, hstep, _⟩
    · rw [hr] at hr'; cases hr'
    · rw [hr] at hr'
      cases hr'
      have hstep := gate_keyed_step_is_a_step _ _ _ _ hstep
      have hst := hall id row hrow
      have : (row.req.status = .allowed ∨ Past row.req.status) ∧ a = row.req.who := by
        rcases he with rfl | rfl | rfl <;> simp only [step] at hstep <;> split at hstep
        · next hc => exact ⟨Or.inl hc.1, hc.2⟩
        · cases hstep
        · next hc => exact ⟨hc.1.imp (·) Or.inl, hc.2⟩
        · cases hstep
        · next hc => exact ⟨Or.inr (Or.inl hc.1), hc.2⟩
        · cases hstep
      rw [this.2]
      exact hst.earned this.1

/-! ## Nothing starts twice -/

theorem replay_past_stays (ls : List (Link String Json)) : ∀ (rows t : Rows) (i : Nat) (id : String) (row : Row), rows[id]? = some row →
    Past row.req.status → replay law rows i ls = .ok t → ∃ row', t[id]? = some row' ∧ Past row'.req.status := by
  induction ls with
  | nil => intro rows t i id row hrow hp h; cases Except.ok.inj h; exact ⟨row, hrow, hp⟩
  | cons l ls ih =>
    intro rows t i id row hrow hp h
    simp only [replay] at h
    split at h
    · cases h
    next rows1 h1 =>
      rcases one_ok h1 with ⟨_, _, _, _, _, _, hnew, rfl⟩ | ⟨_, j, e, old, req, checked, _, hold, _, _, hstep, rfl⟩
      · refine ih _ t _ id row ?_ hp h
        rw [Std.HashMap.getElem?_insert]
        split
        · next hj => have hj : l.sealed = id := by simpa using hj
                     rw [hj, hrow] at hnew; cases hnew
        · exact hrow
      · by_cases hj : j = id
        · subst hj
          rw [hrow] at hold
          cases hold
          refine ih _ t _ j { row with req, checked } (by simp) ?_ h
          exact (gate_past_stays _ _ _ hp (gate_keyed_step_is_a_step _ _ _ _ hstep)).1
        · refine ih _ t _ id row ?_ hp h
          rw [Std.HashMap.getElem?_insert]
          simp [hj, hrow]

/-- In an accepted log no request is recorded as started twice. -/
theorem judge_ok_starts_once (files : List File) (rows : Rows) (h : judge law files = .ok rows)
    (before between after : List (Link String Json)) (l l' : Link String Json) (hl : history files = before ++ l :: between ++ l' :: after)
    (r r' : Rec) (id a a' : String) (hr : reading law l.entry = .ok (.on r id (.start a))) (hr' : reading law l'.entry = .ok (.on r' id (.start a'))) :
    False := by
  have hreplay := judge_ok_the_history files rows h
  rw [hl] at hreplay
  obtain ⟨s2, hs2, j, hj⟩ := replay_split _ _ _ _ _ hreplay
  obtain ⟨s, _, k, hk⟩ := replay_split _ _ _ _ _ hs2
  simp only [replay] at hj hk
  split at hk
  · cases hk
  next s1 h1 =>
    split at hj
    · cases hj
    next s3 h3 =>
      rcases one_ok h1 with ⟨_, _, he, _⟩ | ⟨_, _, _, row, req, checked, he, hrow, _, _, hstep, rfl⟩ <;> rw [hr] at he <;> cases he
      rcases one_ok h3 with ⟨_, _, he, _⟩ | ⟨_, _, _, row', _, _, he, hrow', _, _, hstep', _⟩ <;> rw [hr'] at he <;> cases he
      have hstep := gate_keyed_step_is_a_step _ _ _ _ hstep
      have hstep' := gate_keyed_step_is_a_step _ _ _ _ hstep'
      have hp : Past req.status := by
        simp only [step] at hstep
        split at hstep
        · cases hstep; exact Or.inl rfl
        · cases hstep
      obtain ⟨row2, hrow2, hp2⟩ := replay_past_stays _ _ _ _ id { row with req, checked } (by simp) hp hk
      rw [hrow'] at hrow2
      cases hrow2
      simp only [step] at hstep'
      split at hstep'
      · next hc => rw [hc.1] at hp2; simp [Past] at hp2
      · cases hstep'

end Uncode.Verify

/-! Lean's three standard axioms and no other: anything else here stops the build. -/

/-- info: 'Uncode.Verify.judge_ok_the_files_hold' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in #print axioms Uncode.Verify.judge_ok_the_files_hold
/-- info: 'Uncode.Verify.judge_ok_nothing_ran_unearned' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in #print axioms Uncode.Verify.judge_ok_nothing_ran_unearned
/-- info: 'Uncode.Verify.judge_ok_starts_once' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in #print axioms Uncode.Verify.judge_ok_starts_once
