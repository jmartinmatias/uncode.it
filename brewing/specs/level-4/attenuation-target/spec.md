---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: constraint
---

# Attenuation Target — L4 Brewing Primitive

## Primitive
The deliberate choice of how dry or sweet the finished beer should be; drives mash temperature selection, yeast strain selection, and adjunct choices to achieve a defined body-sweetness-alcohol relationship.

## Role
Every beer design begins with a question: how dry or sweet should this beer be when it's finished? That question, answered precisely, drives most of the downstream technical decisions. A highly attenuated beer (80%+) demands a low mash temperature, a highly attenuative yeast strain, and possibly simple adjunct sugars. A sweeter, fuller-bodied beer requires a high mash temperature, a low-attenuating yeast, and possibly lactose or dextrin-producing malts. The attenuation target is the first technical specification from which several others cascade. Brewers who understand this pattern design recipes from the glass backward: what should this beer feel like? Then they engineer the mash and fermentation to produce that feeling.

## Properties
- **High attenuation target** — >80%; dry, light-bodied, crisp; saison, dry stout, West Coast IPA, pilsner
- **Medium attenuation target** — 72–80%; balanced; amber ale, märzen, most ales
- **Low attenuation target** — <70%; sweet, full-bodied; English mild, oatmeal stout, sweet stout
- **Mash temperature lever** — lower mash temp = more fermentable wort = higher attenuation
- **Yeast strain lever** — attenuative strain vs. characteristically under-attenuating strain

## Behavior
```
Given: target attenuation from style specification or recipe vision
Apply: set mash temperature to produce appropriate fermentability;
       select yeast strain within target attenuation range
Yield: beer attenuating to within range of target FG; body and sweetness as designed
```

## Interactions
- **attenuation** — the measure by which this target is evaluated
- **yeast-profile** — strain attenuation range must be compatible with target
- **temperature** — mash temperature is the primary fermentability control
- **balance** — attenuation affects residual sweetness; impacts perceived balance

## Failure Modes
- **Attenuation target-yeast mismatch** — requiring 85% attenuation with a yeast strain that maxes at 75%
- **Mash temperature override** — targeting dry beer but mashing at 70°C; wort too unfermentable to hit target
- **No explicit target** — recipe designed without attenuation specification; inconsistent body batch-to-batch
- **Adjunct sugar ignored** — adding lactose without accounting for its non-fermentability; sweeter than intended

## Composes Into
- **recipe** — attenuation target cascades into mash temp and yeast specifications
- **balance** — attenuation affects one side of the malt-hop balance perception

## uncode.it Analog
**constraint** — Attenuation target is the `constraint` primitive: a design specification that limits and guides subsequent decisions. Like a `constraint` that restricts the solution space and forces downstream choices to align with it, the attenuation target constrains mash temperature, yeast selection, and adjunct choices to those that can achieve the defined body-sweetness outcome.
