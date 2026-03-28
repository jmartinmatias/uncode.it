---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: state-machine
---

# Fermentation Cellar — L6 Brewing Primitive

## Primitive
The cold-side system of fermentation vessels, temperature control equipment, conditioning tanks, and monitoring infrastructure where wort becomes beer and beer matures.

## Role
The fermentation cellar is where time and biology work. After the brewhouse produces wort, the cellar takes over. Fermentation vessels — typically conical stainless tanks in commercial settings — hold the fermenting beer under precise temperature control. Conditioning tanks provide cold storage after primary fermentation. The cellar's design determines what fermentation profiles are achievable: without dedicated temperature control per vessel, simultaneous lager and ale production is impossible; without enough conditioning tank capacity, production is bottlenecked by conditioning time; without sanitation systems, contamination risk is unmanageable. The fermentation cellar is where the largest portion of capital in a small brewery is invested.

## Properties
- **Fermentation vessels** — conical tanks with cooling jackets; temperature control via glycol; CO2 venting
- **Conditioning tanks** — bright beer tanks for cold conditioning and carbonation before packaging
- **Temperature control** — glycol chiller circulates coolant through vessel jackets; each vessel independently controlled
- **Vessel sizing** — fermenter volume must match brewhouse batch size; conditioning tank capacity determines throughput
- **Sanitation** — CIP (clean-in-place) systems for vessel cleaning without disassembly
- **Pressure capability** — closed vessels allow CO2 collection and pressure fermentation

## Behavior
```
Given: pitched wort from brewhouse
Apply: fermentation at defined temperature; transfer to conditioning; cold crash; carbonate
Yield: finished beer ready for packaging; full fermentation and conditioning cycle executed
       within cellar system
```

## Interactions
- **ferment** — the primary operation occurring within this system
- **condition** — the secondary operation; conditioning tanks in the cellar
- **yeast-management** — cellar is where yeast is harvested and managed
- **temperature** — the primary environmental variable controlled by the cellar system

## Failure Modes
- **Temperature control failure** — refrigeration malfunction; fermentation at wrong temperature
- **Vessel contamination** — CIP failure or incomplete sanitation; infected batch
- **Over-commitment** — fermenters all occupied; brewhouse produces wort with nowhere to go
- **Pressure vessel failure** — seal failure in pressure fermentation; safety hazard

## Composes Into
- **quality-control** — sensory and analytical monitoring happens at the cellar level
- **packaging-line** — cellar feeds the packaging line

## uncode.it Analog
**state-machine** — Fermentation cellar is the `state-machine` primitive: it manages beer through a defined sequence of states (pitching, primary fermentation, conditioning, cold crash, ready-to-package) with transitions triggered by gravity, time, and temperature. Like a `state-machine` that controls the legal transitions between states, the cellar system controls what stage each vessel is at and enforces the correct sequence.
