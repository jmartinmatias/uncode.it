import Verify.Judge

/-!
# What is proved of `judge`

`judge` is the function `Main.lean` runs. When it accepts a log, by any rules file and in any number
of files, then:

- `judge_ok_the_files_hold`: every stamp of every file is the one worked out from its record and the
  stamp before it, every entry is a record, and in no file does time go back.
- `judge_ok_nothing_ran_unearned`: each record that says a request was started, done or failed was written
  under the name of the one who asked for it, and before the action began stands the record that asked for
  it and after that everything the rule asks for, each approval still good at the time the action began.
- `judge_ok_starts_once`: no request is recorded as started twice.

Nothing is assumed of SHA-256 or of Ed25519: "the stamp" is what `sealOf` gives and "signed" is what
`signed` says, and that those are the real ones is tested (`Verify/Read.lean`), not proved.
-/

namespace Uncode.Verify
open Uncode.L1 (Link chainValid)
open Uncode.L2 (Good)
open Uncode.L3

variable {law : Law}

/-- The record says `x` about the request `id`, which was asked under `rule`, and is signed as that rule asks: an event,
its time and, for an approval that was given an end, that end. -/
def Says (law : Law) (c : Clause) (rule id : String) (x : Dated String) (l : Link String Json) : Prop :=
  ∃ r, reading law l.entry = .ok (.on r id x) ∧ vouched c r id x.ev = true ∧ fits rule r x.ev = true ∧ endFits r x.ev = true

/-- The records `log` hold the record that asked for `id`, signed and stamped as its rule asks, and after it
everything that rule asks for: enough approvals, by different people under different keys, none of them the asker or
under the asker's key, each one permitted, and each with no end or one that is not before the time `t`; and a passing check by
someone else who may check. Each signed as the rule asks. -/
def Earned (law : Law) (log : List (Link String Json)) (id who : String) (t : Nat) : Prop :=
  ∃ before l after r c, log = before ++ l :: after ∧ l.sealed = id ∧ reading law l.entry = .ok (.ask r c) ∧ r.who = who ∧
    c.sound = true ∧ askVouched c l.prev r = true ∧ stampFits c r = true ∧
    (c.approval = true → ∃ people : List String, people.Nodup ∧ (people.map (c.keyOf who)).Nodup ∧ c.needs ≤ people.length ∧
      ∀ a ∈ people, a ≠ who ∧ c.keyOf who a ≠ c.keyOf who who ∧ c.rule.may a = true ∧
        ∃ l' ∈ after, ∃ x, x.ev = .approve a ∧ Says law c r.rule id x l' ∧ ∀ u, x.ends = some u → t ≤ u) ∧
    (c.check = true → ∃ a, a ≠ who ∧ c.keyOf who a ≠ c.keyOf who who ∧ c.rule.mayCheck a = true ∧
      ∃ l' ∈ after, ∃ x, x.ev = .check a true ∧ Says law c r.rule id x l')

/-- The records `log` hold the one with which the action asked for as `id` began, a start or, without one, a done, by
`who`, and those before it hold all that its rule asks for, good at the time of that record. -/
def Began (law : Law) (log : List (Link String Json)) (id who : String) : Prop :=
  ∃ before l after r x, log = before ++ l :: after ∧ reading law l.entry = .ok (.on r id x) ∧
    (x.ev = .start who ∨ x.ev = .done who) ∧ Earned law before id who x.time

/-! ## Where a request stands is what the proved gate makes of its events -/

def events (law : Law) (id : String) : List (Link String Json) → List (Dated String)
  | [] => []
  | l :: ls => match reading law l.entry with
    | .ok (.on _ j x) => if j = id then x :: events law id ls else events law id ls
    | _ => events law id ls

def Stands (law : Law) (log : List (Link String Json)) (id : String) (row : Row) : Prop :=
  ∃ before l after, log = before ++ l :: after ∧ l.sealed = id ∧ reading law l.entry = .ok (.ask row.asked row.clause) ∧
    row.clause.sound = true ∧ askVouched row.clause l.prev row.asked = true ∧ stampFits row.clause row.asked = true ∧
    runHeld (row.clause.keyOf row.asked.who) ⟨row.clause.rule.opens row.asked.who, []⟩ (events law id after) = some row.held ∧
    ∀ x ∈ events law id after, ∃ l' ∈ after, Says law row.clause row.asked.rule id x l'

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

theorem runHeld_append {K : Type} [DecidableEq K] (keyOf : String → K) (xs ys : List (Dated String)) :
    ∀ h : Held String, runHeld keyOf h (xs ++ ys) = (runHeld keyOf h xs).bind (runHeld keyOf · ys) := by
  induction xs with
  | nil => intro h; rfl
  | cons x xs ih =>
    intro h
    simp only [List.cons_append, runHeld]
    cases stepHeld keyOf h x with
    | none => rfl
    | some h1 => exact ih h1

/-- What holds of where a request stands: each approval that counts, with its end, and the check are among its events. -/
theorem Stands.holds {log : List (Link String Json)} {id : String} {row : Row} (h : Stands law log id row) :
    ∃ before l after, log = before ++ l :: after ∧ l.sealed = id ∧ reading law l.entry = .ok (.ask row.asked row.clause) ∧
      row.clause.sound = true ∧ askVouched row.clause l.prev row.asked = true ∧ stampFits row.clause row.asked = true ∧
      Holds (row.clause.keyOf row.asked.who) (fun a u => ∃ x ∈ events law id after, x.ev = .approve a ∧ x.ends = u)
        (fun a => ∃ x ∈ events law id after, x.ev = .check a true) (row.clause.rule.opens row.asked.who) row.req row.held.ends ∧
      ∀ x ∈ events law id after, ∃ l' ∈ after, Says law row.clause row.asked.rule id x l' := by
  obtain ⟨before, l, after, hx, hid, hr, hs, hv, hf, hrun, hsays⟩ := h
  exact ⟨before, l, after, hx, hid, hr, hs, hv, hf,
    gate_held_run_keeps_what_holds _ _ _ (gate_open_holds _ _ _ _ _) (fun x hx a ha => ⟨x, hx, ha, rfl⟩) (fun x hx a ha => ⟨x, hx, ha⟩) hrun, hsays⟩

theorem Stands.who {log : List (Link String Json)} {id : String} {row : Row} (h : Stands law log id row) : row.req.who = row.asked.who := by
  obtain ⟨_, _, _, _, _, _, _, _, _, hh, _⟩ := h.holds
  exact hh.rule.1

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
      rows[l.sealed]? = none ∧ rows' = rows.insert l.sealed ⟨⟨c.rule.opens r.who, []⟩, c, r, none⟩) ∨
    (∃ r id x row held checked, reading law l.entry = .ok (.on r id x) ∧ rows[id]? = some row ∧ vouched row.clause r id x.ev = true ∧ fits row.asked.rule r x.ev = true ∧
      endFits r x.ev = true ∧ stepHeld (row.clause.keyOf row.req.who) row.held x = some held ∧ rows' = rows.insert id { row with held, checked }) := by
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
  · next r id x hr =>
    split at h
    · cases h
    · next row hrow =>
      split at h
      · next held hheld =>
        dsimp only at h
        split at h
        · next hc => exact Or.inr ⟨r, id, x, row, held, _, hr, hrow, hc.1, hc.2.1, hc.2.2.1, hheld, (Except.ok.inj h).symm⟩
        · cases h
      · cases h

theorem one_keeps {log : List (Link String Json)} {rows rows' : Rows} {l : Link String Json}
    (hall : AllStand law log rows) (h : one law rows l = .ok rows') : AllStand law (log ++ [l]) rows' := by
  intro id row hrow
  rcases one_ok h with ⟨r, c, hr, hs, hv, hf, _, rfl⟩ | ⟨r, j, x, old, held, checked, hr, hold, hv, hfit, hend, hstep, rfl⟩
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
      have hev : events law j [l] = [x] := by simp [events, hr]
      refine ⟨before, a, after ++ [l], by simp [hx], hid, ha, hs, hav, hf, ?_, ?_⟩
      · rw [events_append, hev, runHeld_append]
        show (runHeld _ _ _).bind _ = _
        rw [hrun]
        rw [hwho] at hstep
        simp [runHeld, hstep]
      · intro e' he'
        rw [events_append, hev] at he'
        rcases List.mem_append.mp he' with he' | he'
        · obtain ⟨l', hl', hsay⟩ := hsays e' he'
          exact ⟨l', List.mem_append_left _ hl', hsay⟩
        · cases List.mem_singleton.mp he'
          exact ⟨l, List.mem_append_right _ List.mem_cons_self, r, hr, hv, hfit, hend⟩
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

/-- A request that stands as allowed at a time was earned, and with approvals that are good at that time. -/
theorem Stands.earned {log : List (Link String Json)} {id : String} {row : Row} (h : Stands law log id row) (t : Nat)
    (hs : (row.held.at t).status = .allowed) : Earned law log id row.req.who t := by
  have hwho := h.who
  obtain ⟨before, l, after, hx, hid, hr, hsound, hv, hf, hh, hsays⟩ := h.holds
  have hl := gate_lapse_keeps_what_holds (row.held.over t) hh
  have hgood := gate_what_counts_is_good hh t hs
  rw [hwho]
  refine ⟨before, l, after, row.asked, row.clause, hx, hid, hr, rfl, hsound, hv, hf, ?_, ?_⟩
  · intro hρ
    refine ⟨(row.held.at t).approvedBy, hl.backed.1, hl.keys, ?_, fun a ha => ?_⟩
    · have := hl.backed.2.2 (hl.rule.2.1.trans hρ) (Or.inl hs)
      rwa [hl.rule.2.2.1] at this
    · have h1 := hl.backed.2.1 a ha
      rw [hl.rule.1, hl.rule.2.2.2.1] at h1
      obtain ⟨u, ⟨x, hx, hxa, hxu⟩, hu⟩ := hgood a ha
      obtain ⟨l', hl', hsay⟩ := hsays x hx
      exact ⟨h1.1, (hl.said a ha).1, h1.2, l', hl', x, hxa, hsay, fun e he => hu e (hxu ▸ he)⟩
  · intro hρ
    obtain ⟨a, ha⟩ := Option.isSome_iff_exists.mp (hl.checked.2 (hl.rule.2.2.2.2.1.trans hρ) (Or.inl hs))
    have h1 := hl.checked.1 a ha
    rw [hl.rule.1, hl.rule.2.2.2.2.2] at h1
    obtain ⟨hk, x, hx, hxa⟩ := hl.seen a ha
    obtain ⟨l', hl', hsay⟩ := hsays x hx
    exact ⟨a, h1.1, hk, h1.2, l', hl', x, hxa, hsay⟩

def AllBegan (law : Law) (log : List (Link String Json)) (rows : Rows) : Prop :=
  ∀ id row, rows[id]? = some row → Past row.req.status → Began law log id row.req.who

theorem Began.longer {log : List (Link String Json)} {id who : String} (h : Began law log id who) (l : Link String Json) :
    Began law (log ++ [l]) id who := by
  obtain ⟨before, a, after, r, x, hx, h⟩ := h
  exact ⟨before, a, after ++ [l], r, x, by simp [hx], h⟩

theorem one_keeps_began {log : List (Link String Json)} {rows rows' : Rows} {l : Link String Json}
    (hall : AllStand law log rows) (hb : AllBegan law log rows) (h : one law rows l = .ok rows') : AllBegan law (log ++ [l]) rows' := by
  intro id row hrow hp
  have hnew := one_keeps hall h id row hrow
  rcases one_ok h with ⟨r, c, _, _, _, _, _, rfl⟩ | ⟨r, j, x, old, held, checked, hr, hold, _, _, _, hstep, rfl⟩
  · rw [Std.HashMap.getElem?_insert] at hrow
    split at hrow
    · cases Option.some.inj hrow
      simp only [Row.req, Rule.opens] at hp
      split at hp <;> simp [Past] at hp
    · exact (hb id row hrow hp).longer l
  · rw [Std.HashMap.getElem?_insert] at hrow
    split at hrow
    · next hj =>
      have hj : j = id := by simpa using hj
      subst hj
      cases Option.some.inj hrow
      have hst := hall j old hold
      have hwho : held.req.who = old.req.who := hnew.who.trans hst.who.symm
      show Began law _ j held.req.who
      rw [hwho]
      by_cases hpo : Past old.req.status
      · exact (hb j old hold hpo).longer l
      · obtain ⟨hev, hat⟩ := gate_held_begins hstep hpo hp
        exact ⟨log, l, [], r, x, rfl, hr, hev, hst.earned x.time hat⟩
    · exact (hb id row hrow hp).longer l

theorem replay_keeps_began (ls : List (Link String Json)) : ∀ (log : List (Link String Json)) (rows rows' : Rows) (i : Nat),
    AllStand law log rows → AllBegan law log rows → replay law rows i ls = .ok rows' → AllBegan law (log ++ ls) rows' := by
  induction ls with
  | nil => intro log rows rows' i _ hb h; cases Except.ok.inj h; simpa using hb
  | cons l ls ih =>
    intro log rows rows' i hall hb h
    simp only [replay] at h
    split at h
    · cases h
    · next rows1 h1 => have := ih (log ++ [l]) rows1 rows' _ (one_keeps hall h1) (one_keeps_began hall hb h1) h; simpa using this

/-- An accepted log lets nothing run unearned: when a record says that `a` started, ended or failed the request `id`, then
`a` is who asked for it, and the records up to that one hold the one with which the action began and before it all that
the rule asks for, each approval good at the time it began. -/
theorem judge_ok_nothing_ran_unearned (files : List File) (rows : Rows) (h : judge law files = .ok rows)
    (before after : List (Link String Json)) (l : Link String Json) (hl : history files = before ++ l :: after)
    (r : Rec) (id a : String) (x : Dated String) (hr : reading law l.entry = .ok (.on r id x))
    (hx : x.ev = .start a ∨ x.ev = .done a ∨ x.ev = .fail a) : Began law (before ++ [l]) id a := by
  have hreplay := judge_ok_the_history files rows h
  rw [hl] at hreplay
  obtain ⟨s, hs, j, hj⟩ := replay_split _ _ _ _ _ hreplay
  have hall : AllStand law before s := by simpa using replay_keeps _ _ _ _ _ none_stand hs
  have hbegan : AllBegan law before s := by simpa using replay_keeps_began _ _ _ _ _ none_stand (fun _ _ h => by simp at h) hs
  simp only [replay] at hj
  split at hj
  · cases hj
  next s1 h1 =>
    have hnew := one_keeps hall h1 id
    have hb := one_keeps_began hall hbegan h1 id
    rcases one_ok h1 with ⟨_, _, hr', _⟩ | ⟨r', id', x', row, held, checked, hr', hrow, _, _, _, hstep, rfl⟩
    · rw [hr] at hr'; cases hr'
    · rw [hr] at hr'
      cases hr'
      obtain ⟨hwho, hp⟩ := gate_held_acts hstep hx
      have hsame : held.req.who = row.req.who := (hnew { row with held, checked } (by simp)).who.trans (hall id row hrow).who.symm
      have := hb { row with held, checked } (by simp) hp
      rwa [show Row.req { row with held, checked } = held.req from rfl, hsame, ← hwho] at this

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
      rcases one_ok h1 with ⟨_, _, _, _, _, _, hnew, rfl⟩ | ⟨_, j, x, old, held, checked, _, hold, _, _, _, hstep, rfl⟩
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
          exact ih _ t _ j { row with held, checked } (by simp) (gate_held_past_stays hp hstep).1 h
        · refine ih _ t _ id row ?_ hp h
          rw [Std.HashMap.getElem?_insert]
          simp [hj, hrow]

/-- In an accepted log no request is recorded as started twice. -/
theorem judge_ok_starts_once (files : List File) (rows : Rows) (h : judge law files = .ok rows)
    (before between after : List (Link String Json)) (l l' : Link String Json) (hl : history files = before ++ l :: between ++ l' :: after)
    (r r' : Rec) (id a a' : String) (x x' : Dated String) (hr : reading law l.entry = .ok (.on r id x)) (hx : x.ev = .start a)
    (hr' : reading law l'.entry = .ok (.on r' id x')) (hx' : x'.ev = .start a') : False := by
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
      rcases one_ok h1 with ⟨_, _, he, _⟩ | ⟨_, _, _, row, held, checked, he, hrow, _, _, _, hstep, rfl⟩ <;> rw [hr] at he <;> cases he
      rcases one_ok h3 with ⟨_, _, he, _⟩ | ⟨_, _, _, row', _, _, he, hrow', _, _, _, hstep', _⟩ <;> rw [hr'] at he <;> cases he
      have hp : Past held.req.status := (gate_held_acts hstep (Or.inl hx)).2
      obtain ⟨row2, hrow2, hp2⟩ := replay_past_stays _ _ _ _ id { row with held, checked } (by simp) hp hk
      rw [hrow'] at hrow2
      cases hrow2
      have := (gate_held_past_stays hp2 hstep').2
      simp [hx', isStart] at this

end Uncode.Verify

/-! Lean's three standard axioms and no other: anything else here stops the build. -/

/-- info: 'Uncode.Verify.judge_ok_the_files_hold' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in #print axioms Uncode.Verify.judge_ok_the_files_hold
/-- info: 'Uncode.Verify.judge_ok_nothing_ran_unearned' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in #print axioms Uncode.Verify.judge_ok_nothing_ran_unearned
/-- info: 'Uncode.Verify.judge_ok_starts_once' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in #print axioms Uncode.Verify.judge_ok_starts_once
