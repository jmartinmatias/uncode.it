/-!
# uncode.it, level 2, started: record

A decision record log: entries that say who did what, under which rule, and when, kept in a
level 1 chain. The chain's own proofs (an edit shows) are in `Level1.lean`. Here are the rules
the record layer adds: only well-formed records get in, and time never goes backwards.

The log is modelled newest first. `good` stands for "is a well-formed record" and `time` for its
`when`; the code compares UTC texts of one fixed shape, which order the same way as numbers.
-/

namespace Uncode.L2

universe u
variable {E : Type u}

/-- Time of the newest entry, or 0 for the empty log. -/
def lastTime (time : E → Nat) : List E → Nat
  | [] => 0
  | e :: _ => time e

/-- Add an entry: refused unless it is a good record and not dated before the newest one. -/
def add (good : E → Bool) (time : E → Nat) (log : List E) (e : E) : Option (List E) :=
  if good e = true ∧ lastTime time log ≤ time e then some (e :: log) else none

/-- Each entry is dated no earlier than the one before it (the list is newest first). -/
def Ordered (time : E → Nat) : List E → Prop
  | [] => True
  | [_] => True
  | a :: b :: rest => time b ≤ time a ∧ Ordered time (b :: rest)

/-- A good log: every entry is a good record, and time never goes backwards. -/
def Good (good : E → Bool) (time : E → Nat) (log : List E) : Prop :=
  (∀ e ∈ log, good e = true) ∧ Ordered time log

theorem record_empty_good (good : E → Bool) (time : E → Nat) : Good good time [] :=
  ⟨fun _ h => absurd h (List.not_mem_nil), trivial⟩

/-- An accepted entry goes on the end and nothing before it changes. -/
theorem record_add_appends (good : E → Bool) (time : E → Nat) (log log' : List E) (e : E)
    (h : add good time log e = some log') : log' = e :: log := by
  unfold add at h
  split at h
  · exact (Option.some.inj h).symm
  · cases h

/-- Adding to a good log gives a good log. So every log made only with `add` is good. -/
theorem record_add_keeps_good (good : E → Bool) (time : E → Nat) (log log' : List E) (e : E)
    (hg : Good good time log) (h : add good time log e = some log') : Good good time log' := by
  unfold add at h
  split at h
  · rename_i hc
    cases Option.some.inj h
    refine ⟨?_, ?_⟩
    · intro x hx
      cases hx with
      | head => exact hc.1
      | tail _ hx => exact hg.1 x hx
    · cases log with
      | nil => trivial
      | cons b rest => exact ⟨hc.2, hg.2⟩
  · cases h

/-- A good record dated no earlier than the newest one always gets in, equal times included. -/
theorem record_add_accepts (good : E → Bool) (time : E → Nat) (log : List E) (e : E)
    (hg : good e = true) (ht : lastTime time log ≤ time e) : add good time log e = some (e :: log) := by
  simp [add, hg, ht]

/-- Something that is not a good record never gets in. -/
theorem record_add_refuses (good : E → Bool) (time : E → Nat) (log : List E) (e : E)
    (hb : good e = false) : add good time log e = none := by
  simp [add, hb]

/-- An entry dated before the newest one never gets in. -/
theorem record_add_refuses_the_past (good : E → Bool) (time : E → Nat) (log : List E) (e : E)
    (hb : time e < lastTime time log) : add good time log e = none := by
  have : ¬ lastTime time log ≤ time e := Nat.not_le.mpr hb
  simp [add, this]

/-- In an ordered log the newest entry carries the latest time of all. -/
theorem record_newest_is_latest (time : E → Nat) (log : List E) (h : Ordered time log) :
    ∀ e ∈ log, time e ≤ lastTime time log := by
  induction log with
  | nil => intro e he; cases he
  | cons a rest ih =>
    intro e he
    cases he with
    | head => exact Nat.le_refl _
    | tail _ he =>
      cases rest with
      | nil => cases he
      | cons b rest' =>
        exact Nat.le_trans (ih h.2 e he) h.1

end Uncode.L2
