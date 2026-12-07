# SCENARIOS: transcender
# HOLDOUT

Rewritten on 7 Dec 2026 with the spec. `D(name, ids, rels)` is a domain spec with those concept ids; a rel `a>b` says that a builds on b, and `a>b:type` gives another type. `P(name, level, tags)` is a primitive. `layers(spec)` is the concepts of each layer of decompose(analyze(spec)).

## S1: The cooking domain in layers
- D("cooking", [menu, braise, sauce, knife-cut, heat, ingredient], [knife-cut>ingredient, sauce>heat, sauce>ingredient, braise>sauce, braise>knife-cut, menu>braise, menu>heat]): layers are [heat, ingredient], [sauce, knife-cut], [braise], [menu]; unlayered is []

## S2: What everything builds on is in layer 0
- D("cooking", [heat, sauce, stock, braise, menu], [sauce>heat, stock>heat, braise>heat, menu>heat]): layers are [heat], [sauce, stock, braise, menu]

## S3: Layer names
- A chain of seven concepts, each building on the one before: the layers are named axioms, molecules, organisms, systems, intelligence, layer-5, layer-6, with levels 0 to 6; totalConcepts is 7

## S4: A circle has no layer
- D("d", [free, a, b, above, self], [a>b, b>a, above>a, above>free, self>self]): layers are [free]; unlayered is [a, b, above, self]

## S5: Only builds-on relationships make layers
- D("d", [a, b, c], [a>b:enables, b>a:constrains, c>a with an empty type]): layers are [a, b], [c]; unlayered is []

## S6: An empty domain
- D("nothing", [], []): no layer, nothing unlayered, totalConcepts 0

## S7: An analysis made by hand
- decompose of an analysis with concepts x (buildsOn [ghost]), y, y again (buildsOn [x]) and z (buildsOn [y]): layers are [y], [z]; unlayered is [x]; totalConcepts 3

## S8: Analyze gives what each concept builds on
- analyze(S1's spec with constraints ["Heat must be controlled", "a menu has a price"]): sauce has buildsOn [heat, ingredient] and kind compound; heat has buildsOn [] and kind atomic; heat's constraints are ["Heat must be controlled"], menu's ["a menu has a price"], sauce's []

## S9: A relationship given twice counts once
- D("d", [a, b], [a>b, a>b, a>b:enables]): a's buildsOn is [b]; all three relationships are kept

## S10: A relationship to an unknown concept is dropped
- D("d", [a, b], [a>ghost, ghost>b, a>b]): dropped is [a>ghost, ghost>b]; kept is [a>b]; a's buildsOn is [b], b's is []

## S11: Analyze refuses
- A name that is "" or " \t\n", a concept id that is "" or "  ", and a concept id given twice: analyze throws and so does generateSpec; status().analyses and status().specs stay 0 and no event is emitted

## S12: Primitives
- addPrimitive(P("store", 1)), then addPrimitive(P("store", 2)) throws, addPrimitive(P("", 2)) throws, addPrimitive(P("  ", 2)) throws; status().primitives is 1; removePrimitive("store") is true, then false

## S13: The words of a text
- "Knife-Cut_2 x/knife" has the words knife, cut, 2, x; "--  " has none; "crème brûlée" has crème, brûlée; "É-é" has the two words É and é

## S14: Similarity is shared words over all words
- With P("heat-source", 1, ["Fire", "heat control"]): "heat" is 1/4, "HEAT_fire" is 2/4, "stock" is 0, "heat source fire control" is 1. "--" with P("__", 1) is 0

## S15: A name inside another is no match
- Strictness 0, P("map", 1), D("d", [roadmap, road-map], []): one mapping, road-map to map with similarity 0.5; unmapped is [roadmap]

## S16: The most similar primitive, the first among equals
- Strictness 0.2; P("reducer", 3, ["stock", "liquid"]), P("stock", 5), P("stock-twin", 6), P("pan", 1, ["sauce"]), P("pot", 2, ["sauce"]); concepts sauce, stock, menu: the mappings are stock to stock (level 5, similarity 1), then sauce to pan (level 1, similarity 0.5). After removePrimitive("pan"): sauce maps to pot

## S17: Most similar first, equals in the order of the concepts
- Strictness 0, P("a b c d", 1), concepts "a x", "b", "a b", "c", "zzz": the mappings come as "a b" (0.5), "b" (0.25), "c" (0.25), "a x" (0.2)

## S18: Strictness
- P("a b c d", 1), concepts "a", "a b", "q": with strictness 0 and with 0.25 the mapped are "a b", "a"; with 0.26 only "a b"; with 1 none. "q" is never mapped
- A strictness of NaN, -0.1, 1.5, a text or nothing counts as 0.3: the mapped are "a b"

## S19: A similarity is never above 1
- Strictness 0, P("process", 1, ["process"]), concept "process": one mapping, with similarity 1

## S20: generateSpec gives one item for each layered concept
- P("heat", 0, ["energy"]); D("cooking", [menu, sauce, heat, a, b], [sauce>heat, menu>sauce, a>b, b>a]) with the constraint "Heat must be controlled": the items are heat (layer 0, axioms, composedFrom [], mapsTo heat), sauce (layer 1, molecules, composedFrom [heat], no mapping), menu (layer 2, organisms, composedFrom [sauce], no mapping); heat's item has the constraint; sauce's description is "Concept 'sauce' in the molecules of the cooking domain"; unlayered is [a, b]; unmapped is [menu, sauce, a, b]; the timestamp is now
- specs() is that one output, analyses() its analysis, decompositions() its decomposition
- A concept given with the description "What cooks" keeps it in its item

## S21: Events in order
- Strictness 0, P("heat", 0), generateSpec(D("d", [heat, "heat lamp"], [])): the events are analysis:complete, decomposition:complete, mapping:found for heat, mapping:found for "heat lamp", spec:generated

## S22: Listeners
- A listener that throws does not stop the next listener or the call
- One function subscribed twice, the first unsubscribed twice: the function is still called once
- A listener that unsubscribes itself while called does not make the next one skipped

## S23: Status and destroy
- One primitive, one analyze, two decompose of it, one generateSpec: status is primitives 1, analyses 2, decompositions 3, specs 1
- Emptying the list analyses() gave changes nothing in the transcender
- destroy(), twice: every count is 0. generateSpec then works, maps nothing, and the listeners of before hear nothing

## S24: The layer rules on random domains
- For 400 random domains: each concept is in one layer or unlayered, once; no layer is empty; a layered concept sits above all it builds on and, above layer 0, on something in the layer just below; a concept that builds on nothing is in layer 0; an unlayered concept builds on an unlayered one; and when no concept builds on a later one, nothing is unlayered
