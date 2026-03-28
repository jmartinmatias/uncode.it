---
type: operator
symbol: fix
layer: 1
arity: 1
---

# fix — Brewing Algebra Operator

## Signature
```
fix(variable: spec_component) → isolated_signal_recipe
```

## What It Does

Holds one variable constant across a series of batches while allowing all other variables to vary freely. The fixed variable becomes the focus of study; everything else is noise that the series design controls for. The output is not a single recipe but a **recipe series** — a set of batches that collectively reveal the signal of the fixed variable against every possible background.

`fix` is the operator for learning rather than for immediate innovation. Its output is knowledge about a specific spec component that cannot be acquired from a single batch. Applied over time, it produces mastery of one variable at a time.

**Key question before applying:** Does this variable have a signal worth isolating? If the variable is a minor contributor to the finished beer's character, fixing it produces no useful information. The most productive targets are variables suspected to have a large but poorly understood effect.

---

## Parameters

| Parameter | What to specify |
|---|---|
| `variable` | The component being held constant across the series |
| `series_scope` | What changes across the batches (must vary while `variable` is fixed) |

---

## Documented Fix Series

### Single-hop series
`fix(hop_variety)` — fix one hop variety across a series of otherwise identical batches; vary timing, rate, form.

Or: hold the recipe fixed; vary only the hop variety across batches. This produces a direct comparison of variety character without confounding variables.

- Produces: clear understanding of what each variety contributes at each addition point
- Used by: experimental homebrewers, commercial hop trials, variety comparison programs
- Example: Same pale ale recipe, same base malt, same yeast, same water — Cascade vs. Citra vs. Mosaic vs. Simcoe in four parallel batches

### Single-malt series
`fix(base_malt)` — fix one malt; vary everything else. Or: fix the recipe; vary only the malt source (different maltster, different variety, different crop year).

- Produces: maltster-to-maltster and variety-to-variety flavor comparison
- Used by: regional malt sourcing decisions; heritage grain variety evaluation
- Example: Same pale ale recipe, same hops, same yeast — Maris Otter vs. Golden Promise vs. 2-row vs. heritage emmer across four batches

### Single-yeast series
`fix(yeast_strain)` — hold one strain constant while varying fermentation temperature, pitch rate, or OG across batches.

Or: hold the recipe fixed; vary only the yeast strain.

- Produces: strain-to-strain comparison; understanding of temperature-ester relationship for a specific strain
- Used by: yeast selection for house character; temperature optimization for a strain
- Example: Same American pale ale recipe — WY1056 vs. WY1272 vs. US-05 vs. Vermont Ale across four batches

### Water profile series
`fix(water_profile)` — apply one specific water profile across a series; vary the beer style.

Or: hold the style fixed; vary only the water profile.

- Produces: understanding of how mineral profile interacts with specific styles
- Used by: water chemistry optimization; understanding sulfate:chloride ratio effects
- Example: Same IPA recipe — soft water (Pilsen-like) vs. sulfate water (Burton-like) vs. chloride-forward water (NEIPA profile) across three batches

### Process variable series
`fix(mash_temperature)` — vary one degree at a time across batches; hold everything else constant.

- Produces: attenuation and body curve for a specific grain bill
- Used by: dialing in FG targets; understanding dextrin contribution
- Example: Same grain bill — 62°C vs. 65°C vs. 68°C vs. 72°C mash temperature across four batches

---

## Fix as Learning Infrastructure

The single-hop series, single-malt series, and fermentation temperature series are standard learning tools in serious homebrew programs. The `fix` operator formalizes them as a systematic practice rather than a one-off experiment.

A brewery that runs `fix` series systematically for 2–3 years accumulates sensory-to-ingredient knowledge that cannot be purchased or read — it can only be brewed. This knowledge base is the foundation for confident original recipe design and for the other operators, which require knowing what each element contributes before you can substitute, scale, or transpose it.

---

## Limits

**Signal requires scale:** A fixed variable only reveals its signal if the other variables are actually varying. Running a single-hop series with the same recipe across five batches but with no deliberate variation in timing, rate, or background recipe produces no comparative data — it's five identical batches. The series must be designed to reveal signal.

**Confound control:** Brewing variables are not perfectly controllable. A single-hop series run across five different brew days introduces yeast viability variation, water chemistry variation, and temperature variation as confounds. Controlled series should be brewed on the same day where possible, or back-to-back with the same yeast starter, to minimize confounds.

**Not productive for complex variables:** Fix is counterproductive when the fixed variable is actually a complex bundle of sub-variables (e.g., `fix(terroir)` — "terroir" is not a single variable; it is a combination of water, grain, microflora, climate). Fix requires that the fixed element be a single, specific, isolable component.

---

## Composes With

- `substitute` — run a `fix` series to understand what each candidate substitution contributes before committing to a recipe change
- `scale` — fix the ingredient and scale the quantity to find the optimal rate; separates variety signal from quantity signal
- `free` — `fix` is the dual of `free`; after `fix` identifies what a variable contributes, `free` releases the constraint on it
