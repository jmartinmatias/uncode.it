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
- **Reverse osmosis** — semipermeable membrane removes 95–99% of dissolved minerals, bacteria, and most organic compounds; produces water at 0–50 ppm total dissolved solids (TDS) from which any target profile can be built precisely; waste water production (reject stream) is typically 2–4× the permeate volume — an environmental and cost consideration; membrane fouling (scaling from calcium carbonate) requires periodic acid cleaning; the RO unit is the most expensive component of a full water treatment system but enables the highest recipe flexibility
- **Carbon filtration** — granular activated carbon (GAC) or carbon block filter removes free chlorine and chloramine (both form chlorophenol with malt phenols, producing medicinal/plastic off-flavor); chloramine requires longer contact time than chlorine for removal (1+ minute at 1 gal/min for adequate contact); Campden tablets (potassium metabisulfite, 1 tablet per 38L) are a fast-acting alternative that neutralizes chloramine within seconds via chemical reduction — effective and cheap at homebrewing scale
- **Mineral addition system** — food-grade brewing salts added to RO or source water to hit target profiles: calcium sulfate (gypsum, CaSO₄·2H₂O) for sulfate character and bitterness dryness; calcium chloride (CaCl₂) for round, full mouthfeel; sodium chloride for malt character; magnesium sulfate (Epsom salt) for sulfate with yeast nutrient function; sodium bicarbonate or calcium carbonate for alkalinity adjustment in dark beers; salts are dissolved in small water volume before addition to ensure even distribution
- **Target mineral profiles and their effects** — calcium (50–150 mg/L): promotes enzyme activity, yeast health, and precipitation; sulfate (50–300 mg/L): emphasizes dry, bitter character; chloride (50–200 mg/L): promotes soft, round, malty character; sodium (0–100 mg/L): flavor perception enhancer at low levels; bicarbonate (0–250 mg/L): alkalinity buffer — useful for dark beers, problematic for pale beers where it opposes mash acidification; the sulfate:chloride ratio is the key bitterness-to-maltiness dial
- **Acid injection** — phosphoric acid (food-grade, 10% solution) or lactic acid (88% food-grade) added to the mash or sparge water to reduce pH; phosphoric has no flavor impact; lactic contributes lactic acid character (noticeable above 3 mL/5 gal); acid is also used to treat sparge water (target 5.6–6.0 pH) to prevent tannin extraction from the grain bed at high temperature
- **Monitoring and verification** — conductivity meter (proxy for TDS; 1 μS/cm ≈ 0.5–0.7 mg/L TDS for most mineral profiles); calibrated pH meter with 2-point buffer calibration per session; water hardness test strips or titration kit; commercial breweries may use full ion chromatography (IC) analysis quarterly to verify mineral addition accuracy; Bru'n Water and Brewer's Friend software cross-check calculated vs. target mineral profiles
- **Hot liquor tank (HLT)** — insulated vessel preheated with treated water to strike temperature before mash-in; sized to hold the full mash water volume plus sparge water (typically 2–4× grain weight for a moderate-efficiency mash); temperature maintained within ±1°C using a heating element and temperature controller; feeds the mash tun by gravity or pump; double as the HERMS heat source when the HLT coil is used for mash recirculation heating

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
