---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: dissolve
---

# Nitrogenate — L1 Brewing Operation

## Primitive
The operation of introducing nitrogen (N₂) into beer — either by dissolving it under high pressure for serving character, or by flushing headspace to displace oxygen — transforming the beer's gas environment from CO₂-only to a defined N₂/CO₂ blend or pure-N₂ protection state.

## Role
Nitrogenate is the operation that commits a beer to a nitrogen-based gas regime. It is irreversible in the sense that once a beer has been served through a stout faucet or packaged under a nitrogen headspace, its gas profile is set. The operation has two distinct modes, both called nitrogenate:

**Serving nitrogenation**: beer in a keg is placed under a 70% N₂/30% CO₂ blend at 30–40 PSI. N₂ does not dissolve at this pressure through the keg wall; it dissolves through the restrictor plate of the stout faucet during the pour, nucleating the characteristic cascade. The nitrogenation happens at the point of service, not in the vessel.

**Packaging nitrogenation**: before sealing cans or bottles, N₂ is injected into the headspace to displace oxygen. A brief CO₂ or N₂ pre-purge of the package, then N₂ injection and immediate sealing. The result is a near-zero oxygen headspace without the overcarbonation that would result from CO₂ headspace pressure.

Both modes share the operational requirement: N₂ supply at appropriate purity and pressure, and compatible delivery hardware.

## Properties
- **Serving mode pressure** — 30–40 PSI N₂/CO₂ blend; high pressure required due to N₂'s low solubility; standard CO₂ regulators insufficient
- **Headspace mode** — pure N₂ at low pressure; brief purge cycle before sealing; target <1 ppm dissolved oxygen in headspace
- **Stout faucet requirement** — serving nitrogenation requires a stout faucet with restrictor plate; standard tap cannot produce cascade effect
- **Gas blend precision** — 70/30 N₂/CO₂ is the standard for Irish stout character; different blends (60/40, 80/20) produce different CO₂ levels and mouthfeel
- **Irreversibility** — once beer is packaged under a nitrogen headspace or served on nitrogen, the gas profile is committed; the operation cannot be reversed
- **Temperature dependence** — N₂ dissolves more at colder temperatures; serving temperature affects the cascade behavior and foam persistence

## Behavior
```
Given: finished beer at target condition; nitrogen supply + appropriate delivery hardware
Apply (serving): place under N₂/CO₂ blend at serving pressure + serve through stout faucet
Apply (packaging): purge package headspace with N₂ → seal immediately
Yield: beer with cascading mouthfeel and soft bitterness (serving)
       OR beer with oxygen-free headspace and extended shelf life (packaging)
```

## Interactions
- **nitrogen** — the atom this operation introduces to the beer's gas environment
- **co2** — nitrogenate changes the relationship between CO₂ and serving pressure; CO₂ levels must be lower in nitrogenated beer to avoid overcarbonation
- **serving-gas-profile** — the L2 structure that specifies what nitrogenate produces; the serving gas profile must be defined before nitrogenate can be executed correctly
- **carbonation-profile** — nitrogenated beer uses a different carbonation profile from CO₂-only beer; typically 1.2–1.5 vol CO₂ rather than 2.0–2.5

## Failure Modes
- **Serving without stout faucet** — N₂ cannot produce cascade through a standard tap; beer pours flat with wrong texture
- **Packaging at high N₂ pressure** — N₂ injected at high pressure; slight dissolution; overcarbonation when headspace re-equilibrates at serving temperature
- **Oxygen contamination through impure N₂** — using industrial-grade N₂ for headspace; residual oxygen causes slow oxidation despite the nitrogen protection attempt
- **Low-temperature serving gas** — N₂ supply line exposed to cold; pressure drops in the line; inconsistent serving pressure and cascade behavior

## Composes Into
- **nitrogenation** — the L3 technique that orchestrates the full nitrogenated serving or packaging practice
- **gas-handling-system** — N₂ supply infrastructure enables the nitrogenate operation

## uncode.it Analog
**dissolve** — Nitrogenate is `dissolve`: it dissolves a new gas context into the beer's serving environment — not by fully dissolving N₂ into solution (N₂ is too insoluble for that), but by dissolving the boundary between the beer and its gas regime, integrating N₂ into the beer's delivery system. Like `dissolve` which causes one substance to become uniformly distributed within another, nitrogenate integrates nitrogen into the beer's environment so thoroughly that the beer's serving character is defined by the nitrogen's presence, even though the nitrogen itself never fully dissolves.
