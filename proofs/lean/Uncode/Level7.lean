import Uncode.Level6

/-!
# Level 7: registry, federation and genesis

The rules of the bricks of level 7, proved on small models. Started 29 Nov 2026 with the registry, then the federation and the genesis: all of level 7.
-/

namespace Uncode.L7

/-! ## registry: only valid primitives get in, search skips the deprecated and ranks by rare words
and by the name, dependents are exactly who composes from a primitive, a breaking change is reported
to each of them

A catalog is a list of entries in the order they were first published; an entry is a name, a
language, a level, what it composes from, its words (for search), the words of its name, and whether
it is deprecated. A name, a language and a word are numbers here (the empty name is 0, and the names
with ":" are the ones a test marks as such). Publishing a valid primitive puts it in, or replaces the
entry of the same name and language, in its place, not deprecated; an invalid one changes nothing.

The search (7 Dec 2026). Whether a query word matches an entry word is a relation `m` given from
outside, as `colon` is; the rules that need it reflexive say so. A query word hits an entry when it
matches one of its words. Its weight is the number of live entries divided by the number of live
entries it hits (whole division), so a rare word weighs more and a word that hits nothing weighs
nothing. The score of an entry is the sum, over the distinct query words that hit it, of the weight,
twice when the word matches a word of the entry's name. A search keeps the live entries that score,
best first (ties in catalog order), and at most `max` of them. In the code a word is a text and `m`
is `rgMatch` on its characters: equal, or the same first five characters.

The dependents of a name are the entries, not deprecated, that compose from it.
-/

section registry

structure RgEntry where
  name : Nat
  lang : Nat
  level : Nat
  deps : List Nat
  words : List Nat
  nameWords : List Nat
  deprecated : Bool

def rgValid (colon : Nat → Bool) (e : RgEntry) : Bool := e.name != 0 && !colon e.name && decide (e.level ≤ 10)

def rgPublish (colon : Nat → Bool) (cat : List RgEntry) (e : RgEntry) : List RgEntry :=
  if !rgValid colon e then cat
  else if cat.any (fun x => x.name == e.name && x.lang == e.lang) then
    cat.map fun x => if x.name == e.name && x.lang == e.lang then { e with deprecated := false } else x
  else cat ++ [{ e with deprecated := false }]

/-- How many characters two words have in common at the start (a word as its characters). -/
def rgCommon : List Nat → List Nat → Nat
  | a :: as, b :: bs => if a == b then 1 + rgCommon as bs else 0
  | _, _ => 0

/-- The match of the code: equal words, or the same first five characters. -/
def rgMatch (a b : List Nat) : Bool := a == b || decide (5 ≤ rgCommon a b)

/-- The query word `w` matches one of the words `ws`. -/
def rgHits (m : Nat → Nat → Bool) (ws : List Nat) (w : Nat) : Bool := ws.any (m w)

def rgLive (cat : List RgEntry) : List RgEntry := cat.filter (!·.deprecated)

/-- How many live entries the word hits. -/
def rgDf (m : Nat → Nat → Bool) (cat : List RgEntry) (w : Nat) : Nat :=
  ((rgLive cat).filter (fun e => rgHits m e.words w)).length

/-- A rare word weighs more; a word that hits nothing weighs nothing (a division by 0 is 0). -/
def rgWeight (m : Nat → Nat → Bool) (cat : List RgEntry) (w : Nat) : Nat := (rgLive cat).length / rgDf m cat w

/-- What one query word brings to an entry: its weight, twice when it matches the name. -/
def rgTerm (m : Nat → Nat → Bool) (cat : List RgEntry) (w : Nat) (e : RgEntry) : Nat :=
  if rgHits m e.words w then rgWeight m cat w * (if rgHits m e.nameWords w then 2 else 1) else 0

/-- The sum over the distinct query words (a word that comes again later is counted there). -/
def rgScore (m : Nat → Nat → Bool) (cat : List RgEntry) : List Nat → RgEntry → Nat
  | [], _ => 0
  | w :: ws, e => (if ws.contains w then 0 else rgTerm m cat w e) + rgScore m cat ws e

/-- Insert keeping the scores going down, after the ones of the same score (so ties keep order). -/
def rgInsert (sc : RgEntry → Nat) (e : RgEntry) : List RgEntry → List RgEntry
  | [] => [e]
  | x :: xs => if sc e > sc x then e :: x :: xs else x :: rgInsert sc e xs

/-- The live entries that score, in catalog order. -/
def rgHitsOf (m : Nat → Nat → Bool) (q : List Nat) (cat : List RgEntry) : List RgEntry :=
  cat.filter (fun e => !e.deprecated && rgScore m cat q e > 0)

def rgRanked (m : Nat → Nat → Bool) (q : List Nat) (cat : List RgEntry) : List RgEntry :=
  (rgHitsOf m q cat).foldl (fun acc e => rgInsert (rgScore m cat q) e acc) []

def rgFind (max : Nat) (m : Nat → Nat → Bool) (q : List Nat) (cat : List RgEntry) : List RgEntry :=
  (rgRanked m q cat).take max


def rgResolve (cat : List RgEntry) (n : Nat) (lang : Option Nat) : Option RgEntry :=
  cat.find? fun e => e.name == n && !e.deprecated && (lang.map (· == e.lang)).getD true

def rgDependents (cat : List RgEntry) (n : Nat) : List Nat :=
  ((cat.filter fun e => !e.deprecated && e.deps.contains n).map (·.name)).eraseDups

/-- What republishing `n` with `newDeps` would remove, and so whom it would break. -/
def rgRemoved (cat : List RgEntry) (n : Nat) (newDeps : List Nat) : List Nat :=
  (((cat.filter (·.name == n)).flatMap (·.deps)).filter (fun d => !newDeps.contains d)).eraseDups

def rgBreaking (cat : List RgEntry) (n : Nat) (newDeps : List Nat) : List Nat :=
  if rgRemoved cat n newDeps = [] then [] else rgDependents cat n

def rgDeprecate (cat : List RgEntry) (n : Nat) : List RgEntry × Bool :=
  (cat.map fun e => if e.name == n then { e with deprecated := true } else e, cat.any (·.name == n))

/-- An invalid primitive changes nothing. -/
theorem registry_invalid_changes_nothing (colon : Nat → Bool) (cat : List RgEntry) (e : RgEntry)
    (h : rgValid colon e = false) : rgPublish colon cat e = cat := by
  simp [rgPublish, h]

theorem rg_insert_mem (sc : RgEntry → Nat) (e : RgEntry) : ∀ (xs : List RgEntry) (y : RgEntry),
    y ∈ rgInsert sc e xs ↔ y = e ∨ y ∈ xs := by
  intro xs
  induction xs with
  | nil => intro y; simp [rgInsert]
  | cons x xs ih =>
    intro y
    unfold rgInsert
    split
    · simp
    · simp only [List.mem_cons, ih]
      exact ⟨fun h => h.elim (fun h => Or.inr (Or.inl h)) (fun h => h.elim Or.inl (fun h => Or.inr (Or.inr h))),
             fun h => h.elim (fun h => Or.inr (Or.inl h)) (fun h => h.elim Or.inl (fun h => Or.inr (Or.inr h)))⟩

theorem rg_fold_mem (sc : RgEntry → Nat) : ∀ (es acc : List RgEntry) (y : RgEntry),
    y ∈ es.foldl (fun acc e => rgInsert sc e acc) acc ↔ y ∈ acc ∨ y ∈ es := by
  intro es
  induction es with
  | nil => intro acc y; simp
  | cons e es ih =>
    intro acc y
    simp only [List.foldl_cons, ih, rg_insert_mem, List.mem_cons]
    exact ⟨fun h => h.elim (fun h => h.elim (fun h => Or.inr (Or.inl h)) Or.inl) (fun h => Or.inr (Or.inr h)),
           fun h => h.elim (fun h => Or.inl (Or.inr h)) (fun h => h.elim (fun h => Or.inl (Or.inl h)) Or.inr)⟩

/-- A search gives no deprecated entry, only entries that score, and at most `max` of them. -/
theorem registry_find_skips_deprecated (max : Nat) (m : Nat → Nat → Bool) (q : List Nat) (cat : List RgEntry) :
    (∀ e ∈ rgFind max m q cat, e.deprecated = false ∧ rgScore m cat q e > 0 ∧ e ∈ cat) ∧
    (rgFind max m q cat).length ≤ max := by
  refine ⟨fun e he => ?_, List.length_take_le _ _⟩
  have := List.mem_of_mem_take he
  rw [rgRanked, rg_fold_mem] at this
  rcases this with h | h
  · simp at h
  · simp only [rgHitsOf, List.mem_filter, Bool.and_eq_true, Bool.not_eq_true', decide_eq_true_eq] at h
    exact ⟨h.2.1, h.2.2, h.1⟩

theorem rg_insert_sorted (sc : RgEntry → Nat) (e : RgEntry) : ∀ (xs : List RgEntry),
    xs.Pairwise (fun a b => sc a ≥ sc b) → (rgInsert sc e xs).Pairwise (fun a b => sc a ≥ sc b) := by
  intro xs
  induction xs with
  | nil => intro _; simp [rgInsert]
  | cons x xs ih =>
    intro h
    rw [List.pairwise_cons] at h
    unfold rgInsert
    split
    · rename_i hgt
      refine List.Pairwise.cons (fun b hb => ?_) (List.Pairwise.cons h.1 h.2)
      rcases List.mem_cons.mp hb with rfl | hb
      · omega
      · have := h.1 b hb; omega
    · rename_i hle
      refine List.Pairwise.cons (fun b hb => ?_) (ih h.2)
      rcases (rg_insert_mem sc e xs b).mp hb with rfl | hb
      · omega
      · exact h.1 b hb

theorem rg_fold_sorted (sc : RgEntry → Nat) : ∀ (es acc : List RgEntry),
    acc.Pairwise (fun a b => sc a ≥ sc b) →
    (es.foldl (fun acc e => rgInsert sc e acc) acc).Pairwise (fun a b => sc a ≥ sc b) := by
  intro es
  induction es with
  | nil => intro acc h; exact h
  | cons e es ih => intro acc h; exact ih _ (rg_insert_sorted sc e acc h)

/-- A search is ranked: the scores go down. -/
theorem registry_find_ranked (max : Nat) (m : Nat → Nat → Bool) (q : List Nat) (cat : List RgEntry) :
    (rgFind max m q cat).Pairwise (fun a b => rgScore m cat q a ≥ rgScore m cat q b) :=
  List.Pairwise.take (rg_fold_sorted _ _ [] List.Pairwise.nil)

theorem rg_insert_ties (sc : RgEntry → Nat) (e : RgEntry) (s : Nat) : ∀ (xs : List RgEntry),
    xs.Pairwise (fun a b => sc a ≥ sc b) →
    (rgInsert sc e xs).filter (fun x => sc x == s) = xs.filter (fun x => sc x == s) ++ [e].filter (fun x => sc x == s) := by
  intro xs
  induction xs with
  | nil => intro _; simp [rgInsert]
  | cons x xs ih =>
    intro h
    rw [List.pairwise_cons] at h
    unfold rgInsert
    split
    · rename_i hgt
      by_cases hs : sc e = s
      · have hx : (sc x == s) = false := by simp; omega
        have hxs : xs.filter (fun y => sc y == s) = [] := by
          simp only [List.filter_eq_nil_iff, beq_iff_eq]
          intro b hb; have := h.1 b hb; omega
        simp [hs, hx, hxs]
      · simp [List.filter_cons, hs]
    · rw [List.filter_cons, List.filter_cons, ih h.2]
      split <;> simp

theorem rg_fold_ties (sc : RgEntry → Nat) (s : Nat) : ∀ (es acc : List RgEntry),
    acc.Pairwise (fun a b => sc a ≥ sc b) →
    (es.foldl (fun acc e => rgInsert sc e acc) acc).filter (fun x => sc x == s)
      = acc.filter (fun x => sc x == s) ++ es.filter (fun x => sc x == s) := by
  intro es
  induction es with
  | nil => intro acc _; simp
  | cons e es ih =>
    intro acc h
    rw [List.foldl_cons, ih _ (rg_insert_sorted sc e acc h), rg_insert_ties sc e s acc h]
    simp [List.filter_cons]
    split <;> simp

/-- Ties follow the order of publishing: the entries of one score come in the order the catalog
has them, and a search cut at `max` gives the first of them. -/
theorem registry_find_ties_in_publishing_order (max : Nat) (m : Nat → Nat → Bool) (q : List Nat)
    (cat : List RgEntry) (s : Nat) :
    (rgRanked m q cat).filter (fun e => rgScore m cat q e == s) = (rgHitsOf m q cat).filter (fun e => rgScore m cat q e == s) ∧
    (rgFind max m q cat).filter (fun e => rgScore m cat q e == s) <+: (rgHitsOf m q cat).filter (fun e => rgScore m cat q e == s) := by
  have h := rg_fold_ties (rgScore m cat q) s (rgHitsOf m q cat) [] List.Pairwise.nil
  simp only [List.filter_nil, List.nil_append] at h
  refine ⟨h, ?_⟩
  rw [← h]
  exact (List.take_prefix _ _).filter _

/-- A word that hits no live entry changes no score, wherever it stands in the query. -/
theorem registry_unmatched_word_changes_no_score (m : Nat → Nat → Bool) (cat : List RgEntry) (w : Nat)
    (h : rgDf m cat w = 0) (e : RgEntry) : ∀ (q1 q2 : List Nat),
    rgScore m cat (q1 ++ w :: q2) e = rgScore m cat (q1 ++ q2) e := by
  have ht : rgTerm m cat w e = 0 := by simp [rgTerm, rgWeight, h]
  intro q1
  induction q1 with
  | nil => intro q2; simp [rgScore, ht]
  | cons x xs ih =>
    intro q2
    simp only [List.cons_append, rgScore, ih]
    by_cases hx : x = w
    · subst hx; simp [ht]
    · simp [List.mem_append, List.mem_cons, hx]

theorem rg_term_le_score (m : Nat → Nat → Bool) (cat : List RgEntry) (w : Nat) (e : RgEntry) :
    ∀ (q : List Nat), w ∈ q → rgTerm m cat w e ≤ rgScore m cat q e := by
  intro q
  induction q with
  | nil => intro h; simp at h
  | cons x xs ih =>
    intro h
    simp only [rgScore]
    by_cases hin : w ∈ xs
    · have := ih hin; omega
    · rcases List.mem_cons.mp h with rfl | h
      · simp [hin]
      · exact absurd h hin

/-- Equal words match, so a query word finds the entries that hold it: when the match is reflexive,
a live entry of the catalog that holds one of the query's words scores. -/
theorem registry_own_word_scores (m : Nat → Nat → Bool) (hrefl : ∀ a, m a a = true) (cat : List RgEntry)
    (q : List Nat) (e : RgEntry) (w : Nat) (he : e ∈ cat) (hl : e.deprecated = false) (hw : w ∈ e.words)
    (hq : w ∈ q) : rgScore m cat q e > 0 := by
  have hhit : rgHits m e.words w = true := List.any_eq_true.mpr ⟨w, hw, hrefl w⟩
  have hmem : e ∈ (rgLive cat).filter (fun e => rgHits m e.words w) := by
    simp [rgLive, List.mem_filter, he, hl, hhit]
  have hpos : 0 < rgDf m cat w := List.length_pos_of_mem hmem
  have hle : rgDf m cat w ≤ (rgLive cat).length := List.length_filter_le _ _
  have hwt : 0 < rgWeight m cat w := Nat.div_pos hle hpos
  have hterm : 0 < rgTerm m cat w e := by
    simp only [rgTerm, hhit, if_true]
    split
    · omega
    · omega
  have := rg_term_le_score m cat w e q hq
  omega

/-- The name counts: of two entries with the same words, the one whose name is matched by every
query word that matches the other's name scores at least as much. So an entry matched by its name
scores at least what it would if the same word stood only in its description. -/
theorem registry_name_match_scores_at_least (m : Nat → Nat → Bool) (cat : List RgEntry) (e e' : RgEntry)
    (hw : e.words = e'.words) (hn : ∀ w, rgHits m e'.nameWords w = true → rgHits m e.nameWords w = true) :
    ∀ (q : List Nat), rgScore m cat q e' ≤ rgScore m cat q e := by
  have ht : ∀ w, rgTerm m cat w e' ≤ rgTerm m cat w e := by
    intro w
    simp only [rgTerm, hw]
    split
    · by_cases h1 : rgHits m e'.nameWords w = true
      · rw [if_pos h1, if_pos (hn w h1)]; exact Nat.le_refl _
      · rw [if_neg h1]; split <;> omega
    · exact Nat.le_refl _
  intro q
  induction q with
  | nil => simp [rgScore]
  | cons x xs ih =>
    simp only [rgScore]
    have := ht x
    split <;> omega

theorem rg_common_comm : ∀ (a b : List Nat), rgCommon a b = rgCommon b a := by
  intro a
  induction a with
  | nil => intro b; cases b <;> simp [rgCommon]
  | cons x xs ih =>
    intro b
    cases b with
    | nil => simp [rgCommon]
    | cons y ys =>
      simp only [rgCommon, ih ys]
      by_cases h : x = y
      · simp [h]
      · have : ¬ y = x := fun h' => h h'.symm
        simp [h, this]

/-- Equal words match. -/
theorem registry_equal_words_match (a : List Nat) : rgMatch a a = true := by
  simp [rgMatch]

/-- The match is symmetric: which word is the query's and which the entry's does not matter. -/
theorem registry_match_symmetric (a b : List Nat) : rgMatch a b = rgMatch b a := by
  simp only [rgMatch, rg_common_comm a b, BEq.comm (a := a) (b := b)]

theorem rg_common_le : ∀ (a b : List Nat), rgCommon a b ≤ a.length := by
  intro a
  induction a with
  | nil => intro b; simp [rgCommon]
  | cons x xs ih =>
    intro b
    cases b with
    | nil => simp [rgCommon]
    | cons y ys =>
      simp only [rgCommon, List.length_cons]
      split
      · have := ih ys; omega
      · omega

/-- A short word matches whole words only: with fewer than five characters, only an equal word. -/
theorem registry_short_word_matches_whole_words (a b : List Nat) (h : a.length < 5) :
    rgMatch a b = true ↔ a = b := by
  have := rg_common_le a b
  simp only [rgMatch, Bool.or_eq_true, beq_iff_eq, decide_eq_true_eq]
  constructor
  · rintro (h1 | h1)
    · exact h1
    · omega
  · exact Or.inl


/-- `resolve` gives an entry of that name, in that language when one is asked for, and never a
deprecated one. -/
theorem registry_resolve_is_live (cat : List RgEntry) (n : Nat) (lang : Option Nat) (e : RgEntry)
    (h : rgResolve cat n lang = some e) :
    e ∈ cat ∧ e.name = n ∧ e.deprecated = false ∧ (∀ l, lang = some l → e.lang = l) := by
  have hm := List.mem_of_find?_eq_some h
  have hp := List.find?_some h
  simp only [Bool.and_eq_true, beq_iff_eq, Bool.not_eq_true'] at hp
  obtain ⟨⟨h1, h2⟩, h3⟩ := hp
  refine ⟨hm, h1, h2, fun l hl => ?_⟩
  subst hl
  simp only [Option.map_some, Option.getD_some, beq_iff_eq] at h3
  exact h3.symm

/-- The dependents of a name are exactly the live entries that compose from it, whatever order
they were published in. -/
theorem registry_dependents_exact (cat : List RgEntry) (n d : Nat) :
    d ∈ rgDependents cat n ↔ ∃ e ∈ cat, e.name = d ∧ e.deprecated = false ∧ n ∈ e.deps := by
  simp only [rgDependents, List.mem_eraseDups, List.mem_map, List.mem_filter, Bool.and_eq_true, Bool.not_eq_true',
    List.contains_iff_mem]
  constructor
  · rintro ⟨e, ⟨he, h1, h2⟩, rfl⟩; exact ⟨e, he, rfl, h1, h2⟩
  · rintro ⟨e, he, rfl, h1, h2⟩; exact ⟨e, ⟨he, h1, h2⟩, rfl⟩

/-- A breaking change is reported to each dependent, and only when something is removed. -/
theorem registry_breaking_reaches_the_dependents (cat : List RgEntry) (n : Nat) (newDeps : List Nat) :
    (rgRemoved cat n newDeps = [] → rgBreaking cat n newDeps = []) ∧
    (rgRemoved cat n newDeps ≠ [] → rgBreaking cat n newDeps = rgDependents cat n) := by
  constructor
  · intro h; simp [rgBreaking, h]
  · intro h; simp [rgBreaking, h]

theorem rg_publish_valid (colon : Nat → Bool) (cat : List RgEntry) (e : RgEntry) (h : rgValid colon e = true) :
    { e with deprecated := false } ∈ rgPublish colon cat e := by
  unfold rgPublish
  simp only [h, Bool.not_true, Bool.false_eq_true, if_false]
  split
  · rename_i ha
    obtain ⟨x, hx, hxe⟩ := List.any_eq_true.mp ha
    exact List.mem_map.mpr ⟨x, hx, by simp only [Bool.and_eq_true, beq_iff_eq] at hxe; simp [hxe]⟩
  · simp

/-- After a valid publish the primitive is in the catalog, live. -/
theorem registry_published_is_in (colon : Nat → Bool) (cat : List RgEntry) (e : RgEntry) (h : rgValid colon e = true) :
    ∃ x ∈ rgPublish colon cat e, x.name = e.name ∧ x.lang = e.lang ∧ x.deprecated = false :=
  ⟨_, rg_publish_valid colon cat e h, rfl, rfl, rfl⟩

/-- `deprecate` is true exactly when an entry of that name was there; after it every entry of that
name is marked deprecated. -/
theorem registry_deprecate (cat : List RgEntry) (n : Nat) :
    ((rgDeprecate cat n).2 = true ↔ ∃ e ∈ cat, e.name = n) ∧
    (∀ e ∈ (rgDeprecate cat n).1, e.name = n → e.deprecated = true) := by
  constructor
  · simp [rgDeprecate, List.any_eq_true]
  · intro e he hn
    simp only [rgDeprecate, List.mem_map] at he
    obtain ⟨x, _, rfl⟩ := he
    split <;> simp_all

end registry

/-! ## federation: a request goes to an online factory that speaks its language, the best scoring
one, ties to the one added first; an eligible factory is never left out, whatever its load

A pool is a list of factories in the order they were added; a factory has a name, the languages and
levels it builds, a domain, a health (0 healthy, 1 degraded, 2 offline) and its build count. A
factory is eligible for a request when it is not offline and builds the request's language. Its
score is 10, plus 10 for the level, plus 20 for the request's domain (40 under the domain strategy),
minus 5 when degraded, minus its builds under the load strategy. A request goes to the first
eligible factory with the best score, and that factory's build count goes up by one.
-/

section federation

/-- A factory of the pool: its name, the languages and levels it builds, its domain (0 for none),
its health (0 healthy, 1 degraded, 2 offline) and how many builds were routed to it. -/
structure FdFac where
  name : Nat
  langs : List Nat
  levels : List Nat
  domain : Nat
  health : Nat
  builds : Nat

/-- A request: language, level, domain (0 for none). Strategies: 0 capability, 1 load, 2 domain. -/
structure FdReq where
  lang : Nat
  level : Nat
  domain : Nat

def fdEligible (r : FdReq) (f : FdFac) : Bool := f.health != 2 && f.langs.contains r.lang

def fdScore (s : Nat) (r : FdReq) (f : FdFac) : Int :=
  10 + (if f.levels.contains r.level then 10 else 0)
     + (if r.domain != 0 && f.domain == r.domain then (if s == 2 then 40 else 20) else 0)
     - (if f.health == 1 then 5 else 0) - (if s == 1 then (f.builds : Int) else 0)

/-- The best score among the eligible factories, none when there is none. -/
def fdBest (s : Nat) (r : FdReq) : List FdFac → Option Int
  | [] => none
  | f :: fs => if fdEligible r f then some (match fdBest s r fs with
      | none => fdScore s r f
      | some m => max (fdScore s r f) m) else fdBest s r fs

/-- The factory a request goes to: the first eligible one with the best score. -/
def fdSelect (s : Nat) (r : FdReq) (pool : List FdFac) : Option FdFac :=
  match fdBest s r pool with
  | none => none
  | some m => pool.find? fun f => fdEligible r f && fdScore s r f == m

def fdRoute (s : Nat) (r : FdReq) (pool : List FdFac) : List FdFac :=
  match fdSelect s r pool with
  | none => pool
  | some c => pool.map fun f => if f.name == c.name then { f with builds := f.builds + 1 } else f

def fdValid (max : Nat) (pool : List FdFac) (f : FdFac) : Bool :=
  f.name != 0 && !(pool.any (·.name == f.name)) && !f.langs.isEmpty && decide (pool.length < max)

def fdAdd (max : Nat) (pool : List FdFac) (f : FdFac) : List FdFac :=
  if fdValid max pool f then pool ++ [{ f with health := 0, builds := 0 }] else pool

def fdRemove (pool : List FdFac) (n : Nat) : List FdFac × Bool :=
  (pool.filter (·.name != n), pool.any (·.name == n))

/-- A broadcast: under a health check (`hc`), a factory that answers is healthy and one that fails
(`fails`) is degraded; any other update changes no health. -/
def fdBroadcast (hc : Bool) (fails : Nat → Bool) (pool : List FdFac) : List FdFac :=
  pool.map fun f => if hc then { f with health := if fails f.name then 1 else 0 } else f

def fdTotal (pool : List FdFac) : Nat := (pool.map (·.builds)).sum

theorem fd_best_none (s : Nat) (r : FdReq) : ∀ pool : List FdFac,
    fdBest s r pool = none ↔ ∀ f ∈ pool, fdEligible r f = false
  | [] => by simp [fdBest]
  | f :: fs => by
    have ih := fd_best_none s r fs
    cases h : fdEligible r f <;> simp [fdBest, h, ih]

theorem fd_best_bound (s : Nat) (r : FdReq) : ∀ (pool : List FdFac) (m : Int),
    fdBest s r pool = some m → ∀ f ∈ pool, fdEligible r f = true → fdScore s r f ≤ m
  | [], _, h => by simp [fdBest] at h
  | f :: fs, m, h => by
    intro g hg he
    cases hf : fdEligible r f with
    | false =>
      simp [fdBest, hf] at h
      rcases List.mem_cons.mp hg with rfl | hg
      · rw [hf] at he; cases he
      · exact fd_best_bound s r fs m h g hg he
    | true =>
      simp only [fdBest, hf, if_true] at h
      cases hb : fdBest s r fs with
      | none =>
        rw [hb] at h; simp at h; subst h
        rcases List.mem_cons.mp hg with rfl | hg
        · exact Int.le_refl _
        · have := (fd_best_none s r fs).mp hb g hg; rw [this] at he; cases he
      | some m' =>
        rw [hb] at h; simp at h; subst h
        rcases List.mem_cons.mp hg with rfl | hg
        · exact Int.le_max_left _ _
        · exact Int.le_trans (fd_best_bound s r fs m' hb g hg he) (Int.le_max_right _ _)

theorem fd_best_attained (s : Nat) (r : FdReq) : ∀ (pool : List FdFac) (m : Int),
    fdBest s r pool = some m → ∃ f ∈ pool, fdEligible r f = true ∧ fdScore s r f = m
  | [], _, h => by simp [fdBest] at h
  | f :: fs, m, h => by
    cases hf : fdEligible r f with
    | false =>
      simp [fdBest, hf] at h
      obtain ⟨g, hg, he, hs⟩ := fd_best_attained s r fs m h
      exact ⟨g, List.mem_cons_of_mem _ hg, he, hs⟩
    | true =>
      simp only [fdBest, hf, if_true] at h
      cases hb : fdBest s r fs with
      | none => rw [hb] at h; simp at h; exact ⟨f, List.mem_cons_self .., hf, h⟩
      | some m' =>
        rw [hb] at h; simp at h
        by_cases hle : fdScore s r f ≥ m'
        · exact ⟨f, List.mem_cons_self .., hf, by rw [← h]; exact (Int.max_eq_left hle).symm⟩
        · obtain ⟨g, hg, he, hs⟩ := fd_best_attained s r fs m' hb
          refine ⟨g, List.mem_cons_of_mem _ hg, he, ?_⟩
          rw [← h, hs]; exact (Int.max_eq_right (Int.le_of_lt (Int.lt_of_not_ge hle))).symm

/-- A request goes nowhere exactly when no factory is eligible: none is online and speaks the
language. So load alone never leaves a request unrouted: one eligible factory is enough. -/
theorem federation_route_none_iff (s : Nat) (r : FdReq) (pool : List FdFac) :
    fdSelect s r pool = none ↔ ∀ f ∈ pool, f.health = 2 ∨ r.lang ∉ f.langs := by
  constructor
  · intro h f hf
    cases hb : fdBest s r pool with
    | none =>
      have := (fd_best_none s r pool).mp hb f hf
      simp [fdEligible] at this
      by_cases h2 : f.health = 2
      · exact Or.inl h2
      · exact Or.inr (this h2)
    | some m =>
      obtain ⟨g, hg, he, hs⟩ := fd_best_attained s r pool m hb
      simp only [fdSelect, hb] at h
      have := List.find?_eq_none.mp h g hg
      simp [he, hs] at this
  · intro h
    have : fdBest s r pool = none := (fd_best_none s r pool).mpr fun f hf => by
      simp [fdEligible]; intro h2; exact (h f hf).resolve_left h2
    simp [fdSelect, this]

/-- The chosen factory is in the pool, online, speaks the language, and no eligible factory scores
more. -/
theorem federation_route_best (s : Nat) (r : FdReq) (pool : List FdFac) (c : FdFac)
    (h : fdSelect s r pool = some c) :
    c ∈ pool ∧ c.health ≠ 2 ∧ r.lang ∈ c.langs ∧
    ∀ g ∈ pool, g.health ≠ 2 → r.lang ∈ g.langs → fdScore s r g ≤ fdScore s r c := by
  cases hb : fdBest s r pool with
  | none => simp [fdSelect, hb] at h
  | some m =>
    simp only [fdSelect, hb] at h
    have hc := List.mem_of_find?_eq_some h
    have hp := List.find?_some h
    simp at hp
    obtain ⟨he, hs⟩ := hp
    simp [fdEligible] at he
    refine ⟨hc, he.1, he.2, fun g hg h2 hl => ?_⟩
    rw [hs]; exact fd_best_bound s r pool m hb g hg (by simp [fdEligible, h2, hl])

/-- Ties go to the factory added first: every factory before the chosen one is either not
eligible or scores less. -/
theorem federation_route_ties_to_first (s : Nat) (r : FdReq) (pool : List FdFac) (c : FdFac)
    (h : fdSelect s r pool = some c) :
    ∃ pre post, pool = pre ++ c :: post ∧
      ∀ g ∈ pre, fdEligible r g = true → fdScore s r g < fdScore s r c := by
  cases hb : fdBest s r pool with
  | none => simp [fdSelect, hb] at h
  | some m =>
    simp only [fdSelect, hb] at h
    obtain ⟨hpc, pre, post, hpool, hpre⟩ := List.find?_eq_some_iff_append.mp h
    simp at hpc
    refine ⟨pre, post, hpool, fun g hg he => ?_⟩
    have hle := fd_best_bound s r pool m hb g (by rw [hpool]; simp [hg]) he
    have hne := hpre g hg
    simp [he] at hne
    rw [hpc.2]; omega

/-- Under the load strategy, of two factories alike in all but their builds, the busier one is
never chosen over the other. -/
theorem federation_load_prefers_fewer (r : FdReq) (pool : List FdFac) (c g : FdFac)
    (h : fdSelect 1 r pool = some c) (hg : g ∈ pool) (hl : g.langs = c.langs) (hv : g.levels = c.levels)
    (hd : g.domain = c.domain) (hh : g.health = c.health) : c.builds ≤ g.builds := by
  obtain ⟨_, h2, hlang, hbest⟩ := federation_route_best 1 r pool c h
  have := hbest g hg (by rw [hh]; exact h2) (by rw [hl]; exact hlang)
  simp [fdScore, hv, hd, hh] at this
  omega

/-- Outside the load strategy, when an eligible factory has the request's domain, the chosen one
has it too. -/
theorem federation_domain_match_wins (s : Nat) (hs : s ≠ 1) (r : FdReq) (pool : List FdFac) (c g : FdFac)
    (h : fdSelect s r pool = some c) (hg : g ∈ pool) (h2 : g.health ≠ 2) (hl : r.lang ∈ g.langs)
    (hr : r.domain ≠ 0) (hd : g.domain = r.domain) :
    c.domain = r.domain := by
  obtain ⟨_, _, _, hbest⟩ := federation_route_best s r pool c h
  have := hbest g hg h2 hl
  by_cases hcd : c.domain = r.domain
  · exact hcd
  · exfalso
    have hs1 : (s == 1) = false := by simp [hs]
    simp only [fdScore, hs1, hd] at this
    simp [hr] at this
    split at this <;> split at this <;> split at this <;> split at this <;> omega

def fdBump (n : Nat) (f : FdFac) : FdFac := if f.name == n then { f with builds := f.builds + 1 } else f

theorem fd_total_bump (n : Nat) : ∀ pool : List FdFac,
    fdTotal (pool.map (fdBump n)) = fdTotal pool + pool.countP (·.name == n)
  | [] => by simp [fdTotal]
  | f :: fs => by
    have ih := fd_total_bump n fs
    simp only [fdTotal, List.map_map] at ih ⊢
    simp only [List.map_cons, List.sum_cons, List.countP_cons, Function.comp, ih]
    cases h : f.name == n <;> simp [fdBump, h] <;> omega

/-- Routing adds one build to the chosen factory and nothing to any other; a request that goes
nowhere changes nothing. -/
theorem federation_route_counts (s : Nat) (r : FdReq) (pool : List FdFac) (hn : (pool.map (·.name)).Nodup) :
    (fdSelect s r pool = none → fdRoute s r pool = pool) ∧
    (∀ c, fdSelect s r pool = some c →
      fdRoute s r pool = pool.map (fdBump c.name) ∧ fdTotal (fdRoute s r pool) = fdTotal pool + 1) := by
  refine ⟨fun h => by simp [fdRoute, h], fun c h => ?_⟩
  have hc := (federation_route_best s r pool c h).1
  have hr : fdRoute s r pool = pool.map (fdBump c.name) := by simp [fdRoute, h, fdBump]
  refine ⟨hr, ?_⟩
  rw [hr, fd_total_bump]
  have h1 : (pool.map (·.name)).count c.name = 1 := by
    rw [List.Nodup.count hn, if_pos (List.mem_map_of_mem hc)]
  rw [List.count_eq_countP, List.countP_map] at h1
  have : pool.countP (·.name == c.name) = pool.countP ((fun x => x == c.name) ∘ (·.name)) := rfl
  rw [this]
  have h1' : pool.countP ((fun x => x == c.name) ∘ (·.name)) = 1 := by
    rw [← h1]
  omega

/-- An invalid factory (no name, a name already there, no language, a full pool) changes nothing;
a valid one is added at the end, healthy and with no builds. -/
theorem federation_add (max : Nat) (pool : List FdFac) (f : FdFac) :
    (fdValid max pool f = false → fdAdd max pool f = pool) ∧
    (fdValid max pool f = true → fdAdd max pool f = pool ++ [{ f with health := 0, builds := 0 }]) := by
  constructor <;> intro h <;> simp [fdAdd, h]

/-- Adding keeps the names different and the pool within its limit. -/
theorem federation_add_keeps (max : Nat) (pool : List FdFac) (f : FdFac)
    (hn : (pool.map (·.name)).Nodup) (hm : pool.length ≤ max) :
    ((fdAdd max pool f).map (·.name)).Nodup ∧ (fdAdd max pool f).length ≤ max := by
  by_cases h : fdValid max pool f = true
  · simp [fdAdd, h]
    simp [fdValid] at h
    refine ⟨?_, by omega⟩
    rw [List.nodup_append]
    refine ⟨hn, List.nodup_cons.mpr ⟨by simp, List.nodup_nil⟩, ?_⟩
    intro a ha b hb
    simp at ha hb
    obtain ⟨x, hx, rfl⟩ := ha
    subst hb
    exact h.1.1.2 x hx
  · simp at h; simp [fdAdd, h]; exact ⟨hn, hm⟩

/-- `removeFactory` is true exactly when the name was there; afterwards it is not, and every other
factory is kept as it was. -/
theorem federation_remove (pool : List FdFac) (n : Nat) :
    ((fdRemove pool n).2 = true ↔ ∃ f ∈ pool, f.name = n) ∧
    (∀ f ∈ (fdRemove pool n).1, f.name ≠ n) ∧
    (∀ f ∈ pool, f.name ≠ n → f ∈ (fdRemove pool n).1) := by
  refine ⟨by simp [fdRemove], fun f hf => ?_, fun f hf hne => ?_⟩
  · simp [fdRemove] at hf; exact hf.2
  · simp [fdRemove]; exact ⟨hf, hne⟩

/-- After a health check every factory that failed is degraded and every other is healthy; any
other update changes nothing. -/
theorem federation_broadcast (fails : Nat → Bool) (pool : List FdFac) :
    (∀ f ∈ fdBroadcast true fails pool, f.health = if fails f.name then 1 else 0) ∧
    fdBroadcast false fails pool = pool ∧
    (fdBroadcast true fails pool).map (·.name) = pool.map (·.name) := by
  refine ⟨fun f hf => ?_, by simp [fdBroadcast], by simp [fdBroadcast]⟩
  simp [fdBroadcast] at hf
  obtain ⟨g, _, rfl⟩ := hf
  rfl

end federation

/-! ## genesis: a subsystem names exactly the known primitives among its words, a gap names none,
a spawned factory starts with the gaps' primitives or the default, and the spawn limit holds

A spec is a list of sections, each a list of words (numbers here); a section with no word is not a
subsystem. A subsystem names the known primitives among its words, each once, in order; it is a gap
when it names none. A gap stands for its first word that is not a common word. A factory spawned
from an analysis starts with the primitives the gaps stand for, each once, or the default
("domain-core") when there is none. A spawn is refused when the spec has no subsystem or the limit
is reached.
-/

section genesis

/-- A subsystem of an analysis: the known primitives its words name (each once, in order), and
whether it is a gap (none named). -/
structure GnSub where
  words : List Nat
  mapped : List Nat
  gap : Bool

def gnSub (known : List Nat) (ws : List Nat) : GnSub :=
  let m := (ws.filter known.contains).eraseDups
  ⟨ws, m, m.isEmpty⟩

/-- The subsystems of a spec: its sections, those with no word left out. -/
def gnAnalyze (known : List Nat) (spec : List (List Nat)) : List GnSub :=
  (spec.filter (!·.isEmpty)).map (gnSub known)

def gnCovered (subs : List GnSub) : Nat := (subs.filter (!·.gap)).length
def gnGaps (subs : List GnSub) : List GnSub := subs.filter (·.gap)

/-- The primitive a gap stands for: its first word that is not a common word. -/
def gnGapPrim (common : List Nat) (s : GnSub) : Option Nat := s.words.find? (!common.contains ·)

/-- A spawned factory's first primitives: those of the gaps, each once, or the default (`dflt`,
"domain-core") when there is none. -/
def gnInitial (common : List Nat) (dflt : Nat) (subs : List GnSub) : List Nat :=
  let ps := ((gnGaps subs).filterMap (gnGapPrim common)).eraseDups
  if ps.isEmpty then [dflt] else ps

/-- Spawn: refused (none) when the spec has no subsystem or the limit is reached; else the analysis
is added to the spawned ones. -/
def gnSpawn (known : List Nat) (max : Nat) (spawned : List (List GnSub)) (spec : List (List Nat)) :
    Option (List (List GnSub)) :=
  let a := gnAnalyze known spec
  if a.isEmpty || decide (max ≤ spawned.length) then none else some (spawned ++ [a])

def gnTotalSubs (spawned : List (List GnSub)) : Nat := (spawned.map List.length).sum
def gnTotalGaps (spawned : List (List GnSub)) : Nat := (spawned.map fun a => (gnGaps a).length).sum

theorem gn_nodup_eraseDups : ∀ (n : Nat) (l : List Nat), l.length ≤ n → l.eraseDups.Nodup
  | _, [], _ => by simp
  | 0, _ :: _, h => by simp at h
  | n + 1, a :: as, h => by
    rw [List.eraseDups_cons, List.nodup_cons]
    refine ⟨?_, gn_nodup_eraseDups n _ (Nat.le_trans (List.length_filter_le _ _) (by simp at h; omega))⟩
    rw [List.mem_eraseDups]; simp

/-- A subsystem names exactly the known primitives among its words, each once. -/
theorem genesis_mapped_exact (known : List Nat) (ws : List Nat) (p : Nat) :
    (p ∈ (gnSub known ws).mapped ↔ p ∈ ws ∧ p ∈ known) ∧ (gnSub known ws).mapped.Nodup := by
  constructor
  · simp [gnSub, List.mem_eraseDups]
  · exact gn_nodup_eraseDups _ _ (Nat.le_refl _)

/-- A subsystem is a gap exactly when none of its words is a known primitive. -/
theorem genesis_gap_iff (known : List Nat) (ws : List Nat) :
    (gnSub known ws).gap = true ↔ ∀ w ∈ ws, w ∉ known := by
  simp only [gnSub, List.isEmpty_iff]
  constructor
  · intro h w hw hk
    have : w ∈ (ws.filter known.contains).eraseDups := List.mem_eraseDups.mpr (by simp [hw, hk])
    rw [h] at this; cases this
  · intro h
    apply List.eq_nil_iff_forall_not_mem.mpr
    intro w hw
    rw [List.mem_eraseDups] at hw
    simp at hw
    exact h w hw.1 hw.2

/-- The subsystems are the sections that are not empty, in order; the covered ones and the gaps
together are all of them. -/
theorem genesis_coverage (known : List Nat) (spec : List (List Nat)) :
    (gnAnalyze known spec).map (·.words) = spec.filter (!·.isEmpty) ∧
    gnCovered (gnAnalyze known spec) + (gnGaps (gnAnalyze known spec)).length = (gnAnalyze known spec).length := by
  constructor
  · simp [gnAnalyze, gnSub, List.map_map, Function.comp_def]
  · simp only [gnCovered, gnGaps]
    have := List.length_eq_countP_add_countP (·.gap) (l := gnAnalyze known spec)
    rw [List.countP_eq_length_filter, List.countP_eq_length_filter] at this
    have e : (gnAnalyze known spec).filter (fun a => !a.gap) = (gnAnalyze known spec).filter (fun a => ¬a.gap = true) := by
      apply List.filter_congr; intro x _; cases x.gap <;> rfl
    rw [e]; omega

/-- Full coverage is exactly no gap. -/
theorem genesis_full_coverage_iff (subs : List GnSub) :
    gnCovered subs = subs.length ↔ gnGaps subs = [] := by
  simp only [gnCovered, gnGaps]
  rw [List.length_filter_eq_length_iff, List.filter_eq_nil_iff]
  constructor <;> intro h x hx
  · have := h x hx; simp at this; simp [this]
  · have := h x hx; simp at this; simp [this]

/-- A spawned factory starts with at least one primitive, each once: the default exactly when no
gap gives one, else only words of the gaps that are not common words. -/
theorem genesis_initial (common : List Nat) (dflt : Nat) (subs : List GnSub) :
    gnInitial common dflt subs ≠ [] ∧ (gnInitial common dflt subs).Nodup ∧
    (((gnGaps subs).filterMap (gnGapPrim common)) = [] → gnInitial common dflt subs = [dflt]) ∧
    (((gnGaps subs).filterMap (gnGapPrim common)) ≠ [] →
      ∀ p ∈ gnInitial common dflt subs, p ∉ common ∧ ∃ s ∈ subs, s.gap = true ∧ p ∈ s.words) := by
  have hnd := gn_nodup_eraseDups _ ((gnGaps subs).filterMap (gnGapPrim common)) (Nat.le_refl _)
  by_cases h : ((gnGaps subs).filterMap (gnGapPrim common)) = []
  · have : ((gnGaps subs).filterMap (gnGapPrim common)).eraseDups = [] := by rw [h]; rfl
    simp only [gnInitial, this, List.isEmpty_nil, if_true]
    exact ⟨by simp, List.nodup_cons.mpr ⟨by simp, List.nodup_nil⟩, fun _ => trivial, fun h' => absurd h h'⟩
  · have hne : ((gnGaps subs).filterMap (gnGapPrim common)).eraseDups ≠ [] := by
      intro he
      obtain ⟨x, hx⟩ := List.exists_mem_of_ne_nil _ h
      have : x ∈ ((gnGaps subs).filterMap (gnGapPrim common)).eraseDups := List.mem_eraseDups.mpr hx
      rw [he] at this; cases this
    have hif : gnInitial common dflt subs = ((gnGaps subs).filterMap (gnGapPrim common)).eraseDups := by
      simp only [gnInitial]; rw [if_neg (by simpa [List.isEmpty_iff] using hne)]
    rw [hif]
    refine ⟨hne, hnd, fun h' => absurd h' h, fun _ p hp => ?_⟩
    rw [List.mem_eraseDups, List.mem_filterMap] at hp
    obtain ⟨s, hs, hp⟩ := hp
    simp only [gnGaps, List.mem_filter] at hs
    simp only [gnGapPrim] at hp
    have hpw := List.mem_of_find?_eq_some hp
    have hpc := List.find?_some hp
    simp at hpc
    exact ⟨hpc, s, hs.1, hs.2, hpw⟩

/-- A spec with no subsystem, or a spawn past the limit, is refused; any other spawn adds one, so
the spawned ones never pass the limit. -/
theorem genesis_spawn (known : List Nat) (max : Nat) (spawned : List (List GnSub)) (spec : List (List Nat)) :
    ((gnAnalyze known spec = [] ∨ max ≤ spawned.length) → gnSpawn known max spawned spec = none) ∧
    (∀ s', gnSpawn known max spawned spec = some s' →
      s' = spawned ++ [gnAnalyze known spec] ∧ s'.length ≤ max) := by
  constructor
  · intro h
    rcases h with h | h
    · simp [gnSpawn, h]
    · simp [gnSpawn, h]
  · intro s' h
    simp only [gnSpawn] at h
    split at h
    · cases h
    · rename_i hc
      simp at hc h
      subst h
      exact ⟨rfl, by simp; omega⟩

/-- The status adds up the spawned analyses: a spawn adds its subsystems and its gaps. -/
theorem genesis_status (known : List Nat) (max : Nat) (spawned s' : List (List GnSub)) (spec : List (List Nat))
    (h : gnSpawn known max spawned spec = some s') :
    gnTotalSubs s' = gnTotalSubs spawned + (gnAnalyze known spec).length ∧
    gnTotalGaps s' = gnTotalGaps spawned + (gnGaps (gnAnalyze known spec)).length := by
  obtain ⟨rfl, _⟩ := (genesis_spawn known max spawned spec).2 s' h
  simp [gnTotalSubs, gnTotalGaps]

end genesis

end Uncode.L7
