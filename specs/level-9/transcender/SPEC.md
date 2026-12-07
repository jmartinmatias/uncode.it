# SPEC: transcender

## Purpose
Applies the layered model to a domain that need not be software. Given the concepts of a domain and what each builds on, the transcender puts the concepts in layers, each layer building only on the layers below it; names the concepts that can have no layer, because they build on each other in a circle; finds for each concept the software primitive nearest to it; and gives one spec item for each layered concept.

Rewritten on 7 Dec 2026 to say what the code does. Until then the three languages held three different bricks under this name, and this file described a fourth. Python and TypeScript had the same shape (register primitives, analyze, decompose, map, generate a spec), so that shape is now the design in every language. Its two parts that went against this file's purpose were replaced: the layers now follow what builds on what, as the earlier file and the reasoning pattern ask, and a similarity is now a share of words between 0 and 1. What the earlier file asked for and is not here is listed at the end.

## Composed From
Nothing at run time: the transcender imports no other brick. A registered primitive has the name, level and tags of a primitive of the `registry` (level 7), and the layer names are those of the project's own hierarchy.

## Interface (pseudocode)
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

## Behavior

### Primitives
- addPrimitive refuses a primitive whose name is empty or blank, or already there. A refused primitive changes nothing.
- removePrimitive is true exactly when a primitive of that name was there.
- The primitives are kept in the order they were added. One that is removed and added again is the last.

### Analysis
- analyze refuses a spec whose name is empty or blank, and a concept whose id is empty, blank or given twice. Nothing is kept of a refused spec and no event is emitted.
- A relationship is kept exactly when both its ends are concepts of the spec. The others are dropped and listed in `dropped`, in the order given.
- A concept builds on exactly the ends of the kept builds-on relationships that start at it, each once, in the order they first come. A relationship of another type is kept and makes no layer.
- A concept that builds on nothing is `atomic`; the others are `compound`.
- The constraints of a concept are those of the spec whose text contains the concept's id, the letters A to Z counting as small.
- The concepts of the analysis are those of the spec, in the order given.

### Layers
- The layers are made in rounds. A round takes, in the order of the concepts, every concept not yet in a layer all of whose builds-on are in a layer already. The rounds stop when one takes nothing. What is left is `unlayered`.
- So layer 0 is exactly the concepts that build on nothing; every layered concept sits above all it builds on; and a concept above layer 0 builds on something in the layer just below: it is in the lowest layer that is above all it builds on. No layer is empty and no concept is in two.
- A concept that builds on itself, two concepts that build on each other, any longer circle, and a concept that builds on an unlayered one, are all unlayered. An unlayered concept always builds on an unlayered concept. When nothing builds in a circle, every concept has a layer.
- The layers are named `axioms`, `molecules`, `organisms`, `systems`, `intelligence`, and from the sixth on `layer-5`, `layer-6` and so on. There are as many layers as the domain needs, and no more.
- `totalConcepts` is the layered and the unlayered together.
- decompose takes any analysis, also one made by hand. A concept that builds on an id the analysis does not have is unlayered. An id given twice counts once, as first given.

### Mapping
- The words of a text: the letters A to Z are made small, and every other character below U+0080 that is not a letter or a digit ends a word. A word counts once.
- The words of a concept are those of its id. The words of a primitive are those of its name and of its tags.
- The similarity of a concept and a primitive is the number of words they share over the number of words they have together. It is from 0 to 1, and 0 when there is no word at all.
- A concept maps to the registered primitive most similar to it, the first registered among equals, when that similarity is above 0 and at least `mappingStrictness`. Otherwise it has no mapping. No concept has two.
- The mappings come most similar first, and those of the same similarity in the order of the concepts.
- A `mappingStrictness` that is not a number from 0 to 1 counts as 0.3.
- mapToPrimitives emits `mapping:found` for each mapping, in that order.

### Spec
- generateSpec analyzes, decomposes and maps, in that order, with the events of each. A spec that analyze refuses is refused here, and nothing is kept.
- There is one item for each layered concept, layer by layer. Its `composedFrom` is what the concept builds on, so it names concepts of lower layers only. Its `mapsTo` is the primitive of its mapping, when it has one. Its description is the concept's own, or one sentence that names its layer and domain.
- An unlayered concept gets no item: its place is not known. It is listed in `decomposition.unlayered`.
- `unmapped` lists every concept that has no mapping, layered or not, in the order of the concepts.
- `timestamp` is the time of day the spec was made (milliseconds in TypeScript, seconds in Python, a `time.Time` in Go).
- `spec:generated` is emitted last, once the spec is kept.

### Status, events, destroy
- analyses(), decompositions() and specs() give everything made so far, oldest first. An analysis or decomposition made by generateSpec is among them. Each call gives a new list.
- status() counts the primitives registered and the analyses, decompositions and specs made.
- A listener that throws does not stop the others or the call. Each subscription is its own: its unsubscribe removes it and no other, and calling it twice does nothing more.
- destroy() forgets the primitives, everything made and the listeners. The transcender can be used again after it, and a second destroy does nothing.

### Limits
- Only the letters A to Z are made small. `É` and `é` are two different words, and so are words that differ by any letter outside A to Z. Characters from U+0080 on never end a word.
- A word must be the same in both for it to be shared: `roadmap` shares nothing with `map`, and `cuts` nothing with `cut`.
- The layers say what builds on what and nothing more. Whether a concept is emergent, that is more than what it is composed from, is not something the code can tell.
- In TypeScript and Python the analyses and specs handed out are the transcender's own objects. In Go the lists inside a result are shared with the transcender.
- Everything is synchronous.

## Rules proved (7 Dec 2026)
Proved in Lean on a small model (`proofs/lean/Uncode/Level9.lean`, section `transcender`), where concepts, words and primitives are numbers, a similarity is a fraction and the strictness is the fraction `sn / sd`. The code is tested against these rules and compared with the Lean definitions on random domains by `scripts/transcender_diff.py`; it is not proved.

- `transcender_kept_exact`: a relationship is kept exactly when it was given and both its ends are concepts.
- `transcender_builds_on_exact`, `transcender_builds_on_once`, `transcender_builds_on_known`: a concept builds on exactly the ends of the relationships that start at it, each listed once, and with the kept relationships both are concepts.
- `transcender_layer_zero`, `transcender_layer_zero_only`: layer 0 is exactly the concepts that build on nothing.
- `transcender_builds_on_lower`: everything a layered concept builds on is in a lower layer.
- `transcender_layer_is_tight`: a concept above layer 0 builds on something in the layer just below.
- `transcender_no_empty_layer`, `transcender_layers_hold_concepts`, `transcender_layered_once`: no layer is empty, a layer holds concepts only, and no concept is in two layers or twice in one.
- `transcender_layered_or_not`: every concept is in a layer or among the unlayered, never both.
- `transcender_unlayered_is_stuck`: an unlayered concept builds on an unlayered concept.
- `transcender_self_has_no_layer`, `transcender_pair_has_no_layer`, `transcender_above_unlayered_has_no_layer`: a concept that builds on itself, two that build on each other, and a concept that builds on an unlayered one, have no layer.
- `transcender_ranked_all_layered`: when the concepts can be ranked so that each builds only on concepts of a lower rank, every concept has a layer.
- `transcender_similarity_bounded`, `transcender_nothing_shared`: a similarity is from 0 to 1, and 0 when no word is shared.
- `transcender_mapping_is_best`: a mapping is for a concept that was given, to a registered primitive, with a similarity that is enough, and no registered primitive is more similar to that concept.
- `transcender_mapped_exact`: a concept is mapped exactly when some registered primitive is similar enough to it.
- `transcender_one_mapping_per_concept`, `transcender_mappings_ranked`: no concept has two mappings, and the mappings come most similar first.
- `transcender_unmapped_exact`, `transcender_no_primitive_no_mapping`: the unmapped are exactly the concepts with no mapping, and with no primitive nothing is mapped.

Not proved, part by part:
- A circle longer than two. The rules for one and for two are proved, and that an unlayered concept builds on an unlayered one; the general statement, that the unlayered are exactly the concepts that reach a circle, is not.
- The first registered among equals, and equals in the order of the concepts. The comparison and the tests cover them.
- The words of a text. In the model a concept and a primitive are given as lists of words; how a text is cut into words is tested and compared, with capitals and every kind of separator.
- The constraints of a concept, the kind, the layer names, the descriptions and the spec items. The items are compared with the Lean definitions through the layers and mappings they are made from.
- The primitives being added and removed (the comparison covers it), the events, the lists of what was made, destroy and time.
- That the similarity means anything. Sharing words is a guess at likeness, not a measure of it.

## Asked for by the earlier file and not here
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
