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
- **Fermentation vessels** — conical stainless tanks are the commercial standard; the cone angle (typically 60°) enables yeast settling and harvesting without removing the tank from service; cooling jackets (glycol circulated through external jacket or internal coil) allow independent temperature control per vessel; standard commercial sizes range from 5 hL (small craft) to 2,000+ hL (large production); tanks are rated for pressure (typically 1.5–3 bar for pressure fermentation and spunding)
- **Glycol chiller system** — a dedicated refrigeration unit maintains propylene glycol solution (food-grade) at −5 to +2°C; the glycol is circulated via pump to vessel jackets through insulated lines; the chiller's cooling capacity (tons of refrigeration) must exceed the peak cooling demand during active fermentation across all occupied vessels simultaneously; undersized chillers cannot maintain temperature during summer or when all fermenters are active
- **Conditioning tanks (bright beer tanks)** — horizontal or vertical stainless tanks where finished beer is carbonated, fined, filtered (if applicable), and held before packaging; carbonation is achieved by CO₂ dosing and pressure or by natural conditioning; bright tank volume determines how much beer can be ready for packaging simultaneously; bright tanks are typically operated at 1–3 bar CO₂ pressure
- **Vessel sizing and flow management** — the ratio of fermenter volume to brewhouse batch volume determines whether a single batch fills one or multiple vessels, or whether multiple batches must be blended into a fermenter; conditioning tank capacity relative to fermenter volume determines throughput — if conditioning takes longer than fermentation, bright tanks become the bottleneck; most successful production schedules are designed around the conditioning bottleneck
- **CIP (clean-in-place)** — automated cleaning sequence that delivers hot caustic solution (NaOH at 1–2%), water rinse, and optional acid rinse (phosphoric at 0.5%) through spray heads inside the tank without disassembly; typical commercial CIP cycle: pre-rinse → caustic 60–80°C 20 min → rinse → acid rinse → final rinse → drain; reduces labor vs. manual cleaning and improves consistency; spray balls must have sufficient coverage for the tank geometry
- **Pressure fermentation** — closed vessels with pressure capability allow fermentation at 0.5–1.5 bar positive pressure; elevated CO₂ partial pressure suppresses ester formation (useful for cleaner ales or lagers at higher temperature); enables spunding (natural carbonation capture); prevents oxygen ingress during primary fermentation; requires pressure-rated tanks and appropriate PRV (pressure relief valve) settings
- **Temperature monitoring and logging** — PT100 or thermocouple sensors in each vessel jacket return; digital controllers log temperature every 1–10 minutes; temperature logs are part of batch records and QC; deviations trigger alarms; retrospective temperature profiles enable diagnosis of fermentation issues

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
