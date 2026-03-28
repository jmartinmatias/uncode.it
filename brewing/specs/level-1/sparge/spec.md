---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: reduce
---

# Sparge — L1 Brewing Primitive

## Primitive
Rinse mashed grain with hot water to extract remaining sugars from the grain bed; maximizes efficiency by recovering the full value of the malt.

## Role
After first runnings are collected, significant sugar remains dissolved in the water retained by the grain. Sparging recovers this sugar by rinsing the grain bed with hot water (typically 75–78°C). The hot temperature inhibits enzyme activity and reduces wort viscosity without extracting excessive tannins. There are three sparge approaches: fly sparging (continuous slow addition of water as wort drains, maintaining grain bed level), batch sparging (drain completely, add fresh water, stir, drain again), and no-sparge (use a single large mash volume, sacrificing efficiency for simplicity and richer malt character). The choice affects efficiency, flavor, and complexity.

## Properties
- **Temperature** — 75–78°C; hot enough to rinse efficiently; below tannin extraction threshold
- **Fly sparge** — continuous water addition while draining; maintains grain bed float; highest efficiency
- **Batch sparge** — drain, add water, stir, drain; simpler; slightly lower efficiency
- **No-sparge** — one large mash volume; no separate sparge; lower efficiency, fuller body
- **Sparge volume** — calculated from target pre-boil volume minus first runnings volume

## Behavior
```
Given: mash after first runnings collection; residual sugar in grain bed
Apply: hot water addition (fly or batch) to rinse grain
Yield: additional wort collected; total pre-boil volume achieved;
       efficiency improved by recovering value left in grain after first runnings
```

## Interactions
- **lauter** — sparge is the continuation of lautering; uses the same grain bed
- **water** — sparge water chemistry matters; high bicarbonate sparge water raises wort pH and extracts tannins
- **temperature** — sparge temperature determines viscosity, enzyme inhibition, and tannin extraction risk
- **no-sparge** — the technique that deliberately omits this operation

## Failure Modes
- **Over-sparging** — too much water; gravity falls below target; tannin extraction threshold exceeded; astringent finish
- **Cold sparge water** — wort viscosity too high; poor extraction; slow runoff
- **Boiling sparge water** — excessive tannin extraction; harsh, astringent wort
- **Channeling during fly sparge** — uneven water distribution; some grain zones not rinsed; efficiency loss

## Composes Into
- **wort** — sparging completes wort collection
- **recipe** — target efficiency from sparge is a recipe input
- **no-sparge** — technique that replaces sparge with a larger mash volume

## uncode.it Analog
**reduce** — Sparge is the `reduce` primitive: it extracts the remaining value from a substrate by passing a solvent through it. Like `reduce` which accumulates value from a sequence by applying a combining function, sparging accumulates sugar from the grain bed by passing hot water through it — adding the residual value to the already-collected wort.
