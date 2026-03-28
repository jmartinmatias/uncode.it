---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: fallback
---

# Dietary-Adaptation — L6 Cooking Primitive

## Primitive
Systematic substitution for dietary restrictions (vegan, gluten-free, allergy) while maintaining the dish's intended flavor and structure.

## Role
Dietary adaptation is constraint-based cooking. The goal is not a lesser version of the original but a dish that satisfies the restriction while preserving the experience. This requires understanding the restricted ingredient's role and finding a substitution that fulfills that role. Lazy adaptation (just removing the ingredient) produces incomplete dishes; thoughtful adaptation produces equivalent ones.

## Properties
- **Role analysis** — identify what the restricted ingredient does (structural, flavor, binding, texture)
- **Substitution hierarchy** — preferred substitute that most closely matches the role
- **Cascade effects** — substitution may affect other ingredients; full recipe review needed
- **Allergy vs. preference** — allergy adaptations require cross-contamination prevention; preference adaptations don't
- **Flavor system preservation** — the dish should taste like itself adapted, not like a different dish

## Behavior
```
Given: a recipe; a dietary restriction
Apply: identify restricted ingredients; analyze each ingredient's role in the dish;
       find substitutions that fulfill the role; test and adjust
Yield: an adapted recipe that satisfies the restriction;
       preserves the dish's intended flavor profile and structure as closely as possible
```

## Interactions
- **ingredient** — substitution requires deep understanding of each ingredient's properties
- **emulsion** — aquafaba substitutes for egg white in vegan emulsions and foams
- **dough** — gluten-free flour blends behave differently; binding agents (xanthan) required
- **season** — flavor compensation when rich umami sources (anchovies, parmesan) are removed
- **sensory-eval** — the adapted dish must be evaluated against the original's intent, not a lesser standard

## Failure Modes
- **Role misidentification** — substituting a flavor ingredient when it was doing structural work
- **Cumulative substitution error** — multiple substitutions each slightly wrong; compounding failure
- **Cross-contamination** — treating allergen adaptation as preference; dangerous
- **Defeatist adaptation** — assuming adaptation produces inferior results; not trying for equivalence

## Composes Into
- **vegan cuisine** — entire dishes adapted to plant-based systems
- **celiac-safe cooking** — gluten-free adaptation as a safety requirement
- **allergen management in restaurants** — systematic kitchen-wide adaptation
- **plant-based innovation** — dietary adaptation as a driver of new technique discovery

## uncode.it Analog
**fallback** — Dietary adaptation is the fallback primitive: it tries the preferred ingredient (dairy butter), and if that fails the constraint, falls back through alternatives (plant butter, coconut oil, olive oil) until one satisfies both the flavor requirement and the dietary restriction, or until all options are exhausted.
