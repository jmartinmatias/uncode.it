---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: identity
---

# Ingredient — L0 Cooking Primitive

## Primitive
A discrete unit of culinary raw material with intrinsic properties: flavor, texture, structure, aroma, and nutritional content.

## Role
The ingredient is the irreducible input of all cooking. Every technique, structure, and dish is a transformation of one or more ingredients. Without ingredients there is nothing to cook — and the specific properties of the ingredient constrain every downstream transformation.

## Properties
- **Flavor profile** — intrinsic taste (sweet, sour, salty, bitter, umami, fat) and aromatic character
- **Texture** — hardness, viscosity, elasticity, moisture content at rest
- **Structural composition** — ratio of proteins, carbohydrates, fats, water, and minerals
- **Transformation potential** — which operations and techniques will change it, and how
- **Freshness state** — degradation over time; ingredients are not static

## Behavior
```
Given: a raw material (vegetable, protein, grain, fat, liquid, spice)
Apply: no transformation (ingredient is the starting state)
Yield: a substance with defined flavor, texture, and compositional properties
       ready to receive operations
```

## Interactions
- **heat** — thermal energy transforms the ingredient's structure, flavor, and state
- **salt** — amplifies the ingredient's existing flavor; draws out moisture
- **ratio** — the proportion of this ingredient relative to others determines dish balance
- **cut** — changing form changes surface area, texture, and transformation rate
- **sensory-eval** — evaluation of the ingredient's current state against expectation

## Failure Modes
- **Wrong ingredient state** — using an ingredient past its transformation window (overripe, stale)
- **Ignoring intrinsic properties** — applying a technique that contradicts the ingredient's structure
- **Mismatch with other ingredients** — combining ingredients whose flavor profiles conflict without a bridging element
- **Substitution without role analysis** — replacing an ingredient without understanding what function it serves

## Composes Into
- **combine** — two or more ingredients brought together
- **mirepoix** — canonical three-ingredient aromatic base
- **stock** — ingredients extracted into a flavor solution
- **any dish pattern** — all dishes are ultimately ingredient compositions

## uncode.it Analog
**identity** — An ingredient, like the identity function, passes through unchanged until acted upon. It is the starting value before any transformation is applied, carrying its intrinsic properties exactly as they are.
