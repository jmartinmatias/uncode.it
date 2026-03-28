---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: memoize
---

# Batch — L2 Mixology Primitive

## Primitive
Pre-mixed cocktails scaled for volume service; all dilution-stable elements combined ahead of service.

## Role
Batching is the memoization of cocktail preparation. The slow part of making a cocktail is measuring and combining individual ingredients. If you can do that computation once and cache the result, you can serve dozens of identical cocktails at the speed of a pour. Batching is the technique that enables high-volume service without sacrificing quality. Done correctly, a batched cocktail is indistinguishable from an individually prepared one.

## Properties
- **Pre-dilution** — batched cocktails must include the water that would normally come from ice dilution; typically 25–30% added water by weight
- **Dilution-stable components only** — spirits, syrups, and stable modifiers; fresh citrus juice is added to order (or with limited shelf life)
- **Scale** — typically 10x to 100x single recipe; requires recalculating ratios by weight
- **Shelf life** — spirit-based batches without citrus: weeks in refrigerator; with citrus: 24–48 hours
- **Service speed** — pour to glass over ice; ready in seconds; the enabling technology of high-volume cocktail programs

## Behavior
```
Given: a single-serve cocktail recipe scaled by 10x or more
Apply: combine all stable ingredients with pre-calculated dilution water; bottle; refrigerate
Yield: pre-mixed cocktail concentrate that produces a correctly balanced, properly diluted
       cocktail on every pour without individual assembly; consistent, fast, scalable
```

## Interactions
- **ratio** — batching requires precise ratio maintenance at scale; weight-based measuring recommended
- **water** — pre-dilution water added to compensate for missing in-service ice dilution
- **ice** — batched cocktails still served over ice for temperature and presentation
- **spec-system** — batch recipes are documented specs at a different scale

## Failure Modes
- **No pre-dilution** — batched cocktail poured over ice produces a drink that never reaches correct dilution
- **Fresh citrus in long-term batch** — oxidizes within hours; batch with separate fresh juice service
- **Wrong scale calculation** — unit errors in scaling; taste-testing the batch before service is mandatory
- **Storage contamination** — off-flavors from improper storage; seal, label, and date all batches

## Composes Into
- **batch-program** — bar system for managing batch preparation at scale
- **punch** — punch is the original batch cocktail
- **carbonation-in-bottle** — batching with controlled forced carbonation for pre-bottled sparkling cocktails

## uncode.it Analog
**memoize** — Batch is the memoize primitive: it caches the result of an expensive computation (individually measuring and combining cocktail ingredients) so that subsequent calls return the cached result instantly. The first batch is the computation; every subsequent pour is the cache hit. Just as memoize makes repeated function calls nearly free after the first invocation, batching makes repeated cocktail service nearly instantaneous after the first preparation.
