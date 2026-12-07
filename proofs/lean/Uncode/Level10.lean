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

/-! ## empathy: a user is read from the newest interactions kept of that user and from nothing
else; the expertise follows the complex and simple queries and the share of errors; a destination
gone to twice, an error type met twice and any negative feedback are read as such, each once; the
needs come most certain first and the recommendations are the most certain of them; the profiles
come the user seen last first.

The model: users, destinations and error types are numbers; a query has a complexity (0 simple,
1 moderate, 2 complex); the expertise is 0 novice, 1 intermediate, 2 advanced, 3 expert; a
severity is 1 low, 2 medium, 3 high; a confidence is in tenths; a time is a whole number.
The code is `implementations/*/level-10/empathy`; `scripts/empathy_diff.py` compares it with these
definitions. -/

section empathy

/-- What a user was seen to do: a query of a complexity, a navigation to a destination, an error
of a type, or a feedback that is negative or not. -/
inductive EmKind where
  | query (cx : Nat)
  | nav (dest : Nat)
  | err (ty : Nat)
  | fb (neg : Bool)
  deriving DecidableEq, Repr

/-- An interaction: when, and what. -/
structure EmInt where
  ts : Nat
  kind : EmKind
  deriving DecidableEq, Repr

/-- The newest `depth` of a list whose last is the newest. -/
def emKeep {α : Type} (depth : Nat) (xs : List α) : List α := xs.drop (xs.length - depth)

/-- The interactions kept of user `u`, oldest first, after the observations `obs`. -/
def emOf (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat) : List EmInt :=
  emKeep depth ((obs.filter fun o => o.1 == u).map (·.2))

/-- The complexities of the queries, in order. -/
def emQueries (xs : List EmInt) : List Nat :=
  xs.filterMap fun i => match i.kind with | .query c => some c | _ => none

/-- The destinations of the navigations, in order. -/
def emDests (xs : List EmInt) : List Nat :=
  xs.filterMap fun i => match i.kind with | .nav d => some d | _ => none

/-- The types of the errors, in order. -/
def emErrs (xs : List EmInt) : List Nat :=
  xs.filterMap fun i => match i.kind with | .err t => some t | _ => none

/-- The times of the errors of type `t`. -/
def emErrTimes (xs : List EmInt) (t : Nat) : List Nat :=
  xs.filterMap fun i => match i.kind with | .err t' => if t' = t then some i.ts else none | _ => none

/-- The times of the negative feedback. -/
def emNegTimes (xs : List EmInt) : List Nat :=
  xs.filterMap fun i => match i.kind with | .fb true => some i.ts | _ => none

/-- The different numbers of a list, in the order they first come. -/
def emDedup : List Nat → List Nat
  | [] => []
  | x :: xs => x :: (emDedup xs).filter (· != x)

/-- The expertise of a user with `c` complex queries, `s` simple ones and `e` errors among `n`
interactions. -/
def emLevel (c s e n : Nat) : Nat :=
  if s < c ∧ e * 10 < n then 3
  else if s ≤ c ∧ 0 < c ∧ e * 5 < n then 2
  else if n * 2 < e * 5 then 0
  else 1

/-- The expertise the interactions show. -/
def emExpertise (xs : List EmInt) : Nat :=
  emLevel ((emQueries xs).count 2) ((emQueries xs).count 0) (emErrs xs).length xs.length

/-- The navigation preferences: each destination gone to at least twice, with how often. -/
def emNavPrefs (xs : List EmInt) : List (Nat × Nat) :=
  ((emDedup (emDests xs)).filter fun d => decide (2 ≤ (emDests xs).count d)).map
    fun d => (d, (emDests xs).count d)

/-- The first of a list with the greatest score. -/
def emBest (score : Nat → Nat) : List Nat → Option Nat
  | [] => none
  | x :: xs =>
    match emBest score xs with
    | none => some x
    | some y => if score y ≤ score x then some x else some y

/-- The complexity asked most often, the first seen among equals. -/
def emCxPref (xs : List EmInt) : Option Nat :=
  emBest (fun c => (emQueries xs).count c) (emDedup (emQueries xs))

/-- A goal: learning or exploring, how far it is out of 5, and how many interactions are behind it. -/
structure EmGoal where
  learn : Bool
  progress : Nat
  related : Nat
  deriving DecidableEq, Repr

/-- `[x]` when `c` holds, nothing otherwise. -/
def emWhen {α : Type} (c : Prop) [Decidable c] (x : α) : List α := if c then [x] else []

/-- The goals: exploring with three different destinations, learning with two complex queries. -/
def emGoals (xs : List EmInt) : List EmGoal :=
  emWhen (3 ≤ (emDedup (emDests xs)).length)
      ⟨false, min (emDedup (emDests xs)).length 5, (emDests xs).length⟩
  ++ emWhen (2 ≤ (emQueries xs).count 2) ⟨true, min ((emQueries xs).count 2) 5, (emQueries xs).count 2⟩

/-- A frustration: its source (an error type, or `none` for negative feedback), how often, how
severe, and when last. -/
structure EmFr where
  src : Option Nat
  n : Nat
  sev : Nat
  last : Nat
  deriving DecidableEq, Repr

/-- The severity of an error type met `n` times. -/
def emErrSev (n : Nat) : Nat := if 4 ≤ n then 3 else if 3 ≤ n then 2 else 1

/-- The severity of `n` negative feedbacks. -/
def emFbSev (n : Nat) : Nat := if 3 ≤ n then 3 else if 2 ≤ n then 2 else 1

/-- The frustrations: each error type met at least twice, then the negative feedback when there is any. -/
def emFrustrations (xs : List EmInt) : List EmFr :=
  (((emDedup (emErrs xs)).filter fun t => decide (2 ≤ (emErrs xs).count t)).map fun t =>
      ⟨some t, (emErrs xs).count t, emErrSev ((emErrs xs).count t), (emErrTimes xs t).foldl max 0⟩)
  ++ emWhen (1 ≤ (emNegTimes xs).length)
      ⟨none, (emNegTimes xs).length, emFbSev (emNegTimes xs).length, (emNegTimes xs).foldl max 0⟩

/-- A need: its kind (0 guidance, 1 recovery, 2 advanced, 3 simplification), its confidence in
tenths, and the frustration it answers when it is a recovery. -/
structure EmNeed where
  kind : Nat
  conf : Nat
  fr : Option EmFr
  deriving DecidableEq, Repr

/-- The needs in the order they are found. -/
def emRaw (xs : List EmInt) : List EmNeed :=
  emWhen (emExpertise xs = 0) ⟨0, 9, none⟩
  ++ ((emFrustrations xs).filter fun f => decide (2 ≤ f.sev)).map
      (fun f => ⟨1, if 3 ≤ f.sev then 9 else 7, some f⟩)
  ++ emWhen (2 ≤ emExpertise xs ∧ 2 ≤ (emQueries xs).count 2) ⟨2, 8, none⟩
  ++ emWhen (emExpertise xs = 1 ∧ 3 ≤ (emQueries xs).count 0) ⟨3, 6, none⟩

/-- Put `x` before the first with a smaller key. -/
def emInsert {α : Type} (key : α → Nat) (x : α) : List α → List α
  | [] => [x]
  | y :: ys => if key x > key y then x :: y :: ys else y :: emInsert key x ys

/-- The greatest key first, those of one key in the order they came. -/
def emSort {α : Type} (key : α → Nat) (xs : List α) : List α :=
  xs.foldl (fun acc x => emInsert key x acc) []

/-- The needs, most certain first. -/
def emNeeds (xs : List EmInt) : List EmNeed := emSort (·.conf) (emRaw xs)

/-- The needs a recommendation is made for: the `cap` most certain. -/
def emRecs (cap : Nat) (xs : List EmInt) : List EmNeed := (emNeeds xs).take cap

/-- The priority of a confidence: 0 low, 1 medium, 2 high, 3 critical. -/
def emPriority (conf : Nat) : Nat := if 9 ≤ conf then 3 else if 7 ≤ conf then 2 else if 5 ≤ conf then 1 else 0

/-- When a user was seen first: the least time of the interactions (0 when there is none). -/
def emFirst (xs : List EmInt) : Nat :=
  match xs.map (·.ts) with
  | [] => 0
  | t :: ts => ts.foldl min t

/-- When a user was seen last: the greatest time of the interactions. -/
def emLast (xs : List EmInt) : Nat := (xs.map (·.ts)).foldl max 0

/-- The users, in the order they were first seen. -/
def emUsers (obs : List (Nat × EmInt)) : List Nat := emDedup (obs.map (·.1))

/-- The users that have a profile: those with at least `th` interactions kept. -/
def emProfiled (depth th : Nat) (obs : List (Nat × EmInt)) : List Nat :=
  (emUsers obs).filter fun u => decide (th ≤ (emOf depth obs u).length)

/-- The profiles, the user seen last first; equals in the order they were first seen. -/
def emProfiles (depth th : Nat) (obs : List (Nat × EmInt)) : List Nat :=
  emSort (fun u => emLast (emOf depth obs u)) (emProfiled depth th obs)

/-! ### What is kept -/

/-- No more interactions are kept of a user than the depth. -/
theorem empathy_kept_bounded (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat) :
    (emOf depth obs u).length ≤ depth := by
  simp only [emOf, emKeep, List.length_drop]; omega

/-- The interactions kept of a user are the newest observed of that user, in their order. -/
theorem empathy_kept_are_newest (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat) :
    ∃ old, old ++ emOf depth obs u = (obs.filter fun o => o.1 == u).map (·.2) :=
  ⟨_, List.take_append_drop _ _⟩

/-- While a user has no more interactions than the depth, all are kept. -/
theorem empathy_kept_all_when_room (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat)
    (h : ((obs.filter fun o => o.1 == u).map (·.2)).length ≤ depth) :
    emOf depth obs u = (obs.filter fun o => o.1 == u).map (·.2) := by
  simp only [emOf, emKeep]
  rw [show ((obs.filter fun o => o.1 == u).map (·.2)).length - depth = 0 by omega]
  rfl

/-- An interaction just observed is kept, and is the newest of its user. -/
theorem empathy_observed_is_newest (depth : Nat) (obs : List (Nat × EmInt)) (u : Nat) (i : EmInt)
    (h : 0 < depth) : (emOf depth (obs ++ [(u, i)]) u).getLast? = some i := by
  simp only [emOf, emKeep, List.filter_append, List.map_append, List.getLast?_drop, List.length_append]
  simp only [List.filter_cons, List.filter_nil, beq_self_eq_true, if_true, List.map_cons, List.map_nil,
    List.length_cons, List.length_nil]
  rw [if_neg (by omega)]; simp

/-- What is observed of one user changes nothing of what is kept of another. -/
theorem empathy_users_apart (depth : Nat) (obs : List (Nat × EmInt)) (u v : Nat) (i : EmInt)
    (h : v ≠ u) : emOf depth (obs ++ [(v, i)]) u = emOf depth obs u := by
  simp [emOf, List.filter_append, h]

/-! ### Expertise -/

/-- A user is expert exactly when the complex queries outnumber the simple ones and the errors
are under a tenth of the interactions. -/
theorem empathy_expert_iff (xs : List EmInt) : emExpertise xs = 3 ↔
    (emQueries xs).count 0 < (emQueries xs).count 2 ∧ (emErrs xs).length * 10 < xs.length := by
  simp only [emExpertise, emLevel]
  split
  · simp [*]
  · split
    · simp [*]
    · split <;> simp [*]

/-- A user is novice exactly when the errors are over two fifths of the interactions. -/
theorem empathy_novice_iff (xs : List EmInt) : emExpertise xs = 0 ↔
    xs.length * 2 < (emErrs xs).length * 5 := by
  simp only [emExpertise, emLevel]
  split
  · omega
  · split
    · omega
    · split <;> simp [*]

/-- A user is advanced exactly when not expert, the complex queries are at least one and no fewer
than the simple ones, and the errors are under a fifth of the interactions. -/
theorem empathy_advanced_iff (xs : List EmInt) : emExpertise xs = 2 ↔
    ¬ ((emQueries xs).count 0 < (emQueries xs).count 2 ∧ (emErrs xs).length * 10 < xs.length) ∧
      (emQueries xs).count 0 ≤ (emQueries xs).count 2 ∧ 0 < (emQueries xs).count 2 ∧
      (emErrs xs).length * 5 < xs.length := by
  simp only [emExpertise, emLevel]
  split
  · omega
  · split
    · omega
    · split <;> omega

/-- The expertise is one of the four levels. -/
theorem empathy_expertise_bounded (xs : List EmInt) : emExpertise xs ≤ 3 := by
  simp only [emExpertise, emLevel]
  split
  · omega
  · split
    · omega
    · split <;> omega

/-- Without a complex query nobody is advanced or expert: there is nothing to show it. -/
theorem empathy_no_complex_query_not_advanced (xs : List EmInt) (h : (emQueries xs).count 2 = 0) :
    emExpertise xs ≤ 1 := by
  simp only [emExpertise, emLevel, h]
  split
  · omega
  · split
    · omega
    · split <;> omega

/-! ### Preferences -/

theorem em_dedup_mem : ∀ (xs : List Nat) (y : Nat), y ∈ emDedup xs ↔ y ∈ xs
  | [], y => by simp [emDedup]
  | x :: xs, y => by
    simp only [emDedup, List.mem_cons, List.mem_filter, em_dedup_mem xs y]
    by_cases h : y = x <;> simp [h]

theorem em_dedup_nodup : ∀ xs : List Nat, (emDedup xs).Nodup
  | [] => by simp [emDedup]
  | x :: xs => by
    simp only [emDedup]
    exact List.nodup_cons.2 ⟨by simp, (em_dedup_nodup xs).sublist List.filter_sublist⟩

theorem em_dedup_length : ∀ xs : List Nat, (emDedup xs).length ≤ xs.length
  | [] => by simp [emDedup]
  | x :: xs => by
    have h1 := List.length_filter_le (· != x) (emDedup xs)
    have h2 := em_dedup_length xs
    simp only [emDedup, List.length_cons]; omega

/-- A destination is a navigation preference exactly when the user went there at least twice,
and the preference says how often. -/
theorem empathy_navigation_preference_exact (xs : List EmInt) (d k : Nat) :
    (d, k) ∈ emNavPrefs xs ↔ k = (emDests xs).count d ∧ 2 ≤ k := by
  simp only [emNavPrefs, List.mem_map, List.mem_filter, em_dedup_mem, decide_eq_true_eq, Prod.mk.injEq]
  constructor
  · rintro ⟨a, ⟨_, h2⟩, rfl, rfl⟩
    exact ⟨rfl, h2⟩
  · rintro ⟨rfl, h2⟩
    exact ⟨d, ⟨List.count_pos_iff.1 (by omega), h2⟩, rfl, rfl⟩

/-- No destination is a preference twice. -/
theorem empathy_navigation_preference_once (xs : List EmInt) : ((emNavPrefs xs).map (·.1)).Nodup := by
  have h : (emNavPrefs xs).map (·.1) =
      (emDedup (emDests xs)).filter fun d => decide (2 ≤ (emDests xs).count d) := by
    simp [emNavPrefs, List.map_map, Function.comp_def]
  rw [h]
  exact (em_dedup_nodup _).sublist List.filter_sublist

/-- A destination is counted no more often than there are navigations: the confidence of a
navigation preference is at most 1. -/
theorem empathy_navigation_confidence_bounded (xs : List EmInt) (d k : Nat) (h : (d, k) ∈ emNavPrefs xs) :
    k ≤ (emDests xs).length := by
  rw [((empathy_navigation_preference_exact xs d k).1 h).1]
  exact List.count_le_length

theorem em_best_spec (score : Nat → Nat) : ∀ (l : List Nat) (x : Nat), emBest score l = some x →
    x ∈ l ∧ ∀ y ∈ l, score y ≤ score x
  | [], x, h => by simp [emBest] at h
  | z :: zs, x, h => by
    simp only [emBest] at h
    cases hb : emBest score zs with
    | none =>
      rw [hb] at h
      simp only [Option.some.injEq] at h
      subst h
      cases zs with
      | nil => simp
      | cons w ws =>
        simp only [emBest] at hb
        split at hb
        · simp at hb
        · split at hb <;> simp at hb
    | some y =>
      rw [hb] at h
      obtain ⟨hy, hall⟩ := em_best_spec score zs y hb
      by_cases hc : score y ≤ score z
      · simp only [hc, if_true, Option.some.injEq] at h
        subst h
        refine ⟨by simp, fun w hw => ?_⟩
        rcases List.mem_cons.1 hw with rfl | hw
        · exact Nat.le_refl _
        · exact Nat.le_trans (hall w hw) hc
      · simp only [hc, if_false, Option.some.injEq] at h
        subst h
        refine ⟨List.mem_cons_of_mem _ hy, fun w hw => ?_⟩
        rcases List.mem_cons.1 hw with rfl | hw
        · omega
        · exact hall w hw

theorem em_best_none (score : Nat → Nat) : ∀ l : List Nat, emBest score l = none ↔ l = []
  | [] => by simp [emBest]
  | z :: zs => by
    simp only [emBest]
    cases emBest score zs with
    | none => simp
    | some y => by_cases hc : score y ≤ score z <;> simp [hc]

/-- The preferred complexity is one the user asked, and none was asked more often. -/
theorem empathy_complexity_is_most_asked (xs : List EmInt) (c : Nat) (h : emCxPref xs = some c) :
    c ∈ emQueries xs ∧ ∀ c', (emQueries xs).count c' ≤ (emQueries xs).count c := by
  obtain ⟨hc, hall⟩ := em_best_spec _ _ c h
  refine ⟨(em_dedup_mem _ c).1 hc, fun c' => ?_⟩
  by_cases hm : c' ∈ emQueries xs
  · exact hall c' ((em_dedup_mem _ c').2 hm)
  · rw [List.count_eq_zero.2 hm]; omega

/-- There is a preferred complexity exactly when the user asked something. -/
theorem empathy_complexity_none_iff (xs : List EmInt) : emCxPref xs = none ↔ emQueries xs = [] := by
  simp only [emCxPref, em_best_none]
  cases emQueries xs with
  | nil => simp [emDedup]
  | cons q qs => simp [emDedup]

/-! ### Goals -/

theorem em_when_mem {α : Type} (c : Prop) [Decidable c] (x y : α) : y ∈ emWhen c x ↔ c ∧ y = x := by
  simp only [emWhen]
  split <;> simp [*]

/-- There is an exploring goal exactly when the user went to three different destinations. -/
theorem empathy_explore_goal_iff (xs : List EmInt) :
    (∃ g ∈ emGoals xs, g.learn = false) ↔ 3 ≤ (emDedup (emDests xs)).length := by
  simp only [emGoals, List.mem_append, em_when_mem]
  constructor
  · rintro ⟨g, (⟨h, _⟩ | ⟨_, rfl⟩), hg⟩
    · exact h
    · simp at hg
  · intro h
    exact ⟨_, Or.inl ⟨h, rfl⟩, rfl⟩

/-- There is a learning goal exactly when the user asked two complex queries. -/
theorem empathy_learn_goal_iff (xs : List EmInt) :
    (∃ g ∈ emGoals xs, g.learn = true) ↔ 2 ≤ (emQueries xs).count 2 := by
  simp only [emGoals, List.mem_append, em_when_mem]
  constructor
  · rintro ⟨g, (⟨_, rfl⟩ | ⟨h, _⟩), hg⟩
    · simp at hg
    · exact h
  · intro h
    exact ⟨_, Or.inr ⟨h, rfl⟩, rfl⟩

/-- A goal is from two to five fifths done, and never further than the interactions behind it. -/
theorem empathy_goal_progress_in_range (xs : List EmInt) (g : EmGoal) (h : g ∈ emGoals xs) :
    2 ≤ g.progress ∧ g.progress ≤ 5 ∧ g.progress ≤ g.related := by
  simp only [emGoals, List.mem_append, em_when_mem] at h
  have hd := em_dedup_length (emDests xs)
  rcases h with ⟨h, rfl⟩ | ⟨h, rfl⟩
  · simp only; omega
  · simp only; omega

/-! ### Frustrations -/

/-- An error type is a frustration exactly when the user met it at least twice. -/
theorem empathy_error_frustration_iff (xs : List EmInt) (t : Nat) :
    (∃ f ∈ emFrustrations xs, f.src = some t) ↔ 2 ≤ (emErrs xs).count t := by
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_dedup_mem,
    decide_eq_true_eq, em_when_mem]
  constructor
  · rintro ⟨f, (⟨a, ⟨_, h2⟩, rfl⟩ | ⟨_, rfl⟩), hf⟩
    · simp only [Option.some.injEq] at hf
      subst hf
      exact h2
    · simp at hf
  · intro h
    exact ⟨_, Or.inl ⟨t, ⟨List.count_pos_iff.1 (by omega), h⟩, rfl⟩, rfl⟩

/-- The frustration of an error type says how often the type was met, and is high from four
times, medium at three, low at two. -/
theorem empathy_error_frustration_counts (xs : List EmInt) (f : EmFr) (t : Nat)
    (h : f ∈ emFrustrations xs) (ht : f.src = some t) :
    f.n = (emErrs xs).count t ∧ f.sev = emErrSev f.n ∧ 2 ≤ f.n := by
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_dedup_mem,
    decide_eq_true_eq, em_when_mem] at h
  rcases h with ⟨a, ⟨_, h2⟩, rfl⟩ | ⟨_, rfl⟩
  · simp only [Option.some.injEq] at ht
    subst ht
    exact ⟨rfl, rfl, h2⟩
  · simp at ht

/-- Negative feedback is a frustration exactly when there is any. -/
theorem empathy_feedback_frustration_iff (xs : List EmInt) :
    (∃ f ∈ emFrustrations xs, f.src = none) ↔ 1 ≤ (emNegTimes xs).length := by
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_dedup_mem,
    decide_eq_true_eq, em_when_mem]
  constructor
  · rintro ⟨f, (⟨a, _, rfl⟩ | ⟨h, _⟩), hf⟩
    · simp at hf
    · exact h
  · intro h
    exact ⟨_, Or.inr ⟨h, rfl⟩, rfl⟩

/-- The frustration of negative feedback says how many there were, and is high from three,
medium at two, low at one. -/
theorem empathy_feedback_frustration_counts (xs : List EmInt) (f : EmFr)
    (h : f ∈ emFrustrations xs) (ht : f.src = none) :
    f.n = (emNegTimes xs).length ∧ f.sev = emFbSev f.n ∧ 1 ≤ f.n := by
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_dedup_mem,
    decide_eq_true_eq, em_when_mem] at h
  rcases h with ⟨a, _, rfl⟩ | ⟨h, rfl⟩
  · simp at ht
  · exact ⟨rfl, rfl, h⟩

/-- More of the same never makes a frustration less severe. -/
theorem empathy_severity_monotone (a b : Nat) (h : a ≤ b) :
    emErrSev a ≤ emErrSev b ∧ emFbSev a ≤ emFbSev b := by
  simp only [emErrSev, emFbSev]
  constructor <;> (split <;> split <;> (try split) <;> (try split) <;> omega)

/-- A severity is low, medium or high. -/
theorem empathy_severity_in_range (xs : List EmInt) (f : EmFr) (h : f ∈ emFrustrations xs) :
    1 ≤ f.sev ∧ f.sev ≤ 3 := by
  have he : ∀ n, 1 ≤ emErrSev n ∧ emErrSev n ≤ 3 := by
    intro n; simp only [emErrSev]; split <;> (try split) <;> omega
  have hf : ∀ n, 1 ≤ emFbSev n ∧ emFbSev n ≤ 3 := by
    intro n; simp only [emFbSev]; split <;> (try split) <;> omega
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_when_mem] at h
  rcases h with ⟨a, _, rfl⟩ | ⟨_, rfl⟩
  · exact he _
  · exact hf _

/-- No error type is a frustration twice, and the negative feedback is one frustration. -/
theorem empathy_one_frustration_per_source (xs : List EmInt) :
    ((emFrustrations xs).map (·.src)).Nodup := by
  simp only [emFrustrations, List.map_append, List.map_map]
  refine List.nodup_append.2 ⟨?_, ?_, ?_⟩
  · have hn : ((emDedup (emErrs xs)).filter fun t => decide (2 ≤ (emErrs xs).count t)).Nodup :=
      (em_dedup_nodup _).sublist List.filter_sublist
    exact List.Pairwise.map _ (fun a b hab => by simpa using hab) hn
  · simp only [emWhen]
    split <;> simp
  · intro a ha b hb
    simp only [List.mem_map, Function.comp_apply] at ha
    obtain ⟨t, _, rfl⟩ := ha
    simp only [emWhen] at hb
    split at hb
    · simp only [List.map_cons, List.map_nil, List.mem_cons, List.not_mem_nil, or_false] at hb
      subst hb
      simp
    · simp at hb

/-! ### Needs and recommendations -/

theorem em_insert_perm {α : Type} (key : α → Nat) (x : α) : ∀ ys : List α, (emInsert key x ys).Perm (x :: ys)
  | [] => by simp [emInsert]
  | y :: ys => by
    simp only [emInsert]
    split
    · exact List.Perm.refl _
    · exact ((em_insert_perm key x ys).cons y).trans (List.Perm.swap x y ys)

theorem em_fold_perm {α : Type} (key : α → Nat) : ∀ (xs acc : List α),
    (xs.foldl (fun acc x => emInsert key x acc) acc).Perm (xs ++ acc)
  | [], acc => by simp
  | x :: xs, acc => by
    simp only [List.foldl_cons, List.cons_append]
    exact (em_fold_perm key xs (emInsert key x acc)).trans
      (((em_insert_perm key x acc).append_left xs).trans List.perm_middle)

theorem em_sort_perm {α : Type} (key : α → Nat) (xs : List α) : (emSort key xs).Perm xs := by
  have h := em_fold_perm key xs []
  simpa [emSort] using h

theorem em_insert_sorted {α : Type} (key : α → Nat) (x : α) : ∀ ys : List α,
    ys.Pairwise (fun a b => key a ≥ key b) → (emInsert key x ys).Pairwise (fun a b => key a ≥ key b)
  | [], _ => by simp [emInsert]
  | y :: ys, h => by
    simp only [emInsert]
    obtain ⟨hy, hys⟩ := List.pairwise_cons.mp h
    split
    · refine List.pairwise_cons.mpr ⟨fun z hz => ?_, h⟩
      rcases List.mem_cons.mp hz with rfl | hz
      · omega
      · have := hy z hz; omega
    · refine List.pairwise_cons.mpr ⟨fun z hz => ?_, em_insert_sorted key x ys hys⟩
      rcases List.mem_cons.mp ((em_insert_perm key x ys).mem_iff.1 hz) with rfl | hz
      · omega
      · exact hy z hz

theorem em_fold_sorted {α : Type} (key : α → Nat) : ∀ (xs acc : List α),
    acc.Pairwise (fun a b => key a ≥ key b) →
    (xs.foldl (fun acc x => emInsert key x acc) acc).Pairwise (fun a b => key a ≥ key b)
  | [], _, h => by simpa using h
  | x :: xs, acc, h => by
    simp only [List.foldl_cons]
    exact em_fold_sorted key xs _ (em_insert_sorted key x acc h)

theorem em_sort_sorted {α : Type} (key : α → Nat) (xs : List α) :
    (emSort key xs).Pairwise (fun a b => key a ≥ key b) :=
  em_fold_sorted key xs [] List.Pairwise.nil

theorem em_raw_mem (xs : List EmInt) (n : EmNeed) : n ∈ emRaw xs ↔
    (emExpertise xs = 0 ∧ n = ⟨0, 9, none⟩) ∨
    (∃ f ∈ emFrustrations xs, 2 ≤ f.sev ∧ n = ⟨1, if 3 ≤ f.sev then 9 else 7, some f⟩) ∨
    ((2 ≤ emExpertise xs ∧ 2 ≤ (emQueries xs).count 2) ∧ n = ⟨2, 8, none⟩) ∨
    ((emExpertise xs = 1 ∧ 3 ≤ (emQueries xs).count 0) ∧ n = ⟨3, 6, none⟩) := by
  simp only [emRaw, List.mem_append, em_when_mem, List.mem_map, List.mem_filter, decide_eq_true_eq]
  constructor
  · rintro (((h | ⟨f, ⟨hf, hs⟩, rfl⟩) | h) | h)
    · exact Or.inl h
    · exact Or.inr (Or.inl ⟨f, hf, hs, rfl⟩)
    · exact Or.inr (Or.inr (Or.inl h))
    · exact Or.inr (Or.inr (Or.inr h))
  · rintro (h | ⟨f, hf, hs, rfl⟩ | h | h)
    · exact Or.inl (Or.inl (Or.inl h))
    · exact Or.inl (Or.inl (Or.inr ⟨f, ⟨hf, hs⟩, rfl⟩))
    · exact Or.inl (Or.inr h)
    · exact Or.inr h

theorem em_needs_mem (xs : List EmInt) (n : EmNeed) : n ∈ emNeeds xs ↔ n ∈ emRaw xs :=
  (em_sort_perm _ _).mem_iff

/-- The needs come most certain first. -/
theorem empathy_needs_ranked (xs : List EmInt) : (emNeeds xs).Pairwise (fun a b => a.conf ≥ b.conf) :=
  em_sort_sorted _ _

/-- Guidance is a need exactly when the user is a novice. -/
theorem empathy_guidance_iff_novice (xs : List EmInt) :
    (∃ n ∈ emNeeds xs, n.kind = 0) ↔ emExpertise xs = 0 := by
  simp only [em_needs_mem, em_raw_mem]
  constructor
  · rintro ⟨n, (⟨h, _⟩ | ⟨f, _, _, rfl⟩ | ⟨_, rfl⟩ | ⟨_, rfl⟩), hk⟩
    · exact h
    · simp at hk
    · simp at hk
    · simp at hk
  · intro h
    exact ⟨_, Or.inl ⟨h, rfl⟩, rfl⟩

/-- A frustration gets a recovery need exactly when it is medium or high: a low one gets none. -/
theorem empathy_recovery_exact (xs : List EmInt) (f : EmFr) :
    (∃ n ∈ emNeeds xs, n.fr = some f) ↔ f ∈ emFrustrations xs ∧ 2 ≤ f.sev := by
  simp only [em_needs_mem, em_raw_mem]
  constructor
  · rintro ⟨n, (⟨_, rfl⟩ | ⟨g, hg, hs, rfl⟩ | ⟨_, rfl⟩ | ⟨_, rfl⟩), hk⟩
    · simp at hk
    · simp only [Option.some.injEq] at hk
      subst hk
      exact ⟨hg, hs⟩
    · simp at hk
    · simp at hk
  · rintro ⟨hf, hs⟩
    exact ⟨_, Or.inr (Or.inl ⟨f, hf, hs, rfl⟩), rfl⟩

/-- A recovery need is as certain as its frustration is severe: nine tenths for a high one, seven
for a medium one. No other need answers a frustration. -/
theorem empathy_recovery_confidence (xs : List EmInt) (n : EmNeed) (f : EmFr) (h : n ∈ emNeeds xs)
    (hf : n.fr = some f) : n.kind = 1 ∧ n.conf = if 3 ≤ f.sev then 9 else 7 := by
  rw [em_needs_mem, em_raw_mem] at h
  rcases h with ⟨_, rfl⟩ | ⟨g, _, _, rfl⟩ | ⟨_, rfl⟩ | ⟨_, rfl⟩
  · simp at hf
  · simp only [Option.some.injEq] at hf
    subst hf
    exact ⟨rfl, rfl⟩
  · simp at hf
  · simp at hf

/-- Advanced tools are a need exactly when the user is advanced or expert and asked two complex queries. -/
theorem empathy_advanced_need_iff (xs : List EmInt) :
    (∃ n ∈ emNeeds xs, n.kind = 2) ↔ 2 ≤ emExpertise xs ∧ 2 ≤ (emQueries xs).count 2 := by
  simp only [em_needs_mem, em_raw_mem]
  constructor
  · rintro ⟨n, (⟨_, rfl⟩ | ⟨f, _, _, rfl⟩ | ⟨h, _⟩ | ⟨_, rfl⟩), hk⟩
    · simp at hk
    · simp at hk
    · exact h
    · simp at hk
  · intro h
    exact ⟨_, Or.inr (Or.inr (Or.inl ⟨h, rfl⟩)), rfl⟩

/-- Simplification is a need exactly when the user is intermediate and asked three simple queries. -/
theorem empathy_simplification_need_iff (xs : List EmInt) :
    (∃ n ∈ emNeeds xs, n.kind = 3) ↔ emExpertise xs = 1 ∧ 3 ≤ (emQueries xs).count 0 := by
  simp only [em_needs_mem, em_raw_mem]
  constructor
  · rintro ⟨n, (⟨_, rfl⟩ | ⟨f, _, _, rfl⟩ | ⟨_, rfl⟩ | ⟨h, _⟩), hk⟩
    · simp at hk
    · simp at hk
    · simp at hk
    · exact h
  · intro h
    exact ⟨_, Or.inr (Or.inr (Or.inr ⟨h, rfl⟩)), rfl⟩

/-- Guidance, advanced tools and simplification never come together: each is for another expertise. -/
theorem empathy_one_need_from_expertise (xs : List EmInt) (a b : EmNeed) (ha : a ∈ emNeeds xs)
    (hb : b ∈ emNeeds xs) (hak : a.kind ≠ 1) (hbk : b.kind ≠ 1) : a = b := by
  rw [em_needs_mem, em_raw_mem] at ha hb
  rcases ha with ⟨h1, rfl⟩ | ⟨f, _, _, rfl⟩ | ⟨⟨h1, _⟩, rfl⟩ | ⟨⟨h1, _⟩, rfl⟩ <;>
    rcases hb with ⟨h2, rfl⟩ | ⟨g, _, _, rfl⟩ | ⟨⟨h2, _⟩, rfl⟩ | ⟨⟨h2, _⟩, rfl⟩ <;>
    first
      | rfl
      | exact absurd rfl hak
      | exact absurd rfl hbk
      | omega

/-- A confidence is from six to nine tenths. -/
theorem empathy_confidence_in_range (xs : List EmInt) (n : EmNeed) (h : n ∈ emNeeds xs) :
    6 ≤ n.conf ∧ n.conf ≤ 9 := by
  rw [em_needs_mem, em_raw_mem] at h
  rcases h with ⟨_, rfl⟩ | ⟨f, _, _, rfl⟩ | ⟨_, rfl⟩ | ⟨_, rfl⟩
  · simp
  · simp only; split <;> omega
  · simp
  · simp

/-- A more certain need never has a lower priority. -/
theorem empathy_priority_monotone (a b : Nat) (h : a ≤ b) : emPriority a ≤ emPriority b := by
  simp only [emPriority]
  split <;> split <;> (try split) <;> (try split) <;> (try split) <;> (try split) <;> omega

/-- No need has the priority low: the least certain need is of medium priority. -/
theorem empathy_priority_never_low (xs : List EmInt) (n : EmNeed) (h : n ∈ emNeeds xs) :
    1 ≤ emPriority n.conf := by
  have hr := empathy_confidence_in_range xs n h
  simp only [emPriority]
  split
  · omega
  · split
    · omega
    · split <;> omega

/-- No more recommendations are made than the cap. -/
theorem empathy_recommendations_capped (cap : Nat) (xs : List EmInt) : (emRecs cap xs).length ≤ cap := by
  simp only [emRecs, List.length_take]; omega

/-- The recommendations come most certain first. -/
theorem empathy_recommendations_ranked (cap : Nat) (xs : List EmInt) :
    (emRecs cap xs).Pairwise (fun a b => a.conf ≥ b.conf) :=
  (empathy_needs_ranked xs).sublist (List.take_sublist _ _)

/-- Every recommendation is made for a need. -/
theorem empathy_recommendations_are_needs (cap : Nat) (xs : List EmInt) (n : EmNeed)
    (h : n ∈ emRecs cap xs) : n ∈ emNeeds xs :=
  List.mem_of_mem_take h

/-- A need left without a recommendation is no more certain than any need that has one. -/
theorem empathy_recommendations_keep_most_certain (cap : Nat) (xs : List EmInt) (c : EmNeed)
    (hc : c ∈ emNeeds xs) (hout : c ∉ emRecs cap xs) : ∀ n ∈ emRecs cap xs, c.conf ≤ n.conf := by
  intro n hn
  have hsorted := empathy_needs_ranked xs
  rw [← List.take_append_drop cap (emNeeds xs)] at hc hsorted
  rcases List.mem_append.1 hc with h | h
  · exact absurd h hout
  · exact (List.pairwise_append.1 hsorted).2.2 n hn c h

/-- When the needs fit in the cap, each gets a recommendation. -/
theorem empathy_recommendations_all_when_room (cap : Nat) (xs : List EmInt)
    (h : (emNeeds xs).length ≤ cap) : emRecs cap xs = emNeeds xs := by
  simp only [emRecs]
  exact List.take_of_length_le h

/-! ### Seen first and last, and the profiles -/

theorem em_foldl_max_le : ∀ (xs : List Nat) (m k : Nat), xs.foldl max m ≤ k ↔ m ≤ k ∧ ∀ x ∈ xs, x ≤ k
  | [], m, k => by simp
  | y :: ys, m, k => by
    simp only [List.foldl_cons, em_foldl_max_le ys (max m y) k, List.mem_cons, forall_eq_or_imp,
      Nat.max_le, and_assoc]

theorem em_foldl_max_mem : ∀ (xs : List Nat) (m : Nat), xs.foldl max m = m ∨ xs.foldl max m ∈ xs
  | [], m => by simp
  | y :: ys, m => by
    simp only [List.foldl_cons, List.mem_cons]
    rcases em_foldl_max_mem ys (max m y) with h | h
    · rw [h]; omega
    · exact Or.inr (Or.inr h)

theorem em_foldl_min_le : ∀ (xs : List Nat) (m k : Nat), k ≤ xs.foldl min m ↔ k ≤ m ∧ ∀ x ∈ xs, k ≤ x
  | [], m, k => by simp
  | y :: ys, m, k => by
    simp only [List.foldl_cons, em_foldl_min_le ys (min m y) k, List.mem_cons, forall_eq_or_imp,
      Nat.le_min, and_assoc]

/-- No interaction of a user is later than when the user was seen last. -/
theorem empathy_last_seen_is_upper (xs : List EmInt) (i : EmInt) (h : i ∈ xs) : i.ts ≤ emLast xs :=
  ((em_foldl_max_le (xs.map (·.ts)) 0 (emLast xs)).1 (Nat.le_refl _)).2 i.ts (List.mem_map_of_mem h)

/-- When a user was seen last is the time of one of the interactions. -/
theorem empathy_last_seen_is_one (xs : List EmInt) (h : xs ≠ []) : ∃ i ∈ xs, i.ts = emLast xs := by
  rcases em_foldl_max_mem (xs.map (·.ts)) 0 with h0 | h0
  · cases xs with
    | nil => exact absurd rfl h
    | cons y ys =>
      have hy := empathy_last_seen_is_upper (y :: ys) y (by simp)
      refine ⟨y, by simp, ?_⟩
      simp only [emLast] at hy ⊢
      omega
  · obtain ⟨i, hi, he⟩ := List.mem_map.1 h0
    exact ⟨i, hi, he⟩

/-- No interaction of a user is earlier than when the user was seen first. -/
theorem empathy_first_seen_is_lower (xs : List EmInt) (i : EmInt) (h : i ∈ xs) : emFirst xs ≤ i.ts := by
  cases xs with
  | nil => simp at h
  | cons y ys =>
    have hm := (em_foldl_min_le (ys.map (·.ts)) y.ts (emFirst (y :: ys))).1 (by simp [emFirst])
    rcases List.mem_cons.1 h with rfl | h
    · exact hm.1
    · exact hm.2 i.ts (List.mem_map_of_mem h)

/-- A frustration was last seen no later than its user. -/
theorem empathy_frustration_seen_before_user (xs : List EmInt) (f : EmFr) (h : f ∈ emFrustrations xs) :
    f.last ≤ emLast xs := by
  have hu : ∀ i ∈ xs, i.ts ≤ emLast xs := empathy_last_seen_is_upper xs
  simp only [emFrustrations, List.mem_append, List.mem_map, List.mem_filter, em_when_mem] at h
  rcases h with ⟨t, _, rfl⟩ | ⟨_, rfl⟩
  · refine (em_foldl_max_le _ 0 _).2 ⟨Nat.zero_le _, fun x hx => ?_⟩
    simp only [emErrTimes, List.mem_filterMap] at hx
    obtain ⟨i, hi, he⟩ := hx
    split at he
    · split at he
      · simp only [Option.some.injEq] at he; subst he; exact hu i hi
      · simp at he
    · simp at he
  · refine (em_foldl_max_le _ 0 _).2 ⟨Nat.zero_le _, fun x hx => ?_⟩
    simp only [emNegTimes, List.mem_filterMap] at hx
    obtain ⟨i, hi, he⟩ := hx
    split at he
    · simp only [Option.some.injEq] at he; subst he; exact hu i hi
    · simp at he

/-- A user has a profile exactly when the user was observed and at least `th` interactions are kept. -/
theorem empathy_profiles_exact (depth th : Nat) (obs : List (Nat × EmInt)) (u : Nat) :
    u ∈ emProfiles depth th obs ↔ u ∈ obs.map (·.1) ∧ th ≤ (emOf depth obs u).length := by
  simp only [emProfiles, (em_sort_perm _ _).mem_iff, emProfiled, List.mem_filter, emUsers, em_dedup_mem,
    decide_eq_true_eq]

/-- No user has two profiles. -/
theorem empathy_one_profile_per_user (depth th : Nat) (obs : List (Nat × EmInt)) :
    (emProfiles depth th obs).Nodup :=
  (em_sort_perm _ _).nodup_iff.2 ((em_dedup_nodup _).sublist List.filter_sublist)

/-- The profiles come the user seen last first. -/
theorem empathy_profiles_ranked (depth th : Nat) (obs : List (Nat × EmInt)) :
    (emProfiles depth th obs).Pairwise
      (fun a b => emLast (emOf depth obs a) ≥ emLast (emOf depth obs b)) :=
  em_sort_sorted _ _

/-- A user never observed has nothing kept, and with a threshold of at least one, no profile. -/
theorem empathy_unseen_has_no_profile (depth th : Nat) (obs : List (Nat × EmInt)) (u : Nat)
    (h : u ∉ obs.map (·.1)) : emOf depth obs u = [] ∧ u ∉ emProfiles depth th obs := by
  refine ⟨?_, fun hp => h ((empathy_profiles_exact depth th obs u).1 hp).1⟩
  have hf : (obs.filter fun o => o.1 == u) = [] := by
    refine List.filter_eq_nil_iff.2 fun o ho => ?_
    intro he
    exact h (List.mem_map.2 ⟨o, ho, by simpa using he⟩)
  simp [emOf, emKeep, hf]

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

/-! ## narrative: to be written -/

section narrative

end narrative

end Uncode.L10
