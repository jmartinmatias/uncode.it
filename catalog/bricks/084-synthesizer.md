# 084 · synthesizer

Level 9 (Wisdom) · family: Reflection · introduced 2026-03-19

## What it is

Works between domains. A domain is a set of primitives, each with properties, and the relationships between them. For every two domains the synthesizer maps primitives of the first to primitives of the second by how alike they are, says what each domain has that the other lacks, and proposes abstractions that neither domain has: a fusion or a bridge for two primitives that correspond, a transposition for a primitive with no counterpart.

## Interface

```
createSynthesizer(config) -> Synthesizer

Config:
  similarityThreshold: number     (the least similarity, 0 to 1, for two primitives to be mapped, default 0.3)
  noveltyThreshold: number        (the least novelty, 0 to 1, for an abstraction to be kept, default 0.2)
  maxAbstractions: number         (the most abstractions one call keeps, default 20)
  maxSnapshots: number            (how many snapshots are kept, default 50)

synthesizer.addDomain(domain)        -> void
synthesizer.removeDomain(id)         -> boolean
synthesizer.findIsomorphisms()       -> Isomorphism[]
synthesizer.identifyGaps()           -> Gap[]
synthesizer.generateAbstractions()   -> Abstraction[]
synthesizer.synthesize()             -> Snapshot      (the three at once)
synthesizer.isomorphisms()           -> Isomorphism[] (of the last call that looked for them)
synthesizer.gaps()                   -> Gap[]
synthesizer.abstractions()           -> Abstraction[]
synthesizer.snapshots()              -> Snapshot[]
synthesizer.status()                 -> Status
synthesizer.on(event, handler)       -> unsubscribe
synthesizer.destroy()                -> void

Domain:        id, name, primitives: Primitive[], relationships: Relationship[]
Primitive:     name, properties: string[], description?
Relationship:  from, to (names of primitives of the domain), type
Isomorphism:   domainA, domainB, mappings: Mapping[], confidence, preserved, exact
Mapping:       primitiveA, primitiveB, sharedProperties: string[], structuralSimilarity
Gap:           sourceDomain, targetDomain, analogousConcept, missingConcept, reason
Abstraction:   kind: 'fusion' | 'bridge' | 'transpose', name, description, the two domains,
               the two concepts (one for a transpose), novelty, utility, feasibility
Snapshot:      timestamp, domainsAnalyzed, isomorphisms, gaps, abstractions
Status:        domains, isomorphisms, gaps, abstractions, snapshots

Events:        'domain:added', 'domain:removed', 'isomorphism:found', 'gap:identified',
               'abstraction:generated', 'synthesis:complete'
```

Names follow each language: `add_domain`, `find_isomorphisms`, `similarity_threshold` in Python, where a relationship has `source`, `target` and `kind`; `AddDomain`, `FindIsomorphisms`, `WithSimilarityThreshold` in Go. In Go `AddDomain` returns an error where the others throw, and everything handed out is a copy. In TypeScript the three kinds of abstraction name their fields differently (`sourceDomains` and `sourceConcepts` for a fusion, `fromDomain`, `toDomain`, `fromConcept`, `toConcept` for a bridge, `originalDomain`, `targetDomain`, `originalConcept` for a transpose); Python and Go have one record with `source_domains` and `source_concepts`. Python and Go also have `domain_ids()`, the ids in order.

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

37 theorems in `proofs/lean/Uncode/Level9.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `synthesizer_pick_is_best`: What is picked from a list is in it, reaches the threshold, is above zero, and nothing in the list scores higher.
- `synthesizer_pick_none`: Nothing is picked only when nothing in the list reaches the threshold with a score above zero.
- `synthesizer_mapping_within`: Every mapped pair is a primitive of the first domain with a primitive of the second, carries their score, and that score reaches the threshold and is above zero.
- `synthesizer_mapping_one_to_one_right`: No primitive of the second domain is the partner of two.
- `synthesizer_mapping_one_to_one_left`: No primitive of the first domain is mapped twice (its primitives have different names).
- `synthesizer_leftovers_cannot_pair`: What the mapping leaves over cannot be paired: a primitive of the first domain and one of the second, both without a partner, score below the threshold or zero.
- `synthesizer_gap_exact`: A gap of the first domain is exactly one of its primitives that no pair maps.
- `synthesizer_gap_exact_right`: The same for the second domain.
- `synthesizer_mapped_or_gap`: Every primitive is mapped or a gap, and never both.
- `synthesizer_carried_exact`: A relationship that is carried has both ends mapped, and its image is a relationship of the second domain.
- `synthesizer_exact_is_isomorphism`: An exact mapping covers both domains and carries structure both ways: every primitive of each domain is mapped, every relationship of the first is carried onto one of the second, and every relationship of the second comes from one of the first.
- `sy_score_le`: A score is never above 1000 thousandths when the shared part is no more than the whole.
- `synthesizer_similarity_in_range`: The similarity of two primitives is between 0 and 1000 thousandths.
- `synthesizer_kind_by_score`: A pair gives a fusion exactly from a score of 500, a bridge between 200 and 500, both ends out, and nothing at 200 or below.
- `synthesizer_scores_in_range`: The scores of an abstraction made from a pair whose similarity is at most 1000 are between 0 and 1000 thousandths, and its novelty is at least 500.
- `synthesizer_abstractions_ranked`: The abstractions kept come most novel first.
- `synthesizer_abstractions_capped`: No more are kept than the cap.
- `synthesizer_kept_is_novel_candidate`: Every abstraction kept is a candidate whose novelty reaches the threshold.
- `synthesizer_most_novel_kept`: The most novel are kept: a candidate novel enough that is left out is no more novel than any that is kept.
- `synthesizer_all_kept_when_room`: With room for all, every candidate novel enough is kept.
- `synthesizer_snapshots_bounded`: No more snapshots are kept than the cap.
- `synthesizer_snapshots_are_newest`: The snapshots kept are the newest, in their order.
- `synthesizer_newest_snapshot_kept`: With room for at least one snapshot, the new snapshot is kept, and is the last.
- `synthesizer_add_keeps_order`: Adding a domain whose id is there keeps every domain in its place.
- `synthesizer_add_ids_unique`: Adding never makes two domains of one id.
- `synthesizer_add_overwrites`: After adding a domain it is there, and it is the only one of its id: an earlier one of the same id is gone.
- `synthesizer_add_keeps_others`: Adding a domain leaves every domain of another id as it was.
- `synthesizer_remove_exact`: Removing takes away exactly the domain of that id.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-9/synthesizer` |
| Python | `implementations/python/level-9/synthesizer` |
| Go | `implementations/go/level-9/synthesizer` |
| Rust | `implementations/rust/level-9/src/synthesizer.rs` |
| lunna | `implementations/lunna/level-9/synthesizer.lunna` |
| Reasoning pattern | `implementations/reasoning/level-9/synthesizer` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/synthesizer_diff.py`, 800 cases.

## Faults found

16 rows in `BUGS.md`: 6 failed the spec as it stood, 7 were choices where the spec was silent, 2 were missing parts, 1 were wrong statements in the spec. Rows 429, 443, 563 to 575, 833.

## Limits and open points

**Asked for by the earlier file and not here**

- synthesize(domainA, domainB) for two named domains. synthesize() takes every two of the domains held; with two domains held it is the same.
- `isomorphismDepth` and `gapWeight`, and comparing nesting depth. The similarity looks at a primitive's own connections only.
- A `strength` on an isomorphism and a `potential` on a gap, with their limits of 0.3 and 0.4. `confidence`, `preserved` and `exact` are what an isomorphism has; every gap gives a transpose.
- An id, a `spec` text, `sourceIsomorphism` and `sourceGap` on an abstraction, and axioms on a domain.
- evaluate() with a council, a composite score, and abstractions() over all runs sorted by it. abstractions() gives the last result, most novel first.
- A default `noveltyThreshold` of 0.5. All three languages had 0.2, which is kept.
- removeDomain and destroy() refusing during a synthesis, and destroy() or any call throwing after destroy(). Every call is synchronous, so there is no synthesis in progress to refuse for; destroy() empties the synthesizer, as in the level 8 bricks.
- `synthesis:started`, `abstraction:discovered` before filtering, and `abstraction:evaluated`.

## Spec

`specs/level-9/synthesizer/SPEC.md`, `specs/level-9/synthesizer/SCENARIOS.md`
