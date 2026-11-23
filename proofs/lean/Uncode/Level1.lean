/-!
# uncode.it, level 1, started: tap and memo

tap and memoize moved here from level 0 on 22 Nov 2026: tap exists to run a side effect and
memo keeps a cache, which level 0's constraints forbid (no side effects, no hidden state).
Level 1 already had both blocks; these are their proofs, carried over from level 0.
-/

namespace Uncode.L1

universe u v
variable {α : Type u} {β : Type v}

/-! ## tap: the side effect is recorded beside the value, the value passes through -/
/-- A tap returns the value and the effects it produced (as a log). -/
def tap (effect : α → List String) (a : α) : α × List String := (a, effect a)

theorem tap_passes_value_through (effect : α → List String) (a : α) : (tap effect a).1 = a := rfl
theorem tap_with_no_effect (a : α) : tap (fun _ => []) a = (a, []) := rfl
/-- Two taps in a row: the value is unchanged and both effects happen, in order. -/
theorem two_taps (e₁ e₂ : α → List String) (a : α) :
    let r₁ := tap e₁ a; let r₂ := tap e₂ r₁.1
    r₂.1 = a ∧ r₁.2 ++ r₂.2 = e₁ a ++ e₂ a := ⟨rfl, rfl⟩

/-! ## memoize: a cache never changes the answer of a pure function -/
section memo
variable [DecidableEq α]

/-- The cache is a list of (input, output) entries. -/
def lookup (a : α) : List (α × β) → Option β
  | [] => none
  | (k, v) :: rest => if k = a then some v else lookup a rest

/-- One call: answer from the cache, or compute and remember. -/
def memoCall (f : α → β) (cache : List (α × β)) (a : α) : β × List (α × β) :=
  match lookup a cache with
  | some b => (b, cache)
  | none => (f a, (a, f a) :: cache)

/-- A cache is honest when every entry it holds is what `f` would return. -/
def Honest (f : α → β) (cache : List (α × β)) : Prop := ∀ e ∈ cache, e.2 = f e.1

theorem lookup_honest (f : α → β) (cache : List (α × β)) (h : Honest f cache) (a : α) (b : β)
    (hl : lookup a cache = some b) : b = f a := by
  induction cache with
  | nil => simp [lookup] at hl
  | cons e rest ih =>
    obtain ⟨k, v⟩ := e
    simp only [lookup] at hl
    split at hl
    · rename_i hk
      have := h (k, v) (List.mem_cons_self ..)
      simp at this hl; subst hk; rw [← hl]; exact this
    · exact ih (fun e he => h e (List.mem_cons_of_mem _ he)) hl

/-- The memoized answer is always `f a`, whatever is in an honest cache. -/
theorem memo_answer_is_f (f : α → β) (cache : List (α × β)) (h : Honest f cache) (a : α) :
    (memoCall f cache a).1 = f a := by
  unfold memoCall
  split
  · rename_i b hl; exact lookup_honest f cache h a b hl
  · rfl

/-- After a call the cache is still honest, so the next call is right too. -/
theorem memo_keeps_cache_honest (f : α → β) (cache : List (α × β)) (h : Honest f cache) (a : α) :
    Honest f (memoCall f cache a).2 := by
  unfold memoCall
  split
  · exact h
  · intro e he
    simp only [List.mem_cons] at he
    rcases he with rfl | he
    · rfl
    · exact h e he

omit [DecidableEq α] in
/-- Evicting entries (the spec's maxSize) keeps a cache honest. -/
theorem evict_keeps_cache_honest (f : α → β) (cache : List (α × β)) (h : Honest f cache) (n : Nat) :
    Honest f (cache.take n) := fun e he => h e (List.mem_of_mem_take he)
end memo

/-! ## chain: an append-only log sealed by hashes

Each link stores its entry, the seal of the link before it, and its own seal, which is
`seal prev entry`. In the code `seal prev entry` is the level 0 hash of the two.
The first link's `prev` is a fixed starting value, `g` (genesis). -/
section chain
variable {H : Type u} {E : Type v}

structure Link (H : Type u) (E : Type v) where
  entry : E
  prev : H
  sealed : H

/-- A chain is valid from `g` when every link points at the seal before it and carries its own seal. -/
def chainValid (sealOf : H → E → H) : H → List (Link H E) → Prop
  | _, [] => True
  | g, l :: rest => l.prev = g ∧ l.sealed = sealOf l.prev l.entry ∧ chainValid sealOf l.sealed rest

/-- Build a chain from its entries, appending one at a time. -/
def chainBuild (sealOf : H → E → H) : H → List E → List (Link H E)
  | _, [] => []
  | g, e :: es => ⟨e, g, sealOf g e⟩ :: chainBuild sealOf (sealOf g e) es

/-- The head: the seal of the last link, or genesis for the empty chain. -/
def chainHead (sealOf : H → E → H) (g : H) (es : List E) : H := es.foldl sealOf g

/-- Rewrite the entry of link `i` and leave the seals as they were: what a tamperer does. -/
def chainTamper : List (Link H E) → Nat → E → List (Link H E)
  | [], _, _ => []
  | l :: rest, 0, e => { l with entry := e } :: rest
  | l :: rest, i + 1, e => l :: chainTamper rest i e

theorem chain_build_valid (sealOf : H → E → H) (g : H) (es : List E) :
    chainValid sealOf g (chainBuild sealOf g es) := by
  induction es generalizing g with
  | nil => trivial
  | cons e es ih => exact ⟨rfl, rfl, ih _⟩

theorem chain_entries_build (sealOf : H → E → H) (g : H) (es : List E) :
    (chainBuild sealOf g es).map Link.entry = es := by
  induction es generalizing g with
  | nil => rfl
  | cons e es ih => simp [chainBuild, ih]

/-- A valid chain holds nothing beyond its entries: it is the chain built from them. -/
theorem chain_valid_is_build (sealOf : H → E → H) (g : H) (c : List (Link H E))
    (h : chainValid sealOf g c) : c = chainBuild sealOf g (c.map Link.entry) := by
  induction c generalizing g with
  | nil => rfl
  | cons l rest ih =>
    obtain ⟨hp, hs, hr⟩ := h
    cases l with
    | mk entry prev sl =>
      simp only at hp hs hr
      subst hp; subst hs
      simp only [List.map, chainBuild]
      rw [← ih _ hr]

/-- The honest statement, with no assumption about the hash: if a chain was valid, one entry was
changed to a different value, and the chain still verifies, then the tamperer holds two different
entries with the same seal: a hash collision. -/
theorem chain_tamper_needs_collision (sealOf : H → E → H) (g : H) (c : List (Link H E)) (i : Nat) (e : E)
    (hi : i < c.length) (hne : ∀ l ∈ c[i]?, l.entry ≠ e)
    (hv : chainValid sealOf g c) (hv' : chainValid sealOf g (chainTamper c i e)) :
    ∃ p a b, a ≠ b ∧ sealOf p a = sealOf p b := by
  induction c generalizing g i with
  | nil => exact absurd hi (Nat.not_lt_zero _)
  | cons l rest ih =>
    cases i with
    | zero =>
      obtain ⟨_, hs, _⟩ := hv
      obtain ⟨_, hs', _⟩ := hv'
      exact ⟨l.prev, l.entry, e, hne l (by simp), by simpa [hs] using hs'⟩
    | succ j =>
      obtain ⟨_, _, hr⟩ := hv
      obtain ⟨_, _, hr'⟩ := hv'
      exact ih l.sealed j (Nat.lt_of_succ_lt_succ hi) (by simpa using hne) hr hr'

/-- So when the seal never gives two entries the same value, a changed entry always breaks the chain. -/
theorem chain_tamper_breaks (sealOf : H → E → H) (hinj : ∀ p a b, sealOf p a = sealOf p b → a = b)
    (g : H) (c : List (Link H E)) (i : Nat) (e : E)
    (hi : i < c.length) (hne : ∀ l ∈ c[i]?, l.entry ≠ e) (hv : chainValid sealOf g c) :
    ¬ chainValid sealOf g (chainTamper c i e) := by
  intro hv'
  obtain ⟨p, a, b, hab, hs⟩ := chain_tamper_needs_collision sealOf g c i e hi hne hv hv'
  exact hab (hinj p a b hs)

theorem chainHead_snoc (sealOf : H → E → H) (g : H) (es : List E) (e : E) :
    chainHead sealOf g (es ++ [e]) = sealOf (chainHead sealOf g es) e := by
  simp [chainHead, List.foldl_append]

/-- The head pins down the whole history: two lists of entries with the same head are the same
list, when the seal never repeats (`hinj`) and never lands back on genesis (`hg`). -/
theorem chain_head_injective (sealOf : H → E → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (xs ys : List E) (h : chainHead sealOf g xs = chainHead sealOf g ys) : xs = ys := by
  have key : ∀ rx ry : List E,
      chainHead sealOf g rx.reverse = chainHead sealOf g ry.reverse → rx = ry := by
    intro rx
    induction rx with
    | nil =>
      intro ry h
      cases ry with
      | nil => rfl
      | cons y ry =>
        rw [List.reverse_cons, chainHead_snoc] at h
        exact absurd h.symm (hg _ _)
    | cons x rx ih =>
      intro ry h
      cases ry with
      | nil =>
        rw [List.reverse_cons, chainHead_snoc] at h
        exact absurd h (hg _ _)
      | cons y ry =>
        rw [List.reverse_cons, chainHead_snoc, List.reverse_cons, chainHead_snoc] at h
        obtain ⟨hp, he⟩ := hinj _ _ _ _ h
        rw [he, ih ry hp]
  have := key xs.reverse ys.reverse (by simpa using h)
  simpa using congrArg List.reverse this

end chain

/-! ## timeout: give work a time limit

Two models, for the two things that can go wrong.

1. **By the clock.** The work either never finishes, or finishes at some time `t` with a result or
   with its own error. `timeoutAt ms run` is what the caller gets under a limit of `ms`.
2. **By arrival.** The work and the timer are two events that arrive in some order, possibly more
   than once. `settle` is the `settled` flag every implementation carries: the first arrival wins.

What is not modelled: the real clock, and whether the abandoned work stops. It does not stop.
A tie (`t = ms`) is counted as too late here; real implementations may go either way. -/

section timeout
variable {ε : Type u}

/-- What a caller of `timeout` can get. -/
inductive Outcome (ε : Type u) (α : Type v) where
  | value (a : α)        -- the work's result
  | failed (e : ε)       -- the work's own error
  | timedOut             -- this brick's TimeoutError
  deriving DecidableEq

/-- How the work behaves if left alone: `none` is "never finishes"; `some (t, r)` is "finishes at
time `t` with `r`", where `r` is its result or its own error. -/
abbrev Run (ε : Type u) (α : Type v) := Option (Nat × Except ε α)

/-- Is the work started at all? Only when the limit is positive. -/
def timeoutStarts (ms : Int) : Bool := decide (0 < ms)

/-- The outcome by the clock. -/
def timeoutAt (ms : Int) (run : Run ε α) : Outcome ε α :=
  if ms ≤ 0 then .timedOut
  else match run with
    | none => .timedOut
    | some (t, r) =>
      if (t : Int) < ms then (match r with | .ok a => .value a | .error e => .failed e)
      else .timedOut

/-- A limit of zero or less fails at once, whatever the work would have done... -/
theorem timeout_nonpositive (ms : Int) (h : ms ≤ 0) (run : Run ε α) :
    timeoutAt ms run = .timedOut := by
  simp [timeoutAt, h]

/-- ...and the work is not even started. -/
theorem timeout_nonpositive_not_started (ms : Int) (h : ms ≤ 0) : timeoutStarts ms = false := by
  simp [timeoutStarts]; omega

/-- Work that finishes in time: the caller gets its result, unchanged. -/
theorem timeout_in_time_value (ms : Int) (t : Nat) (a : α) (h : (t : Int) < ms) :
    timeoutAt ms (some (t, (.ok a : Except ε α))) = .value a := by
  have : ¬ ms ≤ 0 := by omega
  simp [timeoutAt, this, h]

/-- Work that fails in time: the caller gets the work's own error, unchanged. It is never turned
into a timeout, whatever kind of error it is. -/
theorem timeout_in_time_own_error (ms : Int) (t : Nat) (e : ε) (h : (t : Int) < ms) :
    timeoutAt ms (some (t, (.error e : Except ε α))) = .failed e := by
  have : ¬ ms ≤ 0 := by omega
  simp [timeoutAt, this, h]

/-- Work that would finish too late: the caller gets a timeout, and the late result is dropped. -/
theorem timeout_late (ms : Int) (t : Nat) (r : Except ε α) (h : ms ≤ (t : Int)) :
    timeoutAt ms (some (t, r)) = .timedOut := by
  by_cases h0 : ms ≤ 0
  · simp [timeoutAt, h0]
  · have : ¬ (t : Int) < ms := by omega
    simp [timeoutAt, h0, this]

/-- Work that never finishes: the caller still gets an answer. -/
theorem timeout_never (ms : Int) : timeoutAt ms (none : Run ε α) = .timedOut := by
  by_cases h0 : ms ≤ 0 <;> simp [timeoutAt, h0]

/-- A value is never invented: if the caller got `a`, the work really produced `a`, in time. -/
theorem timeout_value_sound (ms : Int) (run : Run ε α) (a : α) (h : timeoutAt ms run = .value a) :
    ∃ t : Nat, run = some (t, .ok a) ∧ (t : Int) < ms := by
  unfold timeoutAt at h
  by_cases h0 : ms ≤ 0
  · simp [h0] at h
  · cases run with
    | none => simp [h0] at h
    | some p =>
      obtain ⟨t, r⟩ := p
      by_cases ht : (t : Int) < ms
      · cases r with
        | ok b => simp [h0, ht] at h; exact ⟨t, by rw [h], ht⟩
        | error e => simp [h0, ht] at h
      · simp [h0, ht] at h

/-- An error is never invented either: a reported failure is the work's own, in time. -/
theorem timeout_failure_sound (ms : Int) (run : Run ε α) (e : ε) (h : timeoutAt ms run = .failed e) :
    ∃ t : Nat, run = some (t, .error e) ∧ (t : Int) < ms := by
  unfold timeoutAt at h
  by_cases h0 : ms ≤ 0
  · simp [h0] at h
  · cases run with
    | none => simp [h0] at h
    | some p =>
      obtain ⟨t, r⟩ := p
      by_cases ht : (t : Int) < ms
      · cases r with
        | ok b => simp [h0, ht] at h
        | error e' => simp [h0, ht] at h; exact ⟨t, by rw [h], ht⟩
      · simp [h0, ht] at h

/-- So a timeout is reported exactly when the limit is not positive, the work never finishes,
or it finishes too late. Never because of what kind of error the work raised. -/
theorem timeout_timedOut_iff (ms : Int) (run : Run ε α) :
    timeoutAt ms run = .timedOut ↔
      ms ≤ 0 ∨ run = none ∨ ∃ t r, run = some (t, r) ∧ ms ≤ (t : Int) := by
  constructor
  · intro h
    by_cases h0 : ms ≤ 0
    · exact Or.inl h0
    · cases run with
      | none => exact Or.inr (Or.inl rfl)
      | some p =>
        obtain ⟨t, r⟩ := p
        by_cases ht : (t : Int) < ms
        · cases r <;> simp [timeoutAt, h0, ht] at h
        · exact Or.inr (Or.inr ⟨t, r, rfl, by omega⟩)
  · rintro (h0 | hn | ⟨t, r, hr, ht⟩)
    · exact timeout_nonpositive ms h0 run
    · rw [hn]; exact timeout_never ms
    · rw [hr]; exact timeout_late ms t r ht

/-- A wider limit never takes an answer away: what came back in time under `ms` comes back
the same under any larger limit. -/
theorem timeout_wider_keeps_answer (ms ms' : Int) (hle : ms ≤ ms') (run : Run ε α)
    (h : timeoutAt ms run ≠ .timedOut) : timeoutAt ms' run = timeoutAt ms run := by
  by_cases h0 : ms ≤ 0
  · exact absurd (timeout_nonpositive ms h0 run) h
  · cases run with
    | none => exact absurd (timeout_never ms) h
    | some p =>
      obtain ⟨t, r⟩ := p
      by_cases ht : (t : Int) < ms
      · have h0' : ¬ ms' ≤ 0 := by omega
        have ht' : (t : Int) < ms' := by omega
        simp [timeoutAt, h0, ht, h0', ht']
      · exact absurd (timeout_late ms t r (by omega)) h

/-- The `settled` flag: once there is an outcome, a later arrival changes nothing. -/
def settle (state : Option (Outcome ε α)) (arrival : Outcome ε α) : Option (Outcome ε α) :=
  match state with
  | none => some arrival
  | some o => some o

/-- Feed the arrivals, in the order they come, through the flag. -/
def settleAll (arrivals : List (Outcome ε α)) : Option (Outcome ε α) :=
  arrivals.foldl settle none

theorem settle_some_stays (o : Outcome ε α) (arrivals : List (Outcome ε α)) :
    arrivals.foldl settle (some o) = some o := by
  induction arrivals with
  | nil => rfl
  | cons x xs ih => simpa [List.foldl, settle] using ih

/-- One outcome: the first arrival wins, whatever arrives afterwards and however often. -/
theorem settle_first_wins (first : Outcome ε α) (later : List (Outcome ε α)) :
    settleAll (first :: later) = some first := by
  simp [settleAll, List.foldl, settle, settle_some_stays]

/-- Never neither: as soon as anything has arrived, there is an outcome. -/
theorem settle_some_of_nonempty (arrivals : List (Outcome ε α)) (h : arrivals ≠ []) :
    ∃ o, settleAll arrivals = some o := by
  cases arrivals with
  | nil => exact absurd rfl h
  | cons x xs => exact ⟨x, settle_first_wins x xs⟩

/-- Never both: more arrivals after the outcome leave it as it was. This is the late result
that must not overwrite a timeout, and the late timer that must not overwrite a result. -/
theorem settle_late_arrivals_ignored (arrivals more : List (Outcome ε α)) (h : arrivals ≠ []) :
    settleAll (arrivals ++ more) = settleAll arrivals := by
  cases arrivals with
  | nil => exact absurd rfl h
  | cons x xs => rw [List.cons_append, settle_first_wins, settle_first_wins]

end timeout

end Uncode.L1
