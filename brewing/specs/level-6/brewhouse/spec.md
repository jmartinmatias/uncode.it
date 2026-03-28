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
- **Mash tun** — insulated vessel for holding mash at conversion temperature; grain loading capacity defines batch size
- **Lauter tun** — false bottom and manifold for wort separation; flow control determines lauter speed
- **Brew kettle** — steam-jacketed or direct-fire; boiling capacity; hop addition ports
- **Whirlpool** — tangential inlet for cone formation; trub and hop material separation
- **HERMS/RIMS** — heat exchange recirculating systems for step-mashing capability
- **Automation** — programmable logic controllers; automated temperature control; consistent process execution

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
