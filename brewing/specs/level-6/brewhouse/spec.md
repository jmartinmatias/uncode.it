---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: runtime
---

# Brewhouse — L6 Brewing Primitive

## Primitive
The mash tun, lauter tun, kettle, and whirlpool; the integrated hot-side system where wort is produced from grain and water through mashing, lautering, boiling, and whirlpool separation.

## Role
The brewhouse is the factory that turns grain and water into wort. It is the hot side of the brewery — every operation above pitching temperature happens here. A traditional three-vessel brewhouse has dedicated vessels for each function: the mash/lauter tun (or separate mash tun + lauter tun), the brew kettle (boil vessel), and the whirlpool (post-boil settling vessel). Modern two-vessel and single-vessel systems combine functions. The brewhouse determines batch size, efficiency ceiling, and available techniques (step-mashing requires HERMS/RIMS, decoction requires a decoction vessel). The brewhouse's capacity is the brewery's primary production constraint.

## Properties
- **Vessel configuration** — three-vessel (dedicated mash tun, lauter tun, and kettle) allows simultaneous operations and maximum throughput; two-vessel (combined mash/lauter tun + kettle/whirlpool) reduces capital cost; single-vessel (BIAB or combination) simplifies but limits throughput and some technique options; vessel configuration determines the brewery's production ceiling and available techniques
- **Mash tun** — insulated vessel for holding mash at conversion temperature; direct heat (steam jacket or electric elements) enables step-mashing without recirculation; thermal mass calculation determines strike water temperature (water volume × (target mash temp − grain temp + dead space correction)); grain loading capacity (kg/hL working volume) defines batch size; typical craft brewery 2–4 kg/L ratio
- **Lauter tun** — false bottom (slotted or perforated stainless plate, typically 1–3 mm slot width) provides the filtration bed for wort separation; grain bed depth of 25–35 cm is optimal (shallower = channeling; deeper = stuck lauter risk); flow rate controlled at 0.5–1.5 hL/hm² per minute; high-adjunct grain bills (oats, wheat, rye) require lower flow rates and often rice hulls to prevent bed compaction
- **Brew kettle** — steam-jacketed kettles are the commercial standard (controllable, safe, efficient at scale); direct-fire (propane or natural gas) is common at homebrewing and small craft scale; kettle geometry (height-to-diameter ratio) affects boil vigor; knockout (whirlpool-to-heat-exchanger transfer) is typically the single longest hot-side step
- **Whirlpool** — tangential inlet creates circular wort flow at 0.5–1.5 m/s; trub cone forms at center-bottom from protein-hop pellet coagulation; 15–25 minute rest allows cone formation and partial cooling; whirlpool hop additions happen during or after whirlpool rest, exploiting the 60–80°C temperature for isomerization and aroma extraction without extended boil
- **HERMS/RIMS** — Heat Exchange Recirculating Mash System (HERMS) heats wort through a coil submerged in the hot liquor tank; Recirculating Infusion Mash System (RIMS) heats wort through an inline heating element; both enable precise step-mashing without decoction; continuous recirculation also clarifies the mash before lautering (vorlauf function integrated)
- **Automation and control** — programmable logic controllers (PLCs) with touchscreen HMIs are the commercial standard; automate temperature ramps, timers, pump sequences, and alarm responses; reduces operator error and improves batch-to-batch consistency; Raspberry Pi and Arduino-based systems are the homebrewing equivalent; full automation does not replace the brewer's judgment — it executes the brewer's protocol precisely

## Behavior
```
Given: milled grain; prepared brewing water; recipe specification
Apply: mash, lauter, sparge, boil, whirlpool in sequence in the brewhouse system
Yield: sterile, hopped wort at target gravity, volume, and temperature for fermentation
```

## Interactions
- **mash** — the primary hot-side operation executed in the brewhouse
- **boil** — the second major operation; kettle is its vessel
- **water-treatment-system** — provides treated water to the brewhouse
- **recipe** — brewhouse capabilities and limitations constrain achievable recipe parameters

## Failure Modes
- **Stuck lauter** — lauter tun design insufficient for high-adjunct grain bill; entire batch at risk
- **Boil-over** — kettle geometry; inadequate headspace; wort loss and safety hazard
- **Temperature control failure** — mash temperature not maintained; conversion incomplete
- **Scale limitations** — recipe requires larger batch than brewhouse maximum; cannot execute at scale

## Composes Into
- **fermentation-cellar** — wort from brewhouse feeds fermentation cellar
- **recipe-management** — brewhouse capabilities constrain recipe design choices

## uncode.it Analog
**runtime** — Brewhouse is the `runtime` primitive: the execution environment where the core computations (mashing, boiling, lautering) actually run. Like a `runtime` that provides the infrastructure for code to execute — memory management, process scheduling, I/O — the brewhouse provides the physical infrastructure within which every hot-side brewing operation runs.
