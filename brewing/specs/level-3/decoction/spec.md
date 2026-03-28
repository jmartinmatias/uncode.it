---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: fork
---

# Decoction — L3 Brewing Primitive

## Primitive
Remove a defined portion of the mash, boil it separately, then return it to the main mash body to raise temperature; the traditional German method for step-mashing without external heat.

## Role
Decoction is the historic engineering solution to step-mashing before thermometers and direct-fire heating. A portion of the thick mash (typically one-third) is removed, brought to a boil in a separate vessel, and returned to raise the main mash temperature by a calculated amount. The physics are reliable: the proportion removed and the temperature difference determine the final combined temperature. But decoction does more than just raise temperature — boiling the thick mash gelatinizes any incompletely gelatinized starches, develops melanoidins through Maillard reactions, and produces a characteristic malt depth and richness that step-mashing with external heat cannot fully replicate. German lager brewers have maintained the practice precisely for these flavor reasons.

## Properties
- **Double decoction** — two decoctions for full step-mash profile
- **Single decoction** — one decoction; common modern practice; balances tradition with practicality
- **Triple decoction** — three decoctions; traditional German pilsner; very time-intensive; maximum melanoidin development
- **Thick vs. thin decoction** — thick mash pulled produces more Maillard flavors; thin decoction is gentler
- **Temperature calculation** — amount to pull = (T_target - T_main) / (T_boil - T_main) × total mash volume

## Behavior
```
Given: mash at initial rest temperature; separate boil vessel
Apply: remove defined fraction of thick mash; boil for 15 minutes; return to main mash
Yield: main mash raised to target temperature; melanoidins developed in decocted fraction;
       starch gelatinization completed in decocted portion
```

## Interactions
- **temperature** — decoction calculates and produces temperature change
- **malt** — Maillard reactions in the decocted fraction develop flavor; best with continental pilsner malts
- **step-mashing** — decoction is one method of achieving step-mashing

## Failure Modes
- **Burning the decoction** — too-thin mash sticking to pot; scorched flavor carried back to main mash
- **Calculation error** — wrong fraction pulled; target temperature missed
- **Over-boiling** — excessive Maillard development; dark, caramel-heavy lager inappropriate for style
- **Time pressure** — triple decoctions take 6–8 hours; modern commercial production rarely justifies

## Composes Into
- **step-mashing** — decoction is the traditional mechanism for step-mashing
- **german-purity** — decoction is inseparable from traditional German lager tradition
- **brewhouse** — commercial decoction requires dedicated decoction vessels

## uncode.it Analog
**fork** — Decoction is the `fork` primitive: it splits the mash into two concurrent operations (main mash resting; decoction vessel boiling), then joins them. Like `fork` which creates a parallel execution path that merges back into the main flow, decoction removes a portion of the mash into a parallel boil operation before rejoining it to advance the main mash to its next temperature.
