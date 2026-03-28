---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: list
---

# Grain Bill — L2 Brewing Primitive

## Primitive
The combination and proportions of malts and adjuncts that define a beer's color, body, malt flavor character, and fermentability profile.

## Role
The grain bill is the malt composition specification of a recipe. It is a structured list of grains with defined ratios whose combined contributions produce the target SRM color, OG gravity, body, and malt flavor profile. A single-malt grain bill (100% pale malt) is simple and clean; a complex grain bill (pale, crystal, chocolate, oat, wheat) creates layered malt character. The grain bill encodes the brewer's flavor architecture: how much roast, how much body, how much residual sweetness, how much fermentable sugar versus dextrin. Every style has a characteristic grain bill profile range.

## Properties
- **Base malt percentage** — typically 60–100% of grain bill; provides fermentable base and enzyme activity
- **Character malt percentage** — crystal, caramel, Munich; adds color and flavor at 5–30%
- **Roasted malt percentage** — dark malts at 2–15%; high roast character with small additions
- **Adjunct percentage** — oats, wheat, rye, corn, sugar; style-dependent; often 10–30%
- **Color contribution** — each malt has a color (Lovibond/EBC); grain bill calculates to predicted SRM
- **Gravity contribution** — each malt has a points-per-pound-per-gallon value; sum produces OG estimate

## Behavior
```
Given: target style with defined color, OG, body, and malt flavor profile
Apply: select malts and ratios that sum to meet all targets
Yield: grain bill specification that, when mashed and lautered at defined efficiency,
       produces wort matching all target parameters
```

## Interactions
- **malt** — the individual components of the grain bill
- **adjunct** — non-malt grain components; part of grain bill
- **recipe** — grain bill is the ingredient section of the recipe
- **SRM** — color is calculated from grain bill composition
- **IBU** — grain bill OG contributes to the balance calculation

## Failure Modes
- **Too much roasted malt** — astringent, acrid bitterness dominates
- **Insufficient base malt** — not enough enzymatic power to convert all adjuncts
- **Stale specialty malts** — old crystal or roasted malts; dull, cardboard flavor
- **Misidentified malt** — wrong malt used; color and flavor targets missed

## Composes Into
- **recipe** — grain bill is a primary component of the recipe structure
- **wort** — grain bill composition determines wort sugar profile
- **balance** — grain bill OG is one side of the bitterness balance calculation

## uncode.it Analog
**list** — Grain bill is the `list` primitive with defined `ratio`: an ordered collection of typed elements (malts) each with a quantity, whose aggregate properties (color, gravity, body) emerge from the composition. Like a `list` where the combination produces emergent properties beyond the elements individually, the grain bill's flavor, color, and fermentability cannot be read from any single malt — they emerge from the composition.
