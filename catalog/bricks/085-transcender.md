# 085 · transcender

Level 9 (Wisdom) · family: Reflection · introduced 2026-03-19

## What it is

Applies the layered model to a domain that need not be software. Given the concepts of a domain and what each builds on, the transcender puts the concepts in layers, each layer building only on the layers below it; names the concepts that can have no layer, because they build on each other in a circle; finds for each concept the software primitive nearest to it; and gives one spec item for each layered concept.

## Interface

```
createTranscender(config) -> Transcender

Config:
  mappingStrictness: number        (the least similarity a mapping needs, 0 to 1, default 0.3)

transcender.addPrimitive(primitive)   -> void
transcender.removePrimitive(name)     -> boolean
transcender.analyze(domainSpec)       -> Analysis
transcender.decompose(analysis)       -> Decomposition
transcender.mapToPrimitives(analysis) -> Mapping[]
transcender.generateSpec(domainSpec)  -> SpecOutput
transcender.analyses()                -> Analysis[]
transcender.decompositions()          -> Decomposition[]
transcender.specs()                   -> SpecOutput[]
transcender.status()                  -> Status
transcender.on(event, handler)        -> unsubscribe
transcender.destroy()                 -> void

DomainSpec:      name, description?, concepts: Concept[], relationships?: Relationship[], constraints?: string[]
Concept:         id, description?
Relationship:    from, to, type?     ('builds-on' when missing or empty: `from` builds on `to`)
Analysis:        domain, concepts: AnalyzedConcept[], relationships: Relationship[], dropped: Relationship[]
AnalyzedConcept: id, description, kind: 'atomic' | 'compound', buildsOn: string[], constraints: string[]
Decomposition:   domain, layers: Layer[], unlayered: string[], totalConcepts
Layer:           level, name, concepts: string[], description
Primitive:       name, level, tags?: string[]
Mapping:         concept, primitive, primitiveLevel, similarity
SpecOutput:      domain, analysis, decomposition, mappings, items: SpecItem[], unmapped: string[], timestamp
SpecItem:        concept, layer, layerName, composedFrom: string[], mapsTo: string | null, constraints: string[], description
Status:          primitives, analyses, decompositions, specs

Events:          'analysis:complete' {analysis}, 'decomposition:complete' {decomposition},
                 'mapping:found' {mapping}, 'spec:generated' {spec}
```

Names follow each language: `add_primitive`, `map_to_primitives`, `generate_spec`, `mapping_strictness`, `builds_on` in Python, where a relationship has `source`, `target` and `kind` (`from` is a word of the language) and the factory is `transcender(config)`; `AddPrimitive`, `MapToPrimitives`, `WithMappingStrictness` in Go. In Go `AddPrimitive`, `Analyze` and `GenerateSpec` return an error where the others throw, an item's `MapsTo` is the empty text when there is no mapping, and an event is one struct whose field of that kind is set.

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

53 theorems in `proofs/lean/Uncode/Level9.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `transcender_kept_exact`: A relationship is kept exactly when it was given and both its ends are concepts.
- `transcender_builds_on_exact`: A concept builds on exactly the ends of the relationships that start at it.
- `transcender_builds_on_once`: What a concept builds on is listed once each.
- `transcender_builds_on_known`: With the kept relationships, a concept that builds on something is a concept, and so is what it builds on: a relationship that names an unknown concept never counts.
- `transcender_layer_zero`: A concept that builds on nothing is in layer 0.
- `transcender_layer_zero_only`: Layer 0 holds nothing else: what is in it is a concept that builds on nothing.
- `transcender_builds_on_lower`: Everything a layered concept builds on is in a lower layer.
- `transcender_layer_is_tight`: No layer is skipped: a concept above layer 0 builds on something in the layer just below, so it is in the lowest layer that is above all it builds on.
- `transcender_no_empty_layer`: No layer is empty.
- `transcender_layers_hold_concepts`: A layer holds concepts and nothing else.
- `transcender_layered_once`: When the concepts have no repeats, no concept is in two layers, or twice in one.
- `transcender_layered_or_not`: Every concept is in a layer or among the unlayered, never both.
- `transcender_unlayered_is_stuck`: A concept with no layer builds on something with no layer: it is held back by something, never left out for nothing.
- `transcender_self_has_no_layer`: A concept that builds on itself has no layer.
- `transcender_pair_has_no_layer`: Two concepts that build on each other have no layer.
- `transcender_above_unlayered_has_no_layer`: A concept that builds on a concept with no layer has no layer.
- `transcender_ranked_all_layered`: When nothing builds in a circle (the concepts can be ranked so that each builds only on concepts of a lower rank), every concept gets a layer.
- `transcender_similarity_bounded`: A similarity is a fraction from 0 to 1.
- `transcender_nothing_shared`: Two lists with no word in common have similarity 0.
- `transcender_mapping_is_best`: A mapping is for a concept that was given, to a registered primitive, with a similarity that is enough; and no registered primitive is more similar to the concept.
- `transcender_mapped_exact`: A concept is mapped exactly when some registered primitive is similar enough to it.
- `transcender_no_primitive_no_mapping`: With no primitive registered, nothing is mapped.
- `transcender_mappings_ranked`: The mappings come most similar first.
- `transcender_one_mapping_per_concept`: When the concept ids are distinct, no concept gets two mappings.
- `transcender_unmapped_exact`: The unmapped are exactly the concepts no mapping is for.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-9/transcender` |
| Python | `implementations/python/level-9/transcender` |
| Go | `implementations/go/level-9/transcender` |
| Rust | `implementations/rust/level-9/src/transcender.rs` |
| lunna | `implementations/lunna/level-9/transcender.lunna` |
| Reasoning pattern | `implementations/reasoning/level-9/transcender` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/transcender_diff.py`, 800 cases.

## Faults found

15 rows in `BUGS.md`: 6 failed the spec as it stood, 6 were choices where the spec was silent, 2 were missing parts, 1 were wrong statements in the spec. Rows 430, 444, 551 to 562, 833.

## Limits and open points

**Asked for by the earlier file and not here**

- Universal patterns (composition, recursion, state, flow, constraint, emergence) found in a domain, each with a strength, and a `universalPatterns` option. Nothing in the code looks for them.
- A complexity given with each concept (atomic, compound, emergent) and its distribution. The kind is worked out from what the concept builds on, and emergent is not among the kinds.
- A confidence of the analysis, and decompose refusing below 0.1. `suggestedLayers` with a least of 3, and a `layerCount` option: the number of layers is what the domain needs.
- `crossLayerDependencies`. Each concept's `buildsOn` and its layer say the same.
- `specDetail` (minimal, standard, full), and an interface and behavior text for each item. An item has what it is composed from, its mapping, its constraints and one sentence.
- map() taking a decomposition and a list of primitives. Primitives are registered, and mapping takes the analysis.
- Transcriptions, and `transcription:complete`. specs() gives every spec generated, oldest first.
- Promises: every call is synchronous.
- destroy() throwing the second time. It does nothing.
- `examples` in a domain spec. They are not read.

## Spec

`specs/level-9/transcender/SPEC.md`, `specs/level-9/transcender/SCENARIOS.md`
