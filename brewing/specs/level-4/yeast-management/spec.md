---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: cache
---

# Yeast Management — L4 Brewing Primitive

## Primitive
The long-term practice of harvesting, storing, maintaining viability, and repitching yeast across multiple batches; the discipline that builds yeast health and brewery character over time.

## Role
Yeast management is what separates a professional brewery from a one-batch experiment. Commercial and serious craft brewers do not buy fresh yeast for every batch — they harvest yeast from each fermentation, store it, assess its viability, and repitch it for the next batch. A healthy, well-maintained yeast bank enables consistent fermentation character and reduces cost. But yeast degrades with each repitch: genetic drift, mutation, contamination, and accumulated cellular damage reduce quality. Most brewers repitch 5–10 generations (commercial) or 3–5 (homebrew) before refreshing from a master culture. The brewery's yeast bank is often its most valuable biological asset.

## Properties
- **Harvesting** — collecting yeast from fermenter bottom or top (top-cropping for English ales); timing critical
- **Storage** — refrigerated at 1–4°C in a small quantity of beer; oxygen exclusion; use within 1–2 weeks
- **Viability testing** — hemocytometer cell count with methylene blue staining; target >95% viability
- **Generation tracking** — counting repitch generations; discarding when quality degrades
- **Starter cultures** — growing small quantities of stored yeast in starter wort before pitching
- **Master culture bank** — long-term frozen storage at -80°C; the original strain preserved indefinitely

## Behavior
```
Given: healthy primary fermentation; yeast slurry at fermentation completion
Apply: harvest; check viability; store; calculate pitch rate for next batch
Yield: viable yeast at correct pitch rate for next fermentation;
       consistent house character maintained across batches
```

## Interactions
- **yeast** — the organism being managed
- **yeast-bank** — the brewery system for yeast management
- **pitch** — repitched yeast is used in the pitch operation
- **process-consistency** — yeast management is a prerequisite for consistent fermentation

## Failure Modes
- **Over-generation repitching** — genetic drift; contamination accumulation; off-flavors develop
- **Poor viability at pitch** — old or damaged yeast; under-pitch despite correct volume
- **Contamination during harvest** — infection introduced at harvest point; propagates through subsequent batches
- **Temperature abuse in storage** — warm storage accelerates yeast death; degraded viability

## Composes Into
- **yeast-bank** — yeast management at scale requires a formal bank system
- **process-consistency** — consistent yeast health enables consistent fermentation
- **recipe** — repitch generation is often an implicit recipe variable

## uncode.it Analog
**cache** — Yeast management is the `cache` primitive: it preserves a valuable computed resource (healthy yeast culture) for reuse across multiple operations, rather than recreating it from scratch each time. Like a `cache` that stores expensive computation results for later retrieval, the yeast bank stores living cultures so that each batch can access the established fermentation capability without paying the full cost of initialization.
