---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: repository
---

# Yeast Bank — L6 Brewing Primitive

## Primitive
The stored collection of yeast cultures in various preservation states — active slurry, agar slants, cryopreserved master stocks — that constitutes the brewery's most valuable biological asset.

## Role
The yeast bank is the brewery's genetic library. It contains the living organisms that define the brewery's house character, and its health determines the brewery's ability to produce consistent beer indefinitely. The yeast bank exists at multiple levels of preservation: active working cultures (slurry in the fridge, for current use); medium-term cultures (agar slants or liquid in cold storage, weeks to months); long-term master cultures (cryopreserved at -80°C, indefinitely stable). Losing a unique house culture — through contamination, freezer failure, or neglect — means losing the biological character that defines beers built around it. The largest commercial breweries and culture banks (White Labs, Wyeast) maintain enormous collections serving the entire brewing industry.

## Properties
- **Active slurry** — harvested from recent fermentation; 1–2 week storage; highest viability for current use
- **Agar slants** — yeast streaked on nutrient agar; weeks to months storage; refrigerated
- **Cryopreservation** — yeast in 20% glycerol at -80°C; indefinite storage; requires specialized equipment
- **Culture documentation** — generation count, viability history, flavor notes, strain identification
- **Backup redundancy** — master culture + working culture; never use master without creating new backup first
- **Contamination testing** — periodic plating to verify culture purity

## Behavior
```
Given: unique or valuable yeast strain in active fermentation
Apply: harvest at peak health; characterize; preserve at multiple levels
Yield: preserved culture retrievable for future use;
       consistent house character maintained indefinitely
```

## Interactions
- **yeast** — the biological resource being preserved
- **yeast-management** — yeast bank is the long-term infrastructure for management
- **fermentation-cellar** — active cultures are fed to fermentation cellar at pitch

## Failure Modes
- **No backup** — working culture contaminates or dies; strain lost
- **Freezer failure** — cryopreserved cultures thaw and die; entire bank lost
- **Generation tracking loss** — lost count; don't know how many repitches accumulated
- **Undocumented strains** — unlabeled or poorly labeled cultures; cannot identify or verify

## Composes Into
- **yeast-management** — bank is the long-term storage component of yeast management
- **process-consistency** — stable bank enables consistent strain access

## uncode.it Analog
**repository** — Yeast bank is the `repository` primitive: the persistent, versioned storage system for the brewery's most critical living assets. Like a `repository` that stores code in a retrievable, versioned, backed-up form, the yeast bank stores living cultures in multiple preservation states with documentation, ensuring the biological capabilities of the brewery are never lost.
