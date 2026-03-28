---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: split
---

# Mill — L1 Brewing Primitive

## Primitive
Crush malt to expose starch granules while preserving the husk; particle size determines extraction efficiency and lauter performance.

## Role
Milling is the first physical transformation in brewing. The goal is precise: crack the grain kernel to expose the starchy endosperm while leaving the husk largely intact. The husk serves a critical function in lautering — it forms the filter bed through which wort drains. Too fine a crush maximizes extraction but destroys the husk, causing a stuck lauter. Too coarse a crush leaves starch intact, reducing efficiency and wort quality. The ideal crush is a middle-ground that exposes maximum surface area for enzymatic access while preserving husks. Crush gap setting is one of the highest-leverage adjustments available to the homebrewer.

## Properties
- **Crush gap** — the distance between mill rollers; typically 0.8–1.1 mm for two-roll mills
- **Roller vs. hammer mill** — roller mills preserve husks; hammer mills produce finer crush for filterless systems
- **Husk preservation** — intact husks form lauter filter bed; critical for conventional lautering
- **Flour fraction** — fine particles; increases efficiency but also tannin and protein extraction if excessive
- **Freshness** — malt should be milled close to brew day; pre-milled malt stales within days through oxidation

## Behavior
```
Given: whole malted grain at defined moisture content
Apply: roller mill at calibrated gap setting
Yield: crushed malt with intact husks, cracked endosperm, defined flour fraction;
       ready for mashing; particle size distribution determines extraction and lauter speed
```

## Interactions
- **malt** — the substrate being split; different malts (base, crystal, roasted) may need different gap settings
- **lauter** — husk preservation by milling determines lauter viability
- **mash** — surface area of crushed malt determines extraction speed and completeness
- **water** — water content of malt at milling affects cracking behavior; very dry malt shatters husks

## Failure Modes
- **Over-milled** — husk destruction; stuck lauter; tannin extraction from excessive husk exposure
- **Under-milled** — uncrushed grain passes through; low efficiency; starch not accessible to enzymes
- **Wet malt** — moisture causes malt to compress rather than crack; poor crush
- **Stale pre-milled malt** — oxidized; stale flavors; loss of enzymatic activity

## Composes Into
- **mash** — milled grain is the input to mashing; crush quality determines mash performance
- **recipe** — mill setting is an implicit specification; affects efficiency and must be consistent

## uncode.it Analog
**split** — Mill is the `split` primitive: it breaks a whole into structured parts for subsequent processing. Like `split` which divides a data structure to enable operations on its components, milling divides the grain kernel to expose the starch that mashing enzymes need to access. The husk-endosperm split is not destructive — it creates the accessible structure for the next operation.
