---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: constant
---

# Mineral — L0 Brewing Primitive

## Primitive
The dissolved ionic compounds in brewing water — primarily calcium, magnesium, sulfate, chloride, sodium, and bicarbonate — that determine the chemical character of the brewing liquor and shape enzyme activity, yeast health, flavor perception, and beer style.

## Role
Water is the solvent; minerals are what water *is*. The distinction matters because a brewer who adjusts "water" without adjusting minerals is pouring the wrong foundation. Two sources of H2O can be chemically identical in appearance and radically different in brewing character. Burton-on-Trent water — high sulfate — clarifies bitterness and dries the finish, making it the natural home of the English IPA. Pilsen water — nearly pure, extremely soft — produces a round, smooth bitterness, the condition that made Czech pilsner what it is. Neither style emerged by accident; both emerged from the mineral character of local water acting on the same process over generations.

Each ion has a specific effect:
- **Calcium (Ca²⁺)** — promotes enzyme activity in the mash, yeast health, and protein precipitation; the most important ion in brewing
- **Magnesium (Mg²⁺)** — yeast nutrient at low levels; harsh and astringent at high levels
- **Sulfate (SO₄²⁻)** — accentuates dryness and hop bitterness; sharpens the finish
- **Chloride (Cl⁻)** — accentuates malt roundness, body, and sweetness; softens the perception of bitterness
- **Sodium (Na⁺)** — enhances fullness at low levels; tastes salty at high levels
- **Bicarbonate (HCO₃⁻)** — raises mash pH; counteracts acidity; useful for dark malts; usually reduced through acidification or dilution

## Properties
- **Sulfate:Chloride ratio** — the primary lever for hop-forward vs. malt-forward character; ratio of 2:1 or higher favors bitterness; 1:2 or lower favors malt
- **Calcium target** — 50–150 ppm is the practical range for most styles; below 50 ppm yeast health degrades; above 200 ppm astringency risk
- **Hardness vs. alkalinity** — often confused; hardness is the concentration of calcium and magnesium ions (determines scale formation and yeast nutrition); alkalinity is the capacity to resist pH change, primarily from bicarbonate and carbonate (determines mash pH buffering); a water can be hard but low in alkalinity (Burton-on-Trent: high calcium sulfate, low bicarbonate) or soft but high in alkalinity (Dublin: low calcium, moderate bicarbonate from the limestone aquifer)
- **Residual alkalinity (RA)** — Kolbach's formula for effective alkalinity after calcium and magnesium partially offset bicarbonate: RA = HCO₃⁻/61.0 − Ca²⁺/3.5 − Mg²⁺/7.1; the number that predicts mash pH shift; negative RA → mash pH falls; positive RA → mash pH rises; the key number for pale vs. dark malt compatibility
- **Bicarbonate sensitivity** — dark malts buffer the mash naturally and tolerate higher bicarbonate; pale malts require low bicarbonate for proper mash pH
- **Style dependency** — mineral targets are not universal; they are style-specific targets derived from historical brewing water profiles

## Behavior
```
Given: target beer style with known flavor profile + source water mineral analysis
Apply: calculate adjustments (additions: CaSO4, CaCl2, MgSO4, NaHCO3, lactic acid)
       to reach target mineral profile → add to mash and/or sparge water
Yield: water with defined ionic composition that will produce target mash pH,
       yeast health conditions, and flavor perception in the finished beer
```

## Interactions
- **water** — minerals are dissolved in water; water is the matrix; minerals are the character
- **ph** — calcium promotes enzymatic reduction of mash pH; bicarbonate raises it; mineral profile directly determines mash pH alongside malt acidity
- **yeast** — calcium and magnesium are yeast nutrients; ionic balance affects yeast health and attenuation
- **malt** — dark malt acids interact with bicarbonate; mineral targets are calibrated to malt bill composition
- **hops** — sulfate amplifies perceived bitterness from the same quantity of isomerized alpha acids

## Failure Modes
- **Ignoring mineral profile** — treating all water as equivalent; producing inconsistent results across locations and water sources
- **Bicarbonate excess** — high bicarbonate in pale beer mash raises pH above 5.4; reduces enzyme efficiency; produces harsh, astringent flavor
- **Over-mineralization** — calcium above 300 ppm or magnesium above 30 ppm produces harsh, astringent, or metallic flavor
- **Sulfate:Chloride inversion** — targeting a malt-forward style with a hop-forward mineral profile, or vice versa; the water fights the recipe
- **Chlorine in source water** — municipal chlorine (or chloramine) reacts with yeast to produce chlorophenol; must be removed (campden tablet / sodium metabisulfite) before use

## Composes Into
- **mash** — mineral profile determines mash pH and enzyme activity within the mash operation
- **water-profile** — the characterized mineral composition of brewing liquor for a target style
- **recipe** — mineral targets are a first-class component of any recipe, not an afterthought
- **style** — historical brewing styles are inseparable from the mineral character of their origin waters

## uncode.it Analog
**constant** — Mineral composition is a `constant`: it is set before the process begins and does not change during execution. Like a `constant` which provides a fixed reference value that all dependent functions rely on, the mineral profile is established at brew day start and referenced by every subsequent operation — mash pH prediction, hop bitterness calculation, yeast nutrition, and flavor targeting all depend on it. Changing minerals mid-process is as ill-defined as mutating a constant at runtime.
