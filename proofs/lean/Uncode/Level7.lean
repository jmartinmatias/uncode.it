import Uncode.Level6

/-!
# Level 7: registry and federation

The rules of the bricks of level 7, proved on small models. Started 29 Nov 2026 with the registry, then the federation.
-/

namespace Uncode.L7

/-! ## registry: only valid primitives get in, search skips the deprecated and ranks by matches,
dependents are exactly who composes from a primitive, a breaking change is reported to each of them

A catalog is a list of entries in the order they were first published; an entry is a name, a
language, a level, what it composes from, its words (for search) and whether it is deprecated. A
name, a language and a word are numbers here (the empty name is 0, and the names with ":" are
the ones a test marks as such). Publishing a valid primitive puts it in, or replaces the entry of
the same name and language, in its place, not deprecated; an invalid one changes nothing. A search
scores each entry that is not deprecated by how many of the query's words are among its words,
keeps those that score, best first (ties in catalog order), and at most `max` of them. The
dependents of a name are the entries, not deprecated, that compose from it.
-/

section registry

structure RgEntry where
  name : Nat
  lang : Nat
  level : Nat
  deps : List Nat
  words : List Nat
  deprecated : Bool

def rgValid (colon : Nat → Bool) (e : RgEntry) : Bool := e.name != 0 && !colon e.name && decide (e.level ≤ 7)

def rgPublish (colon : Nat → Bool) (cat : List RgEntry) (e : RgEntry) : List RgEntry :=
  if !rgValid colon e then cat
  else if cat.any (fun x => x.name == e.name && x.lang == e.lang) then
    cat.map fun x => if x.name == e.name && x.lang == e.lang then { e with deprecated := false } else x
  else cat ++ [{ e with deprecated := false }]

def rgScore (q : List Nat) (e : RgEntry) : Nat := (q.filter (fun w => e.words.contains w)).length

/-- Insert keeping the scores going down, after the ones of the same score (so ties keep order). -/
def rgInsert (q : List Nat) (e : RgEntry) : List RgEntry → List RgEntry
  | [] => [e]
  | x :: xs => if rgScore q e > rgScore q x then e :: x :: xs else x :: rgInsert q e xs

def rgFind (max : Nat) (q : List Nat) (cat : List RgEntry) : List RgEntry :=
  ((cat.filter (fun e => !e.deprecated && rgScore q e > 0)).foldl (fun acc e => rgInsert q e acc) []).take max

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

theorem rg_insert_mem (q : List Nat) (e : RgEntry) : ∀ (xs : List RgEntry) (y : RgEntry),
    y ∈ rgInsert q e xs ↔ y = e ∨ y ∈ xs := by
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

theorem rg_fold_mem (q : List Nat) : ∀ (es acc : List RgEntry) (y : RgEntry),
    y ∈ es.foldl (fun acc e => rgInsert q e acc) acc ↔ y ∈ acc ∨ y ∈ es := by
  intro es
  induction es with
  | nil => intro acc y; simp
  | cons e es ih =>
    intro acc y
    simp only [List.foldl_cons, ih, rg_insert_mem, List.mem_cons]
    exact ⟨fun h => h.elim (fun h => h.elim (fun h => Or.inr (Or.inl h)) Or.inl) (fun h => Or.inr (Or.inr h)),
           fun h => h.elim (fun h => Or.inl (Or.inr h)) (fun h => h.elim (fun h => Or.inl (Or.inl h)) Or.inr)⟩

/-- A search gives no deprecated entry, only entries that match, and at most `max` of them. -/
theorem registry_find_skips_deprecated (max : Nat) (q : List Nat) (cat : List RgEntry) :
    (∀ e ∈ rgFind max q cat, e.deprecated = false ∧ rgScore q e > 0 ∧ e ∈ cat) ∧ (rgFind max q cat).length ≤ max := by
  refine ⟨fun e he => ?_, List.length_take_le _ _⟩
  have := List.mem_of_mem_take he
  rw [rg_fold_mem] at this
  rcases this with h | h
  · simp at h
  · simp only [List.mem_filter, Bool.and_eq_true, Bool.not_eq_true', decide_eq_true_eq] at h
    exact ⟨h.2.1, h.2.2, h.1⟩

theorem rg_insert_sorted (q : List Nat) (e : RgEntry) : ∀ (xs : List RgEntry),
    xs.Pairwise (fun a b => rgScore q a ≥ rgScore q b) → (rgInsert q e xs).Pairwise (fun a b => rgScore q a ≥ rgScore q b) := by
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
      rcases (rg_insert_mem q e xs b).mp hb with rfl | hb
      · omega
      · exact h.1 b hb

theorem rg_fold_sorted (q : List Nat) : ∀ (es acc : List RgEntry),
    acc.Pairwise (fun a b => rgScore q a ≥ rgScore q b) →
    (es.foldl (fun acc e => rgInsert q e acc) acc).Pairwise (fun a b => rgScore q a ≥ rgScore q b) := by
  intro es
  induction es with
  | nil => intro acc h; exact h
  | cons e es ih => intro acc h; exact ih _ (rg_insert_sorted q e acc h)

/-- A search is ranked: the scores go down. -/
theorem registry_find_ranked (max : Nat) (q : List Nat) (cat : List RgEntry) :
    (rgFind max q cat).Pairwise (fun a b => rgScore q a ≥ rgScore q b) :=
  List.Pairwise.take (rg_fold_sorted q _ [] List.Pairwise.nil)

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

/-- `deprecate` is true exactly when an entry of that name was there; after it no entry of that
name is found, resolved or a dependent. -/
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
language. A factory that is eligible is never left out, whatever its load. -/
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

end Uncode.L7
