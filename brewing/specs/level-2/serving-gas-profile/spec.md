---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: spec
---

# Serving Gas Profile — L2 Brewing Structure

## Primitive
The defined specification of gas blend (CO₂ percentage, N₂ percentage), serving pressure, serving temperature, and required dispense hardware for a finished beer; the complete gas contract between the packaged beer and the point of service.

## Role
Every packaged beer has an implicit or explicit serving gas profile: a standard lager keg served at 12 PSI CO₂ at 38°F is one profile; a nitrogenated stout served at 38 PSI 70/30 N₂/CO₂ at 40°F through a stout faucet is another. These are not interchangeable. Connecting a nitrogenated stout keg to a CO₂ system at standard lager pressure produces flat, texturally wrong beer. Connecting a CO₂-conditioned lager to a high-pressure nitrogen system blasts it out of the tap and overcarbonates it.

The serving gas profile is the L2 structure that makes these relationships explicit. Like the carbonation-profile (which specifies how CO₂ is introduced to the beer), the serving gas profile specifies how that CO₂ and/or N₂ is delivered at the point of service. The two structures are related but distinct: carbonation-profile governs what dissolved gas the beer contains; serving gas profile governs what pressure and blend system the beer requires to serve correctly.

For most beers, the serving gas profile is implicit: CO₂ at a pressure calculated from the carbonation level and serving temperature. For nitrogenated beers, cask ales (no external gas), and blended-gas applications, the serving gas profile must be explicitly specified and communicated to the service team.

## Properties
- **Gas blend** — percentage CO₂ and N₂; standard is 100% CO₂; nitrogenated stout is 30% CO₂/70% N₂; nitro cold brew coffee is often 100% N₂
- **Serving pressure (PSI)** — the regulator pressure at the keg; determines dispense rate and dissolved gas equilibrium; calculated from carbonation level, serving temperature, and gas blend
- **Serving temperature** — CO₂ solubility is temperature-dependent; serving pressure must match the temperature at which the beer will be served
- **Dispense hardware** — standard CO₂ tap, stout faucet (restrictor plate required for N₂), beer engine (cask ale), or sparkler (northern UK real ale); hardware is a required component of the profile
- **Line length and diameter** — for CO₂ systems, line resistance must balance keg pressure against serving rate; incorrect line length produces over- or under-carbonated pours
- **Carbonation target** — the dissolved CO₂ volume the serving profile is designed to maintain at serving conditions

## Behavior
```
Given: finished beer at defined dissolved CO₂ level; serving context (temperature, hardware)
Apply: select gas blend → calculate serving pressure from CO₂ solubility table
       → specify required dispense hardware → document as serving gas profile
Yield: complete gas specification that delivers the beer at target carbonation
       with correct serving character for its gas regime
```

## Interactions
- **carbonation-profile** — carbonation-profile defines what CO₂ is in the beer; serving gas profile defines how to deliver that CO₂ at the tap; the two must be designed together
- **nitrogen** — when N₂ is in the blend, serving pressure, hardware requirements, and equilibrium behavior all change
- **nitrogenate** — the L1 operation that implements a nitrogen-based serving gas profile
- **packaging-line** — the serving gas profile must be communicated to the packaging team; they package the beer for the correct gas regime

## Failure Modes
- **Wrong pressure for carbonation** — serving a 2.5 vol CO₂ beer at 25 PSI at 40°F; beer over-serves and pours foamy; overcarbonates sitting on the line
- **CO₂ system on nitro-specified beer** — nitrogenated keg connected to CO₂; no cascade; wrong mouthfeel; potentially over-carbonates if CO₂ pressure is too high
- **Undocumented profile** — bar staff receives kegs without serving gas specification; guesses at pressure; inconsistent pours across service locations
- **Temperature mismatch** — serving gas profile calculated for 38°F but beer stored at 50°F; CO₂ solubility changes; effective carbonation different from specification

## Composes Into
- **nitrogenation** — the L3 technique uses serving gas profile as its target specification
- **cask-ale** — cask ale's serving gas profile is a special case: 0 external gas pressure; natural conditioning carbonation only; beer engine dispense

## uncode.it Analog
**spec** — Serving gas profile is `spec`: it is the formal specification that a serving system must satisfy to deliver the beer correctly. Like a `spec` in test-driven development that defines what correct behavior looks like — the interface contract that an implementation must fulfill — the serving gas profile defines what the gas delivery system must provide: this blend, this pressure, this hardware. Fail any parameter and the beer fails the spec at the tap.
