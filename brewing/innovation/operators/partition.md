---
type: operator
symbol: partition
arity: 2
layer: 1
---

# partition — Brewing Algebra Operator

## Signature
```
partition(batch: in_process_beer, branch_point: process_stage) → [stream_A, stream_B, ...]
```

## What It Does

Splits one batch into two or more independent streams at a defined process branch point, then applies different treatments to each stream. The streams may be recombined (producing one product from differentiated inputs) or released separately (producing a family of products from one brew day).

`partition` is the split operator — the inverse of `blend`. Where `blend` combines finished products, `partition` diverges a shared base before completion, allowing each stream to finish differently. The shared base guarantees a common foundation; the divergent treatments produce differentiation from that foundation.

**Key question before applying:** Where in the process does the branch occur, and what treatments are meaningfully different across the streams? The later the branch point, the more similar the streams will be. The earlier the branch, the more independent the streams become — and the more that shared base character is diluted by divergent treatment.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `batch` | The in-process beer being split |
| `branch_point` | The process stage at which the split occurs (post-boil, post-primary, post-conditioning) |
| `streams` | Number of streams and their respective treatment paths |
| `recombine` | Whether streams are blended back (producing one product) or released separately |

---

## Documented Partitions

### Parti-gyle — wort partition by gravity
`partition(mash_runnings, branch_point: lauter)`:
- Stream A: first runnings (high gravity, ~1.080–1.100) → strong ale / barleywine
- Stream B: second runnings (low gravity, ~1.030–1.040) → small beer / table beer
- Third runnings (very low gravity) → historically used for household or animal consumption

One mash day produces two or three distinct products at radically different gravities. The strong and small beers share malt origin but diverge in fermentation character, ABV, and intended use. Historical standard practice; now specialty technique.

### Post-boil partition — yeast variant series
`partition(wort, branch_point: post-boil_chilling)`:
- Stream A: same wort → pitched with Saccharomyces cerevisiae (clean American ale)
- Stream B: same wort → pitched with kveik (tropical ester, 48-hour primary)
- Stream C: same wort → pitched with Brettanomyces bruxellensis (wild, slow)

One brew day, three fermentation experiments. The wort is identical; the divergence is entirely fermentation-origin. Produces directly comparable yeast character data on a shared substrate.

### Post-primary partition — dry-hop variant series
`partition(green_beer, branch_point: post-primary_fermentation)`:
- Stream A: dry-hopped with Citra at 15 g/L (tropical)
- Stream B: dry-hopped with Mosaic at 15 g/L (berry/earth)
- Stream C: no dry hop (control)

One fermentation, three dry-hop outcomes. Directly comparable because the base beer is identical. Produces clean data on hop variety character independent of fermentation variables.

### Post-conditioning partition — packaging format variant
`partition(conditioned_beer, branch_point: packaging)`:
- Stream A: force carbonated, canned (highest DO risk, immediate consumption)
- Stream B: bottle conditioned with priming sugar (live yeast, evolving)
- Stream C: gravity-dispensed cask (lowest carbonation, cellar temperature)

Same beer, three service formats. The format is the variable; the beer is the control.

### Wood-aging partition
`partition(base_beer, branch_point: post-primary)`:
- Stream A: bourbon barrel (vanilla, coconut, caramel)
- Stream B: red wine barrel (tannin, fruit, acid)
- Stream C: neutral stainless (control, unaged)

One base beer reveals the contribution of each vessel type.

---

## Partition vs. Blend

```
partition: one batch → diverge → [stream_A, stream_B] (produced in one brew day; divergence is prospective)
blend: [batch_A, batch_B] → combine → one product (produced in separate brew days; combination is retrospective)

partition ∘ blend: partition into streams, treat differently, then blend back → the complete split-merge cycle
```

A `partition ∘ blend` cycle is more powerful than either operator alone: it produces a beer that could not have been brewed directly (e.g., one fermented with two different yeast strains in sequence, then merged).

---

## Limits

**Volume floor per stream:** Each stream must be large enough to work with practically. Splitting a 20L homebrew batch into five streams produces 4L each — viable for fermentation but constraining for packaging and tasting. The minimum useful stream volume depends on the purpose: experimental (2L viable), commercial release (minimum viable package run).

**Confound introduction:** If the split occurs at post-boil and streams are moved to different vessels, the vessel itself (surface area, oxygen pickup, temperature variation) becomes a confound. The split introduces vessel variability that wasn't present in the single-batch design. Control for vessel where possible.

**Blend ratio constraint on recombination:** If streams are intended to be blended back, the volume ratio at split must match the intended blend ratio at recombination. An 80/20 split that produces one good stream and one failed stream cannot be recombined at a different ratio without losing the design intent.

---

## Composes With

- `blend` — partition into streams, treat differently, blend back; the full split-merge cycle
- `fix` — partition is a `fix` experiment applied across streams simultaneously (one variable changes; everything else is fixed by the shared base)
- `substitute` — partition is the ideal framework for `substitute` experiments (same base, different replacement in each stream)
- `scale` — determine the optimal treatment in a small partition, then scale to full batch
