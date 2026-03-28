---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: defer
---

# Ferment — L3 Cooking Primitive

## Primitive
Microbial transformation over days or weeks → acidity, complexity, preservation, and flavor compounds impossible through heat alone.

## Role
Fermentation is cooking by proxy — the cook establishes conditions, and microorganisms do the work. Yeast converts sugars to alcohol and CO2. Lactic acid bacteria convert sugars to lactic acid. Mold transforms grain to koji. The transformations produce flavor complexity, preservation, and nutritional changes that heat cannot replicate. Without fermentation: no bread, no wine, no cheese, no miso, no vinegar, no hot sauce.

## Properties
- **Microbial agent** — yeast, bacteria (lactic acid bacteria, acetic acid bacteria), or mold
- **Time scale** — hours (fast bread), days (kimchi, quick pickles), weeks (miso starter, wine), years (aged cheeses, vinegar)
- **Temperature sensitivity** — each microorganism has an optimal temperature range; outside it, activity slows or stops
- **Substrate requirement** — sugar for yeast; carbohydrates + salt environment for LAB; specific substrate for mold
- **Irreversibility** — fermented products cannot be un-fermented; the transformation is permanent

## Behavior
```
Given: a substrate (grain, vegetable, milk, fruit) + appropriate microorganisms + environmental conditions
Apply: maintain temperature and time conditions for microbial activity to proceed
Yield: transformed product with acidity (lactic/acetic acid), CO2 leavening,
       alcohol, complex flavor compounds, and/or altered nutrition
```

## Interactions
- **salt** — regulates fermentation by selecting for salt-tolerant LAB; inhibits pathogens
- **time** — the primary variable; longer fermentation = more acidity, more complexity
- **temperature** — warm accelerates; cool slows; hot kills; precise ranges needed per microorganism
- **water** — medium for microbial activity; hydration required for all fermentation
- **acid** — fermentation produces acid; acid in turn regulates further fermentation

## Failure Modes
- **Pathogen growth** — wrong conditions allow harmful bacteria rather than intended microorganisms
- **Stall** — insufficient warmth, wrong pH, or dead starter; fermentation stops prematurely
- **Over-fermentation** — too acidic; too much alcohol; off-flavors from autolysis
- **Cross-contamination** — unwanted microorganisms interfere with intended fermentation

## Composes Into
- **bread** — yeast fermentation for leavening and flavor
- **wine and beer** — yeast fermentation of fruit or grain sugar
- **miso and soy sauce** — koji mold + salt + soybeans; long fermentation
- **kimchi and sauerkraut** — lacto-fermented vegetables

## uncode.it Analog
**defer** — Ferment is the defer primitive: the cook sets up conditions, defers to microorganisms, and waits for the computation to complete on its own timeline. Like defer that postpones resolution until the appropriate time, fermentation defers transformation to biological agents operating over days or weeks.
