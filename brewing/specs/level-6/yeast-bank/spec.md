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
- **Active slurry** — harvested from the yeast cone of a recently completed fermentation; 0.5–1.5L of thick yeast slurry at approximately 1–2 billion cells/mL; stored cold (2–4°C) in sanitized sealed containers; viability is highest immediately post-harvest and declines at 2–4% per day; suitable for repitch within 1–2 weeks; the practical working layer of the yeast bank for current production
- **Agar slants and plates** — yeast streaked onto nutrient agar (typically YPD: yeast extract, peptone, dextrose) in test tubes or Petri plates; stored refrigerated at 2–4°C; single-cell isolation on plates allows contamination removal and pure culture selection; viable for weeks to 2–3 months before cells begin losing viability and desiccating; the medium-term preservation layer
- **Cryopreservation protocol** — exponential-phase yeast (OD600 1–5, maximum viability) mixed with 15–20% sterile glycerol (food-grade cryoprotectant) at 1:1 v/v in 1–2 mL cryovials; transferred to −80°C freezer (or liquid nitrogen at −196°C for permanent archive); glycerol prevents ice crystal formation that destroys cell membranes; viability remains high for years at −80°C; never use the master cryovial directly — thaw, make a propagation culture, re-freeze before using
- **Generation tracking** — each repitch from a fermentation is one generation; commercial practice limits most ale strains to 5–10 generations before retirement (mutation accumulation, contamination risk, cell wall aging reduce performance); lager strains typically retired at 4–7 generations; generation count is the most critical metadata in the yeast bank; losing count requires restarting from master stock
- **Propagation from bank to pitch** — reviving a frozen culture requires: thaw at room temperature, inoculate into 10–50 mL sterile wort (starter), grow 24–48 hours at fermentation temperature, step up to 500 mL, then to 2L, then to pitch volume; the step-up ratio should not exceed 10:1 per step to avoid osmotic shock; propagation from frozen to pitch-ready takes 3–5 days; this timeline must be factored into production scheduling
- **Contamination testing** — periodic plating of active slurry on differential media (lysine agar selects for non-Saccharomyces; MRS agar selects for Lactobacillus; VLB S7 agar selects for beer-spoilage bacteria); microscopy with methylene blue staining reveals cell morphology and contamination; any evidence of bacterial contamination requires immediate retirement of the working culture and recovery from master stock
- **Backup redundancy and disaster planning** — master cryovials should be stored in a separate freezer or offsite; commercial breweries often duplicate master stocks at culture banks (White Labs, Wyeast); freezer failure is the most catastrophic single-point failure in yeast management; an alarm system on the freezer temperature is essential; a freezer that failed silently overnight can destroy an irreplaceable culture archive worth years of development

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
