# SCENARIOS: synthesizer
# HOLDOUT

Rewritten on 7 Dec 2026 with the spec. `P(name, props...)` is a primitive, `R(from, to, type)` a relationship of type "composes" when none is given, `D(id, prims, rels)` a domain named after its id.

- music: D("music", [P("melody", "temporal", "sequential", "expressive"), P("harmony", "simultaneous", "layered", "expressive"), P("rhythm", "temporal", "periodic", "structural")], [R("melody", "harmony"), R("rhythm", "melody", "constrains")])
- cooking: D("cooking", [P("recipe", "sequential", "temporal", "procedural"), P("flavor", "layered", "simultaneous", "sensory"), P("timing", "temporal", "periodic", "critical")], [R("recipe", "flavor"), R("timing", "recipe", "constrains")])
- left: D("left", [P("x", "p", "q"), P("y", "r", "s"), P("z", "zz")])
- right: D("right", [P("u", "p", "q"), P("v", "r", "s", "m")])

## S1: Two domains of the same shape are an exact isomorphism
- With music and cooking, synthesize() gives one isomorphism, music to cooking: melody with recipe, harmony with flavor, rhythm with timing, each at 0.7; confidence 0.7, preserved 2, exact true; no gap

## S2: Each mapped pair of S1 gives a fusion
- The abstractions of S1 are three fusions, "melody-recipe-fusion" first, each with novelty 0.65, utility 0.7, feasibility 0.85

## S3: A relationship that is not carried
- cooking with R("flavor", "recipe") in place of R("recipe", "flavor"): the same three pairs, preserved 1, exact false

## S4: A primitive left out
- cooking with one more primitive P("garnish", "visual"): exact is false, and identifyGaps() is one gap, of cooking towards music, analogousConcept "garnish"

## S5: No primitive is the partner of two
- D("a", [P("x","p","q"), P("y","p","q")]) and D("b", [P("u","p","q"), P("w","zz")]): the mapping is x with u at 0.6 and nothing else; the gaps are y (a towards b) and w (b towards a)

## S6: A property listed twice counts once
- P("x","p","p","q") against P("u","p","q"): similarity 0.6, sharedProperties ["p","q"]

## S7: A mapped primitive is no gap
- D("a", [P("x","p","q","r","s","t")], [R("x","x")]) and D("b", [P("u","p","z1","z2","z3","z4","z5")], [R("u","u")]): x is mapped to u at 0.46, there is no gap, and the only abstraction is a bridge with novelty 0.74, utility 0.638, feasibility 0.76

## S8: The threshold
- P("x","p","q","r") against P("u","p","m","n") scores 0.12: not mapped with the default threshold, mapped with similarityThreshold 0.12
- Two primitives that share nothing are not mapped even with similarityThreshold 0

## S9: The best free partner, the first of equals
- P("x","p","q") against [P("half","p"), P("first","p","q"), P("second","p","q")]: x is mapped to "first"

## S10: Connections count for four tenths
- D("a", [P("x"), P("y")], [R("x","y"), R("x","y","feeds")]) and D("b", [P("u"), P("v")], [R("u","v")]) with similarityThreshold 0.1: x with u at 0.2, y with v at 0.2

## S11: Most novel first, equals in their order
- With left and right, synthesize() maps x with u at 0.6 and y with v at 0.4; z is a gap; the abstractions are the bridge of y and v (0.8), the transpose of z into right (0.8), the fusion of x and u (0.7), in that order

## S12: The cap keeps the most novel
- S11 with maxAbstractions 2: the bridge and the transpose. With maxAbstractions 1: the bridge

## S13: The novelty threshold
- S11 with noveltyThreshold 0.7: all three. With 0.75: the bridge and the transpose. With 0.81: none

## S14: A weak pair gives nothing
- P("x","p","q") against P("u","p","m") with similarityThreshold 0.1: mapped at 0.2, no gap, no abstraction

## S15: Calls do not pile up
- With left and right, three calls of synthesize() each give 3 abstractions; then status() is { domains: 2, isomorphisms: 1, gaps: 1, abstractions: 3, snapshots: 3 }

## S16: Each step looks at the domains as they are now
- With left and right: identifyGaps() gives 1 gap and generateAbstractions() 3 abstractions; isomorphisms() is still empty
- After removeDomain("right"): generateAbstractions() is [], gaps() still holds the gap found before, and identifyGaps() is []

## S17: Three domains are taken two by two
- D("a", [P("x","p")]), D("b", [P("y","p")]), D("c", [P("z","p"), P("w","other")]): the isomorphisms are a with b, a with c, b with c, in that order; the gaps are w of c towards a, then w of c towards b

## S18: A domain of the same id is replaced in its place
- After adding a and b, addDomain(D("a", [P("x2","p"), P("extra","e")])) does not throw; there are 2 domains; the first isomorphism is a with b and maps x2

## S19: A domain that cannot be taken
- addDomain throws, and nothing changes, for: no domain, an empty id, an empty name, a primitive with an empty name, two primitives of one name, a relationship from or to a name that is not a primitive of the domain

## S20: A relationship given twice counts once
- D("a", [P("x"), P("y")], [R("x","y"), R("x","y")]) and D("b", [P("u"), P("v")], [R("u","v")]): x with u and y with v at 0.4, preserved 1, exact true

## S21: The domain is kept as it was given
- Add a domain, then add a primitive to the list that was passed: findIsomorphisms() is as before

## S22: Remove
- removeDomain("left") is true, then false; `domain:removed` is emitted once, with the id

## S23: A config that makes no sense
- similarityThreshold or noveltyThreshold of NaN, -0.1 or 1.5 counts as the default
- maxAbstractions or maxSnapshots of 0, -1 or NaN counts as the default: after 60 calls of synthesize(), 50 snapshots are kept

## S24: The newest snapshots are kept
- With maxSnapshots 3, five calls of synthesize(): snapshots() is the last three, oldest first

## S25: Events in order
- synthesize() with left and right emits `isomorphism:found` once, `gap:identified` once, `abstraction:generated` three times, then `synthesis:complete` with the snapshot; a listener that asks status() during any of them sees 3 abstractions and 1 snapshot

## S26: Unsubscribe
- After the unsubscribe of a `gap:identified` listener is called, identifyGaps() does not call it; calling the unsubscribe twice removes no other subscription

## S27: Destroy
- After destroy(): status() is all zeros, snapshots() is [], and no earlier listener is called again; addDomain and synthesize() work as on a new synthesizer
