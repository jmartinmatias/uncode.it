# SPEC: synthesizer

## Purpose
Works between domains. A domain is a set of primitives, each with properties, and the relationships between them. For every two domains the synthesizer maps primitives of the first to primitives of the second by how alike they are, says what each domain has that the other lacks, and proposes abstractions that neither domain has: a fusion or a bridge for two primitives that correspond, a transposition for a primitive with no counterpart.

Rewritten on 7 Dec 2026 to say what the code does. Until then the three languages held three different bricks under this name, and this file described a fourth. The TypeScript design was the nearest to this file's purpose and shared its shape with the Python one, so it is now the design in every language. What the earlier file asked for and is not here is listed at the end.

## Composed From (Level 8)
- `observer`: finding what is alike across separate sets of primitives
- `discoverer`: a gap is something one side has and the other lacks

## Interface (pseudocode)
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

## Behavior

### Domains
- addDomain refuses a domain that is missing, or whose id or name is empty, or with a primitive whose name is empty, or with two primitives of one name, or with a relationship that has an end which is not a primitive of the domain. Nothing is changed then.
- A domain whose id is already there replaces the earlier one, and keeps its place in the order.
- The domain is kept as it was given: a later change by the caller to what it passed changes nothing.
- The properties of a primitive are a set, and so are the relationships of a domain: one given twice counts once.
- removeDomain is true exactly when a domain of that id was there.

### Similarity
- The similarity of a primitive of one domain and a primitive of another is six tenths of what their properties share plus four tenths of what their connections share, rounded to the nearest thousandth, a half going up.
- What the properties share: the number of properties both have, over the number of different properties they have together. Zero when neither has any.
- What the connections share: a primitive's connections are counted by type and direction (how many relationships of each type leave it, how many arrive). For each type and direction take the smaller of the two counts, and add them up; divide by the same sum with the larger of the two counts. Zero when neither has a connection.
- Names and descriptions do not count.

### The mapping
- The domains are taken two by two in the order they were added: the first with the second, the first with the third, then the second with the third, and so on.
- For two domains, the primitives of the first are gone through in order. Each takes the primitive of the second that is most similar to it among those not yet taken, the first of them when several are equally similar, provided that similarity is at least `similarityThreshold` and above zero. Otherwise it takes none.
- So no primitive is mapped twice and none is the partner of two.
- findIsomorphisms gives, for each two domains with at least one mapped pair, the pairs with their similarity and shared properties, and:
  - `confidence`: the mean similarity of the pairs, rounded to the nearest thousandth;
  - `preserved`: how many relationships of the first domain the mapping carries onto relationships of the second (both ends mapped, and a relationship of the same type between their partners);
  - `exact`: true when no primitive of either domain is left out, every relationship of the first is carried onto one of the second, and every relationship of the second comes from one of the first.

### Gaps
- A gap is a primitive of one domain that the mapping to another domain leaves without a partner. Every primitive of a domain is, towards each other domain, mapped or a gap, and never both.
- identifyGaps gives them for each two domains: those of the first towards the second, then those of the second towards the first, each in the order of the primitives.
- `missingConcept` is `<name>-in-<target id>`.

### Abstractions
- A mapped pair whose similarity is 0.5 or more gives a fusion: novelty `1 - s/2`, utility `s`, feasibility `(s + 1)/2`.
- A mapped pair whose similarity is above 0.2 and below 0.5 gives a bridge: novelty `1.2 - s`, utility `0.5 + 0.3 s`, feasibility `s + 0.3`.
- A mapped pair whose similarity is 0.2 or less gives nothing.
- A gap gives a transpose into the target domain: novelty 0.8, utility 0.6, feasibility 0.5.
- The scores are thousandths, a half going up.
- generateAbstractions takes what the pairs give, in order, then what the gaps give, in order; leaves out those whose novelty is below `noveltyThreshold`; puts the most novel first, those of the same novelty staying in their order; and keeps no more than `maxAbstractions`.

### Calls, snapshots, status
- findIsomorphisms, identifyGaps, generateAbstractions and synthesize each look at the domains as they are at the moment of the call. Nothing piles up from call to call: asking twice gives the same answer.
- isomorphisms(), gaps() and abstractions() give what the last call that looked for them found (the step of that name, or synthesize). They do not follow a domain that is added or removed afterwards.
- synthesize does the three steps and keeps the result as a snapshot. Only the newest `maxSnapshots` snapshots are kept, oldest first.
- status() counts the domains, what the last calls found, and the snapshots kept.
- A config value that makes no sense counts as the default: a threshold that is not a number from 0 to 1, a cap that is not a whole number of 1 or more.

### Events and destroy
- addDomain emits `domain:added` and removeDomain `domain:removed`, with the id.
- Each step emits its event for each thing it found, once everything is in place. synthesize emits `isomorphism:found`, then `gap:identified`, then `abstraction:generated`, then `synthesis:complete` with the snapshot.
- A listener that throws does not stop the others or the call. Each subscription is its own: its unsubscribe removes it and no other, and calling it twice does nothing more.
- destroy() forgets the domains, what was found, the snapshots and the listeners. The synthesizer can be used again after it.

### Limits
- The scores are computed in whole numbers, so the three languages agree to the last digit. In TypeScript this holds while 20000 times the properties of two primitives times their connections stays below 2^53.
- The mapping is made one primitive at a time, in order. It is not the best mapping over all primitives at once: an earlier primitive can take the partner a later one fits better.
- A relationship from a primitive to itself counts as one leaving and one arriving.
- In TypeScript the records handed out are the synthesizer's own and read-only by type only: a caller that writes to one changes it. Python hands out frozen records, Go copies.

## Rules proved (7 Dec 2026)
Proved in Lean on a small model (`proofs/lean/Uncode/Level9.lean`, section `synthesizer`), where names, properties and relationship types are numbers and scores are whole thousandths. The rules of the mapping hold for any score, not only the one the code uses. The code is tested against these rules and compared with the Lean definitions on random domains by `scripts/synthesizer_diff.py`; it is not proved.

- `synthesizer_pick_is_best`, `synthesizer_pick_none`: what a primitive takes from the free ones is one of them, reaches the threshold, is above zero, and none of them scores higher; it takes none only when none qualifies.
- `synthesizer_mapping_within`: every mapped pair is a primitive of the first domain with one of the second, carries their score, and that score reaches the threshold and is above zero.
- `synthesizer_mapping_one_to_one_left`, `synthesizer_mapping_one_to_one_right`: no primitive is mapped twice, and none is the partner of two.
- `synthesizer_leftovers_cannot_pair`: a primitive of the first domain and one of the second that are both left without a partner score below the threshold, or zero.
- `synthesizer_gap_exact`, `synthesizer_gap_exact_right`, `synthesizer_mapped_or_gap`: a gap is exactly a primitive no pair maps; every primitive is mapped or a gap, never both.
- `synthesizer_carried_exact`, `synthesizer_exact_is_isomorphism`: a carried relationship has both ends mapped and its image is a relationship of the second domain; an exact mapping maps every primitive of each domain and carries the relationships of each onto the other.
- `synthesizer_similarity_in_range`: the similarity is between 0 and 1.
- `synthesizer_kind_by_score`, `synthesizer_scores_in_range`: a fusion exactly from 0.5, a bridge between 0.2 and 0.5, nothing at 0.2 or below; the three scores of a fusion or a bridge are between 0 and 1, and its novelty is at least 0.5.
- `synthesizer_abstractions_ranked`, `synthesizer_abstractions_capped`: the abstractions kept come most novel first, and no more than the cap.
- `synthesizer_kept_is_novel_candidate`, `synthesizer_most_novel_kept`, `synthesizer_all_kept_when_room`: each one kept is a candidate that is novel enough; one that is novel enough and left out is no more novel than any that is kept; with room for all, all that are novel enough are kept.
- `synthesizer_snapshots_bounded`, `synthesizer_snapshots_are_newest`, `synthesizer_newest_snapshot_kept`: no more snapshots than the cap, they are the newest in their order, and the new one is the last.
- `synthesizer_add_keeps_order`, `synthesizer_add_ids_unique`, `synthesizer_add_overwrites`, `synthesizer_add_keeps_others`, `synthesizer_remove_exact`: a domain added under an id that is there takes that place; no two domains share an id; the one added is the only one of its id; the others are as they were; removing takes away exactly the domain of that id.

Not in the model: events, time, the texts (names, descriptions, reasons), the shared properties listed in a mapping, and the refusals of addDomain (the comparison covers them through `syValid`).

### What has no rule clear enough to prove
- That a high similarity means two primitives truly correspond. The score is a heuristic: the weights of six and four tenths, and counting connections by type and direction, are choices.
- That the mapping found is the best one. It is the one the order of the primitives gives.
- The three scores of an abstraction and the limits of 0.5 and 0.2. The formulas are proved to stay between 0 and 1 and nothing more is claimed for them. Novelty does not measure distance from existing primitives, utility and feasibility are not estimates of anything measured.
- The mean in `confidence` is compared and tested, not the subject of a theorem.
- Whether an abstraction is worth making. The reasoning pattern asks that a synthesis yield a testable prediction and make sense inside each domain; the code checks neither. `exact` and `preserved` are what it offers towards the pattern's test that relationships map and not only elements.

## Asked for by the earlier file and not here
- synthesize(domainA, domainB) for two named domains. synthesize() takes every two of the domains held; with two domains held it is the same.
- `isomorphismDepth` and `gapWeight`, and comparing nesting depth. The similarity looks at a primitive's own connections only.
- A `strength` on an isomorphism and a `potential` on a gap, with their limits of 0.3 and 0.4. `confidence`, `preserved` and `exact` are what an isomorphism has; every gap gives a transpose.
- An id, a `spec` text, `sourceIsomorphism` and `sourceGap` on an abstraction, and axioms on a domain.
- evaluate() with a council, a composite score, and abstractions() over all runs sorted by it. abstractions() gives the last result, most novel first.
- A default `noveltyThreshold` of 0.5. All three languages had 0.2, which is kept.
- removeDomain and destroy() refusing during a synthesis, and destroy() or any call throwing after destroy(). Every call is synchronous, so there is no synthesis in progress to refuse for; destroy() empties the synthesizer, as in the level 8 bricks.
- `synthesis:started`, `abstraction:discovered` before filtering, and `abstraction:evaluated`.
