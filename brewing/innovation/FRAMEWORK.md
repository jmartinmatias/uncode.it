# Brewing Algebra — Innovation Framework

## What This Is

The spec library describes what exists. The Brewing Algebra describes the operations that generate what could exist.

The specs at L0–L9 form a **state space** — a structured map of every primitive, technique, pattern, family, and philosophy in the brewing domain. The innovation operators are **transformations** that move through that space, producing recipe hypotheses, new techniques, and novel styles from existing primitives.

Every documented brewing innovation in history is the result of one or more operators applied to prior state. The algebra makes that implicit process explicit and systematic.

---

## The Four Layers

Brewing innovation happens across four distinct dimensions. Each layer has its own operator set. Operators compose within and across layers.

| Layer | Dimension | What it transforms |
|---|---|---|
| **1 — Product** | What is in the beer and how it is made | Recipe, ingredients, process, constraints |
| **2 — Encounter** | How the beer reaches the drinker and over what time | Format, experience, lifecycle, product family |
| **3 — Institution** | Who makes it, in what relationship, with what transparency | Brewery identity, community, rights, certification |
| **4 — Meta** | The knowledge infrastructure that makes better operators possible | Measurement, modeling, optimization, documentation |

---

## Layer 1 — Product Operators

| Operator | Signature | What it does |
|---|---|---|
| `substitute` | `sub(target, replacement)` | Replace one element with another at the same structural position |
| `transpose` | `trans(technique, source → target)` | Lift a technique from its native domain into a new one |
| `invert` | `inv(assumption)` | Negate a constraint the field treats as axiomatic |
| `cross` | `cross(domain_A, domain_B)` | Run two traditions simultaneously in the same vessel |
| `scale` | `scale(process, dimension, factor)` | Compress or extend a process along time, temperature, gravity, or quantity |
| `fix` | `fix(variable)` | Hold one variable constant; explore signal in all others |
| `free` | `free(constraint)` | Remove a constraint; expand the available solution space |
| `stack` | `stack(technique, n)` | Apply a technique at multiple stages or in successive layers |
| `blend` | `blend(batch_A, batch_B, ratio)` | Combine two finished beers post-fermentation |
| `partition` | `partition(batch, branch_point)` | Split one batch into streams at a process branch point |
| `restrict` | `restrict(variable, rule)` | Deliberately impose a self-chosen constraint |
| `reclaim` | `reclaim(extinct_style)` | Resurrect an extinct style, ingredient, or technique from historical evidence |
| `sequence` | `sequence(additions, order)` | Use the order of additions as the primary design variable |
| `add` | `add(element, stage)` | Add a new element without removing anything; augmentation |

---

## Layer 2 — Encounter Operators

| Operator | Signature | What it does |
|---|---|---|
| `stage` | `stage(beer, format)` | Hold the recipe fixed; vary the presentation format |
| `pair` | `pair(beer, dish)` | Design the beer with a specific food context as the primary brief |
| `curate` | `curate(beer_set, sequence)` | Design a tasting flight as a unit with a designed arc |
| `unfold` | `unfold(beer, timeline)` | Design the product as a sequence of states across time |
| `iterate` | `iterate(recipe, generation, change)` | Evolve a recipe through deliberate generational changes |
| `branch` | `branch(base, variable)` | Generate a family from one shared base; one variable changes per member |
| `occasion` | `occasion(beer, context)` | Design a beer with a specific occasion as the primary brief |
| `limit` | `limit(release, constraint)` | Design the availability of a beer as a product variable |
| `narrate` | `narrate(beer, story)` | Assign a story or provenance as an explicit product component |

---

## Layer 3 — Institution Operators

| Operator | Signature | What it does |
|---|---|---|
| `collab` | `collab(brewery_A, brewery_B)` | Two institutions produce one beer; identity crossing |
| `open` | `open(recipe)` | Publish the full recipe as a public artifact |
| `seed` | `seed(homebrew, commercial)` | Formalize the pipeline from small-scale hypothesis to commercial production |
| `license` | `license(recipe, licensee)` | Allow another institution to produce a recipe under defined terms |
| `community` | `community(decision, participants)` | Involve an external community in a design decision |
| `certify` | `certify(brewery, standard)` | Pursue external certification as an institutional and product signal |

---

## Layer 4 — Meta Operators

| Operator | Signature | What it does |
|---|---|---|
| `sense` | `sense(variable, resolution)` | Instrument a process variable at higher resolution |
| `optimize` | `optimize(target, parameters, method)` | Apply systematic methods to find optimal parameter settings |
| `model` | `model(process, data)` | Build a predictive representation of a brewing process |
| `benchmark` | `benchmark(beer, reference)` | Compare systematically against a reference to identify gaps |
| `document` | `document(batch, resolution)` | Record a brewing event at a defined level of detail |

---

## How to Use It

### 1. Pick a base

Start with any spec in the library at L3–L5. The base is your starting point in the state space.

```
base: ale (L5) + IPA fermentation profile (L4) + dry-hopping (L3)
```

### 2. Pick a layer

Decide which dimension you are innovating in. Product (what's in the beer)? Encounter (how it reaches the drinker)? Institution (who makes it and how)? Meta (what you know and can predict)?

Most recipe innovation starts at Layer 1. Experience and differentiation questions often require Layers 2–3. Systematic improvement requires Layer 4.

### 3. Apply an operator

Apply one operator from the relevant layer.

```
transpose(malolactic_fermentation, wine → IPA)
→ hypothesis: MLF treatment of IPA wort; lactic acid character replacing sulfate-accentuated bitterness
```

### 4. Validate against the Interactions graph

Check the Interactions sections of the relevant specs. Does the proposed combination have known conflicts?

```
MLF bacteria (Oenococcus oeni) are hop-sensitive above 15 IBU — conflict ✗
→ revised hypothesis: apply MLF to wort pre-boil, before hop addition
```

### 5. Brew and document

Brew the hypothesis. Document as a derivation record (see below). If the delta is significant, repeatable, and desirable: the result is a candidate for a new spec.

---

## Composition Syntax

Operators compose within and across layers. The output of one operator is a valid input to another.

**Inline notation:**
```
invert(clarity) ∘ scale(dry_hop, 15×) → NEIPA                                 [L1 × L1]
cross(beer, wine) ∘ transpose(barrel_aging, wine → beer) → wine-barrel grape ale  [L1 × L1]
branch(base_IPA, hop_variety) ∘ curate(flight) → hop education series         [L1 → L2]
open(recipe) ∘ community(recipe, homebrewers) → co-created recipe              [L3 × L3]
sense(fermentation, continuous) ∘ model(fermentation_curve) ∘ optimize(attenuation) → precision fermentation  [L4 × L4 × L4]
```

**Order matters:** operators are applied left to right; the result of each becomes the input to the next.

**Cross-layer composition:** Layer 1 operators produce a beer; Layer 2 operators design the encounter with that beer; Layer 3 operators define the institutional context; Layer 4 operators build the knowledge infrastructure that makes all other operators more precise.

---

## The Derivation Log

Every hypothesis brewed gets a derivation record. This is the institutional memory of the innovation program.

```
---
id: [unique id, e.g. trans-001]
date: [brew date]
layer: [1 | 2 | 3 | 4]
base: [base spec slug(s)]
operator: [operator(s) applied, in order]
hypothesis: [one-sentence description of what was attempted]
parameters: [key variable values]
result:
  sensory: [tasting notes]
  measured: [gravity, pH, DO, carbonation, SRM, panel score if applicable]
delta: [what changed from base, specifically]
assessment: [dead end / variant / significant / candidate for new spec]
next: [what to try next if continuing this thread]
---
```

The derivation log is a directed graph: each record references the base spec(s) and can reference prior derivation records as bases for further operators.

---

## The Compatibility Matrix

| | sub | trans | inv | cross | scale | fix | free | stack | blend | partition | restrict | reclaim | sequence | add |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L0 atoms | high | low | low | n/a | high | high | low | low | n/a | n/a | low | low | low | high |
| L1 operations | high | high | med | med | high | high | med | med | n/a | n/a | med | low | high | high |
| L2 structures | high | med | low | med | med | high | med | low | n/a | n/a | med | low | med | high |
| L3 techniques | high | high | med | high | high | med | high | high | n/a | high | high | med | high | high |
| L4 patterns | med | high | high | high | med | med | high | med | n/a | high | high | med | high | med |
| L5 families | med | high | high | high | med | low | high | low | high | high | high | high | low | med |
| L7 traditions | low | high | high | high | low | med | high | low | high | low | high | high | low | low |

**High** = reliably produces a viable hypothesis worth testing
**Medium** = viable with constraints; requires careful Interactions validation
**Low** = rarely productive; the structural level resists this operator

---

## The Novelty Map

Uncharted territory in the state space is where the most original innovations live. For each operator × spec combination, track:

- **Explored** — the operator has been applied; results documented in the derivation log
- **Partial** — applied in adjacent contexts but not this specific combination
- **Open** — not applied; hypothesis generation is virgin territory

The derivation log populates the novelty map over time. Where the map is empty is where to look next.

---

## Operator Files

### Layer 1 — Product
- [`operators/substitute.md`](operators/substitute.md) — element replacement
- [`operators/transpose.md`](operators/transpose.md) — domain lifting
- [`operators/invert.md`](operators/invert.md) — assumption negation
- [`operators/cross.md`](operators/cross.md) — tradition intersection
- [`operators/scale.md`](operators/scale.md) — dimensional compression/extension
- [`operators/fix.md`](operators/fix.md) — variable isolation
- [`operators/free.md`](operators/free.md) — constraint removal
- [`operators/stack.md`](operators/stack.md) — technique layering
- [`operators/blend.md`](operators/blend.md) — post-fermentation combination
- [`operators/partition.md`](operators/partition.md) — split-stream design
- [`operators/restrict.md`](operators/restrict.md) — deliberate constraint imposition
- [`operators/reclaim.md`](operators/reclaim.md) — historical style resurrection
- [`operators/sequence.md`](operators/sequence.md) — addition order as design variable
- [`operators/add.md`](operators/add.md) — augmentation without substitution

### Layer 2 — Encounter
- [`operators/encounter/stage.md`](operators/encounter/stage.md) — presentation format design
- [`operators/encounter/pair.md`](operators/encounter/pair.md) — food pairing as design constraint
- [`operators/encounter/curate.md`](operators/encounter/curate.md) — flight sequence design
- [`operators/encounter/unfold.md`](operators/encounter/unfold.md) — lifecycle and vintage design
- [`operators/encounter/iterate.md`](operators/encounter/iterate.md) — generational recipe evolution
- [`operators/encounter/branch.md`](operators/encounter/branch.md) — product family from shared base
- [`operators/encounter/occasion.md`](operators/encounter/occasion.md) — occasion as design brief
- [`operators/encounter/limit.md`](operators/encounter/limit.md) — availability as product variable
- [`operators/encounter/narrate.md`](operators/encounter/narrate.md) — story as product component

### Layer 3 — Institution
- [`operators/institution/collab.md`](operators/institution/collab.md) — institutional collaboration
- [`operators/institution/open.md`](operators/institution/open.md) — recipe transparency
- [`operators/institution/seed.md`](operators/institution/seed.md) — homebrew-to-commercial pipeline
- [`operators/institution/license.md`](operators/institution/license.md) — recipe licensing
- [`operators/institution/community.md`](operators/institution/community.md) — community co-creation
- [`operators/institution/certify.md`](operators/institution/certify.md) — external certification

### Layer 4 — Meta
- [`operators/meta/sense.md`](operators/meta/sense.md) — process instrumentation
- [`operators/meta/optimize.md`](operators/meta/optimize.md) — statistical optimization
- [`operators/meta/model.md`](operators/meta/model.md) — predictive process modeling
- [`operators/meta/benchmark.md`](operators/meta/benchmark.md) — systematic comparative evaluation
- [`operators/meta/document.md`](operators/meta/document.md) — derivation record keeping
