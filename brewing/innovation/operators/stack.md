---
type: operator
symbol: stack
arity: 2
layer: 1
---

# stack — Brewing Algebra Operator

## Signature
```
stack(technique: process_step, n: integer) → layered_effect_recipe
```

## What It Does

Applies the same technique or addition multiple times within one batch, layering its effects. Stack assumes that repetition is not mere scaling — each application of the technique operates on the output of the previous one, producing a compounded or differentiated effect rather than a linear accumulation.

`stack` differs from `scale(quantity, n)`: scaling increases the amount of one addition; stacking repeats the technique at different points or conditions so that each pass contributes a distinct character. Three dry-hop additions at different temperatures are not three times one dry-hop — they are three different extraction regimes.

**Key question before applying:** Does repetition produce differentiated layers, or does it just add more of the same thing? If the effect is identical at each pass, `scale` is the correct operator. If each pass operates under different conditions and extracts different compounds, `stack` is the correct operator.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `technique` | The process step being repeated |
| `n` | Number of applications |
| `conditions` | How conditions differ across each application (temperature, timing, substrate state) |

---

## Documented Stackings

### Hop additions — multi-stage dry-hop
`stack(dry_hop, 3)` at different temperature windows:
- Pass 1: biotransformation temp (20°C, 24–48 hours) — thiol conversion, aroma precursor activation
- Pass 2: cold conditioning (2–4°C, 3 days) — isomerized alpha acid extraction, resin character
- Pass 3: keg/serving (dry-hop in keg) — fresh volatile aroma, terminal freshness signal

Each pass extracts a different compound family. The three-pass result is more complex than three times one pass at one temperature.

### Mash decoction — triple decoction
`stack(decoction, 3)`:
- First decoction: protein rest extraction, diastatic activity
- Second decoction: saccharification, Maillard early-stage
- Third decoction: conversion completion, Maillard advanced, melanoidin development

Traditional German wheat beer and Munich lager process. Each boil of the thick decoction develops different melanoidin compound families.

### Fermentation organisms — sequential inoculation
`stack(organism, 2)`:
- Primary: Saccharomyces cerevisiae (pitching through terminal gravity)
- Secondary: Brettanomyces (post-primary, slow-working on remaining dextrins)

Wild ale canonical process. Brett stacked on top of Saccharomyces produces a different result than pitching Brett simultaneously (which is `cross`).

### Boil additions — layered bitterness
`stack(hop_addition, 4)` at: 60 min / 30 min / 10 min / flameout:
- 60 min: isomerized alpha acids, bittering extraction only
- 30 min: partial isomerization + some volatile retention
- 10 min: low isomerization, high volatile retention, flavor compounds
- Flameout: minimal isomerization, maximum volatile, oil-derived character

Each addition extracts from different temperature regimes. The stacked bitterness is layered in character, not just in IBU.

### Aging — solera model
`stack(vintage, n)` — each year, a portion of the barrel is drawn off and replaced with fresh beer. The vessel contains stacked vintages in continuous contact. Each year's addition becomes the next year's blending component. The solera is a stack with a rolling window.

---

## Stack vs. Scale

```
scale(dry_hop, 3×) → triple the hop rate at one addition point → more of the same character
stack(dry_hop, 3) → three additions at different conditions → differentiated compound extraction at each pass

scale(decoction, 2×) → not coherent (you cannot do twice as much of one decoction)
stack(decoction, 3) → three separate decoction steps, each operating on transformed substrate
```

Stack is appropriate when each repetition operates on a changed substrate or under changed conditions. Scale is appropriate when the substrate and conditions are identical.

---

## Limits

**Diminishing returns and degradation:** Each additional pass of `stack(dry_hop)` risks extracting chlorophyll, vegetative compounds, and polyphenols that increase astringency and grassy off-notes. Stacking beyond 3–4 passes typically degrades the result. There is a productive range; document it experimentally.

**Sequential dependency:** Each pass in a stack depends on the state left by the previous pass. If the first pass produces an unexpected result (infection, stalled fermentation, pH shift), subsequent passes compound the problem rather than correcting it. `stack` amplifies both success and failure.

**Interaction complexity:** Three dry-hop passes at different temperatures produce a result that is difficult to reverse-engineer. If the final beer has an unwanted character, isolating which pass introduced it requires a full `fix` series. Stack trades control for complexity.

---

## Composes With

- `fix` — run a `fix` series to isolate which pass in a stack produces which character, before committing to the full stack design
- `scale` — after identifying the optimal n for a stack, fix the parameters and scale the quantity at each pass
- `blend` — stack can produce intermediate batches at each pass that are blended rather than consumed sequentially
