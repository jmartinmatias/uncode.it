---
type: operator
symbol: age
arity: 3
layer: 1
---

# age — Brewing Algebra Operator

## Signature
```
age(beer: finished_beer, medium: [oak | stainless | concrete | clay | contact_material], duration: time_range) → aged_beer
```

## What It Does

Applies a defined aging condition — medium and duration — to a finished beer as a post-fermentation design variable. Aging is not a passive waiting period; it is a process condition with a specific mechanism (the medium contributes compounds, extracts flavor, or transforms existing compounds) and a defined duration (too short produces no effect; too long produces overextraction or oxidation). The beer at 6 months in new charred oak is a different product from the same beer at 6 months in second-fill bourbon barrels — `age` makes medium and duration explicit parameters, not incidental facts about storage.

`age` is structurally distinct from `unfold` (which designs the temporal trajectory as a product) and from `add` (which adds an ingredient). `age` applies a *process condition* to a finished beer: the medium contributes or transforms while the beer rests in contact with it. The design questions are: what does the medium do at this concentration and duration, and what does it do to this specific beer?

---

## Parameters

| Parameter | What to specify |
|---|---|
| `beer` | The finished beer — typically post-fermentation, pre-packaging |
| `medium` | The aging vessel or contact material: oak (specify char/toast level and fill history), stainless (neutral), concrete (neutral + micro-oxidation), clay/amphora (micro-oxidation, mineral), adjunct material (coffee, fruit, vanilla, etc.) |
| `duration` | Aging period: short (2–8 weeks), medium (3–6 months), long (12+ months); specify as range with defined assessment checkpoints |
| `mechanism` | What the medium does: oak lactones, vanillin, tannins; oxidative rounding; fruit character integration; mineral contribution |

---

## Composes With

**`partition`** — split one base beer into multiple aging conditions (oak vs. stainless vs. concrete) to produce controlled comparison; each arm is an `age` application to the same source beer

**`blend`** — combine aged and fresh fractions post-aging; the classic brewery technique for managing wood character intensity

**`unfold`** — `age` can be one checkpoint in a designed temporal trajectory; the beer at release, at 6 months of wood contact, and at 18 months is an `unfold` that includes an `age` phase

**`substitute`** — test the same base recipe aged in different media; `substitute(medium, bourbon-oak → sherry-oak)`

---

## When to Use `age` vs. Other Operators

| Situation | Correct operator |
|---|---|
| Post-fermentation contact with a vessel or material | **`age`** |
| Designing the beer's full lifecycle trajectory | `unfold` |
| Adding an ingredient before or during fermentation | `add` |
| Scaling the gravity to make a higher-ABV aging candidate | `scale` |
| Testing two barrel types on the same base beer | `partition` → `age` |

---

## Evaluation Timeline

The standard log template (day 0, week 2, week 4) is insufficient for `age` experiments. Use the extended evaluation table from `TASTING_PROTOCOL.md`:

| Timepoint | When | What to look for |
|---|---|---|
| Month 1 | 30 days | Initial oak/medium integration; tannin harshness; off-flavor presence |
| Month 3 | 90 days | First character development; vanilla/lactone emergence (oak); minerality (concrete/clay) |
| Month 6 | 180 days | Mid-arc character; oxidative rounding; CO₂ integration |
| Month 12 | 365 days | Full-year reference; peak vs. decline inflection point |
| Month 18 | 545 days | Long-arc result; decline indicators |

**Specify in the Parameters section:** at which timepoint is the primary result expected? This is the hypothesis's assessment timepoint. All other timepoints are monitoring, not primary evaluation.

## Failure Modes

- **Overextraction** — too much oak tannin or lactone; the wood dominates rather than integrates; most common with new charred oak and high surface-area contact; use smaller sample volumes for first trials, define duration ceiling
- **Oxidation** — excessive DO pickup through porous or poorly sealed vessels; flat, papery, cardboard character; concrete and clay require seasoning; confirm DO protocol for any non-stainless aging
- **Infection** — wood harbors organisms; barrels from distillery supply are not microbiologically clean; oak chips and spirals are lower-risk; define sanitation protocol for any wood contact
- **Insufficient character** — second- or third-fill barrels with very low residual spirit character produce no perceptible effect; define fill-history criteria before procurement
