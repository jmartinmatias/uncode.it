---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: configure
---

# Water Adjustment — L4 Brewing Primitive

## Primitive
Modify the mineral content of source water through addition or dilution to match the target water profile for a given recipe and style; the practice that enables any brewery to replicate any regional water character.

## Role
Water adjustment is the technique that liberated brewing from geography. Before reverse osmosis and mineral salt availability, Burton-on-Trent's sulfate-rich wells gave English brewers an advantage for pale ale; Pilsen's soft water enabled Czech pilsner; Dublin's bicarbonate-rich water suited Irish stout. Today, any brewer anywhere can profile their source water, determine what adjustments are needed, and add mineral salts to match the target profile. Gypsum (calcium sulfate) adds calcium and sulfate; calcium chloride adds calcium and chloride; magnesium sulfate adds magnesium; chalk adds calcium and bicarbonate for dark beer styles; lactic or phosphoric acid reduces pH. The pattern requires water profiling before any adjustment.

## Properties
- **Water profile measurement** — laboratory analysis or brewing water reports; must know starting composition
- **Target profile** — defined by style; soft water for lager; sulfate for bitter; chloride for malt-forward
- **Addition calculations** — gram quantities per liter; brewing software (Bru'n Water, Brewfather) handles calculations
- **Dilution with RO water** — reverse osmosis water dilutes concentrated source water; enables precise building
- **Build from RO** — start with nearly mineral-free RO; add exact mineral targets; maximum precision

## Behavior
```
Given: source water profile; target style water profile; batch volume
Apply: calculate mineral additions; add to strike water and sparge water
Yield: brewing water at target mineral profile; subsequent mash and fermentation
       in appropriate mineral environment for the style
```

## Interactions
- **water-profile** — the target specification that water adjustment pursues
- **pH** — water adjustment directly affects mash pH through mineral and acid additions
- **water-treatment-system** — the brewery system that implements water adjustment at scale

## Failure Modes
- **Over-mineralization** — adding minerals to already-high source water; multiple ion imbalances
- **Ignoring bicarbonate** — adjusting calcium and sulfate but leaving high alkalinity; mash pH still too high
- **Calculation error** — grams vs. milligrams confusion; 10× mineral overshoot
- **No baseline measurement** — adjusting without knowing starting water composition; unknown final profile

## Composes Into
- **water-treatment-system** — brewery system for water adjustment
- **recipe** — water adjustment specifications are part of complete recipe documentation

## uncode.it Analog
**configure** — Water adjustment is the `configure` primitive: it sets the environmental parameters before the main process runs, ensuring the environment matches the requirements of the computation to follow. Like `configure` which sets up the runtime environment before code executes, water adjustment sets up the mineral environment before mashing begins.
