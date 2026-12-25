import Uncode.Level0

/-!
# uncode.it, level 1, proved: 22 of its 23 bricks, starting with tap and memo

The one brick not here is signature: it rests on mathematics these proofs do not reach, and is
checked against the official test vectors instead.

Ten bricks here are also proved to be level 0 bricks combined (the theorems marked "Built from
level 0"): tap, pipe, map, filter, select, split, join, if-then, guard and loop. The others are
modelled directly and use nothing from level 0.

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

/-- Built from level 0: a tap is `converge` of `pair`, `identity` and the effect. The value goes
through identity, which is why it comes out untouched. -/
theorem tap_is_converge_of_identity_and_effect (effect : α → List String) :
    tap effect = Uncode.L0.converge Uncode.L0.pair Uncode.L0.identity effect := rfl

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

/-- After a call the answer is in the cache, so asking again does not compute again. -/
theorem memo_remembers (f : α → β) (cache : List (α × β)) (h : Honest f cache) (a : α) :
    lookup a (memoCall f cache a).2 = some (f a) := by
  unfold memoCall
  split
  · rename_i b hl; rw [hl, lookup_honest f cache h a b hl]
  · simp [lookup]

/-- A call forgets nothing that was already in the cache. -/
theorem memo_forgets_nothing (f : α → β) (cache : List (α × β)) (a k : α) (v : β)
    (hk : lookup k cache = some v) : lookup k (memoCall f cache a).2 = some v := by
  unfold memoCall
  split
  · exact hk
  · rename_i hl
    have hne : a ≠ k := fun e => by rw [e, hk] at hl; cases hl
    simp [lookup, hne, hk]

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

theorem chain_build_append (sealOf : H → E → H) (g : H) (xs ys : List E) :
    chainBuild sealOf g (xs ++ ys) = chainBuild sealOf g xs ++ chainBuild sealOf (chainHead sealOf g xs) ys := by
  induction xs generalizing g with
  | nil => rfl
  | cons x xs ih => simp [chainBuild, chainHead, ih]

/-- A link of a chain says where it stands: its `prev` is the head of the entries before it. -/
theorem chain_link_stands_after_its_prev (sealOf : H → E → H) (g : H) (es : List E) (l : Link H E)
    (h : l ∈ chainBuild sealOf g es) :
    ∃ before after, es = before ++ l.entry :: after ∧ l.prev = chainHead sealOf g before := by
  induction es generalizing g with
  | nil => cases h
  | cons e es ih =>
    rcases List.mem_cons.mp h with rfl | h
    · exact ⟨[], es, rfl, rfl⟩
    · obtain ⟨before, after, he, hp⟩ := ih _ h
      exact ⟨e :: before, after, by rw [he]; rfl, hp⟩

/-- (25 Dec 2026) Links taken out of a chain, moved or repeated break it: a chain that verifies and is made only
of links of another that verifies is that other one with its tail cut, or whole. No head is needed
to see it; to see a cut tail, one is. -/
theorem chain_only_the_tail_can_go (sealOf : H → E → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (c c' : List (Link H E)) (hv : chainValid sealOf g c) (hv' : chainValid sealOf g c')
    (hsub : ∀ l ∈ c', l ∈ c) : c' <+: c := by
  have hc := chain_valid_is_build sealOf g c hv
  have hc' := chain_valid_is_build sealOf g c' hv'
  rcases List.eq_nil_or_concat (c'.map Link.entry) with hnil | ⟨before, e, hlast⟩
  · rw [List.map_eq_nil_iff.mp hnil]; exact List.nil_prefix
  · rw [List.concat_eq_append] at hlast
    rw [hlast, chain_build_append] at hc'
    have hin : (⟨e, chainHead sealOf g before, sealOf (chainHead sealOf g before) e⟩ : Link H E) ∈ c' := by
      rw [hc']; simp [chainBuild]
    have hin := hsub _ hin
    rw [hc] at hin
    obtain ⟨before', after, hes, hp⟩ := chain_link_stands_after_its_prev sealOf g _ _ hin
    have hb := chain_head_injective sealOf hinj g hg _ _ hp
    subst hb
    rw [hc, hc', hes, show before ++ e :: after = (before ++ [e]) ++ after by simp, chain_build_append sealOf g (before ++ [e]),
      chain_build_append sealOf g before]
    exact List.prefix_append _ _

/-- A stamp kept earlier pins the log up to it: a chain that verifies and holds, anywhere, the head
that the log `es` once had starts with that log, link for link. What came after it is not pinned. -/
theorem chain_kept_stamp_pins_the_log_before_it (sealOf : H → E → H)
    (hinj : ∀ p q a b, sealOf p a = sealOf q b → p = q ∧ a = b) (g : H) (hg : ∀ p a, sealOf p a ≠ g)
    (es : List E) (c : List (Link H E)) (hv : chainValid sealOf g c) (l : Link H E) (hl : l ∈ c)
    (hs : l.sealed = chainHead sealOf g es) : ∃ rest, c = chainBuild sealOf g es ++ rest := by
  have split : ∀ (c : List (Link H E)) (g' : H), chainValid sealOf g' c → l ∈ c →
      ∃ xs rest, c = chainBuild sealOf g' xs ++ rest ∧ chainHead sealOf g' xs = l.sealed := by
    intro c
    induction c with
    | nil => intro _ _ hl; cases hl
    | cons k c ih =>
      intro g' hv hl
      obtain ⟨hp, hk, hr⟩ := hv
      cases k with
      | mk entry prev sl =>
        simp only at hp hk hr
        subst hp; subst hk
        cases hl with
        | head => exact ⟨[entry], c, rfl, rfl⟩
        | tail _ hl =>
          obtain ⟨xs, rest, hc, hh⟩ := ih _ hr hl
          exact ⟨entry :: xs, rest, by rw [hc]; rfl, hh⟩
  obtain ⟨xs, rest, hc, hh⟩ := split c g hv hl
  rw [chain_head_injective sealOf hinj g hg xs es (hh.trans hs)] at hc
  exact ⟨rest, hc⟩

end chain

/-! ## timeout: give work a time limit

Two models, for the two things that can go wrong.

1. **By the clock.** The work either never finishes, or finishes at some time `t` with a result or
   with its own error. `timeoutAt ms run` is what the caller gets under a limit of `ms`.
2. **By arrival.** The work and the timer are two events that arrive in some order, possibly more
   than once. `settle` is the `settled` flag every implementation carries: the first arrival wins.

What is not modelled: the real clock, and whether work that is told to stop does so. No language can
make a plain function stop that never looks.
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

/-- Is the work told to stop? At the limit, when it was started and has not ended by then. -/
def timeoutTold (ms : Int) (run : Run ε α) : Bool :=
  timeoutStarts ms && match run with
    | none => true
    | some (t, _) => decide (ms ≤ (t : Int))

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

/-- **At the limit the work is told to stop**: it is told exactly when it was started and the caller
got a timeout. So work that ends in time is never told, and a timeout never leaves running work
untold. -/
theorem timeout_told_iff (ms : Int) (run : Run ε α) :
    timeoutTold ms run = true ↔ timeoutStarts ms = true ∧ timeoutAt ms run = .timedOut := by
  rw [timeout_timedOut_iff]
  rcases run with _ | ⟨t, r⟩ <;> simp [timeoutTold, timeoutStarts] <;> omega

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

/-! ## retry: try again when the work fails

The work is modelled by what each attempt would give: `outs k` is the outcome of attempt `k`
(attempts count from 1), a result or an error. `should e k` is the caller's "is it worth trying
again after error `e` on attempt `k`?". `retryRun` returns the outcome and how many attempts
were made.

What is not modelled: the real clock (the waits are numbers), and work whose outcome depends on
when it is tried. -/

section retry
variable {ε : Type u}

/-- From attempt `k`, with `fuel` further attempts allowed after it. -/
def retryFrom (should : ε → Nat → Bool) (outs : Nat → Except ε α) : Nat → Nat → Except ε α × Nat
  | 0, k => (outs k, k)
  | fuel + 1, k =>
    match outs k with
    | .ok a => (.ok a, k)
    | .error e => if should e k then retryFrom should outs fuel (k + 1) else (.error e, k)

/-- `retry` with a limit of `max` attempts. A limit below 1 still makes one attempt. -/
def retryRun (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α) : Except ε α × Nat :=
  retryFrom should outs (max - 1) 1

/-- The attempts made lie between the first one and the last one allowed. -/
theorem retryFrom_attempts (should : ε → Nat → Bool) (outs : Nat → Except ε α) (fuel k : Nat) :
    k ≤ (retryFrom should outs fuel k).2 ∧ (retryFrom should outs fuel k).2 ≤ k + fuel := by
  induction fuel generalizing k with
  | zero => simp [retryFrom]
  | succ n ih =>
    unfold retryFrom
    cases h : outs k with
    | ok a => simp
    | error e =>
      by_cases hs : should e k
      · simp only [hs, if_true]
        have := ih (k + 1)
        omega
      · simp [hs]

/-- At least one attempt is always made, and never more than the limit. -/
theorem retry_attempts_bounds (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α) :
    1 ≤ (retryRun max should outs).2 ∧ (1 ≤ max → (retryRun max should outs).2 ≤ max) := by
  have h := retryFrom_attempts should outs (max - 1) 1
  unfold retryRun
  exact ⟨h.1, fun hm => by omega⟩

/-- A limit of zero is treated as one: exactly one attempt. -/
theorem retry_limit_zero_attempts (should : ε → Nat → Bool) (outs : Nat → Except ε α) :
    (retryRun 0 should outs).2 = 1 := rfl

/-- What comes out is the outcome of the last attempt made: a result is never invented, and an
error is the last attempt's own, not an earlier one. -/
theorem retryFrom_result_is_last (should : ε → Nat → Bool) (outs : Nat → Except ε α) (fuel k : Nat) :
    (retryFrom should outs fuel k).1 = outs (retryFrom should outs fuel k).2 := by
  induction fuel generalizing k with
  | zero => simp [retryFrom]
  | succ n ih =>
    unfold retryFrom
    cases h : outs k with
    | ok a => simp [h]
    | error e =>
      by_cases hs : should e k
      · simp only [hs, if_true]; exact ih (k + 1)
      · simp [hs, h]

theorem retry_result_is_last (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α) :
    (retryRun max should outs).1 = outs (retryRun max should outs).2 :=
  retryFrom_result_is_last should outs (max - 1) 1

/-- Every attempt before the last one failed, with an error the caller said was worth retrying.
So the first success wins: no attempt is ever made after one that succeeded. -/
theorem retryFrom_earlier_failed (should : ε → Nat → Bool) (outs : Nat → Except ε α) (fuel k j : Nat)
    (hk : k ≤ j) (hj : j < (retryFrom should outs fuel k).2) :
    ∃ e, outs j = .error e ∧ should e j = true := by
  induction fuel generalizing k with
  | zero => simp [retryFrom] at hj; omega
  | succ n ih =>
    unfold retryFrom at hj
    cases h : outs k with
    | ok a => simp [h] at hj; omega
    | error e =>
      by_cases hs : should e k
      · simp only [h, hs, if_true] at hj
        rcases Nat.eq_or_lt_of_le hk with heq | hlt
        · subst heq; exact ⟨e, h, hs⟩
        · exact ih (k + 1) hlt hj
      · simp [h, hs] at hj; omega

theorem retry_earlier_failed (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α) (j : Nat)
    (h1 : 1 ≤ j) (hj : j < (retryRun max should outs).2) :
    ∃ e, outs j = .error e ∧ should e j = true :=
  retryFrom_earlier_failed should outs (max - 1) 1 j h1 hj

/-- Work that succeeds on the first attempt is run once. -/
theorem retry_first_success (max : Nat) (should : ε → Nat → Bool) (outs : Nat → Except ε α) (a : α)
    (h : outs 1 = .ok a) : retryRun max should outs = (.ok a, 1) := by
  unfold retryRun
  cases hm : max - 1 with
  | zero => simp [retryFrom, h]
  | succ n => simp [retryFrom, h]

/-- A limit of one, or of zero, is the work itself, run once. -/
theorem retry_limit_one (should : ε → Nat → Bool) (outs : Nat → Except ε α) :
    retryRun 1 should outs = (outs 1, 1) ∧ retryRun 0 should outs = (outs 1, 1) := by
  constructor <;> rfl

/-- When an error comes out, it is for one of two reasons only: the attempts ran out, or the
caller said not to try again. -/
theorem retryFrom_error_reason (should : ε → Nat → Bool) (outs : Nat → Except ε α) (fuel k : Nat) (e : ε)
    (h : (retryFrom should outs fuel k).1 = .error e) :
    (retryFrom should outs fuel k).2 = k + fuel ∨ should e (retryFrom should outs fuel k).2 = false := by
  induction fuel generalizing k with
  | zero => left; simp [retryFrom]
  | succ n ih =>
    unfold retryFrom at h ⊢
    cases ho : outs k with
    | ok a => simp [ho] at h
    | error e' =>
      by_cases hs : should e' k
      · simp only [ho, hs, if_true] at h ⊢
        rcases ih (k + 1) h with hfull | hstop
        · left; omega
        · right; exact hstop
      · simp only [ho, hs] at h ⊢
        right
        simp at h ⊢
        subst h
        simpa using hs

/-- When the caller says "do not retry" on attempt `k`, that is the last attempt: no wait, no more. -/
theorem retryFrom_stops_when_told (should : ε → Nat → Bool) (outs : Nat → Except ε α) (fuel k : Nat) (e : ε)
    (ho : outs k = .error e) (hs : should e k = false) :
    retryFrom should outs fuel k = (.error e, k) := by
  cases fuel with
  | zero => simp [retryFrom, ho]
  | succ n => simp [retryFrom, ho, hs]

/-- Work that always fails, with a caller that always retries: starting at attempt `k` with `fuel`
attempts left, the last attempt is number `k + fuel` (from attempt 0 with `max` left, that is
`max`). -/
theorem retryFrom_all_fail (should : ε → Nat → Bool) (outs : Nat → Except ε α) (fuel k : Nat)
    (h : ∀ j, ∃ e, outs j = .error e ∧ should e j = true) :
    (retryFrom should outs fuel k).2 = k + fuel := by
  induction fuel generalizing k with
  | zero => simp [retryFrom]
  | succ n ih =>
    obtain ⟨e, ho, hs⟩ := h k
    unfold retryFrom
    simp only [ho, hs, if_true]
    rw [ih (k + 1)]; omega

/-- The waits. One between two attempts, none after the last: `attempts - 1` of them. -/
inductive Backoff where
  | fixed | linear | exponential

/-- The wait after attempt `k` (counting from 1), for a base delay. -/
def waitAfter (b : Backoff) (base k : Nat) : Nat :=
  match b with
  | .fixed => base
  | .linear => base * k
  | .exponential => base * 2 ^ (k - 1)

/-- All the waits of a run that made `attempts` attempts. -/
def waits (b : Backoff) (base attempts : Nat) : List Nat :=
  (List.range (attempts - 1)).map (fun i => waitAfter b base (i + 1))

theorem waits_count (b : Backoff) (base attempts : Nat) :
    (waits b base attempts).length = attempts - 1 := by
  simp [waits]

/-- One attempt means no waiting at all. -/
theorem waits_none_for_one_attempt (b : Backoff) (base : Nat) : waits b base 1 = [] := rfl

/-- The first wait is the base delay, under every strategy. -/
theorem waitAfter_first (b : Backoff) (base : Nat) : waitAfter b base 1 = base := by
  cases b <;> simp [waitAfter]

/-- Exponential waits double each time. -/
theorem waitAfter_exponential_doubles (base k : Nat) (hk : 1 ≤ k) :
    waitAfter .exponential base (k + 1) = 2 * waitAfter .exponential base k := by
  simp only [waitAfter]
  have : k + 1 - 1 = (k - 1) + 1 := by omega
  rw [this, Nat.pow_succ]
  rw [Nat.mul_comm (2 ^ (k - 1)) 2, ← Nat.mul_assoc, Nat.mul_comm base 2, Nat.mul_assoc]

private theorem sum_range_map_succ (f : Nat → Nat) (n : Nat) :
    ((List.range (n + 1)).map f).sum = ((List.range n).map f).sum + f n := by
  rw [List.range_succ, List.map_append, List.sum_append]
  simp

/-- Total time spent waiting with a fixed delay. -/
theorem waits_total_fixed (base attempts : Nat) :
    (waits .fixed base attempts).sum = base * (attempts - 1) := by
  unfold waits
  induction (attempts - 1) with
  | zero => simp
  | succ n ih => rw [sum_range_map_succ, ih]; simp [waitAfter, Nat.mul_succ]

/-- Total time spent waiting with exponential backoff: one base delay short of the next wait. -/
theorem waits_total_exponential (base attempts : Nat) :
    (waits .exponential base attempts).sum + base = base * 2 ^ (attempts - 1) := by
  unfold waits
  induction (attempts - 1) with
  | zero => simp
  | succ n ih =>
    rw [sum_range_map_succ]
    simp only [waitAfter, Nat.add_sub_cancel] at ih ⊢
    have h2 : base * 2 ^ (n + 1) = base * 2 ^ n + base * 2 ^ n := by
      rw [Nat.pow_succ, ← Nat.mul_assoc, Nat.mul_two]
    omega

end retry

/-! ## fallback and try-catch: what to do when the work fails

Both are modelled by outcomes, as retry is. For one input, each function of a fallback gives a
result or an error; `fallbackFrom o rest` is what the caller gets from the first function's
outcome `o` and the outcomes of the others, with how many functions were run.
`tryCatch o handler` is the outcome of the work, with the handler applied to an error.

What is not modelled: functions that change their input, and work that fails later, after it has
already handed back something that looks like a result (a promise that rejects). -/

section fallback
variable {ε : Type u}

/-- The outcome and the number of functions run. -/
def fallbackFrom (o : Except ε α) : List (Except ε α) → Except ε α × Nat
  | [] => (o, 1)
  | o' :: rest =>
    match o with
    | .ok a => (.ok a, 1)
    | .error _ => ((fallbackFrom o' rest).1, (fallbackFrom o' rest).2 + 1)

/-- A fallback of one function is that function. -/
theorem fallback_single (o : Except ε α) : fallbackFrom o [] = (o, 1) := rfl

/-- If the first function succeeds, its result comes out and nothing else is run. -/
theorem fallback_first_success (a : α) (rest : List (Except ε α)) :
    fallbackFrom (.ok a : Except ε α) rest = (.ok a, 1) := by
  cases rest <;> rfl

/-- If the first function fails, the answer is that of the fallback over the others. -/
theorem fallback_first_fails (e : ε) (o' : Except ε α) (rest : List (Except ε α)) :
    (fallbackFrom (.error e) (o' :: rest)).1 = (fallbackFrom o' rest).1 := rfl

/-- At least one function is run, and never more than there are. -/
theorem fallback_runs_bounds (o : Except ε α) (rest : List (Except ε α)) :
    1 ≤ (fallbackFrom o rest).2 ∧ (fallbackFrom o rest).2 ≤ rest.length + 1 := by
  induction rest generalizing o with
  | nil => simp [fallbackFrom]
  | cons o' rest ih =>
    cases o with
    | ok a => simp [fallbackFrom]
    | error e =>
      have := ih o'
      simp only [fallbackFrom, List.length_cons]
      omega

/-- Every function run before the last one failed: the first success wins. -/
theorem fallback_earlier_failed (o : Except ε α) (rest : List (Except ε α)) :
    ∀ x ∈ (o :: rest).take ((fallbackFrom o rest).2 - 1), ∃ e, x = .error e := by
  induction rest generalizing o with
  | nil => simp [fallbackFrom]
  | cons o' rest ih =>
    cases o with
    | ok a => simp [fallbackFrom]
    | error e =>
      intro x hx
      simp only [fallbackFrom, Nat.add_sub_cancel] at hx
      have hb := (fallback_runs_bounds o' rest).1
      have hk : (fallbackFrom o' rest).2 = ((fallbackFrom o' rest).2 - 1) + 1 := by omega
      rw [hk, List.take_succ_cons] at hx
      rcases List.mem_cons.mp hx with h | h
      · exact ⟨e, h⟩
      · exact ih o' x h

/-- What comes out is the outcome of the last function run: never an invented result, and when
all fail, the last error, not the first. -/
theorem fallback_result_is_last_run (o : Except ε α) (rest : List (Except ε α)) :
    ((o :: rest).take (fallbackFrom o rest).2).getLast? = some (fallbackFrom o rest).1 := by
  induction rest generalizing o with
  | nil => simp [fallbackFrom]
  | cons o' rest ih =>
    cases o with
    | ok a => simp [fallbackFrom]
    | error e =>
      simp only [fallbackFrom, List.take_succ_cons]
      have hb := (fallback_runs_bounds o' rest).1
      have hne : (o' :: rest).take (fallbackFrom o' rest).2 ≠ [] := by
        intro h
        have := congrArg List.length h
        simp at this
        omega
      rw [List.getLast?_cons_of_ne_nil hne]
      exact ih o'

/-- When every function fails, all of them were run. -/
theorem fallback_all_fail_runs_all (o : Except ε α) (rest : List (Except ε α))
    (h : ∀ x ∈ o :: rest, ∃ e, x = .error e) : (fallbackFrom o rest).2 = rest.length + 1 := by
  induction rest generalizing o with
  | nil => rfl
  | cons o' rest ih =>
    obtain ⟨e, he⟩ := h o (List.mem_cons_self ..)
    subst he
    simp only [fallbackFrom, List.length_cons]
    rw [ih o' (fun x hx => h x (List.mem_cons_of_mem _ hx))]

/-- The fallback succeeds exactly when at least one of its functions does. -/
theorem fallback_succeeds_iff (o : Except ε α) (rest : List (Except ε α)) :
    (∃ a, (fallbackFrom o rest).1 = .ok a) ↔ ∃ a, (.ok a : Except ε α) ∈ o :: rest := by
  induction rest generalizing o with
  | nil =>
    simp only [fallbackFrom, List.mem_singleton]
    constructor
    · rintro ⟨a, h⟩; exact ⟨a, h.symm⟩
    · rintro ⟨a, h⟩; exact ⟨a, h.symm⟩
  | cons o' rest ih =>
    cases o with
    | ok a =>
      simp only [fallbackFrom]
      exact ⟨fun _ => ⟨a, List.mem_cons_self ..⟩, fun _ => ⟨a, rfl⟩⟩
    | error e =>
      simp only [fallbackFrom]
      rw [ih o']
      constructor
      · rintro ⟨a, h⟩; exact ⟨a, List.mem_cons_of_mem _ h⟩
      · rintro ⟨a, h⟩
        rcases List.mem_cons.mp h with h | h
        · cases h
        · exact ⟨a, h⟩

/-- try-catch: a result passes through; an error goes to the handler, whose outcome comes out. -/
def tryCatch {ε' : Type u} (o : Except ε α) (handler : ε → Except ε' α) : Except ε' α :=
  match o with
  | .ok a => .ok a
  | .error e => handler e

/-- How many times the handler runs: once on failure, never on success. -/
def tryCatchHandlerRuns (o : Except ε α) : Nat :=
  match o with
  | .ok _ => 0
  | .error _ => 1

theorem tryCatch_success_passes_through {ε' : Type u} (a : α) (handler : ε → Except ε' α) :
    tryCatch (.ok a) handler = .ok a ∧ tryCatchHandlerRuns (.ok a : Except ε α) = 0 := ⟨rfl, rfl⟩

/-- On failure the caller gets exactly what the handler gives for that error, including the
handler's own failure: a handler that fails is not hidden. -/
theorem tryCatch_failure_gives_handler {ε' : Type u} (e : ε) (handler : ε → Except ε' α) :
    tryCatch (.error e : Except ε α) handler = handler e ∧ tryCatchHandlerRuns (.error e : Except ε α) = 1 :=
  ⟨rfl, rfl⟩

/-- A handler that passes the error on changes nothing. -/
theorem tryCatch_rethrow_is_identity (o : Except ε α) : tryCatch o (fun e => .error e) = o := by
  cases o <;> rfl

/-- A handler that always recovers means the call never fails. -/
theorem tryCatch_total_handler_never_fails {ε' : Type u} (o : Except ε α) (recover : ε → α) :
    ∃ a, tryCatch o (fun e => (.ok (recover e) : Except ε' α)) = .ok a := by
  cases o with
  | ok a => exact ⟨a, rfl⟩
  | error e => exact ⟨recover e, rfl⟩

/-- A fallback of two functions is a try-catch whose handler ignores the error and runs the second. -/
theorem fallback_two_is_tryCatch (o o' : Except ε α) :
    (fallbackFrom o [o']).1 = tryCatch o (fun _ => o') := by
  cases o <;> rfl

/-- Retry is a fallback onto the same work again: with a caller that always retries, `n + 1`
attempts give what a fallback over those attempts' outcomes gives, after as many runs. -/
theorem retry_is_fallback_over_attempts (outs : Nat → Except ε α) (fuel k : Nat) :
    (retryFrom (fun _ _ => true) outs fuel k).1
        = (fallbackFrom (outs k) ((List.range fuel).map (fun i => outs (k + 1 + i)))).1
      ∧ (retryFrom (fun _ _ => true) outs fuel k).2 + 1
        = k + (fallbackFrom (outs k) ((List.range fuel).map (fun i => outs (k + 1 + i)))).2 := by
  induction fuel generalizing k with
  | zero => simp [retryFrom, fallbackFrom]
  | succ n ih =>
    have hr : (List.range (n + 1)).map (fun i => outs (k + 1 + i))
        = outs (k + 1) :: (List.range n).map (fun i => outs (k + 1 + 1 + i)) := by
      rw [List.range_succ_eq_map, List.map_cons, List.map_map]
      congr 1
      apply List.map_congr_left
      intro i _
      simp only [Function.comp]
      congr 1
      omega
    rw [hr]
    unfold retryFrom
    cases ho : outs k with
    | ok a => simp [fallbackFrom]
    | error e =>
      simp only [if_true, fallbackFrom]
      obtain ⟨h1, h2⟩ := ih (k + 1)
      exact ⟨h1, by omega⟩

end fallback

/-! ## race: several pieces of work at once, the first to finish wins

Each piece of work is a `Run`, as for timeout: `none` if it never finishes, or the time it
finishes and what it gives. `raceOutcome` is the plain race (first to finish, result or error).
`raceSettled` is the variant that waits for the first success.

An outcome of `none` means the race itself never ends. Ties go to the work listed first here;
real implementations may go either way. What is not modelled: the losers, which keep running. -/

section race
variable {ε : Type u} {β : Type v}

/-- The entry with the smallest time; on a tie, the one listed first. -/
def earliest : List (Nat × β) → Option (Nat × β)
  | [] => none
  | x :: xs =>
    match earliest xs with
    | none => some x
    | some y => some (if y.1 < x.1 then y else x)

/-- The entry with the largest time; on a tie, the one listed last. -/
def latest : List (Nat × β) → Option (Nat × β)
  | [] => none
  | x :: xs =>
    match latest xs with
    | none => some x
    | some y => some (if y.1 < x.1 then x else y)

theorem earliest_none_iff (l : List (Nat × β)) : earliest l = none ↔ l = [] := by
  cases l with
  | nil => simp [earliest]
  | cons x xs => cases h : earliest xs <;> simp [earliest, h]

theorem earliest_mem (l : List (Nat × β)) (w : Nat × β) (h : earliest l = some w) : w ∈ l := by
  induction l generalizing w with
  | nil => simp [earliest] at h
  | cons x xs ih =>
    cases hx : earliest xs with
    | none => simp [earliest, hx] at h; subst h; exact List.mem_cons_self ..
    | some y =>
      simp only [earliest, hx, Option.some.injEq] at h
      by_cases hlt : y.1 < x.1
      · simp only [hlt, if_true] at h; subst h; exact List.mem_cons_of_mem _ (ih y hx)
      · simp only [hlt, if_false] at h; subst h; exact List.mem_cons_self ..

theorem earliest_le (l : List (Nat × β)) (w : Nat × β) (h : earliest l = some w) :
    ∀ x ∈ l, w.1 ≤ x.1 := by
  induction l generalizing w with
  | nil => simp [earliest] at h
  | cons x xs ih =>
    cases hx : earliest xs with
    | none =>
      simp [earliest, hx] at h; subst h
      have : xs = [] := (earliest_none_iff xs).mp hx
      subst this
      intro z hz; simp at hz; subst hz; exact Nat.le_refl _
    | some y =>
      simp only [earliest, hx, Option.some.injEq] at h
      have hy := ih y hx
      intro z hz
      by_cases hlt : y.1 < x.1
      · simp only [hlt, if_true] at h; subst h
        rcases List.mem_cons.mp hz with rfl | hz'
        · omega
        · exact hy z hz'
      · simp only [hlt, if_false] at h; subst h
        rcases List.mem_cons.mp hz with rfl | hz'
        · exact Nat.le_refl _
        · have := hy z hz'; omega

theorem latest_none_iff (l : List (Nat × β)) : latest l = none ↔ l = [] := by
  cases l with
  | nil => simp [latest]
  | cons x xs => cases h : latest xs <;> simp [latest, h]

/-- The work that has finished, with its finishing time. -/
def finished (runs : List (Run ε α)) : List (Nat × Except ε α) := runs.filterMap id

/-- The plain race: what the first to finish gives, a result or an error. -/
def raceOutcome (runs : List (Run ε α)) : Option (Except ε α) :=
  (earliest (finished runs)).map (·.2)

/-- The race never ends exactly when none of the work ever finishes. -/
theorem race_never_ends_iff (runs : List (Run ε α)) :
    raceOutcome runs = none ↔ ∀ r ∈ runs, r = none := by
  unfold raceOutcome finished
  rw [Option.map_eq_none_iff, earliest_none_iff, List.filterMap_eq_nil_iff]
  constructor
  · intro h r hr
    have := h r hr
    simpa using this
  · intro h r hr
    simp [h r hr]

/-- The winner is one of the pieces of work, with its own outcome: nothing is invented... -/
theorem race_winner_took_part (runs : List (Run ε α)) (o : Except ε α) (h : raceOutcome runs = some o) :
    ∃ t, some (t, o) ∈ runs := by
  unfold raceOutcome at h
  obtain ⟨w, hw, rfl⟩ := Option.map_eq_some_iff.mp h
  have hm := earliest_mem _ w hw
  unfold finished at hm
  obtain ⟨r, hr, hid⟩ := List.mem_filterMap.mp hm
  have hrw : r = some w := hid
  subst hrw
  exact ⟨w.1, hr⟩

/-- ...and nothing else finished before it. An error that comes first wins too: the plain race
does not wait for a success. -/
theorem race_winner_was_first (runs : List (Run ε α)) (w : Nat × Except ε α)
    (h : earliest (finished runs) = some w) : ∀ t o, some (t, o) ∈ runs → w.1 ≤ t := by
  intro t o hm
  have : (t, o) ∈ finished runs := by
    unfold finished
    exact List.mem_filterMap.mpr ⟨some (t, o), hm, rfl⟩
  exact earliest_le _ w h (t, o) this

/-- A race of one is that piece of work. -/
theorem race_single (r : Run ε α) : raceOutcome [r] = r.map (·.2) := by
  cases r <;> rfl

/-- The successes among the finished work, and the failures. -/
def successes (runs : List (Run ε α)) : List (Nat × α) :=
  (finished runs).filterMap (fun p => match p.2 with | .ok a => some (p.1, a) | .error _ => none)

def failures (runs : List (Run ε α)) : List (Nat × ε) :=
  (finished runs).filterMap (fun p => match p.2 with | .ok _ => none | .error e => some (p.1, e))

/-- The settled race: the first success. If there is none and all the work has finished, the
last failure. If there is none and some work never finishes, it never ends. -/
def raceSettled (runs : List (Run ε α)) : Option (Except ε α) :=
  match earliest (successes runs) with
  | some w => some (.ok w.2)
  | none => if runs.all Option.isSome then (latest (failures runs)).map (fun w => .error w.2) else none

/-- It succeeds exactly when at least one piece of work succeeds, whatever the others do:
fail first, fail later, or never finish. -/
theorem raceSettled_succeeds_iff (runs : List (Run ε α)) :
    (∃ a, raceSettled runs = some (.ok a)) ↔ successes runs ≠ [] := by
  unfold raceSettled
  cases h : earliest (successes runs) with
  | some w =>
    have : successes runs ≠ [] := fun hn => by rw [hn] at h; simp [earliest] at h
    simp [this]
  | none =>
    have hn : successes runs = [] := (earliest_none_iff _).mp h
    simp only [hn, ne_eq, not_true_eq_false, iff_false, not_exists]
    intro a
    by_cases hall : runs.all Option.isSome
    · simp only [hall, if_true]
      cases latest (failures runs) <;> simp
    · simp [hall]

/-- The success that comes out is the earliest one. -/
theorem raceSettled_is_earliest_success (runs : List (Run ε α)) (w : Nat × α)
    (h : earliest (successes runs) = some w) :
    raceSettled runs = some (.ok w.2) ∧ ∀ x ∈ successes runs, w.1 ≤ x.1 := by
  refine ⟨by simp [raceSettled, h], earliest_le _ w h⟩

/-- A failure comes out only when every piece of work has finished and none succeeded. -/
theorem raceSettled_fails_only_when_all_failed (runs : List (Run ε α)) (e : ε)
    (h : raceSettled runs = some (.error e)) :
    runs.all Option.isSome = true ∧ successes runs = [] := by
  unfold raceSettled at h
  cases hs : earliest (successes runs) with
  | some w => simp [hs] at h
  | none =>
    have hn : successes runs = [] := (earliest_none_iff _).mp hs
    by_cases hall : runs.all Option.isSome
    · exact ⟨hall, hn⟩
    · simp [hs, hall] at h

/-- With no success and one piece of work that never finishes, the settled race never ends. -/
theorem raceSettled_hangs (runs : List (Run ε α)) (hs : successes runs = [])
    (hn : runs.all Option.isSome = false) : raceSettled runs = none := by
  simp [raceSettled, hs, earliest, hn]

/-- If the plain race is won by a success, the settled race succeeds too. -/
theorem race_success_implies_settled_success (runs : List (Run ε α)) (a : α)
    (h : raceOutcome runs = some (.ok a)) : ∃ b, raceSettled runs = some (.ok b) := by
  rw [raceSettled_succeeds_iff]
  unfold raceOutcome at h
  obtain ⟨w, hw, hwa⟩ := Option.map_eq_some_iff.mp h
  have hm := earliest_mem _ w hw
  intro hn
  have : (w.1, a) ∈ successes runs := by
    unfold successes
    refine List.mem_filterMap.mpr ⟨w, hm, ?_⟩
    simp [hwa]
  rw [hn] at this
  exact absurd this (List.not_mem_nil)

end race

/-! ## map, filter, reduce and pipe: working through a collection, and chaining steps

Collections are lists. `map`, `filter` and `reduce` are Lean's own `List.map`, `List.filter` and
`List.foldl`: the theorems state, for those, exactly what the specs promise.

What is not modelled: a function that changes the collection while it is being walked, and how
often a function with side effects is called (each implementation is tested for "exactly once"). -/

section collections
variable {γ : Type u}

/-- map keeps the number of elements. -/
theorem map_keeps_length (f : α → β) (l : List α) : (l.map f).length = l.length := by simp

/-- map keeps the order: what is at position `i` afterwards is `f` of what was there before. -/
theorem map_keeps_positions (f : α → β) (l : List α) (i : Nat) : (l.map f)[i]? = (l[i]?).map f := by simp

/-- Mapping the identity changes nothing. -/
theorem map_identity (l : List α) : l.map id = l := by simp

/-- Two maps in a row are one map of the two functions chained. -/
theorem map_then_map (f : α → β) (g : β → γ) (l : List α) : (l.map f).map g = l.map (fun x => g (f x)) := by
  simp

/-- map works piece by piece: a collection in two parts can be mapped part by part. -/
theorem map_over_parts (f : α → β) (l₁ l₂ : List α) : (l₁ ++ l₂).map f = l₁.map f ++ l₂.map f := by simp

/-- The variant that also hands the position to the function keeps the number of elements too. -/
theorem mapIdx_keeps_length (f : Nat → α → β) (l : List α) : (l.mapIdx f).length = l.length := by simp

/-- filter invents nothing and keeps the order: its result is the collection with elements left out. -/
theorem filter_keeps_order (p : α → Bool) (l : List α) : (l.filter p).Sublist l := List.filter_sublist

/-- Everything filter keeps passes the test... -/
theorem filter_kept_pass (p : α → Bool) (l : List α) (x : α) (h : x ∈ l.filter p) : p x = true :=
  (List.mem_filter.mp h).2

/-- ...and everything that passes the test is kept. -/
theorem filter_keeps_all_that_pass (p : α → Bool) (l : List α) (x : α) (hx : x ∈ l) (hp : p x = true) :
    x ∈ l.filter p := List.mem_filter.mpr ⟨hx, hp⟩

/-- filter never makes a collection longer. -/
theorem filter_not_longer (p : α → Bool) (l : List α) : (l.filter p).length ≤ l.length :=
  List.length_filter_le p l

/-- Filtering twice with the same test is filtering once. -/
theorem filter_twice (p : α → Bool) (l : List α) : (l.filter p).filter p = l.filter p := by
  simp [List.filter_filter]

/-- Two filters in a row are one filter that asks for both. -/
theorem filter_then_filter (p q : α → Bool) (l : List α) :
    (l.filter p).filter q = l.filter (fun x => p x && q x) := by
  simp [List.filter_filter, Bool.and_comm]

/-- A test everything passes keeps everything; a test nothing passes keeps nothing. -/
theorem filter_all_or_none (l : List α) :
    l.filter (fun _ => true) = l ∧ l.filter (fun _ => false) = [] := by
  constructor <;> simp

/-- Filtering after a map is mapping after filtering on the mapped test. -/
theorem filter_after_map (f : α → β) (p : β → Bool) (l : List α) :
    (l.map f).filter p = (l.filter (fun x => p (f x))).map f := by
  induction l with
  | nil => rfl
  | cons x xs ih => by_cases h : p (f x) <;> simp [h, ih]

/-- reduce without a start value: nothing for an empty collection, otherwise the first element
is the start. -/
def reduceNoInit (f : α → α → α) : List α → Option α
  | [] => none
  | a :: l => some (l.foldl f a)

/-- An empty collection and no start value: there is no answer (the implementations refuse). -/
theorem reduce_empty_no_start (f : α → α → α) : reduceNoInit f [] = none := rfl

/-- One element and no start value: that element, and the reducer is not consulted. -/
theorem reduce_single_no_start (f g : α → α → α) (a : α) :
    reduceNoInit f [a] = some a ∧ reduceNoInit f [a] = reduceNoInit g [a] := ⟨rfl, rfl⟩

/-- No start value is the same as using the first element as the start value. -/
theorem reduce_no_start_is_first_as_start (f : α → α → α) (a : α) (l : List α) :
    reduceNoInit f (a :: l) = some (l.foldl f a) := rfl

/-- An empty collection with a start value gives the start value back. -/
theorem reduce_empty_with_start (f : β → α → β) (init : β) : ([] : List α).foldl f init = init := rfl

/-- reduce works piece by piece: reduce the first part, then go on from there with the second. -/
theorem reduce_over_parts (f : β → α → β) (init : β) (l₁ l₂ : List α) :
    (l₁ ++ l₂).foldl f init = l₂.foldl f (l₁.foldl f init) := by simp

/-- Counting is a reduce. -/
theorem count_is_a_reduce (l : List α) : l.foldl (fun n _ => n + 1) 0 = l.length := by
  have h : ∀ (l : List α) (k : Nat), l.foldl (fun n _ => n + 1) k = k + l.length := by
    intro l
    induction l with
    | nil => intro k; rfl
    | cons x xs ih => intro k; simp [List.foldl, ih]; omega
  simp [h l 0]

/-- map is a reduce: collect `f` of each element, in order. -/
theorem map_is_a_reduce (f : α → β) (l : List α) :
    l.foldl (fun acc x => acc ++ [f x]) [] = l.map f := by
  have h : ∀ (l : List α) (acc : List β), l.foldl (fun acc x => acc ++ [f x]) acc = acc ++ l.map f := by
    intro l
    induction l with
    | nil => intro acc; simp
    | cons x xs ih => intro acc; simp [List.foldl, ih]
  simpa using h l []

/-- filter is a reduce: collect the elements that pass, in order. -/
theorem filter_is_a_reduce (p : α → Bool) (l : List α) :
    l.foldl (fun acc x => if p x then acc ++ [x] else acc) [] = l.filter p := by
  have h : ∀ (l : List α) (acc : List α),
      l.foldl (fun acc x => if p x then acc ++ [x] else acc) acc = acc ++ l.filter p := by
    intro l
    induction l with
    | nil => intro acc; simp
    | cons x xs ih => intro acc; by_cases hp : p x <;> simp [List.foldl, hp, ih]
  simpa using h l []

/-- pipe: hand a value through the steps, left to right. -/
def pipe (steps : List (α → α)) (x : α) : α := steps.foldl (fun acc f => f acc) x

/-- An empty pipe changes nothing; a pipe of one step is that step. -/
theorem pipe_empty_and_single (f : α → α) (x : α) : pipe [] x = x ∧ pipe [f] x = f x := ⟨rfl, rfl⟩

/-- The steps run left to right: the first one first. -/
theorem pipe_first_step_first (f : α → α) (rest : List (α → α)) (x : α) :
    pipe (f :: rest) x = pipe rest (f x) := rfl

/-- Pipes join end to end: one long pipe is the first part, then the second. -/
theorem pipe_joins (first second : List (α → α)) (x : α) :
    pipe (first ++ second) x = pipe second (pipe first x) := by simp [pipe]

/-- A pipe of steps that can fail. -/
def pipeE {ε : Type u} : List (α → Except ε α) → α → Except ε α
  | [], x => .ok x
  | f :: rest, x =>
    match f x with
    | .ok y => pipeE rest y
    | .error e => .error e

/-- When a step fails, its error comes out and the steps after it do not run: the answer no
longer depends on them. -/
theorem pipe_stops_at_a_failure {ε : Type u} (f : α → Except ε α) (rest other : List (α → Except ε α))
    (x : α) (e : ε) (h : f x = .error e) :
    pipeE (f :: rest) x = .error e ∧ pipeE (f :: rest) x = pipeE (f :: other) x := by
  simp [pipeE, h]

/-- A failing pipe joined to more steps fails the same way; a succeeding one hands its value on. -/
theorem pipeE_joins {ε : Type u} (first second : List (α → Except ε α)) (x : α) :
    pipeE (first ++ second) x =
      match pipeE first x with
      | .ok y => pipeE second y
      | .error e => .error e := by
  induction first generalizing x with
  | nil => rfl
  | cons f rest ih =>
    simp only [List.cons_append, pipeE]
    cases f x with
    | ok y => exact ih y
    | error e => rfl

/-- When no step fails, the failing kind of pipe gives what the plain pipe gives. -/
theorem pipeE_without_failures {ε : Type u} (steps : List (α → α)) (x : α) :
    pipeE (steps.map (fun f => fun a => (.ok (f a) : Except ε α))) x = .ok (pipe steps x) := by
  induction steps generalizing x with
  | nil => rfl
  | cons f rest ih => simp [pipeE, pipe] at ih ⊢; exact ih (f x)

/-! Built from level 0. The four theorems below tie this brick to the level 0 definitions. -/

/-- Built from level 0: a pipe is level 0's `composeAll` over its steps. -/
theorem pipe_is_composeAll (steps : List (α → α)) : pipe steps = Uncode.L0.composeAll steps := by
  funext x
  induction steps generalizing x with
  | nil => rfl
  | cons f rest ih =>
    show pipe rest (f x) = Uncode.L0.composeAll rest (f x)
    exact ih (f x)

/-- Built from level 0: a pipe of two steps is `compose`. -/
theorem pipe_of_two_is_compose (f g : α → α) : pipe [f, g] = Uncode.L0.compose f g := rfl

/-- Built from level 0: mapping with `identity` changes nothing, and two maps are one map of `compose`. -/
theorem map_identity_and_compose {γ : Type u} (xs : List α) (f : α → β) (g : β → γ) :
    xs.map Uncode.L0.identity = xs ∧ (xs.map f).map g = xs.map (Uncode.L0.compose f g) := by
  constructor
  · induction xs with
    | nil => rfl
    | cons a rest ih => simp [Uncode.L0.identity]; exact ih
  · simp [Uncode.L0.compose, List.map_map, Function.comp_def]

/-- Built from level 0: two filters are one filter of the level 0 `and` of their tests. -/
theorem two_filters_are_one_filter_of_and (xs : List α) (p q : α → Bool) :
    (xs.filter p).filter q = xs.filter (Uncode.L0.andFn p q) := by
  induction xs with
  | nil => rfl
  | cons a rest ih =>
    by_cases hp : p a = true <;> by_cases hq : q a = true <;> simp [Uncode.L0.andFn, hp, hq, ih]

/-- Built from level 0: a test and its level 0 `not` split a list in two, with nothing lost or counted twice. -/
theorem filter_and_its_opposite_split_the_list (xs : List α) (p : α → Bool) :
    (xs.filter p).length + (xs.filter (Uncode.L0.notFn p)).length = xs.length := by
  induction xs with
  | nil => rfl
  | cons a rest ih =>
    by_cases hp : p a = true <;> simp [Uncode.L0.notFn, hp] <;> omega

/-! A test that remembers. The rules above are about a test that is a plain function. In code a
test may keep notes between calls ("have I seen this before?"). Then it matters how often it is
called: a filter that calls it twice per element keeps the wrong things. -/

/-- Filter with a test that carries notes from call to call. Gives what was kept, the notes at
the end, and every element the test was called on, in the order of the calls. -/
def filterNoting {σ : Type u} (test : σ → α → Bool × σ) : σ → List α → List α × σ × List α
  | s, [] => ([], s, [])
  | s, a :: rest =>
      let r := filterNoting test (test s a).2 rest
      (if (test s a).1 then a :: r.1 else r.1, r.2.1, a :: r.2.2)

/-- The test is called once for each element, in order: the calls made are the list itself. -/
theorem filter_calls_the_test_once_per_element {σ : Type u} (test : σ → α → Bool × σ) (s : σ)
    (xs : List α) : (filterNoting test s xs).2.2 = xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons a rest ih => simp [filterNoting, ih]

/-- With a test that keeps no notes this is the plain filter. -/
theorem filter_noting_nothing_is_filter {σ : Type u} (p : α → Bool) (s : σ) (xs : List α) :
    (filterNoting (fun n a => (p a, n)) s xs).1 = xs.filter p := by
  induction xs with
  | nil => rfl
  | cons a rest ih => by_cases h : p a = true <;> simp [filterNoting, ih, h]

/-- A test that remembers what it saw, "is this the first time?", never keeps an element that was
already in its memory when it started. This is all that is proved here: that the output has no
repeats, or keeps the first of each, is not stated. -/
theorem filter_first_time_keeps_no_repeats [DecidableEq α] (seen : List α) (xs : List α) :
    ∀ x ∈ (filterNoting (fun (n : List α) a => (decide (a ∉ n), a :: n)) seen xs).1,
      x ∉ seen := by
  induction xs generalizing seen with
  | nil => intro x hx; cases hx
  | cons a rest ih =>
      intro x hx
      simp only [filterNoting] at hx
      by_cases ha : a ∈ seen
      · simp only [ha, not_true_eq_false, decide_false, Bool.false_eq_true, if_false] at hx
        have := ih (a :: seen) x hx
        exact fun h => this (List.mem_cons_of_mem _ h)
      · simp only [ha, not_false_eq_true, decide_true, if_true] at hx
        rcases List.mem_cons.mp hx with rfl | hx
        · exact ha
        · have := ih (a :: seen) x hx
          exact fun h => this (List.mem_cons_of_mem _ h)

end collections

/-! ## select: the first case that matches decides

A case is a test and what to do when it passes. `select` goes through the cases in order and
gives the result of the first one whose test passes; if none does, the default's result when
there is a default, and nothing otherwise. -/

section select

/-- `none` means: no case matched and there was no default. -/
def select (cases : List ((α → Bool) × (α → β))) (dflt : Option (α → β)) (x : α) : Option β :=
  match cases with
  | [] => dflt.map (fun d => d x)
  | c :: rest => if c.1 x then some (c.2 x) else select rest dflt x

/-- How many tests were looked at before the answer was known. -/
def selectTestsRun (cases : List ((α → Bool) × (α → β))) (x : α) : Nat :=
  match cases with
  | [] => 0
  | c :: rest => if c.1 x then 1 else 1 + selectTestsRun rest x

/-- With no cases, the default decides; with no default either, there is no answer. -/
theorem select_no_cases (d : α → β) (x : α) :
    select [] (some d) x = some (d x) ∧ select ([] : List ((α → Bool) × (α → β))) none x = none := ⟨rfl, rfl⟩

/-- A first case that matches decides, whatever comes after it: the later cases and the default
do not matter, and only one test is looked at. -/
theorem select_first_case_matches (c : (α → Bool) × (α → β)) (rest other : List ((α → Bool) × (α → β)))
    (d d' : Option (α → β)) (x : α) (h : c.1 x = true) :
    select (c :: rest) d x = some (c.2 x) ∧ select (c :: rest) d x = select (c :: other) d' x
      ∧ selectTestsRun (c :: rest) x = 1 := by
  simp [select, selectTestsRun, h]

/-- A first case that does not match is skipped. -/
theorem select_first_case_skipped (c : (α → Bool) × (α → β)) (rest : List ((α → Bool) × (α → β)))
    (d : Option (α → β)) (x : α) (h : c.1 x = false) : select (c :: rest) d x = select rest d x := by
  simp [select, h]

/-- The general statement: if nothing before a case matches and it does, it decides. -/
theorem select_first_match_wins (before after : List ((α → Bool) × (α → β))) (c : (α → Bool) × (α → β))
    (d : Option (α → β)) (x : α) (hb : ∀ b ∈ before, b.1 x = false) (hc : c.1 x = true) :
    select (before ++ c :: after) d x = some (c.2 x) := by
  induction before with
  | nil => simp [select, hc]
  | cons b bs ih =>
    have hb0 : b.1 x = false := hb b (List.mem_cons_self ..)
    simp only [List.cons_append, select, hb0]
    exact ih (fun y hy => hb y (List.mem_cons_of_mem _ hy))

/-- If no case matches, the default decides; with no default there is no answer. -/
theorem select_nothing_matches (cases : List ((α → Bool) × (α → β))) (d : Option (α → β)) (x : α)
    (h : ∀ c ∈ cases, c.1 x = false) : select cases d x = d.map (fun f => f x) := by
  induction cases with
  | nil => rfl
  | cons c rest ih =>
    have h0 : c.1 x = false := h c (List.mem_cons_self ..)
    simp only [select, h0]
    exact ih (fun y hy => h y (List.mem_cons_of_mem _ hy))

/-- With a default there is always an answer. -/
theorem select_with_default_always_answers (cases : List ((α → Bool) × (α → β))) (d : α → β) (x : α) :
    ∃ r, select cases (some d) x = some r := by
  induction cases with
  | nil => exact ⟨d x, rfl⟩
  | cons c rest ih =>
    by_cases h : c.1 x
    · exact ⟨c.2 x, by simp [select, h]⟩
    · simpa [select, h] using ih

/-- Two lists of cases, one after the other: the first list decides if it can, otherwise the second. -/
theorem select_joins (first second : List ((α → Bool) × (α → β))) (d : Option (α → β)) (x : α) :
    select (first ++ second) d x =
      match select first none x with
      | some r => some r
      | none => select second d x := by
  induction first with
  | nil => rfl
  | cons c rest ih =>
    by_cases h : c.1 x
    · simp [select, h]
    · simpa [select, h] using ih

/-- The tests are looked at one by one until the first match: never more than there are cases. -/
theorem select_tests_run_bounds (cases : List ((α → Bool) × (α → β))) (x : α) :
    selectTestsRun cases x ≤ cases.length := by
  induction cases with
  | nil => simp [selectTestsRun]
  | cons c rest ih => by_cases h : c.1 x <;> simp [selectTestsRun, h] <;> omega

/-- A case whose test always passes catches everything after it: the default is never reached. -/
theorem select_catch_all_hides_default (before : List ((α → Bool) × (α → β))) (f : α → β)
    (d d' : Option (α → β)) (x : α) :
    select (before ++ [((fun _ => true), f)]) d x = select (before ++ [((fun _ => true), f)]) d' x := by
  induction before with
  | nil => simp [select]
  | cons c rest ih => by_cases h : c.1 x <;> simp [select, h, ih]

/-- One case and a default is "if the test passes then this, otherwise that". -/
theorem select_one_case_is_if_then_else (p : α → Bool) (f g : α → β) (x : α) :
    select [(p, f)] (some g) x = some (if p x then f x else g x) := by
  by_cases h : p x <;> simp [select, h]

/-- Built from level 0: a case whose test is `constant true` always decides: it is a catch-all. -/
theorem select_constant_true_is_a_catch_all (f : α → β) (rest : List ((α → Bool) × (α → β)))
    (dflt : Option (α → β)) (x : α) :
    select ((Uncode.L0.constant true, f) :: rest) dflt x = some (f x) := by
  simp [select, Uncode.L0.constant]

end select

/-! ## split: one input to several functions, the results in the order of the functions

`split fns x` is each function's result for the same `x`. `splitE` is the same for functions
that can fail: the first failure, by position, comes out.

What is not modelled: a function that changes the input the others then see, and the order in
which functions that run at once finish. The results are ordered by position either way. -/

section split
variable {ε : Type u}

def split (fns : List (α → β)) (x : α) : List β := fns.map (fun f => f x)

/-- One result per function. -/
theorem split_one_result_each (fns : List (α → β)) (x : α) : (split fns x).length = fns.length := by
  simp [split]

/-- The result at a position is that function's own, for the same input as every other. -/
theorem split_results_in_function_order (fns : List (α → β)) (x : α) (i : Nat) :
    (split fns x)[i]? = (fns[i]?).map (fun f => f x) := by simp [split]

/-- No functions give no results; one function gives its one result. -/
theorem split_none_and_one (f : α → β) (x : α) : split ([] : List (α → β)) x = [] ∧ split [f] x = [f x] :=
  ⟨rfl, rfl⟩

/-- Two lists of functions, one after the other, give the two lists of results, one after the other. -/
theorem split_joins (first second : List (α → β)) (x : α) :
    split (first ++ second) x = split first x ++ split second x := by simp [split]

/-- A function applied to every result is the same as chaining it onto every function. -/
theorem map_after_split {γ : Type u} (g : β → γ) (fns : List (α → β)) (x : α) :
    (split fns x).map g = split (fns.map (fun f => fun a => g (f a))) x := by simp [split]

/-- split for functions that can fail: the results in order, or the first failure by position. -/
def splitE : List (α → Except ε β) → α → Except ε (List β)
  | [], _ => .ok []
  | f :: rest, x =>
    match f x with
    | .error e => .error e
    | .ok b =>
      match splitE rest x with
      | .error e => .error e
      | .ok bs => .ok (b :: bs)

/-- When every function succeeds, the results come out, in order. -/
theorem splitE_all_succeed (fns : List (α → β)) (x : α) :
    splitE (fns.map (fun f => fun a => (.ok (f a) : Except ε β))) x = .ok (split fns x) := by
  induction fns with
  | nil => rfl
  | cons f rest ih => simp [splitE, split] at ih ⊢; simp [ih]

/-- If the functions before one all succeed and it fails, its error comes out, whatever the
functions after it would do. -/
theorem splitE_first_failure_wins (before after : List (α → Except ε β)) (f : α → Except ε β)
    (x : α) (e : ε) (hb : ∀ g ∈ before, ∃ b, g x = .ok b) (hf : f x = .error e) :
    splitE (before ++ f :: after) x = .error e := by
  induction before with
  | nil => simp [splitE, hf]
  | cons g rest ih =>
    obtain ⟨b, hg⟩ := hb g (List.mem_cons_self ..)
    simp only [List.cons_append, splitE, hg]
    rw [ih (fun y hy => hb y (List.mem_cons_of_mem _ hy))]

/-- It succeeds exactly when every function does. -/
theorem splitE_succeeds_iff (fns : List (α → Except ε β)) (x : α) :
    (∃ bs, splitE fns x = .ok bs) ↔ ∀ f ∈ fns, ∃ b, f x = .ok b := by
  induction fns with
  | nil => simp [splitE]
  | cons f rest ih =>
    constructor
    · rintro ⟨bs, h⟩
      simp only [splitE] at h
      cases hf : f x with
      | error e => simp [hf] at h
      | ok b =>
        cases hr : splitE rest x with
        | error e => simp [hf, hr] at h
        | ok bs' =>
          intro g hg
          rcases List.mem_cons.mp hg with rfl | hg'
          · exact ⟨b, hf⟩
          · exact (ih.mp ⟨bs', hr⟩) g hg'
    · intro h
      obtain ⟨b, hf⟩ := h f (List.mem_cons_self ..)
      obtain ⟨bs, hr⟩ := ih.mpr (fun g hg => h g (List.mem_cons_of_mem _ hg))
      exact ⟨b :: bs, by simp [splitE, hf, hr]⟩

/-- A success has one result per function. -/
theorem splitE_one_result_each (fns : List (α → Except ε β)) (x : α) (bs : List β)
    (h : splitE fns x = .ok bs) : bs.length = fns.length := by
  induction fns generalizing bs with
  | nil => simp [splitE] at h; subst h; rfl
  | cons f rest ih =>
    simp only [splitE] at h
    cases hf : f x with
    | error e => simp [hf] at h
    | ok b =>
      cases hr : splitE rest x with
      | error e => simp [hf, hr] at h
      | ok bs' =>
        simp [hf, hr] at h
        subst h
        simp [ih bs' hr]

/-- Built from level 0: a split into two functions is `converge` with "put both in a list". -/
theorem split_of_two_is_converge (f g : α → β) (x : α) :
    split [f, g] x = Uncode.L0.converge (fun a b => [a, b]) f g x := rfl

end split

/-! ## merge: combine two records, or two lists

A record is modelled as a function from keys to an optional value. Lists are Lean lists and
merging them is appending. The deep merge is proved here for records two levels deep: a value is
a plain value or a record of plain values. That is enough to state the rule (nested records are
merged, not overwritten) and to show the one thing merge does not have: it is not associative.

What is not modelled: sharing. That the result shares nothing with the inputs is tested in each
language, not proved. -/

section merge

/-- A flat record: for each key, a value or nothing. -/
abbrev Rec (β : Type v) := Nat → Option β

/-- Merge two flat records: the right one wins where both have a key. -/
def mergeFlat (a b : Rec β) : Rec β := fun k => match b k with | some v => some v | none => a k

/-- Where the right record has a key, its value comes out. -/
theorem merge_right_wins (a b : Rec β) (k : Nat) (v : β) (h : b k = some v) : mergeFlat a b k = some v := by
  simp [mergeFlat, h]

/-- Where the right record has no such key, the left one's value is kept. -/
theorem merge_keeps_left (a b : Rec β) (k : Nat) (h : b k = none) : mergeFlat a b k = a k := by
  simp [mergeFlat, h]

/-- The result has a key exactly when one of the two has it: nothing is lost, nothing invented. -/
theorem merge_keys_are_the_union (a b : Rec β) (k : Nat) :
    (mergeFlat a b k).isSome = ((a k).isSome || (b k).isSome) := by
  unfold mergeFlat
  cases b k <;> cases a k <;> rfl

/-- Merging with an empty record, on either side, changes nothing. -/
theorem merge_empty (a : Rec β) : mergeFlat a (fun _ => none) = a ∧ mergeFlat (fun _ => none) a = a := by
  constructor
  · rfl
  · funext k; unfold mergeFlat; cases a k <;> rfl

/-- Merging a record with itself changes nothing. -/
theorem merge_with_itself (a : Rec β) : mergeFlat a a = a := by
  funext k; unfold mergeFlat; cases a k <;> rfl

/-- For flat records the grouping does not matter: (a, b), c is a, (b, c). -/
theorem merge_flat_associative (a b c : Rec β) :
    mergeFlat (mergeFlat a b) c = mergeFlat a (mergeFlat b c) := by
  funext k; unfold mergeFlat; cases c k <;> cases b k <;> rfl

/-- The order matters only where both have a key: with no key in common, either order gives the same. -/
theorem merge_order_free_without_shared_keys (a b : Rec β) (h : ∀ k, a k = none ∨ b k = none) :
    mergeFlat a b = mergeFlat b a := by
  funext k
  unfold mergeFlat
  rcases h k with ha | hb
  · rw [ha]; cases b k <;> rfl
  · rw [hb]; cases a k <;> rfl

/-- Merging two lists is the first followed by the second: lengths add up. -/
theorem merge_lists_lengths_add (l₁ l₂ : List α) : (l₁ ++ l₂).length = l₁.length + l₂.length := by simp

/-- Merging lists: an empty list changes nothing, and the grouping does not matter. -/
theorem merge_lists_empty_and_grouping (l₁ l₂ l₃ : List α) :
    l₁ ++ [] = l₁ ∧ [] ++ l₁ = l₁ ∧ (l₁ ++ l₂) ++ l₃ = l₁ ++ (l₂ ++ l₃) := by simp

/-- A value two levels deep: a plain value, or a record of plain values. -/
inductive Deep (β : Type v) where
  | plain (v : β)
  | record (r : Rec β)

/-- Deep merge of two values: two records are merged; in any other case the right one replaces
the left one. -/
def mergeValue : Deep β → Deep β → Deep β
  | .record x, .record y => .record (mergeFlat x y)
  | _, y => y

/-- Deep merge of two records of such values. -/
def mergeDeep (a b : Nat → Option (Deep β)) : Nat → Option (Deep β) := fun k =>
  match a k, b k with
  | some x, some y => some (mergeValue x y)
  | x, none => x
  | none, some y => some y

/-- Nested records are merged, not overwritten: under a shared key, the result is the flat merge of
the two nested records, so the keys of both survive, and where both have a key the right one's
value wins. -/
theorem merge_deep_merges_nested (a b : Nat → Option (Deep β)) (k : Nat) (x y : Rec β)
    (ha : a k = some (.record x)) (hb : b k = some (.record y)) :
    mergeDeep a b k = some (.record (mergeFlat x y)) := by
  simp [mergeDeep, ha, hb, mergeValue]

/-- When the right side holds a plain value under a key, it replaces whatever the left had. -/
theorem merge_deep_plain_replaces (a b : Nat → Option (Deep β)) (k : Nat) (v : β) (hb : b k = some (.plain v)) :
    mergeDeep a b k = some (.plain v) := by
  unfold mergeDeep
  rw [hb]
  cases a k with
  | none => rfl
  | some x => cases x <;> rfl

/-- A key only the left has is kept; a key only the right has is added. -/
theorem merge_deep_keeps_and_adds (a b : Nat → Option (Deep β)) (k : Nat) :
    (b k = none → mergeDeep a b k = a k) ∧ (a k = none → mergeDeep a b k = b k) := by
  constructor
  · intro h; unfold mergeDeep; rw [h]; cases a k <;> rfl
  · intro h; unfold mergeDeep; rw [h]; cases b k <;> rfl

/-- Deep merge is not associative. With a record, then a plain value, then a record under the
same key, grouping to the left loses the first record's fields and grouping to the right keeps
them. This is why merge(a, b, c) is defined as merge(merge(a, b), c), left to right. -/
theorem merge_deep_not_associative :
    ∃ a b c : Nat → Option (Deep Nat),
      mergeDeep (mergeDeep a b) c ≠ mergeDeep a (mergeDeep b c) := by
  refine ⟨fun _ => some (.record (fun j => if j = 0 then some 1 else none)),
          fun _ => some (.plain 5),
          fun _ => some (.record (fun j => if j = 1 then some 2 else none)), ?_⟩
  intro h
  have h0 := congrFun h 0
  simp only [mergeDeep, mergeValue] at h0
  have h1 : (fun j => if j = 1 then some 2 else none : Rec Nat)
      = mergeFlat (fun j => if j = 0 then some 1 else none) (fun j => if j = 1 then some 2 else none) := by
    injection h0 with h0
    injection h0
  have := congrFun h1 0
  simp [mergeFlat] at this

end merge

/-! ## join: several values into one, the other end of split

A joiner takes the list of values and gives one result. `join` hands it the values in their
order. Its laws are about what comes out when it follows a split. -/

section join
variable {γ : Type u} {ε : Type u}

def join (joiner : List β → γ) (values : List β) : γ := joiner values

/-- After a split, the joiner sees each function's result, in the order of the functions. -/
theorem join_after_split (joiner : List β → γ) (fns : List (α → β)) (x : α) :
    join joiner (split fns x) = joiner (fns.map (fun f => f x)) := rfl

/-- With two functions: the joiner gets the first one's result, then the second one's. -/
theorem join_after_split_two (joiner : List β → γ) (f g : α → β) (x : α) :
    join joiner (split [f, g] x) = joiner [f x, g x] := rfl

/-- Joining with "give me the list back" undoes nothing and loses nothing: split, then that
join, is split. In that sense join is the other end of split. -/
theorem join_identity_after_split (fns : List (α → β)) (x : α) : join id (split fns x) = split fns x := rfl

/-- The joiner is handed exactly as many values as there were functions. -/
theorem join_sees_one_value_per_function (fns : List (α → β)) (x : α) :
    join List.length (split fns x) = fns.length := by simp [join, split]

/-- A reduce is a join: combining the values one by one is one way of joining them. -/
theorem reduce_is_a_join (step : γ → β → γ) (start : γ) (values : List β) :
    join (fun vs => vs.foldl step start) values = values.foldl step start := rfl

/-- When the split before it fails, the joiner is never consulted: the failure passes through. -/
theorem join_not_reached_after_a_failed_split (joiner joiner' : List β → γ)
    (fns : List (α → Except ε β)) (x : α) (e : ε) (h : splitE fns x = .error e) :
    (splitE fns x).map (join joiner) = .error e
      ∧ (splitE fns x).map (join joiner) = (splitE fns x).map (join joiner') := by
  simp [h, Except.map]

/-- Built from level 0: a join is `apply`: the joiner called with the values. -/
theorem join_is_apply {γ : Type u} (joiner : List β → γ) (values : List β) :
    join joiner values = Uncode.L0.apply joiner values := rfl

end join

/-! ## if-then: one test, two ways to go

`ifThen p f g x` is `f x` when the test passes and `g x` otherwise. `ifThenOnly` is the form
without an else: nothing comes out when the test fails. -/

section ifThen

def ifThen (p : α → Bool) (f g : α → β) (x : α) : β := if p x then f x else g x

def ifThenOnly (p : α → Bool) (f : α → β) (x : α) : Option β := if p x then some (f x) else none

/-- When the test passes, the then-branch decides, whatever the else-branch is. -/
theorem ifThen_passes (p : α → Bool) (f g g' : α → β) (x : α) (h : p x = true) :
    ifThen p f g x = f x ∧ ifThen p f g x = ifThen p f g' x := by simp [ifThen, h]

/-- When the test fails, the else-branch decides, whatever the then-branch is. -/
theorem ifThen_fails (p : α → Bool) (f f' g : α → β) (x : α) (h : p x = false) :
    ifThen p f g x = g x ∧ ifThen p f g x = ifThen p f' g x := by simp [ifThen, h]

/-- The same thing on both branches makes the test irrelevant. -/
theorem ifThen_same_branches (p : α → Bool) (f : α → β) (x : α) : ifThen p f f x = f x := by
  simp [ifThen]

/-- Turning the test round swaps the branches. -/
theorem ifThen_negated_swaps (p : α → Bool) (f g : α → β) (x : α) :
    ifThen (fun a => !p a) f g x = ifThen p g f x := by
  by_cases h : p x <;> simp [ifThen, h]

/-- Asking the same question again inside a branch adds nothing. -/
theorem ifThen_same_test_nested (p : α → Bool) (f g h : α → β) (x : α) :
    ifThen p (ifThen p f g) h x = ifThen p f h x ∧ ifThen p f (ifThen p g h) x = ifThen p f h x := by
  by_cases hp : p x <;> simp [ifThen, hp]

/-- Without an else: a result when the test passes, nothing when it fails. -/
theorem ifThenOnly_result (p : α → Bool) (f : α → β) (x : α) :
    (p x = true → ifThenOnly p f x = some (f x)) ∧ (p x = false → ifThenOnly p f x = none) := by
  constructor <;> intro h <;> simp [ifThenOnly, h]

/-- Filling in the missing else gives the full form. -/
theorem ifThenOnly_with_default (p : α → Bool) (f g : α → β) (x : α) :
    (ifThenOnly p f x).getD (g x) = ifThen p f g x := by
  by_cases h : p x <;> simp [ifThenOnly, ifThen, h]

/-- if-then is a select of one case, with the else as its default. -/
theorem ifThen_is_select (p : α → Bool) (f g : α → β) (x : α) :
    select [(p, f)] (some g) x = some (ifThen p f g x) ∧ select [(p, f)] none x = ifThenOnly p f x := by
  by_cases h : p x <;> simp [select, ifThen, ifThenOnly, h]

/-- A chain of if, else-if, else is a select of two cases with a default. -/
theorem ifThen_chain_is_select (p q : α → Bool) (f g h : α → β) (x : α) :
    some (ifThen p f (ifThen q g h) x) = select [(p, f), (q, g)] (some h) x := by
  by_cases hp : p x <;> by_cases hq : q x <;> simp [select, ifThen, hp, hq]

/-- A step applied after the choice is the same as applying it on both branches. -/
theorem map_after_ifThen {γ : Type u} (k : β → γ) (p : α → Bool) (f g : α → β) (x : α) :
    k (ifThen p f g x) = ifThen p (fun a => k (f a)) (fun a => k (g a)) x := by
  by_cases h : p x <;> simp [ifThen, h]

/-- Built from level 0: turning the test round with `not` swaps the two branches. -/
theorem ifThen_with_not_swaps_the_branches (p : α → Bool) (f g : α → β) :
    ifThen (Uncode.L0.notFn p) f g = ifThen p g f := by
  funext x
  by_cases hp : p x = true <;> simp [ifThen, Uncode.L0.notFn, hp]

/-- Built from level 0: a test made with `and` is two tests, one inside the other. -/
theorem ifThen_with_and_is_two_tests (p q : α → Bool) (f g : α → β) (x : α) :
    ifThen (Uncode.L0.andFn p q) f g x = ifThen p (ifThen q f g) g x := by
  by_cases hp : p x = true <;> by_cases hq : q x = true <;> simp [ifThen, Uncode.L0.andFn, hp, hq]

/-- Built from level 0: a test made with `or` is two tests, one after the other. -/
theorem ifThen_with_or_is_two_tests (p q : α → Bool) (f g : α → β) (x : α) :
    ifThen (Uncode.L0.orFn p q) f g x = ifThen p f (ifThen q f g) x := by
  by_cases hp : p x = true <;> by_cases hq : q x = true <;> simp [ifThen, Uncode.L0.orFn, hp, hq]

end ifThen

/-! ## guard: check a value against several conditions and report every one that fails

A condition is a test and a message. `guardErrors` collects the messages of all the conditions
that fail, in order. The guard is "ok" exactly when there are none. Unlike select, guard looks
at every condition: it does not stop at the first failure. -/

section guard

def guardErrors (conds : List ((α → Bool) × String)) (x : α) : List String :=
  (conds.filter (fun c => !c.1 x)).map (·.2)

/-- The guard's answer: the value itself when every condition passes, otherwise the messages. -/
def guard (conds : List ((α → Bool) × String)) (x : α) : Except (List String) α :=
  if guardErrors conds x = [] then .ok x else .error (guardErrors conds x)

/-- It passes exactly when every condition passes. -/
theorem guard_passes_iff (conds : List ((α → Bool) × String)) (x : α) :
    guardErrors conds x = [] ↔ ∀ c ∈ conds, c.1 x = true := by
  simp [guardErrors, List.filter_eq_nil_iff]

/-- When it passes, the value comes back untouched. -/
theorem guard_returns_the_value (conds : List ((α → Bool) × String)) (x : α)
    (h : ∀ c ∈ conds, c.1 x = true) : guard conds x = .ok x := by
  simp [guard, (guard_passes_iff conds x).mpr h]

/-- No conditions: everything passes. -/
theorem guard_no_conditions (x : α) : guard ([] : List ((α → Bool) × String)) x = .ok x := rfl

/-- Every failing condition is reported: one message per failure, none left out. -/
theorem guard_reports_every_failure (conds : List ((α → Bool) × String)) (x : α) :
    (guardErrors conds x).length = (conds.filter (fun c => !c.1 x)).length := by
  simp [guardErrors]

/-- Never more messages than conditions. -/
theorem guard_messages_bounded (conds : List ((α → Bool) × String)) (x : α) :
    (guardErrors conds x).length ≤ conds.length := by
  simp only [guardErrors, List.length_map]
  exact List.length_filter_le _ _

/-- A message is reported exactly when it belongs to a condition that fails. -/
theorem guard_message_iff (conds : List ((α → Bool) × String)) (x : α) (m : String) :
    m ∈ guardErrors conds x ↔ ∃ c ∈ conds, c.1 x = false ∧ c.2 = m := by
  simp only [guardErrors, List.mem_map, List.mem_filter]
  constructor
  · rintro ⟨c, ⟨hc, hf⟩, rfl⟩; exact ⟨c, hc, by simpa using hf, rfl⟩
  · rintro ⟨c, hc, hf, rfl⟩; exact ⟨c, ⟨hc, by simp [hf]⟩, rfl⟩

/-- Two lists of conditions, one after the other: the messages of the first, then of the second.
So the messages come in the order of the conditions, and a later condition is still looked at
when an earlier one has failed. -/
theorem guard_joins (first second : List ((α → Bool) × String)) (x : α) :
    guardErrors (first ++ second) x = guardErrors first x ++ guardErrors second x := by
  simp [guardErrors]

/-- Passing two guards is the same as passing one guard with all the conditions. -/
theorem guard_both_iff_combined (first second : List ((α → Bool) × String)) (x : α) :
    (guardErrors first x = [] ∧ guardErrors second x = []) ↔ guardErrors (first ++ second) x = [] := by
  rw [guard_joins]; simp

/-- Guarding a value that already passed, again, changes nothing. -/
theorem guard_again (conds : List ((α → Bool) × String)) (x : α) (h : guard conds x = .ok x) :
    (guard conds x).bind (guard conds) = .ok x := by
  rw [h]; exact h

/-- Built from level 0: a guard has nothing to report exactly when the level 0 `andAll` of its
conditions holds. -/
theorem guard_passes_iff_andAll (conds : List ((α → Bool) × String)) (x : α) :
    guardErrors conds x = [] ↔ Uncode.L0.andAll (conds.map (·.1)) x = true := by
  rw [guard_passes_iff]
  simp [Uncode.L0.andAll]

end guard

/-! ## loop: repeat a step until a condition holds, or a limit is reached

`iterate step done limit s` gives the final state, whether it ended because the condition held,
and how many steps were taken. The limit is what makes it always end.

The brick's other three functions (mapOver, filterBy, reduceInto) are map, filter and reduce,
proved above. -/

section loop

/-- A step applied `n` times. -/
def stepN (step : α → α) : Nat → α → α
  | 0, s => s
  | n + 1, s => stepN step n (step s)

/-- The final state, whether the condition held at the end, and the number of steps taken. -/
def iterate (step : α → α) (done : α → Bool) : Nat → α → α × Bool × Nat
  | 0, s => (s, done s, 0)
  | n + 1, s =>
    if done s then (s, true, 0)
    else ((iterate step done n (step s)).1, (iterate step done n (step s)).2.1, (iterate step done n (step s)).2.2 + 1)

/-- It never takes more steps than the limit. -/
theorem iterate_steps_within_limit (step : α → α) (done : α → Bool) (limit : Nat) (s : α) :
    (iterate step done limit s).2.2 ≤ limit := by
  induction limit generalizing s with
  | zero => simp [iterate]
  | succ n ih =>
    unfold iterate
    by_cases h : done s
    · simp [h]
    · simp only [h]; have := ih (step s); simp; omega

/-- The final state is the starting state with the step applied exactly that many times. -/
theorem iterate_result_is_the_step_repeated (step : α → α) (done : α → Bool) (limit : Nat) (s : α) :
    (iterate step done limit s).1 = stepN step (iterate step done limit s).2.2 s := by
  induction limit generalizing s with
  | zero => simp [iterate, stepN]
  | succ n ih =>
    unfold iterate
    by_cases h : done s
    · simp [h, stepN]
    · simp only [h]; simp [stepN, ih (step s)]

/-- The flag says exactly whether the condition holds for the final state. -/
theorem iterate_flag_is_honest (step : α → α) (done : α → Bool) (limit : Nat) (s : α) :
    (iterate step done limit s).2.1 = done (iterate step done limit s).1 := by
  induction limit generalizing s with
  | zero => simp [iterate]
  | succ n ih =>
    unfold iterate
    by_cases h : done s
    · simp [h]
    · simp only [h]; simpa using ih (step s)

/-- If it did not finish, it used every step it was allowed: it was the limit that stopped it. -/
theorem iterate_gave_up_only_at_the_limit (step : α → α) (done : α → Bool) (limit : Nat) (s : α)
    (h : (iterate step done limit s).2.1 = false) : (iterate step done limit s).2.2 = limit := by
  induction limit generalizing s with
  | zero => simp [iterate]
  | succ n ih =>
    unfold iterate at h ⊢
    by_cases hd : done s
    · simp [hd] at h
    · simp only [hd] at h ⊢; have := ih (step s) (by simpa using h); simp; omega

/-- It never steps past a state where the condition holds: no state before the last one had it. -/
theorem iterate_stops_at_the_first_done (step : α → α) (done : α → Bool) (limit : Nat) (s : α) (j : Nat)
    (hj : j < (iterate step done limit s).2.2) : done (stepN step j s) = false := by
  induction limit generalizing s j with
  | zero => simp [iterate] at hj
  | succ n ih =>
    unfold iterate at hj
    by_cases hd : done s
    · simp [hd] at hj
    · simp only [hd] at hj
      cases j with
      | zero => simpa [stepN] using hd
      | succ k => exact ih (step s) k (by simpa using hj)

/-- A state where the condition already holds is returned as it is, with no step taken. -/
theorem iterate_already_done (step : α → α) (done : α → Bool) (limit : Nat) (s : α) (h : done s = true) :
    iterate step done limit s = (s, true, 0) := by
  cases limit <;> simp [iterate, h]

/-- A limit of zero takes no step. -/
theorem iterate_limit_zero (step : α → α) (done : α → Bool) (s : α) :
    iterate step done 0 s = (s, done s, 0) := rfl

/-- Once it has finished within a limit, a larger limit changes nothing. -/
theorem iterate_larger_limit_same_answer (step : α → α) (done : α → Bool) (limit extra : Nat) (s : α)
    (h : (iterate step done limit s).2.1 = true) :
    iterate step done (limit + extra) s = iterate step done limit s := by
  induction limit generalizing s with
  | zero =>
    have hd : done s = true := by simpa [iterate] using h
    rw [iterate_already_done step done _ s hd, iterate_already_done step done _ s hd]
  | succ n ih =>
    have : n + 1 + extra = (n + extra) + 1 := by omega
    rw [this]
    unfold iterate at h ⊢
    by_cases hd : done s
    · simp [hd]
    · simp only [hd] at h ⊢
      rw [ih (step s) (by simpa using h)]

/-- Built from level 0: taking a step `n` times is `composeAll` of the step repeated `n` times. -/
theorem stepN_is_composeAll_of_the_step_repeated (step : α → α) (n : Nat) :
    stepN step n = Uncode.L0.composeAll (List.replicate n step) := by
  funext s
  induction n generalizing s with
  | zero => rfl
  | succ k ih =>
    show stepN step k (step s) = Uncode.L0.composeAll (List.replicate k step) (step s)
    exact ih (step s)

end loop

/-! ## debounce: wait for calm

Time is a number that only goes up. The model is a small machine: it holds a timer (a deadline) and at
most one waiting call. Events arrive in time order: a call, a cancel, a flush. Before each event, a
timer whose deadline has passed fires. At the end, a timer still running fires at its deadline. -/

section debounce

variable {α : Type}

/-- What a debounced function remembers: when its timer runs out, and the call that is waiting. -/
structure DState (α : Type) where
  timer : Option Nat
  pending : Option α

/-- What can happen to a debounced function, each with the time it happens. -/
inductive DEv (α : Type) where
  | call (t : Nat) (a : α)
  | cancel (t : Nat)
  | flush (t : Nat)

def DEv.time : DEv α → Nat
  | .call t _ => t
  | .cancel t => t
  | .flush t => t

/-- A timer whose deadline has passed fires the waiting call, at the deadline. -/
def dSettle (now : Nat) (s : DState α) : DState α × List (Nat × α) :=
  match s.timer with
  | some dl =>
    if dl ≤ now then
      (⟨none, none⟩, match s.pending with | some a => [(dl, a)] | none => [])
    else (s, [])
  | none => (s, [])

def dApply (leading : Bool) (d : Nat) (s : DState α) : DEv α → DState α × List (Nat × α)
  | .call t a =>
    if leading && s.timer.isNone then (⟨some (t + d), none⟩, [(t, a)])
    else (⟨some (t + d), some a⟩, [])
  | .cancel _ => (⟨none, none⟩, [])
  | .flush t => (⟨none, none⟩, match s.pending with | some a => [(t, a)] | none => [])

def dStep (leading : Bool) (d : Nat) (s : DState α) (ev : DEv α) : DState α × List (Nat × α) :=
  ((dApply leading d (dSettle ev.time s).1 ev).1, (dSettle ev.time s).2 ++ (dApply leading d (dSettle ev.time s).1 ev).2)

/-- What is left when the events stop: a running timer fires its waiting call. -/
def dDrain (s : DState α) : List (Nat × α) :=
  match s.timer, s.pending with
  | some dl, some a => [(dl, a)]
  | _, _ => []

def dRun (leading : Bool) (d : Nat) : DState α → List (DEv α) → List (Nat × α)
  | s, [] => dDrain s
  | s, ev :: rest => (dStep leading d s ev).2 ++ dRun leading d (dStep leading d s ev).1 rest

/-- Every firing of a debounced function, as (time, argument), given everything that happened to it. -/
def debounceRun (leading : Bool) (d : Nat) (evs : List (DEv α)) : List (Nat × α) :=
  dRun leading d ⟨none, none⟩ evs

/-- One call fires once, exactly `d` later, with its own argument. -/
theorem debounce_single_call (d t : Nat) (a : α) :
    debounceRun false d [DEv.call t a] = [(t + d, a)] := by
  simp [debounceRun, dRun, dStep, dSettle, dApply, dDrain]

/-- A second call inside the waiting time replaces the first: only the second fires, `d` after it. -/
theorem debounce_second_call_replaces_first (d t1 t2 : Nat) (a b : α) (h : t2 < t1 + d) :
    debounceRun false d [DEv.call t1 a, DEv.call t2 b] = [(t2 + d, b)] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  simp [debounceRun, dRun, dStep, dSettle, dApply, dDrain, DEv.time, this]

/-- Two calls far enough apart both fire, each `d` after its own call. -/
theorem debounce_spaced_calls_both_fire (d t1 t2 : Nat) (a b : α) (h : t1 + d ≤ t2) :
    debounceRun false d [DEv.call t1 a, DEv.call t2 b] = [(t1 + d, a), (t2 + d, b)] := by
  simp [debounceRun, dRun, dStep, dSettle, dApply, dDrain, DEv.time, h]

/-- Cancel before the timer runs out: nothing fires. -/
theorem debounce_cancel_fires_nothing (d t1 t2 : Nat) (a : α) (h : t2 < t1 + d) :
    debounceRun false d [DEv.call t1 a, DEv.cancel t2] = [] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  simp [debounceRun, dRun, dStep, dSettle, dApply, dDrain, DEv.time, this]

/-- Flush before the timer runs out: the waiting call fires at once, and only once. -/
theorem debounce_flush_fires_now_once (d t1 t2 : Nat) (a : α) (h : t2 < t1 + d) :
    debounceRun false d [DEv.call t1 a, DEv.flush t2] = [(t2, a)] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  simp [debounceRun, dRun, dStep, dSettle, dApply, dDrain, DEv.time, this]

/-- Flush with nothing waiting does nothing. -/
theorem debounce_flush_idle (leading : Bool) (d t : Nat) :
    debounceRun leading d [(DEv.flush t : DEv α)] = [] := by
  simp [debounceRun, dRun, dStep, dSettle, dApply, dDrain]

/-- Leading mode, one call: it fires at once, and not a second time when the timer runs out. -/
theorem debounce_leading_single_fires_once (d t : Nat) (a : α) :
    debounceRun true d [DEv.call t a] = [(t, a)] := by
  simp [debounceRun, dRun, dStep, dSettle, dApply, dDrain]

/-- Leading mode, a burst: the first call fires at once, the last one `d` after it. -/
theorem debounce_leading_burst (d t1 t2 : Nat) (a b : α) (h : t2 < t1 + d) :
    debounceRun true d [DEv.call t1 a, DEv.call t2 b] = [(t1, a), (t2 + d, b)] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  simp [debounceRun, dRun, dStep, dSettle, dApply, dDrain, DEv.time, this]

/-- Leading mode: after a flush the burst is over, so the next call fires at once again. -/
theorem debounce_leading_flush_ends_burst (d t1 t2 t3 : Nat) (a b : α) (h : t2 < t1 + d) :
    debounceRun true d [DEv.call t1 a, DEv.flush t2, DEv.call t3 b] = [(t1, a), (t3, b)] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  simp [debounceRun, dRun, dStep, dSettle, dApply, dDrain, DEv.time, this]

def dCalls : List (DEv α) → Nat
  | [] => 0
  | .call _ _ :: rest => dCalls rest + 1
  | _ :: rest => dCalls rest

theorem dSettle_length (now : Nat) (s : DState α) :
    (dSettle now s).2.length + (if (dSettle now s).1.pending.isSome then 1 else 0)
      ≤ (if s.pending.isSome then 1 else 0) := by
  unfold dSettle
  cases ht : s.timer with
  | none => simp
  | some dl =>
    by_cases hd : dl ≤ now
    · cases hp : s.pending <;> simp [hd]
    · simp [hd]

theorem dRun_length_le (leading : Bool) (d : Nat) (s : DState α) (evs : List (DEv α)) :
    (dRun leading d s evs).length ≤ dCalls evs + (if s.pending.isSome then 1 else 0) := by
  induction evs generalizing s with
  | nil =>
    simp only [dRun, dDrain, dCalls]
    cases s.timer <;> cases s.pending <;> simp
  | cons ev rest ih =>
    have hs := dSettle_length ev.time s
    have hr := ih (dStep leading d s ev).1
    simp only [dRun, List.length_append]
    cases ev with
    | call t a =>
      simp only [dStep, dApply, dCalls, DEv.time, List.length_append] at hs hr ⊢
      by_cases hc : (leading && (dSettle t s).1.timer.isNone) = true
      · simp only [hc, if_true] at hr ⊢
        cases h0 : s.pending.isSome <;> cases h1 : (dSettle t s).1.pending.isSome <;> simp_all <;> omega
      · simp only [hc] at hr ⊢
        cases h0 : s.pending.isSome <;> cases h1 : (dSettle t s).1.pending.isSome <;> simp_all <;> omega
    | cancel t =>
      simp only [dStep, dApply, dCalls, DEv.time, List.length_append] at hs hr ⊢
      cases h0 : s.pending.isSome <;> cases h1 : (dSettle t s).1.pending.isSome <;> simp_all <;> omega
    | flush t =>
      simp only [dStep, dApply, dCalls, DEv.time, List.length_append] at hs hr ⊢
      cases h0 : s.pending.isSome <;> cases hp : (dSettle t s).1.pending <;> simp_all <;> omega

/-- It never fires more often than it was called, whatever the order of calls, cancels and flushes. -/
theorem debounce_never_fires_more_than_called (leading : Bool) (d : Nat) (evs : List (DEv α)) :
    (debounceRun leading d evs).length ≤ dCalls evs := by
  simpa [debounceRun] using dRun_length_le leading d ⟨none, none⟩ evs

theorem dSettle_mem (now : Nat) (s : DState α) :
    (∀ x ∈ (dSettle now s).2, s.pending = some x.2) ∧
    ((dSettle now s).1.pending = s.pending ∨ (dSettle now s).1.pending = none) := by
  unfold dSettle
  cases ht : s.timer with
  | none => simp
  | some dl =>
    by_cases hd : dl ≤ now
    · cases hp : s.pending <;> simp [hd]
    · simp [hd]

theorem dRun_mem (leading : Bool) (d : Nat) (s : DState α) (evs : List (DEv α)) (x : Nat × α)
    (hx : x ∈ dRun leading d s evs) :
    s.pending = some x.2 ∨ ∃ t, DEv.call t x.2 ∈ evs := by
  induction evs generalizing s with
  | nil =>
    simp only [dRun, dDrain] at hx
    cases ht : s.timer <;> cases hp : s.pending <;> simp_all
  | cons ev rest ih =>
    have hs := dSettle_mem ev.time s
    simp only [dRun, List.mem_append] at hx
    rcases hx with hx | hx
    · simp only [dStep, List.mem_append] at hx
      rcases hx with hx | hx
      · exact Or.inl (hs.1 x hx)
      · cases ev with
        | call t a =>
          simp only [dApply, DEv.time] at hx
          by_cases hc : (leading && (dSettle t s).1.timer.isNone) = true
          · simp only [hc, if_true, List.mem_singleton] at hx
            right; exact ⟨t, by simp [hx]⟩
          · simp [hc] at hx
        | cancel t => simp [dApply] at hx
        | flush t =>
          simp only [dApply, DEv.time] at hx hs
          cases hp : (dSettle t s).1.pending with
          | none => simp [hp] at hx
          | some p =>
            simp [hp] at hx
            rcases hs.2 with h | h
            · left; rw [← h, hp, hx]
            · rw [hp] at h; cases h
    · rcases ih _ hx with h | ⟨t, h⟩
      · cases ev with
        | call t a =>
          simp only [dStep, dApply, DEv.time] at h
          by_cases hc : (leading && (dSettle t s).1.timer.isNone) = true
          · simp [hc] at h
          · simp [hc] at h; right; exact ⟨t, by simp [h]⟩
        | cancel t => simp [dStep, dApply] at h
        | flush t => simp [dStep, dApply] at h
      · right; exact ⟨t, by simp [h]⟩

/-- It never invents an argument: whatever it fires with was handed to it in some call. -/
theorem debounce_fires_only_what_was_called (leading : Bool) (d : Nat) (evs : List (DEv α)) (x : Nat × α)
    (hx : x ∈ debounceRun leading d evs) : ∃ t, DEv.call t x.2 ∈ evs := by
  rcases dRun_mem leading d ⟨none, none⟩ evs x hx with h | h
  · simp at h
  · exact h

/-- The calls of a burst: each one arrives before the timer of the one before it has run out. -/
def dBurst (d : Nat) : Nat → List (Nat × α) → Prop
  | _, [] => True
  | t, c :: rest => c.1 < t + d ∧ dBurst d c.1 rest

def dLast : Nat × α → List (Nat × α) → Nat × α
  | c, [] => c
  | _, c :: rest => dLast c rest

theorem dRun_burst (d : Nat) (t : Nat) (a : α) (cs : List (Nat × α)) (h : dBurst d t cs) :
    dRun false d ⟨some (t + d), some a⟩ (cs.map fun c => DEv.call c.1 c.2)
      = [((dLast (t, a) cs).1 + d, (dLast (t, a) cs).2)] := by
  induction cs generalizing t a with
  | nil => simp [dRun, dDrain, dLast]
  | cons c rest ih =>
    obtain ⟨h1, h2⟩ := h
    have : ¬ (t + d ≤ c.1) := by omega
    simp only [List.map_cons, dRun, dStep, dSettle, dApply, DEv.time, this, dLast]
    simpa using ih c.1 c.2 h2

/-- A burst of any length fires exactly once: with the last call's argument, `d` after the last call. -/
theorem debounce_burst_fires_last_only (d : Nat) (t : Nat) (a : α) (cs : List (Nat × α))
    (h : dBurst d t cs) :
    debounceRun false d (DEv.call t a :: cs.map fun c => DEv.call c.1 c.2)
      = [((dLast (t, a) cs).1 + d, (dLast (t, a) cs).2)] := by
  have := dRun_burst d t a cs h
  simpa [debounceRun, dRun, dStep, dSettle, dApply, DEv.time] using this

end debounce

/-! ## throttle: at most once per interval

The same kind of machine as debounce, with one difference that matters: a call inside the window
does not restart it. The window opens when something fires and stays shut for `d`. With `trailing`,
the last call that arrived inside the window fires when it ends, and that firing opens a new window. -/

section throttle

variable {α : Type}

/-- What can happen to a throttled function, each with the time it happens. -/
inductive TEv (α : Type) where
  | call (t : Nat) (a : α)
  | cancel (t : Nat)

def TEv.time : TEv α → Nat
  | .call t _ => t
  | .cancel t => t

/-- A window whose end has passed: the waiting call fires at the end, and that opens the next window. -/
def tSettle (d now : Nat) (s : DState α) : DState α × List (Nat × α) :=
  match s.timer with
  | none => (s, [])
  | some w =>
    if w ≤ now then
      match s.pending with
      | some a => (⟨if w + d ≤ now then none else some (w + d), none⟩, [(w, a)])
      | none => (⟨none, none⟩, [])
    else (s, [])

def tApply (leading trailing : Bool) (d : Nat) (s : DState α) : TEv α → DState α × List (Nat × α)
  | .call t a =>
    match s.timer with
    | none =>
      if leading then (⟨some (t + d), none⟩, [(t, a)])
      else (⟨some (t + d), if trailing then some a else none⟩, [])
    | some w => (⟨some w, if trailing then some a else s.pending⟩, [])
  | .cancel _ => (⟨s.timer, none⟩, [])

def tStep (leading trailing : Bool) (d : Nat) (s : DState α) (ev : TEv α) : DState α × List (Nat × α) :=
  ((tApply leading trailing d (tSettle d ev.time s).1 ev).1,
   (tSettle d ev.time s).2 ++ (tApply leading trailing d (tSettle d ev.time s).1 ev).2)

def tRun (leading trailing : Bool) (d : Nat) : DState α → List (TEv α) → List (Nat × α)
  | s, [] => dDrain s
  | s, ev :: rest => (tStep leading trailing d s ev).2 ++ tRun leading trailing d (tStep leading trailing d s ev).1 rest

/-- Every firing of a throttled function, as (time, argument), given everything that happened to it. -/
def throttleRun (leading trailing : Bool) (d : Nat) (evs : List (TEv α)) : List (Nat × α) :=
  tRun leading trailing d ⟨none, none⟩ evs

/-- The first call fires at once. -/
theorem throttle_first_call_fires_at_once (trailing : Bool) (d t : Nat) (a : α) :
    throttleRun true trailing d [TEv.call t a] = [(t, a)] := by
  simp [throttleRun, tRun, tStep, tSettle, tApply, dDrain]

/-- A call inside the window is ignored (without `trailing`). -/
theorem throttle_call_in_window_ignored (d t1 t2 : Nat) (a b : α) (h : t2 < t1 + d) :
    throttleRun true false d [TEv.call t1 a, TEv.call t2 b] = [(t1, a)] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  simp [throttleRun, tRun, tStep, tSettle, tApply, dDrain, TEv.time, this]

/-- A call after the window fires at once, like a first call. -/
theorem throttle_call_after_window_fires (trailing : Bool) (d t1 t2 : Nat) (a b : α) (h : t1 + d ≤ t2) :
    throttleRun true trailing d [TEv.call t1 a, TEv.call t2 b] = [(t1, a), (t2, b)] := by
  simp [throttleRun, tRun, tStep, tSettle, tApply, dDrain, TEv.time, h]

/-- An interval of zero, with `leading` on: three calls in time order all fire, each at its own
time. -/
theorem throttle_zero_interval_every_call_fires (trailing : Bool) (t1 t2 t3 : Nat) (a b c : α)
    (h12 : t1 ≤ t2) (h23 : t2 ≤ t3) :
    throttleRun true trailing 0 [TEv.call t1 a, TEv.call t2 b, TEv.call t3 c] = [(t1, a), (t2, b), (t3, c)] := by
  simp [throttleRun, tRun, tStep, tSettle, tApply, dDrain, TEv.time, h12, h23]

/-- With `leading` and `trailing` on: the first call fires at once and opens the window; of two
more calls inside the window, only the last fires, when the window ends. -/
theorem throttle_trailing_fires_last_at_window_end (d t1 t2 t3 : Nat) (a b c : α)
    (h2 : t2 < t1 + d) (h3 : t3 < t1 + d) :
    throttleRun true true d [TEv.call t1 a, TEv.call t2 b, TEv.call t3 c] = [(t1, a), (t1 + d, c)] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  have : ¬ (t1 + d ≤ t3) := by omega
  simp [throttleRun, tRun, tStep, tSettle, tApply, dDrain, TEv.time, *]

/-- Cancel drops the waiting call: nothing fires when the window ends. -/
theorem throttle_cancel_drops_the_waiting_call (d t1 t2 t3 : Nat) (a b : α)
    (h2 : t2 < t1 + d) (h3 : t3 < t1 + d) :
    throttleRun true true d [TEv.call t1 a, TEv.call t2 b, TEv.cancel t3] = [(t1, a)] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  have : ¬ (t1 + d ≤ t3) := by omega
  simp [throttleRun, tRun, tStep, tSettle, tApply, dDrain, TEv.time, *]

/-- Cancel does not reopen the gate: a call still inside the window stays ignored. -/
theorem throttle_cancel_keeps_the_window (d t1 t2 t3 : Nat) (a b : α)
    (h2 : t2 < t1 + d) (h3 : t3 < t1 + d) :
    throttleRun true false d [TEv.call t1 a, TEv.cancel t2, TEv.call t3 b] = [(t1, a)] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  have : ¬ (t1 + d ≤ t3) := by omega
  simp [throttleRun, tRun, tStep, tSettle, tApply, dDrain, TEv.time, *]

/-- Leading off, trailing on: the first call does not fire at once; the last of the window fires at its end. -/
theorem throttle_trailing_only (d t1 t2 : Nat) (a b : α) (h : t2 < t1 + d) :
    throttleRun false true d [TEv.call t1 a, TEv.call t2 b] = [(t1 + d, b)] := by
  have : ¬ (t1 + d ≤ t2) := by omega
  simp [throttleRun, tRun, tStep, tSettle, tApply, dDrain, TEv.time, this]

/-- Events in time order, none before `now`. -/
def tOrdered : Nat → List (TEv α) → Prop
  | _, [] => True
  | now, ev :: rest => now ≤ ev.time ∧ tOrdered ev.time rest

/-- Nothing can fire before this: the end of the window if one is open, else now. -/
def tBound (s : DState α) (now : Nat) : Nat :=
  match s.timer with
  | some w => w
  | none => now

theorem tStep_spacing (leading trailing : Bool) (d : Nat) (s : DState α) (ev : TEv α) (now : Nat)
    (h : now ≤ ev.time) :
    tBound s now ≤ tBound (tStep leading trailing d s ev).1 ev.time ∧
    (∀ e ∈ (tStep leading trailing d s ev).2,
      tBound s now ≤ e.1 ∧ e.1 + d ≤ tBound (tStep leading trailing d s ev).1 ev.time) ∧
    (tStep leading trailing d s ev).2.Pairwise (fun x y => x.1 + d ≤ y.1) := by
  obtain ⟨timer, pending⟩ := s
  cases ev with
  | call t a =>
    simp only [TEv.time] at h
    cases timer with
    | none => cases leading <;> simp [tStep, tSettle, tApply, tBound] <;> omega
    | some w =>
      by_cases hw : w ≤ t
      · cases pending with
        | none => cases leading <;> simp [tStep, tSettle, tApply, tBound, TEv.time, hw] <;> omega
        | some p =>
          by_cases hwd : w + d ≤ t
          · cases leading <;> simp [tStep, tSettle, tApply, tBound, TEv.time, hw, hwd] <;> omega
          · simp [tStep, tSettle, tApply, tBound, TEv.time, hw, hwd]
      · simp [tStep, tSettle, tApply, tBound, TEv.time, hw]
  | cancel t =>
    simp only [TEv.time] at h
    cases timer with
    | none => simp [tStep, tSettle, tApply, tBound, TEv.time]; omega
    | some w =>
      by_cases hw : w ≤ t
      · cases pending with
        | none => simp [tStep, tSettle, tApply, tBound, TEv.time, hw]
        | some p =>
          by_cases hwd : w + d ≤ t
          · simp [tStep, tSettle, tApply, tBound, TEv.time, hw, hwd]
          · simp [tStep, tSettle, tApply, tBound, TEv.time, hw, hwd]
      · simp [tStep, tSettle, tApply, tBound, TEv.time, hw]

theorem tRun_spacing (leading trailing : Bool) (d : Nat) (s : DState α) (evs : List (TEv α)) (now : Nat)
    (h : tOrdered now evs) :
    (∀ e ∈ tRun leading trailing d s evs, tBound s now ≤ e.1) ∧
    (tRun leading trailing d s evs).Pairwise (fun x y => x.1 + d ≤ y.1) := by
  induction evs generalizing s now with
  | nil =>
    obtain ⟨timer, pending⟩ := s
    cases timer <;> cases pending <;> simp [tRun, dDrain, tBound]
  | cons ev rest ih =>
    obtain ⟨h1, h2⟩ := h
    obtain ⟨hb, he, hp⟩ := tStep_spacing leading trailing d s ev now h1
    obtain ⟨ihb, ihp⟩ := ih (tStep leading trailing d s ev).1 ev.time h2
    simp only [tRun]
    refine ⟨?_, ?_⟩
    · intro e hmem
      rcases List.mem_append.mp hmem with hm | hm
      · exact (he e hm).1
      · exact Nat.le_trans hb (ihb e hm)
    · rw [List.pairwise_append]
      refine ⟨hp, ihp, ?_⟩
      intro x hx y hy
      exact Nat.le_trans (he x hx).2 (ihb y hy)

/-- The point of throttle: for events given in time order, in whatever mode, two firings are never
closer than `d`. -/
theorem throttle_firings_at_least_an_interval_apart (leading trailing : Bool) (d : Nat)
    (evs : List (TEv α)) (h : tOrdered 0 evs) :
    (throttleRun leading trailing d evs).Pairwise (fun x y => x.1 + d ≤ y.1) :=
  (tRun_spacing leading trailing d ⟨none, none⟩ evs 0 h).2

def tCalls : List (TEv α) → Nat
  | [] => 0
  | .call _ _ :: rest => tCalls rest + 1
  | _ :: rest => tCalls rest

theorem tStep_length (leading trailing : Bool) (d : Nat) (s : DState α) (ev : TEv α) :
    (tStep leading trailing d s ev).2.length
        + (if (tStep leading trailing d s ev).1.pending.isSome then 1 else 0)
      ≤ tCalls [ev] + (if s.pending.isSome then 1 else 0) := by
  obtain ⟨timer, pending⟩ := s
  cases ev with
  | call t a =>
    cases timer with
    | none => cases leading <;> cases trailing <;> cases pending <;> simp [tStep, tSettle, tApply, tCalls]
    | some w =>
      by_cases hw : w ≤ t
      · by_cases hwd : w + d ≤ t <;> cases leading <;> cases trailing <;> cases pending <;>
          simp [tStep, tSettle, tApply, tCalls, TEv.time, hw, hwd]
      · cases trailing <;> cases pending <;> simp [tStep, tSettle, tApply, tCalls, TEv.time, hw]
  | cancel t =>
    cases timer with
    | none => cases pending <;> simp [tStep, tSettle, tApply, tCalls]
    | some w =>
      by_cases hw : w ≤ t
      · cases pending <;> simp [tStep, tSettle, tApply, tCalls, TEv.time, hw]
      · cases pending <;> simp [tStep, tSettle, tApply, tCalls, TEv.time, hw]

theorem tCalls_cons (ev : TEv α) (rest : List (TEv α)) : tCalls (ev :: rest) = tCalls [ev] + tCalls rest := by
  cases ev <;> simp [tCalls] <;> omega

theorem tRun_length_le (leading trailing : Bool) (d : Nat) (s : DState α) (evs : List (TEv α)) :
    (tRun leading trailing d s evs).length ≤ tCalls evs + (if s.pending.isSome then 1 else 0) := by
  induction evs generalizing s with
  | nil =>
    simp only [tRun, dDrain, tCalls]
    cases s.timer <;> cases s.pending <;> simp
  | cons ev rest ih =>
    have hs := tStep_length leading trailing d s ev
    have hr := ih (tStep leading trailing d s ev).1
    rw [tCalls_cons]
    simp only [tRun, List.length_append]
    omega

/-- It never fires more often than it was called. -/
theorem throttle_never_fires_more_than_called (leading trailing : Bool) (d : Nat) (evs : List (TEv α)) :
    (throttleRun leading trailing d evs).length ≤ tCalls evs := by
  simpa [throttleRun] using tRun_length_le leading trailing d ⟨none, none⟩ evs

theorem tStep_mem (leading trailing : Bool) (d : Nat) (s : DState α) (ev : TEv α) (x : α) :
    ((∃ τ, (τ, x) ∈ (tStep leading trailing d s ev).2) ∨ (tStep leading trailing d s ev).1.pending = some x) →
    s.pending = some x ∨ ∃ t, ev = TEv.call t x := by
  obtain ⟨timer, pending⟩ := s
  cases ev with
  | call t a =>
    cases timer with
    | none => cases leading <;> cases trailing <;> simp [tStep, tSettle, tApply] <;> intro h <;> simp [h]
    | some w =>
      by_cases hw : w ≤ t
      · cases pending with
        | none => cases leading <;> cases trailing <;> simp [tStep, tSettle, tApply, TEv.time, hw] <;> intro h <;> simp [h]
        | some p =>
          by_cases hwd : w + d ≤ t <;> cases leading <;> cases trailing <;>
            simp [tStep, tSettle, tApply, TEv.time, hw, hwd] <;> grind
      · cases trailing <;> simp [tStep, tSettle, tApply, TEv.time, hw] <;> grind
  | cancel t =>
    cases timer with
    | none => simp [tStep, tSettle, tApply]
    | some w =>
      by_cases hw : w ≤ t
      · cases pending <;> simp [tStep, tSettle, tApply, TEv.time, hw] <;> grind
      · simp [tStep, tSettle, tApply, TEv.time, hw]

theorem tRun_mem (leading trailing : Bool) (d : Nat) (s : DState α) (evs : List (TEv α)) (x : Nat × α)
    (hx : x ∈ tRun leading trailing d s evs) :
    s.pending = some x.2 ∨ ∃ t, TEv.call t x.2 ∈ evs := by
  induction evs generalizing s with
  | nil =>
    simp only [tRun, dDrain] at hx
    cases ht : s.timer <;> cases hp : s.pending <;> simp_all
  | cons ev rest ih =>
    have hs := tStep_mem leading trailing d s ev x.2
    simp only [tRun, List.mem_append] at hx
    rcases hx with hx | hx
    · rcases hs (Or.inl ⟨x.1, hx⟩) with h | ⟨t, h⟩
      · exact Or.inl h
      · exact Or.inr ⟨t, by simp [h]⟩
    · rcases ih _ hx with h | ⟨t, h⟩
      · rcases hs (Or.inr h) with h | ⟨t, h⟩
        · exact Or.inl h
        · exact Or.inr ⟨t, by simp [h]⟩
      · exact Or.inr ⟨t, by simp [h]⟩

/-- It never invents an argument: whatever it fires with was handed to it in some call. -/
theorem throttle_fires_only_what_was_called (leading trailing : Bool) (d : Nat) (evs : List (TEv α))
    (x : Nat × α) (hx : x ∈ throttleRun leading trailing d evs) : ∃ t, TEv.call t x.2 ∈ evs := by
  rcases tRun_mem leading trailing d ⟨none, none⟩ evs x hx with h | h
  · simp at h
  · exact h

end throttle

/-! ## defer: do this later, unless cancelled

One piece of work, scheduled `d` after the call. Cancels may arrive at any times. A cancel that
arrives no later than `d` wins: this is what "a delay of zero is still later" means, the caller
always gets the chance to cancel. The model is close to the definition; its worth is that every
language is checked against the same one. -/

section defer

variable {α ε : Type}

/-- How a deferred piece of work can end. -/
inductive DeferOutcome (α ε : Type) where
  | value (a : α)
  | failed (e : ε)
  | cancelled
  deriving DecidableEq

/-- What happened: the outcome, how many times the work ran, and when the promise settled. -/
structure DeferResult (α ε : Type) where
  outcome : DeferOutcome α ε
  runs : Nat
  settledAt : Nat

def deferOutcomeOf : Except ε α → DeferOutcome α ε
  | .ok a => .value a
  | .error e => .failed e

/-- `work` is what the function would do if it ran; `cancels` are the times cancel is called. -/
def deferRun (d : Nat) (work : Except ε α) (cancels : List Nat) : DeferResult α ε :=
  match cancels.find? (· ≤ d) with
  | some c => ⟨.cancelled, 0, c⟩
  | none => ⟨deferOutcomeOf work, 1, d⟩

/-- Not cancelled: the work runs exactly once, exactly `d` after the call, never earlier. -/
theorem defer_runs_once_at_the_delay (d : Nat) (work : Except ε α) :
    (deferRun d work []).runs = 1 ∧ (deferRun d work []).settledAt = d := by
  simp [deferRun]

/-- The promise gives the work's own value. -/
theorem defer_gives_the_value (d : Nat) (a : α) :
    (deferRun d (.ok a : Except ε α) []).outcome = .value a := by
  simp [deferRun, deferOutcomeOf]

/-- The work's own error comes out unchanged. -/
theorem defer_gives_the_error_unchanged (d : Nat) (e : ε) :
    (deferRun d (.error e : Except ε α) []).outcome = .failed e := by
  simp [deferRun, deferOutcomeOf]

/-- Cancelled in time: the work never runs, and the promise settles at once, at the cancel. -/
theorem defer_cancel_in_time (d c : Nat) (work : Except ε α) (rest : List Nat) (h : c ≤ d) :
    deferRun d work (c :: rest) = ⟨.cancelled, 0, c⟩ := by
  simp [deferRun, h]

/-- A cancel after the work has run changes nothing. -/
theorem defer_cancel_too_late_changes_nothing (d c : Nat) (work : Except ε α) (h : d < c) :
    deferRun d work [c] = deferRun d work [] := by
  have : ¬ (c ≤ d) := by omega
  simp [deferRun, this]

/-- A delay of zero is still later: a cancel at the very instant of the call prevents the work. -/
theorem defer_zero_delay_can_still_be_cancelled (work : Except ε α) :
    (deferRun 0 work [0]).outcome = .cancelled ∧ (deferRun 0 work [0]).runs = 0 := by
  simp [deferRun]

/-- The work runs at most once, whatever is cancelled and when. -/
theorem defer_runs_at_most_once (d : Nat) (work : Except ε α) (cancels : List Nat) :
    (deferRun d work cancels).runs ≤ 1 := by
  unfold deferRun
  cases cancels.find? (· ≤ d) <;> simp

/-- The work did not run exactly when some cancel came in time. "Cancelled" is never a guess. -/
theorem defer_did_not_run_iff_cancelled_in_time (d : Nat) (work : Except ε α) (cancels : List Nat) :
    (deferRun d work cancels).runs = 0 ↔ ∃ c ∈ cancels, c ≤ d := by
  unfold deferRun
  cases h : cancels.find? (· ≤ d) with
  | none =>
    simp only [List.find?_eq_none, decide_eq_true_eq] at h
    simp only [Nat.succ_ne_zero, false_iff, not_exists, not_and]
    exact h
  | some c =>
    have hm := List.mem_of_find?_eq_some h
    have hc := List.find?_some h
    simp only [decide_eq_true_eq] at hc
    simp only [true_iff]
    exact ⟨c, hm, hc⟩

/-- The outcome says "cancelled" only when the work did not run: a cancel never hides a result. -/
theorem defer_cancelled_means_it_did_not_run (d : Nat) (work : Except ε α) (cancels : List Nat)
    (h : (deferRun d work cancels).runs = 1) : (deferRun d work cancels).outcome = deferOutcomeOf work := by
  unfold deferRun at h ⊢
  cases hf : cancels.find? (· ≤ d) <;> simp_all

/-- Cancelling again changes nothing: once a cancel has taken effect, later ones are ignored. -/
theorem defer_cancel_again_changes_nothing (d c : Nat) (work : Except ε α) (rest more : List Nat)
    (h : c ≤ d) : deferRun d work (c :: rest ++ more) = deferRun d work (c :: rest) := by
  simp [deferRun, h]

end defer

end Uncode.L1
