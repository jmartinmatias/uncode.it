---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: pipeline
---

# Step-Mashing — L3 Brewing Primitive

## Primitive
A mashing technique using multiple precisely controlled temperature rests to activate different enzymes in sequence, producing specific fermentability and body profiles impossible with single-temperature infusion mashing.

## Role
Step-mashing is the technique that treats the mash as a programmable enzymatic pipeline. Each temperature rest activates or deactivates specific enzyme groups: a protein rest at 50–55°C degrades large proteins and improves clarity and head retention in under-modified malts; a ferulic acid rest at 44–46°C produces the 4-vinylguaiacol precursor that hefeweizen yeast converts to clove flavor; a beta-amylase rest at 62–65°C produces a dry, fermentable wort; an alpha-amylase rest at 68–72°C adds body and reduces fermentability. Step-mashing requires a direct-fire mash tun or heating system — simple insulated infusion coolers cannot hold or change temperature.

## Properties
- **Protein rest** — 50–55°C, 15–20 min; reduces haze-active proteins; head retention improvement
- **Ferulic acid rest** — 44–46°C, 10–15 min; produces clove precursor for hefeweizen
- **Beta-amylase rest** — 62–65°C, 20–40 min; produces highly fermentable, dry wort
- **Alpha-amylase rest** — 68–72°C, 20–30 min; produces less fermentable, full-bodied wort
- **Mash-out** — 76–78°C, 10 min; denatures all enzymes; locks fermentability; improves lautering
- **Equipment requirement** — requires temperature-controllable mash system; HERMS, RIMS, or decoction

## Behavior
```
Given: milled grain; hot liquor supply; temperature-controlled mash vessel
Apply: sequence of temperature rests, each at a defined temperature and duration
Yield: wort with fermentability and body profile achievable only through
       the specific sequence of enzymatic activations
```

## Interactions
- **temperature** — the primary control variable; each rest targets a specific enzyme optimum
- **mash** — step-mashing is an advanced mash technique
- **yeast-profile** — fermentability produced by step-mash must match attenuation capability of yeast

## Failure Modes
- **Temperature overshoot** — skips beta-amylase rest; less fermentable wort than intended
- **Rest too brief** — enzyme incomplete; insufficient conversion or modification
- **Poor temperature control** — rests drift; inconsistent batch-to-batch results
- **Applying to well-modified malt** — protein rest on well-modified base malt over-degrades protein; poor head retention

## Composes Into
- **recipe** — step-mashing profile is an explicit advanced recipe specification
- **brewhouse** — HERMS/RIMS systems enable step-mashing at scale

## uncode.it Analog
**pipeline** — Step-mashing is the `pipeline` primitive: it composes a sequence of operations (temperature rests) where each step's enzymatic output is the context for the next. Like a `pipeline` that passes state through a series of transforms, each mash rest transforms the grain environment in preparation for the next rest.
