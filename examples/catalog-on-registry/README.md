# catalog-on-registry: the catalog's data in the level 7 registry

The registry brick (level 7) is described as the store of every brick with its level, its
description, what it is composed from and what depends on it, with a search. The catalog in
`catalog/` is that list for this library, and was built without the brick. This program puts the
catalog's data into the registry to see what fits. It is the registry's first use outside its own
tests. Tried on 7 Dec 2026 with the Python brick. The search was changed the same day for points 2
to 4 below; what the program prints and checks is the search as it is now.

```bash
python3 -B examples/catalog-on-registry/catalog_on_registry.py
```

## What fits

| The catalog needs | The registry gives | Result |
|---|---|---|
| "What is built on this brick" | `dependents(name)` | The same answer as the generator's own reading of the imports, in the same order, for all 98 bricks. |
| A brick's entry by name | `resolve(name)` | Works. |
| Words to find a brick by | `find(query)` over name, description, tags and dependencies | Works for the plain cases: "audit trail" gives the nine bricks of that family first, "rate limit" gives throttle, api-gateway and timeout, "state machine" gives state-machine first. |
| Who is affected by a change | `check_breaking(name, new dependencies)` | New to the catalog: if chain dropped hash, it names record, gate, keeper, kept-machine and toolbox. The catalog could not say this before. |

## What does not fit

1. **It refused 9 of the 98 bricks. Fixed the same day (row 662 of `BUGS.md`).** `publish` took
   levels 0 to 7 only, so the bricks of levels 8, 9 and 10 could not be held. The rule was written
   when level 7 was the top, and it was one of the rules proved in Lean. The limit is now 10, in
   the Lean definition and in every language, and the registry holds all 98.
2. **A search word matched whole words only. Fixed the same day (row 529 of `BUGS.md`).**
   "approval" found the gate and "approve" found nothing. Now a query word matches a word that is
   equal or has the same first five characters, so "approve" and "approval" both find chain (its
   purpose says "approvals") and gate. A word of fewer than five characters still matches whole
   words only. What is left: the rule is about letters, not meaning. "undo" still finds nothing, and
   two words that share five letters match whatever they mean.
3. **Every word of a question counted the same. Fixed the same day.** "log that survives a crash"
   brought compose, constant and partial into the first ten, on the words "that" and "a". There is
   still no list of ignored words: a word now weighs the number of live entries divided by the
   number it matches, so "that" (26 of 98 bricks) weighs 3 and "crash" (2 bricks) weighs 49, and
   those three bricks are gone from the first ten. What is left: no purpose holds the word
   "survives", so the two first answers are nothing and bug-detector, on "crash" alone ("without
   crashing" in the purpose of nothing); the bricks that hold "log" (hash, gate, keeper and the
   others of the audit trail) come after. A rare word wins even when it is there by accident, and
   there is still no way to ask for all the words.
4. **A brick's own name weighed no more than a word in a description. Fixed the same day.** A
   search for "retry" listed fallback before retry. Now a query word that matches a word of the
   name counts twice: "retry" lists retry first, "state machine" lists state-machine first.
5. **No place for what a catalogue entry is.** There is no field for a number, a day of
   introduction or a family. The family went into `tags`. The day could go into `locked_at`, which
   is otherwise a reading of a clock that only counts up and means nothing as a date. The number
   has nowhere to go, so the register in `catalog/data/register.json` stays.
6. **One entry per name and language.** The catalog has one entry per brick, in six forms. Here
   the brick was published once with the language "spec"; `resolve("gate", "typescript")` then
   finds nothing.
7. **It lives in memory.** Nothing is kept between runs, so it is filled again each time. For a
   generator that is no cost. For a registry several programs share it would be the first thing to add.
8. **Direct dependents only.** "Everything that rests on hash, at any distance" has to be worked
   out by the caller.

## What follows

- With point 1 fixed, the catalog generator now asks the registry: "Used by" on every sheet and in
  `catalog/lineage.md` is `dependents()`, and 23 sheets have a new line, "A change here reaches",
  worked out by asking again for each dependent (point 8). The pages it wrote before did not change
  by one character, which is the check that the registry's answers are the generator's old ones.
- Points 2 to 4 were one piece of work on the search, done on 7 Dec 2026: the Lean definition first,
  then the five forms of the code, compared with it by `scripts/registry_diff.py`. The rules are in
  `specs/level-7/registry/SPEC.md`.
- Points 5 and 6 are a question about what the registry is for: a store of published code per
  language, as its spec says, or a catalogue of bricks. It cannot be both without new fields.
