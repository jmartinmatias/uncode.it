---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: configure
---

# Water Treatment System — L6 Brewing Primitive

## Primitive
The integrated system of reverse osmosis filtration, mineral addition, pH management, and monitoring that builds brewing water to specification from any source water; the environmental foundation of the brewery.

## Role
The water treatment system is the brewery's environmental control infrastructure for the most basic ingredient. At the simplest level (homebrew), it is a filter to remove chloramine and a set of mineral salts measured by the gram. At the commercial level, it is an RO unit that strips water nearly mineral-free, then a mineral addition system that builds the profile back up precisely for each recipe. The system must also remove chloramine (carbon filtration or campden tablet), manage pH with acid, and deliver treated water to the brewhouse at controlled temperature. The quality of water treatment determines the ceiling of brewing quality — no amount of recipe sophistication compensates for mineral imbalances or chloramine contamination.

## Properties
- **Reverse osmosis** — removes 95%+ of dissolved minerals; produces near-pure water for building profiles from scratch
- **Carbon filtration** — removes chlorine and chloramine; essential when using municipal water
- **Mineral addition system** — food-grade mineral salts measured and added per recipe specification
- **Acid injection** — lactic or phosphoric acid; reduces mash pH or bicarbonate alkalinity
- **Monitoring** — conductivity (total dissolved solids proxy), pH, hardness testing
- **Hot liquor tank** — heated water storage; maintained at strike temperature; feeds brewhouse

## Behavior
```
Given: source water (municipal or well) with known composition; target water profile per recipe
Apply: filter for chloramine; RO if over-mineralized; add minerals to target profile; adjust pH
Yield: treated brewing water at target mineral profile and pH; fed to brewhouse for each batch
```

## Interactions
- **water-profile** — the target specification the system pursues
- **water-adjustment** — the technique implemented by this system
- **brewhouse** — water treatment system feeds the brewhouse
- **pH** — water treatment includes pH adjustment for brewing water and mash

## Failure Modes
- **RO membrane fouling** — reduced efficiency; inadequate mineral removal
- **Chloramine bypass** — activated carbon exhausted; chloramine reaches yeast; damage to fermentation
- **Mineral addition error** — wrong salts, wrong quantities; mineral imbalance
- **No monitoring** — system running without measurement; drift in water quality undetected

## Composes Into
- **brewhouse** — treated water feeds the brewhouse
- **water-adjustment** — this system is the physical implementation of the water-adjustment technique

## uncode.it Analog
**configure** — Water treatment system is the `configure` primitive at system scale: it establishes the environmental parameters (mineral composition, pH) that every downstream brewing operation depends upon. Like `configure` which sets up the runtime environment before execution begins, the water treatment system configures the aqueous medium before a single grain is milled.
