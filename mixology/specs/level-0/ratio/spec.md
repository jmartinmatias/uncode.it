---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: constant
---

# Ratio — L0 Mixology Primitive

## Primitive
The proportion between spirit, sweet, sour, and modifier; the invariant structure beneath every recipe.

## Role
Ratio is the architecture of the cocktail. Recipes list ingredients; ratios define the relationship between them. The daiquiri is not "2 oz rum, ¾ oz lime, ¾ oz simple" — it is "2:¾:¾ spirit:acid:sweet." That ratio is invariant; the specific ingredients are variables. Understanding ratio means understanding that every classic cocktail family has a structural DNA that persists across all its variants. You can riff endlessly as long as the ratio is maintained.

## Properties
- **Spirit:modifier proportion** — the strong-to-weak ratio; determines perceived ABV and body
- **Sweet:sour balance** — the central balance point; classic sour ratio is ¾:¾ (1:1) sweet:sour
- **Volume relationships** — absolute volumes matter for dilution; ratios define flavor relationships
- **Invariance under scaling** — a 2:¾:¾ ratio produces the same character at any scale
- **Diagnostic power** — most cocktail balance problems are ratio problems, not ingredient problems

## Behavior
```
Given: a cocktail concept with defined spirit, acid, and sweetener categories
Apply: a ratio specification (e.g., 2:¾:¾ for sour; 1:1 for negroni; 2:1 for old-fashioned modifier)
Yield: cocktail with predictable balance where flavor relationships are defined by proportion;
       the same ratio with different ingredients produces related but distinct cocktails
```

## Interactions
- **spirit** — ratio establishes how much spirit relative to modifiers; determines spirit-forwardness
- **sugar** — sweetness ratio relative to acid; the balance fulcrum of most cocktails
- **acid** — acid ratio relative to sweet; changes above/below ¾:¾ shift toward tart or rich
- **dilution** — ratio must account for dilution from ice; batched cocktails require pre-dilution adjustment

## Failure Modes
- **Recipe without ratio understanding** — following measurements without understanding ratios; unable to adapt, scale, or troubleshoot
- **Wrong ratio for the spirit** — using sour ratios designed for neutral spirits with heavily flavored spirits; the spirit is lost or overwhelmed
- **Ignoring modifier sweetness in ratio** — a sweet liqueur adds sweet volume that must be factored into the ratio
- **Scaling without adjusting dilution** — scaling a recipe up without accounting for how ice-to-volume ratio changes

## Composes Into
- **sour** — the 2:¾:¾ ratio as the defining structure
- **old-fashioned-base** — the 2:¼:2 dashes ratio of spirit:sugar:bitters
- **balance-theory** — ratio as the structural mechanism of flavor balance
- **spec-system** — documented ratios as the operational specification of every cocktail

## uncode.it Analog
**constant** — Ratio is the constant that defines a cocktail's identity. Change the ingredients and you have a variation; change the ratio and you have a different cocktail. Just as a mathematical constant defines a relationship that persists regardless of what other values change around it, a cocktail ratio defines the flavor architecture that persists regardless of which specific spirit, acid, or sweetener is used. The ratio is the invariant; the ingredients are the variables.
