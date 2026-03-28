---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: isolate
---

# Single-Hop — L4 Brewing Pattern

## Primitive
A recipe design pattern that constrains all hop additions to a single variety across bittering, flavor, and aroma additions; used to isolate and fully characterize that variety's contribution without confounding variables from blending.

## Role
The single-hop pattern is an epistemological tool as much as a recipe strategy. When a brewer uses Citra at 60 minutes, Mosaic at 10 minutes, and Simcoe for dry-hop, the resulting beer contains all three varieties' oil profiles blending, biotransforming, and interacting. What Citra tastes like in isolation is unknowable from that batch. The single-hop pattern removes that ambiguity: one variety, all additions, nothing to confound the result.

This matters for several reasons. First, hop varieties evolve — new cultivars (Cryo hops, proprietary experimental varieties, Australian varieties new to the American market) arrive with marketing descriptions but no direct sensory reference for the brewer. A single-hop beer made with the new variety, at consistent parameters, produces a data point: this is what this variety does in this beer at this charge rate. That knowledge is transferable to subsequent recipes. Second, it forces the brewer to understand the variety's full profile across addition timing — how it contributes bitterness from early additions, flavor from late additions, and aroma from dry-hop — which cannot be inferred from a single-timing use.

Single-hop brewing is standard practice in quality-focused brewery R&D and in homebrew experimentation. The craft homebrew community has produced extensive sensory libraries from single-hop SMaSH (Single Malt and Single Hop) brewing that form the empirical foundation for hop selection in blended recipes. Without the pattern, those sensory references would not exist.

## Properties
- **Single variety, all additions** — the defining constraint; the same hop variety is used at all timing points where hops appear in the recipe; no blending across varieties at any addition
- **Consistent grain bill** — typically a simple, neutral grain bill (pale malt 95%+ or SMaSH with one base malt); minimizes malt interference with hop character assessment
- **Timing coverage** — to fully profile a variety, the brewer uses it across the range: 60-minute bittering addition (extract bitterness character), late addition (10–0 min, aroma oil character), and dry-hop (cold aroma, biotransformation potential)
- **Controlled gravity** — moderate gravity (1.040–1.055) at a rate that puts the beer in balance; enough body to support the hops but not so much malt that the malt character dominates
- **Reference batch design** — the recipe is designed for repeatability; the same recipe brewed with different hop varieties on different dates produces directly comparable results; batch date, hop lot, and AA% are recorded
- **Sensory documentation** — single-hop batches are most valuable when systematically tasted and documented; the resulting sensory notes form a variety reference library

## Behavior
```
Given: hop variety to characterize; controlled grain bill and gravity
Apply: calculate all additions (bittering, flavor, aroma, dry-hop) using that variety alone
       → brew at consistent parameters
       → document hop lot, AA%, addition rates, and addition timing
       → taste and document sensory results systematically
Yield: characterized sensory profile of the hop variety across its full contribution range;
       reference data for use in blended multi-variety recipe design
```

## Interactions
- **hops** — the single hop variety is the subject of the pattern; the pattern only isolates the variable effectively if the variety is consistent (same lot, same harvest year)
- **hop-schedule** — the single-hop pattern produces a simplified hop schedule: one variety entry at multiple timings
- **balance** — the single-hop pattern requires careful balance between hop rate and grain bill; IBU and gravity must be calibrated so the beer is palatable as a reference, not just as an exercise
- **recipe** — the single-hop recipe is a controlled experiment structure; the recipe documents the experimental design, not just the ingredients

## Failure Modes
- **Confounding the grain bill** — using a complex multi-malt grain bill; malt character interferes with hop character assessment; the single-hop isolation fails
- **Single timing only** — using one hop variety only at flameout, then calling it a single-hop analysis; the bittering and dry-hop contributions are uncharacterized; incomplete variety profile
- **Inconsistent lot** — using two different harvest lots or suppliers of the "same" variety at different timings; oil profiles differ between lots; the character being isolated is actually two overlapping profiles
- **No documentation** — brewing the single-hop batch without systematic tasting notes; the sensory data is lost; the experimental value of the batch is unrealized

## Composes Into
- **recipe** — single-hop is a recipe design pattern; recipes can be designed under this constraint deliberately for variety characterization
- **hop-schedule** — the single-hop schedule is the simplest possible hop-schedule structure: one variety, multiple timings
- **quality-control** — single-hop batches as periodic QC references; if the same single-hop recipe produces different character across batches, the variable is somewhere other than the hop variety

## uncode.it Analog
**isolate** — Single-hop is `isolate`: it wraps a single variable in a controlled environment that eliminates all confounding dependencies, so its behavior can be observed cleanly. Like `isolate` in a testing framework which runs a test in an isolated context with mocked dependencies so that only the unit under test contributes to the result, the single-hop pattern isolates a single hop variety by removing all other hop variables, so the brewer observes only that variety's contribution.
