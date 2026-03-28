---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: memoize
---

# Yeast-Harvesting — L3 Brewing Technique

## Primitive
The collection, washing, storage, and viability assessment of yeast from a completed fermentation for re-use in subsequent batches; the technique that transforms a single yeast purchase into a sustained, generation-tracked culture.

## Role
Without yeast-harvesting, every batch requires new yeast. With it, a single vial of a characterful strain — a Wyeast 3787 Trappist High Gravity, a White Labs WLP001 California Ale — can produce 8–10 high-quality batches before the culture should be retired. For breweries that rotate through a small core of house strains, yeast-harvesting is not optional — it is the foundation of consistency and economics.

The technique has two variants:

**Slurry harvesting** (most common): after racking finished beer off the yeast cake, collect the settled slurry from the bottom of the fermentor. Wash with cold sterile water to separate yeast from trub (hop material, protein break). Store cold (34–38°F) in sanitized, sealed containers. Slurry viability degrades over time — use within 2–4 weeks for best results; 6–8 weeks maximum.

**Top-cropping** (traditional for English and some Belgian ales): collect actively fermenting yeast from the krausen (the foamy head of fermentation) during peak activity. This yeast is in peak health and vitality. Used by traditional English cask breweries and some Belgian abbeys. Requires open fermentation or a vessel with access to the krausen.

Both variants feed into the `yeast-bank` — the structured library of maintained cultures.

## Properties
- **Generation tracking** — yeast quality degrades with each repitch due to accumulated mutations, cell wall stress, and adaptive pressures; track generation count from the original pitch; most commercial strains begin showing character drift or health decline after 8–12 generations in homebrewing (commercial breweries often retire strains after 5–7 generations with rigorous QC); log generation number on every harvested container
- **Viability assessment** — methylene blue staining (dead cells stain blue; living cells are metabolically active and exclude the stain) or hemocytometer counting quantifies viable cells; slurry that looks healthy and smells clean can contain 30–70% dead cells depending on age and storage; assessment prevents under-pitching on repitch; simplified: fresh slurry (<1 week) assume 70–90% viability; 2–4 week slurry assume 50–70%; >4 weeks assess before use
- **Washing protocol** — cold sterile water mixed with slurry at 1:2 ratio; gently swirl; allow to settle 20–30 minutes at 34–38°F; living yeast settles separately from trub (hop material, proteins, dead yeast debris); pour off the settled yeast layer, leaving the dark trub below; repeat 2–3 times; produces cleaner yeast with lower bacterial load and reduced carry-over of old beer compounds and flavor precursors
- **Storage temperature** — 34–38°F in a sealed, sanitized container; below freezing requires 15–20% glycerol addition to prevent cell wall rupture from ice crystal formation (cryopreservation); above 40°F accelerates viability loss (yeast remains metabolically active and exhausts its glycogen reserves) and contamination risk
- **Top-cropping** — harvesting yeast from the active krausen (foamy surface bloom) during peak fermentation activity (24–72 hours after pitch); the yeast at peak krausen is in ideal health (high glycogen reserves, strong cell walls, peak viability); traditional for English cask ale strains and some Belgian strains that are adapted to top-cropping; requires open fermentation vessel or a vessel with a krausen port
- **Retirement criteria** — retire a yeast culture when: fermentation character has shifted from expectations (more or fewer esters, different attenuation, off-flavors); viability on a fresh slurry drops below 60%; the culture shows contamination signs (sourness in the starter, pellicle formation, abnormal aroma); or after the laboratory-specified maximum generation count for the strain
- **Glycerol cryopreservation** — for indefinite storage, mix harvested yeast slurry with food-grade glycerol to 15–20% final concentration and freeze at −20°C to −80°C; cells survive freezing without ice crystal damage due to glycerol's cryoprotective properties; commercial yeast banks (White Labs Vault, YEAST.HAUS) maintain strains indefinitely this way; thaw for use by warming to room temperature and stepping up in a small starter

## Behavior
```
Given: completed fermentation, beer racked off yeast cake
Apply: collect slurry → wash with cold sterile water (2-3 cycles)
       → assess volume and estimate cell count
       → store in sealed, sanitized container at 34-38°F
       → label: strain, generation, date, batch harvested from
Yield: viable yeast culture for re-use within 2-6 weeks
       → calculate pitch rate using known viability and adjust for generation count
```

## Interactions
- **pitch-rate** — harvested yeast requires viability-adjusted pitch-rate calculation; old or stressed slurry has lower viable cell percentage than labeled count
- **sanitation** — harvested yeast is a contamination vector; all collection and storage equipment must be sanitized; one contaminated harvest can carry infection across multiple subsequent batches
- **fermentation-profile** — subsequent batches using harvested yeast should note generation count; fermentation-profiles may need adjustment as generations accumulate (some strains ferment faster on later generations)
- **brew-log** — each harvest event is logged with strain, generation, viability estimate, and batch sourced from; the brew-log is the generation tracking system
- **yeast-profile** — yeast-profile characterizes the strain; yeast-harvesting is the practice that sustains access to that strain across batches

## Failure Modes
- **Not tracking generations** — repitching without knowing generation count; drift goes unnoticed until flavor is noticeably wrong; no record of when the culture was healthy
- **Harvesting from infected batch** — carrying infection forward into all subsequent batches using that culture; infection compounds across generations
- **Over-storing slurry** — using 8-week-old slurry without viability assessment; dramatically under-pitching; fermentation stress; off-flavors
- **Not washing** — slurry carries significant trub, old beer compounds, and bacterial load; these affect subsequent batch flavor and yeast health
- **Harvesting from high-gravity beer** — yeast stressed by high alcohol fermentation shows poor viability and vigor; better to harvest from a normal-gravity batch

## Composes Into
- **yeast-bank** — yeast-harvesting is the input operation to the yeast-bank system; without harvesting, the bank has no contents
- **house-yeast** — commercial breweries develop characteristic house strains through continuous harvesting, selection, and maintenance over years or decades; house character is the accumulated product of yeast-harvesting discipline
- **process-economics** — liquid yeast at $10–15/vial × 10 batches saved = $100–150/strain; for breweries running multiple strains, yeast-harvesting is a significant cost center

## uncode.it Analog
**memoize** — Yeast-harvesting is `memoize` for biological computation: instead of re-computing (re-purchasing, re-propagating) the yeast culture for every batch, harvesting captures the result of the previous computation (the healthy, adapted yeast population) and reuses it. Like `memoize(f)(x)` which stores `f(x)` so subsequent calls to `f(x)` return the cached result, yeast-harvesting stores the fermentation culture so subsequent batches return the same biological character without repeating the cost of sourcing it fresh.
