---
type: operator
symbol: unfold
arity: 2
layer: 2
---

# unfold — Brewing Algebra Operator

## Signature
```
unfold(beer: recipe, timeline: [checkpoint: date | condition]) → temporal_product_sequence
```

## What It Does

Designs a beer as a sequence of distinct states across time. The product is not a fixed point — it is a trajectory. The beer at month 3, month 12, and month 36 are different products from the same original batch, each with its own intended character. The brewer designs not just what the beer is at release, but what it becomes across its entire life.

`unfold` elevates time from a variable to a structural element of the product. The consumer relationship is multi-encounter: they may purchase the beer at release and again at one-year and three-year intervals, tasting a different product each time from bottles of the same batch.

**Key question before applying:** Does this beer actually change in a way worth designing for? Not all beers benefit from aging. Low-ABV, hop-forward beers decline with time; `unfold` is counterproductive for them. The productive targets are beers with biological or chemical mechanisms that develop complexity over the designed timeline.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `beer` | The recipe — must have a mechanism that drives change over time |
| `timeline` | The sequence of checkpoints at which distinct character states are expected |
| `mechanism` | The biological or chemical process driving the evolution |
| `release_strategy` | When the beer is available: at packaging, at first checkpoint, or staggered across checkpoints |

---

## Mechanisms of Temporal Unfolding

### Biological mechanisms

**Bottle conditioning (CO₂ and flavor development)**
Active yeast continues consuming residual sugars post-packaging. CO₂ development, ester formation, and flavor integration continue for weeks to months. The beer is different at bottling, at 3 months, and at 1 year.

**Brett secondary fermentation**
Brettanomyces continues working on dextrins that Saccharomyces cannot ferment. At 6 months: early brett character (fruity). At 18 months: leather/barnyard. At 36 months: dry, complex, integrated. The trajectory is designed by the initial Brett inoculation level and substrate.

**Spontaneous fermentation progression**
Lambic unfolds in defined phases: Enterobacteriaceae (months 1–3) → Saccharomyces (months 3–6) → LAB (months 6–12) → Brett (months 12–36+). Each phase produces a different beer. The 36-month beer is not the same product as the 6-month beer; they share a batch origin but have different characters.

### Chemical mechanisms

**Oxidative aging (intentional)**
At high ABV and low O₂ ingress rates, controlled oxidation produces sherry-like, raisiny, leather character. Imperial stout and barleywine develop these characters over 2–5 years. Above 10% ABV, the alcohol acts as a preservative while slow oxidation continues to develop complexity.

**Maillard-derived compound evolution**
Melanoidins from the mash and boil continue to react with acids and alcohols during aging. Color deepens; sweetness mellows; caramel character integrates. This is chemical, not biological.

**Hop alpha acid isomerization decay**
Bitterness decays over time as iso-alpha acids polymerize and precipitate. In hop-forward beers, bitterness decreases and malt character becomes more prominent. For barleywine, this is a designed part of the unfold — the early bitterness is a preservation mechanism; the mature beer is malt-driven.

---

## Documented Unfolds

### Gueuze vintage program
`unfold(lambic, [1_year, 2_year, 3_year])`:
- Year 1: young lambic — tart, sharp, partially developed, carbonation substrate
- Year 2: developing — brett character emerging, acid integration
- Year 3: mature — complex, dry, oak-integrated, complete
- Gueuze is `blend([year_1, year_2, year_3])` applied to the unfolded timeline; the blend is the product of the unfold

### Imperial stout vertical
`unfold(imperial_stout, [release, 1_year, 3_year, 5_year])`:
- Release: roast-forward, bright bitterness, full sweetness
- 1 year: roast softening, sweetness integrating, alcohol warming
- 3 year: dark fruit emerging, leather, chocolate-coffee integration
- 5 year: sherry-like, oxidative complexity, full integration

### Barleywine release strategy
`unfold(barleywine, [release, 2_year, 5_year])` with staggered reserve:
- Hold 30% of production at packaging; release 70% at year 0
- At year 2: release 20% of reserves alongside fresh vintage
- At year 5: release remaining 10% as "library" batch alongside new vintage

### Belgian strong ale (Duvel-class)
`unfold(strong_ale, [6_weeks, 6_months, 2_years])`:
- 6 weeks: fresh, yeast-driven, bright esters, full carbonation
- 6 months: ester integration, carbonation softening, complexity emerging
- 2 years: fully integrated, complex, still alive — the Belgian strong tradition considers 2-year bottles to be a distinct product

---

## Release Strategy Options

```
immediate_release: all stock sold at packaging; consumer manages their own timeline
staggered_release: hold portion of production; release at designed checkpoints alongside new vintages
reserve_program: subscription or club; members receive bottles at each checkpoint from same batch
vertical_set: sell a set of three bottles (same batch, same label, same beer) intended to be opened at designed intervals
```

---

## Limits

**Unfold requires storage infrastructure:** Designing a 5-year aging trajectory requires that someone — brewery or consumer — stores the beer appropriately for 5 years (cellar temperature, dark, stable). If the consumer cannot or does not store correctly, the unfold is not experienced as designed.

**The trajectory is a hypothesis, not a guarantee:** Not all batches age identically. A batch with a slightly higher oxygen pickup at packaging will develop differently from a batch that is more tightly sealed. Document expected range, not a single predicted trajectory.

**Consumer communication gap:** The value of `unfold` is experienced only by consumers who understand and engage with the aging program. Marketing must communicate the design intent; without it, aged bottles may simply be consumed prematurely.

---

## Composes With

- `blend` — the unfold produces timestamped versions that can be blended (gueuze model); the unfold generates the blend's raw materials
- `curate` — a curated vertical flight is an `unfold` experienced in compressed time
- `document` — `unfold` requires high-resolution documentation at each checkpoint; without records, the trajectory cannot be understood or designed
- `narrate` — the aging program's story is a `narrate` application on top of the `unfold` design
