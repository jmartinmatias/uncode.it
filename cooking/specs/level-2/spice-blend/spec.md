---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: curry
---

# Spice-Blend — L2 Cooking Primitive

## Primitive
A pre-combined seasoning profile; compressed flavor identity encoded in a fixed combination of spices, herbs, and aromatics.

## Role
A spice blend is a portable cuisine identity. Ras el hanout encodes Moroccan flavor logic. Garam masala encodes North Indian flavor logic. Za'atar encodes Levantine flavor logic. Five-spice encodes Chinese flavor logic. The blend is a partially applied flavor function: add it to any protein or vegetable and the dish is oriented toward its cuisine identity, regardless of what else you do.

## Properties
- **Compression** — multiple individual spices pre-combined into a single flavor profile
- **Cuisine encoding** — each blend encodes the flavor preferences of a culinary tradition
- **Partial application** — the blend pre-applies a flavor dimension; the cook applies remaining dimensions (salt, acid, fat)
- **Balance within the blend** — skilled blenders ensure each component contributes without dominating
- **Freshness degradation** — pre-blended spices degrade faster than whole spices; blend fresh when possible

## Behavior
```
Given: a set of individual spices in specified proportions
Apply: combine (and optionally toast and grind) into a unified blend
Yield: a compound seasoning that applies a consistent flavor profile when used;
       the whole expresses a character not present in any individual component
```

## Interactions
- **fat** — spice compounds bloom in fat; heating a blend in oil activates fat-soluble aromatics
- **heat** — toasting activates volatile aromatics; burning destroys them
- **ingredient** — applied to protein, grain, or vegetable to orient the dish toward a flavor tradition
- **cuisine identity** — each blend is a portable token of its cuisine's flavor logic
- **season** — spice blend works alongside salt and acid; it is not a substitute for them

## Failure Modes
- **Stale blend** — pre-blended spices oxidize; flavor becomes flat and dusty rather than vibrant
- **Overuse** — dominant flavor; spice blend overwhelms the ingredient's own character
- **No fresh aromatics to complement** — dried blends need fresh elements (herbs, citrus) to balance
- **Incorrect bloom** — adding directly to cold wet ingredients without blooming in fat; muted flavor

## Composes Into
- **curry** — spice blend + fat bloom + liquid + protein
- **dry rub** — spice blend applied to protein surface before cooking
- **marinades** — spice blend dissolved in oil and acid for penetrating flavoring
- **cuisine identity** — the blend is the portable expression of a cuisine's flavor identity

## uncode.it Analog
**curry** — Spice blend is the curry primitive: it partially applies a flavor function, fixing the cuisine-specific seasoning dimension while leaving the specific ingredient, technique, and quantity free. Like curry that fixes some arguments of a multi-argument function, a spice blend fixes the flavor identity while the cook applies the remaining variables.
