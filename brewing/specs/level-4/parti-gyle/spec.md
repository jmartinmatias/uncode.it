---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: split
---

# Parti-Gyle — L4 Brewing Pattern

## Primitive
The practice of collecting wort from a single mash in separate fractions — first runnings at high gravity, second runnings at lower gravity, and optionally third runnings — to brew multiple beers of different strengths from one brew day's grain investment.

## Role
A mash contains more sugar than any single kettle fill recovers. In conventional sparging, the brewer dilutes the grain bed progressively, recovering all runnings into one kettle to hit a target pre-boil gravity. Parti-gyle instead collects the fractions separately: the dense, rich first runnings become a strong beer; the thinner second runnings become a session beer; the near-water third runnings, if collected, become a small beer or are used to start the next mash.

This is not inefficiency — it is maximum resource extraction from the grain bill. Historically, English and Scottish breweries produced their full portfolio from a single large mash: a strong Ale or Barleywine from first runnings, a Bitter from second, and a Mild or Table Beer from third. The grain was used once and fully. Modern craft revivalists use the same pattern to produce two beers from one brew day with one equipment setup and one set of raw materials.

The pattern requires the brewer to design two or three beers simultaneously and understand how the wort composition changes across the runnings. First runnings carry disproportionately more fermentable sugars and proteins; later runnings carry more tannins and less fermentable material. This produces natural differences in body, fermentability, and character that can be exploited by style choice, or corrected by blending runnings proportionally.

## Properties
- **Gravity gradient** — first runnings typically 1.080–1.100+; second runnings 1.030–1.060; third runnings 1.010–1.025; actual values depend on grist, mash thickness, and collection volumes
- **Fermentability gradient** — first runnings are more fermentable (beta-amylase products dominate); later runnings carry more complex dextrins; this affects body and attenuation of each beer
- **Volume planning** — total grain determines total extractable sugar; must be planned across all beers before mashing to hit target gravities in each kettle
- **Independent hop schedules** — each collected fraction is boiled separately with its own hop schedule appropriate to the target style

## Behavior
```
Given: single mash → multiple target beers with known OG and volume targets
Apply: calculate total grain for combined extraction
       → mash as normal → collect first runnings into kettle A (stop at target volume)
       → collect second runnings into kettle B → optional third into kettle C
       → boil each kettle independently with style-appropriate hop schedules
       → ferment each with appropriate yeast and fermentation-profile
Yield: 2-3 distinct beers from one mash, each with characteristic gravity and flavor
       derived from its position in the wort collection sequence
```

## Interactions
- **lauter** — parti-gyle is a modified lauter protocol: the valve is redirected between kettles at specific volumes rather than running all wort to one vessel
- **recipe-scaling** — the total grain bill is calculated to supply all beers simultaneously; recipe-scaling must account for the extraction gradient across runnings
- **efficiency** — parti-gyle efficiency is calculated across the full grain investment; individual beers may appear efficient or inefficient, but the total grain utilization is the meaningful number
- **hop-schedule** — each beer has its own hop schedule; the strong first-runnings beer typically receives noble or characterful hops; the session beer receives simpler or lower-rate additions
- **brew-log** — a parti-gyle session generates multiple brew-logs, one per beer, all referencing the same mash event

## Failure Modes
- **Not planning volumes before mashing** — discovering after collection that first runnings filled the kettle before the second beer's volume was collected; no second beer possible
- **Identical hop schedule for all runnings** — the strong beer and session beer need different bitterness levels; a single IBU target appropriate for the strong beer over-bitters the session beer
- **Ignoring tannin extraction in late runnings** — third runnings extract disproportionately more tannin from husks; the small beer can be astringent if runnings are extended too far
- **Assuming equal fermentability** — designing the session beer as a lower-gravity version of the strong beer; late runnings are less fermentable; the session beer finishes sweeter and fuller than expected

## Composes Into
- **english-portfolio** — traditional English brewery parti-gyle: Strong Ale, Bitter, and Mild from one mash; the pattern that defined English brewing economics for centuries
- **barleywine-ordinary** — a modern homebrewing parti-gyle: Barleywine from first runnings brewed concurrently with an Ordinary Bitter from second; one long brew day produces two very different beers

## uncode.it Analog
**split** — Parti-gyle is `split`: it takes a single stream (the mash runoff) and divides it into multiple independent streams (kettle A, kettle B, kettle C) that are processed separately. Like `split(runoff, [kettle_A_volume, kettle_B_volume])` which partitions a stream by volume into independent subsequences, parti-gyle partitions the wort stream into separate fermentations that diverge completely after the split point.
