---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: intercept
---

# Enzyme Attenuation — L4 Brewing Pattern

## Primitive
The pattern of using exogenous amyloglucosidase (glucoamylase) to achieve fermentability beyond what mash temperature can produce — converting residual dextrins to glucose during fermentation to reach target gravities of 1.000–1.003 that yeast alone cannot achieve from a standard mash.

## Role
Every mash has a fermentability ceiling determined by temperature: high mash temperature (68–72°C) produces wort with 20–30% unfermentable dextrins; low mash temperature (62–65°C) produces 10–15% unfermentables. Neither approaches zero. Saccharomyces cannot ferment alpha-1,6 glycosidic bonds (the branch points in amylopectin starch); those dextrins always remain regardless of mash temperature.

Amyloglucosidase cleaves those bonds. Added at pitch, it converts residual dextrins to glucose throughout fermentation. Yeast ferments that glucose. FG drops to 1.000–1.003. The beer finishes bone-dry regardless of mash temperature.

The pattern has three primary applications:

**Brut IPA**: extremely dry, sparkling, champagne-like IPA with no residual sweetness to compete with or soften the hop character. The dryness is not subtle — it is the point. FG at 1.000 with high hop rates produces a beer unlike anything achievable without the enzyme.

**Light beer production**: achieving the low calorie content of commercial light lager requires near-complete fermentability; enzyme attenuation is the production mechanism for all major light beer brands.

**Gluten-free brewing**: sorghum, millet, and rice malts have different starch structures requiring exogenous amyloglucosidase for complete conversion; enzyme attenuation is a requirement, not an option.

## Properties
- **Target FG range** — 1.000–1.003 for full enzyme attenuation; achievable regardless of mash temperature
- **Enzyme addition timing** — add at pitch or within 24 hours; active enzyme converts dextrins in parallel with yeast fermentation; adding after yeast reaches terminal gravity produces no additional attenuation (no more fermentable sugar delivered)
- **Heat inactivation decision** — if retaining any body in the finished beer is desired, heat-inactivate the enzyme before packaging; if ultra-dry is the target, allow enzyme to continue until packaging
- **Hop rate adjustment** — in brut IPA applications, the bone-dry finish amplifies perceived bitterness; IBU rates that would be balanced in a standard beer become harsh without residual sweetness to buffer them
- **Carbonation adjustment** — FG at 1.000 means no residual sugar; priming calculations must be based on measured FG, not estimated FG; final gravity must be stable before packaging
- **Yeast pitch rate** — standard pitch rate; the enzyme addition does not affect yeast health or required pitch rate

## Behavior
```
Given: wort at standard OG; amyloglucosidase; target FG ≤ 1.003
Apply: mash at standard temperature (enzyme handles residual dextrins regardless)
       → pitch yeast and add amyloglucosidase at calculated dose
       → ferment to apparent terminal gravity
       → allow additional 3–5 days for enzyme to convert remaining dextrins
       → measure FG twice over 2 days to confirm stability
       → heat-inactivate if needed → package
Yield: bone-dry beer at target FG; flavor unmediated by residual sweetness;
       maximum expression of hop, roast, or other character on a dry, clean base
```

## Interactions
- **enzyme** — the L0 atom; amyloglucosidase is the specific enzyme this pattern uses
- **exogenous-enzyme** — the L3 technique that this pattern operationalizes at scale
- **attenuation-target** — the existing L4 pattern for controlling fermentability through mash temperature; enzyme-attenuation is the pattern for achieving fermentability beyond that range
- **hop-schedule** — brut IPA applications require recalculating bitterness balance against a zero-residual-sugar base; the hop schedule must be designed for the dry finish
- **measure** — gravity measurement at multiple points is essential; enzyme-attenuated beer has no "expected" FG from mash alone; gravity must be measured until stable

## Failure Modes
- **Enzyme added to terminal fermentation** — adding amyloglucosidase after yeast has already reached apparent terminal gravity; no remaining dextrins available for conversion; no additional attenuation achieved
- **Packaging before FG stability** — bottling before enzyme has converted all residual dextrins; enzyme continues in sealed package; CO₂ production; bottle bombs or overcarbonated cans
- **IBU not adjusted for dry finish** — using standard balanced-recipe IBU targets; brut IPA comes out harsh because the dry finish removes all sweetness buffering
- **Labeling gluten-free without testing** — using enzyme attenuation as the gluten-free mechanism; Clarity Ferm (not amyloglucosidase) reduces gluten; confusing the two enzyme functions; gluten remains

## Composes Into
- **brut-ipa** — the canonical brut IPA is the primary craft expression of the enzyme-attenuation pattern
- **light-beer** — all commercial light beer production uses amyloglucosidase for extreme fermentability
- **gluten-free-brewing** — enzyme attenuation is required for complete conversion of non-barley starches

## uncode.it Analog
**intercept** — Enzyme attenuation is `intercept`: it intercepts the fermentation's default termination point — the gravity where yeast runs out of fermentable substrate — and extends it by continuously delivering new fermentable substrate (glucose from dextrin conversion) that yeast can continue consuming. Like `intercept` which catches a process at a defined point and redirects its behavior, enzyme attenuation intercepts the apparent terminal gravity and redirects fermentation to a new, lower terminal defined by the enzyme's conversion capacity rather than the mash's fermentability.
