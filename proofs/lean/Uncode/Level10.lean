import Uncode.Level9

/-!
# Level 10: mirror, empathy, narrative

Small models of the level 10 bricks and the rules proved on them. The code in each language is
tested against these rules and compared with these definitions; it is not proved.
-/

namespace Uncode.L10

/-! ## mirror: to be written -/

section mirror

end mirror

-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)

/-! ## empathy: to be written -/

section empathy

end empathy

-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)
-- (space kept between the sections so that three workers can fill them at once)

/-! ## narrative: the chapters of the events chronicled, cut where a shift comes; the arcs, each with
the words of its origin, its heading and its destination; the arcs that drift, whose heading has
more words outside the mission than the threshold allows, and since which events; and how much of
a period fits an arc. Events, arcs and words are numbers, a time is a number, and a deviation, a
coherence and the threshold are fractions. -/

section narrative

/-- An event: its id, its time, and whether it is a shift. -/
structure NaEvent where
  id : Nat
  time : Nat
  shift : Bool
deriving DecidableEq, Repr

/-- The events in the order of their time; those of the same time stay in the order given. -/
def naByTime (evs : List NaEvent) : List NaEvent := evs.mergeSort fun a b => decide (a.time ≤ b.time)

/-- The events cut into chapters, `cur` being the chapter still open: a shift starts a new chapter
when the open one has at least `min` events, and joins it otherwise. -/
def naSplit (min : Nat) : List NaEvent → List NaEvent → List (List NaEvent)
  | [], cur => if cur = [] then [] else [cur]
  | e :: rest, cur =>
    if e.shift = true ∧ cur ≠ [] ∧ min ≤ cur.length then cur :: naSplit min rest [e]
    else naSplit min rest (cur ++ [e])

/-- The chapters of the events chronicled, the oldest first. -/
def naChapters (min : Nat) (evs : List NaEvent) : List (List NaEvent) := naSplit min (naByTime evs) []

theorem na_split_flatten (min : Nat) : ∀ (evs cur : List NaEvent), (naSplit min evs cur).flatten = cur ++ evs
  | [], cur => by
    by_cases h : cur = [] <;> simp [naSplit, h]
  | e :: rest, cur => by
    unfold naSplit
    split
    · simp [na_split_flatten min rest [e]]
    · simp [na_split_flatten min rest (cur ++ [e])]

theorem na_split_no_empty (min : Nat) : ∀ (evs cur : List NaEvent), ∀ c ∈ naSplit min evs cur, c ≠ []
  | [], cur => by
    by_cases h : cur = [] <;> simp [naSplit, h]
  | e :: rest, cur => by
    unfold naSplit
    split
    · next h =>
      intro c hc
      rcases List.mem_cons.1 hc with rfl | hc
      · exact h.2.1
      · exact na_split_no_empty min rest [e] c hc
    · exact na_split_no_empty min rest (cur ++ [e])

theorem na_split_first (min : Nat) : ∀ (evs cur : List NaEvent), cur ≠ [] →
    ∃ f t, naSplit min evs cur = f :: t ∧ f.head? = cur.head?
  | [], cur, h => ⟨cur, [], by simp [naSplit, h], rfl⟩
  | e :: rest, cur, h => by
    unfold naSplit
    split
    · exact ⟨cur, _, rfl, rfl⟩
    · obtain ⟨f, t, h1, h2⟩ := na_split_first min rest (cur ++ [e]) (by simp)
      refine ⟨f, t, h1, ?_⟩
      rw [h2]
      cases cur with
      | nil => exact absurd rfl h
      | cons x xs => rfl

theorem na_split_later_start (min : Nat) : ∀ (evs cur : List NaEvent), ∀ c ∈ (naSplit min evs cur).tail,
    ∃ e r, c = e :: r ∧ e.shift = true
  | [], cur => by
    by_cases h : cur = [] <;> simp [naSplit, h]
  | e :: rest, cur => by
    unfold naSplit
    split
    · next h =>
      intro c hc
      obtain ⟨f, t, h1, h2⟩ := na_split_first min rest [e] (by simp)
      have ih := na_split_later_start min rest [e]
      rw [h1] at ih
      simp only [List.tail_cons] at hc ih
      rw [h1] at hc
      rcases List.mem_cons.1 hc with rfl | hc
      · cases c with
        | nil => simp at h2
        | cons x xs =>
          simp only [List.head?_cons, Option.some.injEq] at h2
          exact ⟨x, xs, rfl, h2 ▸ h.1⟩
      · exact ih c hc
    · exact na_split_later_start min rest (cur ++ [e])

theorem na_split_closed_long (min : Nat) : ∀ (evs cur : List NaEvent), ∀ c ∈ (naSplit min evs cur).dropLast,
    min ≤ c.length
  | [], cur => by
    by_cases h : cur = [] <;> simp [naSplit, h]
  | e :: rest, cur => by
    unfold naSplit
    split
    · next h =>
      intro c hc
      obtain ⟨f, t, h1, _⟩ := na_split_first min rest [e] (by simp)
      rw [List.dropLast_cons_of_ne_nil (by simp [h1])] at hc
      rcases List.mem_cons.1 hc with rfl | hc
      · exact h.2.2
      · exact na_split_closed_long min rest [e] c hc
    · exact na_split_closed_long min rest (cur ++ [e])

/-- No shift sits inside the list after at least `min` events. -/
def NaTight (min : Nat) (c : List NaEvent) : Prop :=
  ∀ pre e post, c = pre ++ e :: post → pre ≠ [] → e.shift = true → pre.length < min

theorem na_split_tight (min : Nat) : ∀ (evs cur : List NaEvent), NaTight min cur →
    ∀ c ∈ naSplit min evs cur, NaTight min c
  | [], cur, hg => by
    by_cases h : cur = []
    · simp [naSplit, h]
    · simp only [naSplit, h, if_false, List.mem_singleton]
      rintro c rfl
      exact hg
  | e :: rest, cur, hg => by
    unfold naSplit
    split
    · intro c hc
      rcases List.mem_cons.1 hc with rfl | hc
      · exact hg
      · refine na_split_tight min rest [e] ?_ c hc
        intro pre x post hx hpre _
        have hl := congrArg List.length hx
        cases pre with
        | nil => exact absurd rfl hpre
        | cons p ps => simp at hl
    · next hno =>
      refine na_split_tight min rest (cur ++ [e]) ?_
      intro pre x post hx hpre hshift
      rcases List.eq_nil_or_concat post with rfl | ⟨L, b, rfl⟩
      · have hx' : cur ++ [e] = pre ++ [x] := hx
        obtain ⟨h1, h2⟩ := List.append_inj' hx' rfl
        have h3 : e = x := by simpa using h2
        subst h1 h3
        exact Nat.lt_of_not_le fun hle => hno ⟨hshift, hpre, hle⟩
      · have hx' : cur ++ [e] = (pre ++ x :: L) ++ [b] := by simpa using hx
        obtain ⟨h1, _⟩ := List.append_inj' hx' rfl
        exact hg pre x L h1 hpre hshift

/-- The chapters, one after the other, are the events in the order of their time: no event is left
out and none is added. -/
theorem narrative_chapters_keep_every_event (min : Nat) (evs : List NaEvent) :
    (naChapters min evs).flatten = naByTime evs := by
  simp [naChapters, na_split_flatten]

/-- Every event chronicled is in the chapters as often as it was given: once. -/
theorem narrative_chapters_hold_the_events (min : Nat) (evs : List NaEvent) :
    (naChapters min evs).flatten.Perm evs := by
  rw [narrative_chapters_keep_every_event]
  exact List.mergeSort_perm _ _

/-- Read from the first chapter to the last, no event comes before an earlier one. -/
theorem narrative_chapters_in_time_order (min : Nat) (evs : List NaEvent) :
    (naChapters min evs).flatten.Pairwise fun a b => a.time ≤ b.time := by
  rw [narrative_chapters_keep_every_event]
  have h := List.pairwise_mergeSort (le := fun (a b : NaEvent) => decide (a.time ≤ b.time))
    (fun a b c hab hbc => by simp only [decide_eq_true_eq] at *; omega)
    (fun a b => by simp only [Bool.or_eq_true, decide_eq_true_eq]; omega) evs
  simpa [naByTime] using h

/-- No chapter is empty. -/
theorem narrative_no_empty_chapter (min : Nat) (evs : List NaEvent) : ∀ c ∈ naChapters min evs, c ≠ [] :=
  na_split_no_empty min _ []

/-- Every chapter after the first starts with a shift. -/
theorem narrative_later_chapter_starts_with_shift (min : Nat) (evs : List NaEvent) :
    ∀ c ∈ (naChapters min evs).tail, ∃ e r, c = e :: r ∧ e.shift = true :=
  na_split_later_start min _ []

/-- Every chapter but the last has at least `min` events. -/
theorem narrative_closed_chapter_long_enough (min : Nat) (evs : List NaEvent) :
    ∀ c ∈ (naChapters min evs).dropLast, min ≤ c.length :=
  na_split_closed_long min _ []

/-- A shift that is inside a chapter, not at its start, came when the chapter had fewer than `min`
events. So a shift that comes when the chapter has `min` events always starts a chapter. -/
theorem narrative_shift_inside_came_early (min : Nat) (evs : List NaEvent) (c pre post : List NaEvent)
    (e : NaEvent) (hc : c ∈ naChapters min evs) (h : c = pre ++ e :: post) (hpre : pre ≠ [])
    (hs : e.shift = true) : pre.length < min :=
  na_split_tight min _ [] (fun _ _ _ h _ _ => absurd h (by simp)) c hc pre e post h hpre hs

theorem na_split_no_shift (min : Nat) : ∀ (evs cur : List NaEvent), (∀ e ∈ evs, e.shift = false) →
    cur ++ evs ≠ [] → naSplit min evs cur = [cur ++ evs]
  | [], cur, _, hne => by
    have : cur ≠ [] := by simpa using hne
    simp [naSplit, this]
  | e :: rest, cur, h, _ => by
    have he : e.shift = false := h e (by simp)
    unfold naSplit
    rw [if_neg (by simp [he])]
    rw [na_split_no_shift min rest (cur ++ [e]) (fun x hx => h x (by simp [hx])) (by simp)]
    simp

/-- With no shift among the events, there is one chapter and it holds them all. -/
theorem narrative_no_shift_one_chapter (min : Nat) (evs : List NaEvent) (h : ∀ e ∈ evs, e.shift = false)
    (hne : evs ≠ []) : naChapters min evs = [naByTime evs] := by
  have hp : (naByTime evs).Perm evs := List.mergeSort_perm _ _
  have h1 : naSplit min (naByTime evs) [] = [[] ++ naByTime evs] :=
    na_split_no_shift min (naByTime evs) [] (fun e he => h e (hp.mem_iff.1 he))
      (by
        intro h0
        have h2 : naByTime evs = [] := by simpa using h0
        rw [h2] at hp
        exact hne hp.symm.eq_nil)
  simpa [naChapters] using h1

/-- With no event there is no chapter. -/
theorem narrative_no_event_no_chapter (min : Nat) : naChapters min [] = [] := by
  simp only [naChapters, naByTime, List.mergeSort_nil]
  simp [naSplit]

/-- Whether an arc is still followed, or closed as completed or as abandoned. -/
inductive NaStatus where
  | active
  | completed
  | abandoned
deriving DecidableEq, Repr

/-- An event put on an arc, with the words of where the arc was heading after it. -/
structure NaStep where
  event : Nat
  words : List Nat
deriving DecidableEq, Repr

/-- An arc: the words of its origin and of its destination, its steps and its status. -/
structure NaArc where
  id : Nat
  origin : List Nat
  destination : List Nat
  steps : List NaStep
  status : NaStatus
deriving DecidableEq, Repr

/-- The words of the mission of an arc: those of its origin and of its destination. -/
def naMission (a : NaArc) : List Nat := a.origin ++ a.destination

/-- The words of where the arc is heading: those of its last step, or of its origin. -/
def naHeading (a : NaArc) : List Nat :=
  match a.steps.getLast? with
  | some s => s.words
  | none => a.origin

/-- The words of `ws`, each once, that are not words of the mission. -/
def naStray (mission ws : List Nat) : List Nat := (L9.trDedup ws).filter fun w => !mission.contains w

/-- The deviation of `ws` from the mission, as a fraction: the stray words over all the words. -/
def naDev (mission ws : List Nat) : Nat × Nat := ((naStray mission ws).length, (L9.trDedup ws).length)

/-- Whether the fraction `x` is above the threshold `tn / td`. -/
def naOver (tn td : Nat) (x : Nat × Nat) : Bool := decide (tn * x.2 < x.1 * td)

/-- Whether the words `ws` are off the mission of the arc. -/
def naOff (tn td : Nat) (a : NaArc) (ws : List Nat) : Bool := naOver tn td (naDev (naMission a) ws)

/-- Whether the arc drifts: it is active and its heading is off its mission. -/
def naDrifting (tn td : Nat) (a : NaArc) : Bool := a.status == .active && naOff tn td a (naHeading a)

/-- The arcs that drift, in the order of the arcs. -/
def naDrifts (tn td : Nat) (arcs : List NaArc) : List NaArc := arcs.filter (naDrifting tn td)

/-- The last unbroken run of steps that are off the mission. -/
def naCauseSteps (tn td : Nat) (a : NaArc) : List NaStep :=
  (a.steps.reverse.takeWhile fun s => naOff tn td a s.words).reverse

/-- The events of that run: since when the arc is off its mission. -/
def naCauses (tn td : Nat) (a : NaArc) : List Nat := (naCauseSteps tn td a).map (·.event)

/-- The severity of a deviation: 2 (high) above 4/5, 1 (medium) above 3/5, else 0 (low). -/
def naSeverity (x : Nat × Nat) : Nat := if 4 * x.2 < 5 * x.1 then 2 else if 3 * x.2 < 5 * x.1 then 1 else 0

/-- A word is stray exactly when it is a word of the heading and not a word of the mission. -/
theorem narrative_stray_exact (mission ws : List Nat) (w : Nat) :
    w ∈ naStray mission ws ↔ w ∈ ws ∧ w ∉ mission := by
  simp [naStray, L9.tr_dedup_mem]

/-- No stray word is listed twice. -/
theorem narrative_stray_once (mission ws : List Nat) : (naStray mission ws).Nodup :=
  (L9.tr_dedup_nodup ws).sublist List.filter_sublist

/-- A deviation is from 0 to 1: the stray words are never more than the words. -/
theorem narrative_deviation_bounded (mission ws : List Nat) : (naDev mission ws).1 ≤ (naDev mission ws).2 := by
  simp only [naDev, naStray]
  exact List.length_filter_le _ _

/-- The deviation is 0 exactly when every word of the heading is a word of the mission. -/
theorem narrative_no_deviation_exact (mission ws : List Nat) :
    (naDev mission ws).1 = 0 ↔ ∀ w ∈ ws, w ∈ mission := by
  simp only [naDev, List.length_eq_zero_iff]
  constructor
  · intro h w hw
    apply Classical.byContradiction
    intro hn
    have : w ∈ naStray mission ws := (narrative_stray_exact mission ws w).2 ⟨hw, hn⟩
    rw [h] at this
    exact absurd this (by simp)
  · intro h
    apply List.eq_nil_iff_forall_not_mem.2
    intro w hw
    obtain ⟨h1, h2⟩ := (narrative_stray_exact mission ws w).1 hw
    exact h2 (h w h1)

theorem na_over_zero (tn td : Nat) (x : Nat × Nat) (h : x.1 = 0) : naOver tn td x = false := by
  simp [naOver, h]

/-- An arc whose heading has only words of its mission does not drift, whatever the threshold. -/
theorem narrative_on_mission_never_drifts (tn td : Nat) (a : NaArc)
    (h : ∀ w ∈ naHeading a, w ∈ naMission a) : naDrifting tn td a = false := by
  simp [naDrifting, naOff, na_over_zero tn td _ ((narrative_no_deviation_exact _ _).2 h)]

/-- An arc with no event on it does not drift: it is heading where it started. -/
theorem narrative_new_arc_does_not_drift (tn td : Nat) (a : NaArc) (h : a.steps = []) :
    naDrifting tn td a = false := by
  apply narrative_on_mission_never_drifts
  intro w hw
  simp only [naHeading, h, List.getLast?_nil] at hw
  simp [naMission, hw]

/-- The drifts are exactly the active arcs whose deviation is above the threshold. -/
theorem narrative_drift_exact (tn td : Nat) (arcs : List NaArc) (a : NaArc) :
    a ∈ naDrifts tn td arcs ↔ a ∈ arcs ∧ a.status = .active ∧
      tn * (naDev (naMission a) (naHeading a)).2 < (naDev (naMission a) (naHeading a)).1 * td := by
  simp [naDrifts, naDrifting, naOff, naOver]

/-- An arc that is completed or abandoned is never among the drifts. -/
theorem narrative_closed_arc_never_drifts (tn td : Nat) (arcs : List NaArc) (a : NaArc)
    (h : a.status ≠ .active) : a ∉ naDrifts tn td arcs := fun hm =>
  h ((narrative_drift_exact tn td arcs a).1 hm).2.1

/-- With a threshold of 1 or more, nothing drifts. -/
theorem narrative_threshold_one_no_drift (tn td : Nat) (arcs : List NaArc) (h : td ≤ tn) :
    naDrifts tn td arcs = [] := by
  apply List.eq_nil_iff_forall_not_mem.2
  intro a ha
  have h1 := ((narrative_drift_exact tn td arcs a).1 ha).2.2
  have h2 := narrative_deviation_bounded (naMission a) (naHeading a)
  have h3 : (naDev (naMission a) (naHeading a)).1 * td ≤ (naDev (naMission a) (naHeading a)).2 * tn :=
    Nat.mul_le_mul h2 h
  rw [Nat.mul_comm tn] at h1
  omega

/-- Under a lower threshold every drift is still a drift. -/
theorem narrative_lower_threshold_keeps_drifts (tn tn' td : Nat) (arcs : List NaArc) (a : NaArc)
    (h : tn' ≤ tn) (ha : a ∈ naDrifts tn td arcs) : a ∈ naDrifts tn' td arcs := by
  rw [narrative_drift_exact] at ha ⊢
  refine ⟨ha.1, ha.2.1, Nat.lt_of_le_of_lt (Nat.mul_le_mul_right _ h) ha.2.2⟩

theorem na_take_while_all (p : NaStep → Bool) : ∀ (l : List NaStep) (x : NaStep), x ∈ l.takeWhile p → p x = true
  | [], x, h => by simp at h
  | a :: l, x, h => by
    rw [List.takeWhile_cons] at h
    split at h
    · next hp =>
      rcases List.mem_cons.1 h with rfl | h
      · exact hp
      · exact na_take_while_all p l x h
    · simp at h

/-- Every cause is an event of the arc. -/
theorem narrative_causes_are_on_the_arc (tn td : Nat) (a : NaArc) :
    ∀ e ∈ naCauses tn td a, e ∈ a.steps.map (·.event) := by
  intro e he
  simp only [naCauses, naCauseSteps, List.mem_map, List.mem_reverse] at he ⊢
  obtain ⟨s, hs, rfl⟩ := he
  exact ⟨s, List.mem_reverse.1 ((List.takeWhile_sublist _).subset hs), rfl⟩

/-- Every step among the causes is off the mission. -/
theorem narrative_causes_are_all_off (tn td : Nat) (a : NaArc) :
    ∀ s ∈ naCauseSteps tn td a, naOff tn td a s.words = true := by
  intro s hs
  simp only [naCauseSteps, List.mem_reverse] at hs
  exact na_take_while_all _ _ s hs

/-- The causes are the end of the steps of the arc, and the step just before them, when there is
one, is on the mission: the run is whole. -/
theorem narrative_causes_are_the_whole_run (tn td : Nat) (a : NaArc) :
    ∃ pre, a.steps = pre ++ naCauseSteps tn td a ∧
      ∀ s, pre.getLast? = some s → naOff tn td a s.words = false := by
  refine ⟨(a.steps.reverse.dropWhile fun s => naOff tn td a s.words).reverse, ?_, ?_⟩
  · rw [naCauseSteps, ← List.reverse_append, List.takeWhile_append_dropWhile, List.reverse_reverse]
  · intro s hs
    rw [List.getLast?_reverse] at hs
    have h := List.head?_dropWhile_not (fun s => naOff tn td a s.words) a.steps.reverse
    rw [hs] at h
    simpa using h

/-- An arc that drifts has a cause: its last event is one. -/
theorem narrative_drift_has_a_cause (tn td : Nat) (a : NaArc) (h : naDrifting tn td a = true) :
    naCauses tn td a ≠ [] := by
  simp only [naDrifting, Bool.and_eq_true] at h
  rcases List.eq_nil_or_concat a.steps with h0 | ⟨L, s, hL⟩
  · have := narrative_new_arc_does_not_drift tn td a h0
    simp [naDrifting, h.1, h.2] at this
  · have hh : naHeading a = s.words := by simp [naHeading, hL]
    have hoff : naOff tn td a s.words = true := hh ▸ h.2
    simp [naCauses, naCauseSteps, hL, hoff]

/-- A severity is 0, 1 or 2, and it is 2 exactly when the deviation is above 4/5. -/
theorem narrative_severity_exact (x : Nat × Nat) :
    naSeverity x ≤ 2 ∧ (naSeverity x = 2 ↔ 4 * x.2 < 5 * x.1) ∧ (naSeverity x = 0 ↔ 5 * x.1 ≤ 3 * x.2) := by
  unfold naSeverity
  split
  · omega
  · split <;> omega

/-- What the narrative holds: the events chronicled, the arcs, and the number of the next arc. -/
structure NaState where
  events : List NaEvent
  arcs : List NaArc
  next : Nat

/-- A call that changes the narrative. -/
inductive NaOp where
  | chronicle (e : NaEvent)
  | track (origin destination : List Nat)
  | advance (arc event : Nat) (words : List Nat)
  | complete (arc : Nat)
  | abandon (arc : Nat)

/-- Whether an event of this id was chronicled. -/
def naKnown (s : NaState) (id : Nat) : Bool := s.events.any (·.id == id)

/-- Put the event on the arc `arc`, when that arc is active and does not have it. -/
def naPut (arc event : Nat) (words : List Nat) (a : NaArc) : NaArc :=
  if a.id = arc ∧ a.status = .active ∧ event ∉ a.steps.map (·.event) then
    { a with steps := a.steps ++ [⟨event, words⟩] }
  else a

/-- Close the arc `arc` with the status `st`, when it is active. -/
def naClose (arc : Nat) (st : NaStatus) (a : NaArc) : NaArc :=
  if a.id = arc ∧ a.status = .active then { a with status := st } else a

/-- One call. A call that is refused changes nothing. -/
def naStep (s : NaState) : NaOp → NaState
  | .chronicle e => if naKnown s e.id then s else { s with events := s.events ++ [e] }
  | .track o d => { s with arcs := s.arcs ++ [⟨s.next, o, d, [], .active⟩], next := s.next + 1 }
  | .advance arc event words => if naKnown s event then { s with arcs := s.arcs.map (naPut arc event words) } else s
  | .complete arc => { s with arcs := s.arcs.map (naClose arc .completed) }
  | .abandon arc => { s with arcs := s.arcs.map (naClose arc .abandoned) }

/-- The narrative after the calls, from an empty one. -/
def naRun (ops : List NaOp) : NaState := ops.foldl naStep ⟨[], [], 1⟩

/-- What holds of a narrative after any calls. -/
def NaOk (s : NaState) : Prop :=
  (s.events.map (·.id)).Nodup ∧ (s.arcs.map (·.id)).Nodup ∧ (∀ a ∈ s.arcs, a.id < s.next) ∧
  (∀ a ∈ s.arcs, (a.steps.map (·.event)).Nodup) ∧
  (∀ a ∈ s.arcs, ∀ st ∈ a.steps, st.event ∈ s.events.map (·.id))

theorem na_known_iff (s : NaState) (id : Nat) : naKnown s id = true ↔ id ∈ s.events.map (·.id) := by
  simp only [naKnown, List.any_eq_true, beq_iff_eq, List.mem_map]

theorem na_put_id (arc event : Nat) (words : List Nat) (a : NaArc) : (naPut arc event words a).id = a.id := by
  unfold naPut; split <;> rfl

theorem na_close_id (arc : Nat) (st : NaStatus) (a : NaArc) : (naClose arc st a).id = a.id := by
  unfold naClose; split <;> rfl

theorem na_close_steps (arc : Nat) (st : NaStatus) (a : NaArc) : (naClose arc st a).steps = a.steps := by
  unfold naClose; split <;> rfl

theorem na_map_ids (f : NaArc → NaArc) (hf : ∀ a, (f a).id = a.id) (arcs : List NaArc) :
    (arcs.map f).map (·.id) = arcs.map (·.id) := by
  induction arcs with
  | nil => rfl
  | cons a t ih => simp [hf a, ih]

theorem na_step_ok (s : NaState) (op : NaOp) (h : NaOk s) : NaOk (naStep s op) := by
  obtain ⟨h1, h2, h3, h4, h5⟩ := h
  cases op with
  | chronicle e =>
    simp only [naStep]
    split
    · exact ⟨h1, h2, h3, h4, h5⟩
    · next hk =>
      refine ⟨?_, h2, h3, h4, ?_⟩
      · have hk' : e.id ∉ s.events.map (·.id) := fun hm => hk ((na_known_iff s e.id).2 hm)
        rw [List.map_append, List.nodup_append]
        refine ⟨h1, by simp, ?_⟩
        intro a ha b hb
        simp only [List.map_cons, List.map_nil, List.mem_singleton] at hb
        subst hb
        exact fun hab => hk' (hab ▸ ha)
      · intro a ha st hst
        simp only [List.map_append, List.mem_append]
        exact Or.inl (h5 a ha st hst)
  | track o d =>
    simp only [naStep]
    refine ⟨h1, ?_, ?_, ?_, ?_⟩
    · rw [List.map_append, List.nodup_append]
      refine ⟨h2, by simp, ?_⟩
      intro x hx y hy
      simp only [List.map_cons, List.map_nil, List.mem_singleton] at hy
      subst hy
      obtain ⟨a, ha, rfl⟩ := List.mem_map.1 hx
      exact Nat.ne_of_lt (h3 a ha)
    · intro a ha
      rcases List.mem_append.1 ha with ha | ha
      · exact Nat.lt_succ_of_lt (h3 a ha)
      · simp only [List.mem_singleton] at ha
        subst ha
        exact Nat.lt_succ_self _
    · intro a ha
      rcases List.mem_append.1 ha with ha | ha
      · exact h4 a ha
      · simp only [List.mem_singleton] at ha
        subst ha
        simp
    · intro a ha st hst
      rcases List.mem_append.1 ha with ha | ha
      · exact h5 a ha st hst
      · simp only [List.mem_singleton] at ha
        subst ha
        simp at hst
  | advance arc event words =>
    simp only [naStep]
    split
    · next hk =>
      have hk' := (na_known_iff s event).1 hk
      refine ⟨h1, ?_, ?_, ?_, ?_⟩
      · show ((s.arcs.map (naPut arc event words)).map (·.id)).Nodup
        rw [na_map_ids _ (na_put_id arc event words)]
        exact h2
      · intro a ha
        obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
        rw [na_put_id]
        exact h3 b hb
      · intro a ha
        obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
        unfold naPut
        split
        · next hc =>
          show ((b.steps ++ [NaStep.mk event words]).map NaStep.event).Nodup
          rw [List.map_append, List.nodup_append]
          refine ⟨h4 b hb, by simp, ?_⟩
          intro x hx y hy
          simp only [List.map_cons, List.map_nil, List.mem_singleton] at hy
          subst hy
          exact fun hxy => hc.2.2 (hxy ▸ hx)
        · exact h4 b hb
      · intro a ha st hst
        obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
        unfold naPut at hst
        split at hst
        · have hst' : st ∈ b.steps ++ [NaStep.mk event words] := hst
          rcases List.mem_append.1 hst' with hst' | hst'
          · exact h5 b hb st hst'
          · simp only [List.mem_singleton] at hst'
            subst hst'
            exact hk'
        · exact h5 b hb st hst
    · exact ⟨h1, h2, h3, h4, h5⟩
  | complete arc =>
    simp only [naStep]
    refine ⟨h1, ?_, ?_, ?_, ?_⟩
    · show ((s.arcs.map (naClose arc .completed)).map (·.id)).Nodup
      rw [na_map_ids _ (na_close_id arc .completed)]
      exact h2
    · intro a ha
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_id]
      exact h3 b hb
    · intro a ha
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_steps]
      exact h4 b hb
    · intro a ha st hst
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_steps] at hst
      exact h5 b hb st hst
  | abandon arc =>
    simp only [naStep]
    refine ⟨h1, ?_, ?_, ?_, ?_⟩
    · show ((s.arcs.map (naClose arc .abandoned)).map (·.id)).Nodup
      rw [na_map_ids _ (na_close_id arc .abandoned)]
      exact h2
    · intro a ha
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_id]
      exact h3 b hb
    · intro a ha
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_steps]
      exact h4 b hb
    · intro a ha st hst
      obtain ⟨b, hb, rfl⟩ := List.mem_map.1 ha
      rw [na_close_steps] at hst
      exact h5 b hb st hst

theorem na_run_ok (ops : List NaOp) : NaOk (naRun ops) := by
  have : ∀ (ops : List NaOp) (s : NaState), NaOk s → NaOk (ops.foldl naStep s) := by
    intro ops
    induction ops with
    | nil => exact fun s h => h
    | cons op t ih => exact fun s h => ih _ (na_step_ok s op h)
  exact this ops _ ⟨by simp, by simp, by simp, by simp, by simp⟩

/-- After any calls, no two events chronicled have the same id. -/
theorem narrative_event_ids_unique (ops : List NaOp) : ((naRun ops).events.map (·.id)).Nodup :=
  (na_run_ok ops).1

/-- After any calls, no two arcs have the same id. -/
theorem narrative_arc_ids_unique (ops : List NaOp) : ((naRun ops).arcs.map (·.id)).Nodup :=
  (na_run_ok ops).2.1

/-- After any calls, no event is on one arc twice. -/
theorem narrative_arc_holds_event_once (ops : List NaOp) :
    ∀ a ∈ (naRun ops).arcs, (a.steps.map (·.event)).Nodup :=
  (na_run_ok ops).2.2.2.1

/-- After any calls, every event on an arc was chronicled. -/
theorem narrative_arc_events_were_chronicled (ops : List NaOp) :
    ∀ a ∈ (naRun ops).arcs, ∀ st ∈ a.steps, st.event ∈ (naRun ops).events.map (·.id) :=
  (na_run_ok ops).2.2.2.2

/-- No call takes an event away or changes the order: what was chronicled stays as the start of
what is chronicled. -/
theorem narrative_events_stay (s : NaState) (op : NaOp) : s.events <+: (naStep s op).events := by
  cases op with
  | chronicle e =>
    simp only [naStep]
    split
    · exact List.prefix_refl _
    · exact List.prefix_append _ _
  | track o d => exact List.prefix_refl _
  | advance arc event words =>
    simp only [naStep]
    split <;> exact List.prefix_refl _
  | complete arc => exact List.prefix_refl _
  | abandon arc => exact List.prefix_refl _

/-- An arc that is completed or abandoned is changed by no call. -/
theorem narrative_closed_arc_stays (s : NaState) (op : NaOp) (a : NaArc) (ha : a ∈ s.arcs)
    (hc : a.status ≠ .active) : a ∈ (naStep s op).arcs := by
  have hput : ∀ arc event words, naPut arc event words a = a := by
    intro arc event words
    unfold naPut
    rw [if_neg (fun h => hc h.2.1)]
  have hclose : ∀ arc st, naClose arc st a = a := by
    intro arc st
    unfold naClose
    rw [if_neg (fun h => hc h.2)]
  cases op with
  | chronicle e =>
    simp only [naStep]
    split <;> exact ha
  | track o d => exact List.mem_append_left _ ha
  | advance arc event words =>
    simp only [naStep]
    split
    · exact List.mem_map.2 ⟨a, ha, hput arc event words⟩
    · exact ha
  | complete arc => exact List.mem_map.2 ⟨a, ha, hclose arc _⟩
  | abandon arc => exact List.mem_map.2 ⟨a, ha, hclose arc _⟩

/-- A call that puts on an arc an event that was not chronicled changes nothing. -/
theorem narrative_unknown_event_changes_nothing (s : NaState) (arc event : Nat) (words : List Nat)
    (h : event ∉ s.events.map (·.id)) : naStep s (.advance arc event words) = s := by
  have hk : naKnown s event = false := by
    cases hb : naKnown s event with
    | false => rfl
    | true => exact absurd ((na_known_iff s event).1 hb) h
  simp [naStep, hk]

/-- The events of the period: those from `lo` to `hi`, both counted, in the order chronicled. -/
def naPeriod (lo hi : Nat) (evs : List NaEvent) : List NaEvent :=
  evs.filter fun e => decide (lo ≤ e.time) && decide (e.time ≤ hi)

/-- Whether the event is on an arc that is not abandoned. -/
def naOnArc (arcs : List NaArc) (id : Nat) : Bool :=
  arcs.any fun a => a.status != .abandoned && a.steps.any (·.event == id)

/-- The events that are on an arc, and those that are on none. -/
def naAligned (arcs : List NaArc) (evs : List NaEvent) : List NaEvent := evs.filter fun e => naOnArc arcs e.id
def naUnaligned (arcs : List NaArc) (evs : List NaEvent) : List NaEvent := evs.filter fun e => !naOnArc arcs e.id

/-- The coherence of the events, as a fraction: those on an arc over all. -/
def naCoherence (arcs : List NaArc) (evs : List NaEvent) : Nat × Nat := ((naAligned arcs evs).length, evs.length)

/-- The value: 0 (unknown) with no event, 3 (high) from 7/10, 2 (moderate) from 4/10, else 1 (low). -/
def naValue (x : Nat × Nat) : Nat :=
  if x.2 = 0 then 0 else if 7 * x.2 ≤ 10 * x.1 then 3 else if 4 * x.2 ≤ 10 * x.1 then 2 else 1

/-- The chapters that are wholly inside the period. -/
def naWithin (lo hi : Nat) (chapters : List (List NaEvent)) : List (List NaEvent) :=
  chapters.filter fun c => c.all fun e => decide (lo ≤ e.time) && decide (e.time ≤ hi)

/-- The events of a period are exactly the events chronicled whose time is in it. -/
theorem narrative_period_exact (lo hi : Nat) (evs : List NaEvent) (e : NaEvent) :
    e ∈ naPeriod lo hi evs ↔ e ∈ evs ∧ lo ≤ e.time ∧ e.time ≤ hi := by
  simp [naPeriod]

/-- An event is aligned exactly when some arc that is not abandoned has it. -/
theorem narrative_aligned_exact (arcs : List NaArc) (evs : List NaEvent) (e : NaEvent) :
    e ∈ naAligned arcs evs ↔ e ∈ evs ∧ ∃ a ∈ arcs, a.status ≠ .abandoned ∧ e.id ∈ a.steps.map (·.event) := by
  simp only [naAligned, naOnArc, List.mem_filter, List.any_eq_true, Bool.and_eq_true, bne_iff_ne, ne_eq,
    beq_iff_eq, List.mem_map]

/-- Every event of the period is aligned or unaligned, and never both. -/
theorem narrative_aligned_or_not (arcs : List NaArc) (evs : List NaEvent) (e : NaEvent) (he : e ∈ evs) :
    (e ∈ naAligned arcs evs ∨ e ∈ naUnaligned arcs evs) ∧ ¬ (e ∈ naAligned arcs evs ∧ e ∈ naUnaligned arcs evs) := by
  simp only [naAligned, naUnaligned, List.mem_filter, he, true_and]
  cases naOnArc arcs e.id <;> simp

/-- The aligned and the unaligned together are as many as the events. -/
theorem narrative_aligned_and_not_count (arcs : List NaArc) (evs : List NaEvent) :
    (naAligned arcs evs).length + (naUnaligned arcs evs).length = evs.length := by
  induction evs with
  | nil => rfl
  | cons e t ih =>
    simp only [naAligned, naUnaligned, List.filter_cons] at ih ⊢
    cases naOnArc arcs e.id
    · simp only [Bool.false_eq_true, if_false, Bool.not_false, if_true, List.length_cons]
      omega
    · simp only [if_true, Bool.not_true, Bool.false_eq_true, if_false, List.length_cons]
      omega

/-- A coherence is from 0 to 1. -/
theorem narrative_coherence_bounded (arcs : List NaArc) (evs : List NaEvent) :
    (naCoherence arcs evs).1 ≤ (naCoherence arcs evs).2 := by
  simp only [naCoherence, naAligned]
  exact List.length_filter_le _ _

/-- The coherence is 1 exactly when no event is unaligned. -/
theorem narrative_fully_coherent_exact (arcs : List NaArc) (evs : List NaEvent) :
    (naCoherence arcs evs).1 = (naCoherence arcs evs).2 ↔ naUnaligned arcs evs = [] := by
  have h := narrative_aligned_and_not_count arcs evs
  simp only [naCoherence]
  rw [← List.length_eq_zero_iff]
  omega

/-- The value is unknown exactly when the period has no event. -/
theorem narrative_value_unknown_exact (arcs : List NaArc) (evs : List NaEvent) :
    naValue (naCoherence arcs evs) = 0 ↔ evs = [] := by
  simp only [naValue, naCoherence]
  rw [← List.length_eq_zero_iff]
  by_cases h0 : evs.length = 0
  · simp [h0]
  · by_cases h7 : 7 * evs.length ≤ 10 * (naAligned arcs evs).length
    · simp [h0, h7]
    · by_cases h4 : 4 * evs.length ≤ 10 * (naAligned arcs evs).length <;> simp [h0, h7, h4]

/-- When the period has an event and none is unaligned, the value is high. -/
theorem narrative_all_aligned_is_high (arcs : List NaArc) (evs : List NaEvent) (hne : evs ≠ [])
    (h : naUnaligned arcs evs = []) : naValue (naCoherence arcs evs) = 3 := by
  have h1 := (narrative_fully_coherent_exact arcs evs).2 h
  have h2 : evs.length ≠ 0 := fun h0 => hne (List.length_eq_zero_iff.1 h0)
  simp only [naCoherence] at h1
  simp only [naValue, naCoherence, h1]
  rw [if_neg h2, if_pos (by omega)]

/-- When the period has an event and none is aligned, the value is low. -/
theorem narrative_none_aligned_is_low (arcs : List NaArc) (evs : List NaEvent) (hne : evs ≠ [])
    (h : naAligned arcs evs = []) : naValue (naCoherence arcs evs) = 1 := by
  have h2 : evs.length ≠ 0 := fun h0 => hne (List.length_eq_zero_iff.1 h0)
  simp only [naValue, naCoherence, h, List.length_nil]
  rw [if_neg h2, if_neg (by omega), if_neg (by omega)]

/-- An abandoned arc aligns nothing: with only abandoned arcs, no event is aligned. -/
theorem narrative_abandoned_arcs_align_nothing (arcs : List NaArc) (evs : List NaEvent)
    (h : ∀ a ∈ arcs, a.status = .abandoned) : naAligned arcs evs = [] := by
  apply List.eq_nil_iff_forall_not_mem.2
  intro e he
  obtain ⟨_, a, ha, hs, _⟩ := (narrative_aligned_exact arcs evs e).1 he
  exact hs (h a ha)

/-- A chapter is counted in a report exactly when every one of its events is in the period. -/
theorem narrative_chapter_within_exact (lo hi : Nat) (chapters : List (List NaEvent)) (c : List NaEvent) :
    c ∈ naWithin lo hi chapters ↔ c ∈ chapters ∧ ∀ e ∈ c, lo ≤ e.time ∧ e.time ≤ hi := by
  simp [naWithin]

end narrative

end Uncode.L10
