---
type: operator
symbol: iterate
arity: 3
layer: 2
---

# iterate — Brewing Algebra Operator

## Signature
```
iterate(recipe: spec, generation: integer, change: delta) → evolved_recipe_lineage
```

## What It Does

Evolves a recipe through deliberate generational changes, each informed by the result of the previous generation. The recipe has a history. Each generation produces a new recipe that is derived from but distinct from its predecessor. The lineage of changes, and the reasoning behind each, is as much a part of the product as the current recipe.

`iterate` is the operator for long-term recipe development. It formalizes what every long-running brewery does implicitly — the house pale ale of 2026 is not the same recipe as the house pale ale of 2006 — and makes the iteration history a product feature rather than an organizational accident.

**Key question before applying:** Does the recipe have a target it is converging toward, or is it exploring? Convergent iteration has a defined endpoint (the recipe reaches its ideal state and stops changing). Exploratory iteration has no endpoint — the recipe continues to evolve as ingredients, preferences, and technique change. The iteration strategy depends on which mode is appropriate.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `recipe` | The current generation recipe |
| `generation` | The generation number (G1, G2, G3...) |
| `change` | The specific delta applied to produce the next generation |
| `rationale` | Why this change was made (what the previous generation revealed) |

---

## Iteration Modes

### Convergent iteration
Moving toward a defined target. Each generation closes a gap.

```
G1: Recipe hypothesis → assess → [too bitter at 45 IBU; dry hop rate too low]
G2: Reduce bittering to 38 IBU; increase dry hop to 20 g/L → assess → [better balance; malt still receding]
G3: Add 5% Munich malt; hold other changes → assess → [malt presence improved; achieved target]
G3 = final recipe (convergence)
```

### Exploratory iteration
No fixed target; the recipe evolves continuously in response to new knowledge, new ingredients, and new preferences.

```
G1: Original recipe → [Cascade hops; 2012]
G2: Substitute Mosaic for Cascade → [2015, Mosaic becomes available]
G3: Add biotransformation dry-hop temp hold → [2018, technique emerges]
G4: Reduce bitterness to 25 IBU; increase dry-hop to 18 g/L → [2021, consumer preference shift]
G5: Add oats at 10% for body enhancement → [2023]
...
```

The recipe continues evolving; no generation is final; the lineage is the history of the brewery's knowledge and taste.

### Seasonal iteration
The recipe changes on a fixed schedule (annual, quarterly) incorporating the new harvest's ingredients. Each generation is tied to an agricultural cycle.

```
G2024: Citra from Yakima Valley, 2024 harvest → [pronounced tropical, high alpha]
G2025: Same recipe, 2025 Citra crop → [different alpha, some climate effect] → adjust rate
G2026: 2026 crop; ongoing adjustment
```

The recipe is stable in structure; the iteration reflects ingredient variation across harvests.

---

## Documented Iterations

### Sierra Nevada Pale Ale (1980–present)
The canonical long-running American craft recipe. Has evolved in hop varieties (as Cascade became more available and consistent), yeast management (as equipment improved), and malt sourcing (as supply chains developed). The 2026 version is demonstrably different from the 1980 version, but continuous iteration means no single generation is a break from the previous. The lineage is unbroken.

### Weihenstephan 1516 (ongoing)
Annual minor adjustments to malt sourcing, water chemistry, and fermentation parameters to maintain a consistent target profile against changing input variables. The recipe holds still; the parameters iterate to compensate for external change.

### Rodenbach blend evolution (annual)
Foeder inventory changes each year; the master blender iterates the blend ratios to produce a consistent house character from a changing set of inputs. The recipe is a target; the blend ratios iterate to hit it.

---

## Iteration Log Format

Each generation should be documented with:

```
---
recipe: [recipe name]
generation: G[n]
date: [YYYY-MM-DD]
base: G[n-1] spec (or initial if G1)
change: [specific delta applied]
rationale: [what G[n-1] revealed that motivated this change]
assessment: [what G[n] produced; did the change have the expected effect?]
next: [what G[n+1] should address]
---
```

The iteration log is the most valuable form of brewery knowledge — it documents not just what the recipe is, but why it is that and what was tried before.

---

## Limits

**Drift without rationale:** Iteration without documented rationale produces drift — the recipe changes but no one understands why or in what direction. After several undocumented generations, the recipe's history is lost even if the recipe itself is retained. Rationale is not optional.

**Generation length:** Iteration requires enough time between generations to assess the previous generation properly. Iterating after one batch produces imprecise assessment data; iterating after three or more batches produces more reliable signal. The generation length should be sufficient for the assessment to be meaningful.

**Reversibility:** A change that produces a worse result in G[n] should be reverted in G[n+1], not worked around. Working around a bad change compounds the problem. The iteration must be willing to go backward.

---

## Composes With

- `fix` — within an iteration, `fix` one variable to understand what it contributes before changing it in the next generation
- `document` — `iterate` requires `document` at each generation; the log is the iteration record
- `benchmark` — assess each generation against a benchmark (the target profile, the competition, the previous generation's best version) to make the change rationale data-driven
- `branch` — a recipe under iteration can be branched at any generation to explore two evolutionary paths simultaneously
