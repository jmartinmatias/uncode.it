---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: apply
---

# Heat — L0 Cooking Primitive

## Primitive
Thermal energy applied to or removed from ingredients; the universal transformation agent of cooking.

## Role
Heat is the primary driver of culinary change. Proteins denature, starches gelatinize, sugars caramelize, and Maillard reactions occur — all through heat. Without heat, cooking is limited to raw preparation, fermentation, and curing. Heat is what makes the kitchen different from a pantry.

## Properties
- **Source** — conduction (pan contact), convection (air/liquid circulation), radiation (grill, broiler), induction
- **Intensity** — quantity of thermal energy delivered per unit time
- **Direction** — which surfaces receive heat; affects evenness of transformation
- **Penetration rate** — how quickly heat moves through the ingredient's mass
- **Reversibility** — heat applied creates changes; cooling does not reverse most of them

## Behavior
```
Given: an ingredient with a defined initial temperature and composition
Apply: thermal energy from a source at a specified intensity and duration
Yield: ingredient with transformed protein structure, altered texture, changed flavor profile,
       and potentially different state (raw → cooked, liquid → reduced, solid → melted)
```

## Interactions
- **temperature** — heat is the agent; temperature is the quantity; they are not the same
- **time** — heat applied over duration accumulates to produce transformation impossible at short exposure
- **fat** — conducts and stores heat; mediates between heat source and ingredient
- **water** — limits temperature ceiling at atmospheric pressure (boils at 100°C); steam transfers heat
- **change** — heat triggers the moment of transformation

## Failure Modes
- **Too much heat** — surface burns before interior cooks; proteins seize and toughen
- **Too little heat** — transformation is incomplete; pathogens survive; Maillard doesn't occur
- **Uneven heat** — hot spots create uneven cooking; some areas overcooked while others are raw
- **Wrong heat source** — dry heat applied where moisture is needed, or vice versa

## Composes Into
- **apply-heat** — the operation that applies this primitive deliberately
- **sauté, roast, grill** — techniques that define specific heat delivery contracts
- **crust** — Maillard reaction product of heat + surface dryness
- **caramelize** — heat applied to sugar past specific temperature threshold

## uncode.it Analog
**apply** — Heat is the apply primitive of cooking: it takes a function (a transformation contract like Maillard or gelatinization) and applies it to an ingredient, producing a new state. Without apply, no computation occurs; without heat, no cooking occurs.
