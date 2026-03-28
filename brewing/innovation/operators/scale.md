---
type: operator
symbol: scale
layer: 1
arity: 3
---

# scale — Brewing Algebra Operator

## Signature
```
scale(process: spec, dimension: time|temperature|gravity|quantity|ratio, factor: number) → scaled_variant
```

## What It Does

Compresses or extends a process along one dimension — time, temperature, gravity, quantity, or ratio — while holding other dimensions fixed. The resulting variant occupies a different point in the design space along that dimension. Scaling is directional: scale(time, 0.1) compresses a process to 10% of its original duration; scale(time, 10) extends it to 10× duration.

Biological processes have hard limits in both directions: compress too far and the biological mechanism stalls or produces off-flavors; extend too far and the process completes and degrades. The productive range of every dimension is bounded; the operator reveals where those bounds are.

**Key question before applying:** What is the biological mechanism that determines this dimension's minimum and maximum? At what factor does the mechanism break down in each direction?

---

## Parameters

| Parameter | What to specify |
|---|---|
| `process` | The spec or recipe component being scaled |
| `dimension` | The axis along which scaling is applied |
| `factor` | The multiplier; <1 = compression, >1 = extension |

---

## Documented Scalings

### Time scaling

| Process | Factor | Result | Status |
|---|---|---|---|
| Biological souring (months) | 0.001–0.01 | Kettle souring (24–48 hours) | Established |
| Lager conditioning (12 weeks) | 0.25 | Accelerated lagering (3 weeks) | Commercial compromise |
| Lambic aging (36 months) | 3.0 | Extended vintage lambic (9+ years) | Rare; some experimental |
| Dry-hop contact (cold side, 3 days) | 0.33 | Flash dry-hop (12–18 hours) | Experimental; less extraction |
| Primary fermentation (7 days) | 0.14 | Kveik primary (24 hours at 40°C) | Established with kveik |

### Temperature scaling

| Process | Factor / Target | Result | Status |
|---|---|---|---|
| Ale fermentation (20°C) | ×2 (40°C, kveik) | Faster fermentation, tropical esters | Established |
| Lager fermentation (10°C) | ×2 (20°C, under pressure) | Pseudo-lager from lager yeast | Established technique |
| Mash saccharification (67°C) | 0.85 (57°C) | Higher fermentability, thinner body | Beta-amylase optimization |
| Mash saccharification (67°C) | 1.12 (75°C) | Lower fermentability, fuller body | Dextrinous mash |
| Dry-hop (cold, 2°C) | ×10 (20°C biotransformation) | Thiol biotransformation active | NEIPA technique |

### Gravity scaling

| Process | Factor | Result | Status |
|---|---|---|---|
| Target OG 1.050 | ×1.5 | High-gravity base at 1.075; dilute post-fermentation | High-gravity brewing |
| Target OG 1.065 barleywine | ×1.5 | 1.095–1.100 extreme barleywine | Experimental |
| Normal OG | ×0.5–0.7 | Session strength version of any style | Session IPA, session stout |
| Lambic OG (1.050) | ×1.3 | Higher-gravity lambic; longer fermentation substrate | Experimental |

### Quantity scaling

| Process | Factor | Result | Status |
|---|---|---|---|
| Dry-hop rate (1 g/L standard) | ×15–30 | NEIPA dry-hop rate (15–30 g/L) | Established |
| Dry-hop rate (10 g/L) | ×0.5 | More restrained; less aroma intensity | Valid design choice |
| Pitch rate (0.75M/mL/°P) | ×0.5 | Under-pitch; more yeast character (Belgian style) | Intentional technique |
| Pitch rate (0.75M/mL/°P) | ×2 | Over-pitch; cleaner fermentation, less ester | American lager production |
| Hop bitterness (40 IBU) | ×0.2 | 8 IBU; hops as background only | Malt-forward, low-bitter styles |

### Ratio scaling (ingredient proportions)

| Process | Factor | Result | Status |
|---|---|---|---|
| Grain bill: 90% base malt | Scale specialty malt ratio to 40% | More specialty character; darker color | Crystal-heavy amber ales |
| Grape must: 30% of fermentables | Scale to 60% | Wine character dominates | Edge of cross(beer, wine) collapse |
| Adjunct: 20% rice | Scale to 40% | Lighter body, more adjunct impact | American macro production |

---

## The Viable Range Problem

Every dimension has a viable range outside of which the biological mechanism fails. The operator's most useful function is discovering where those bounds are for a specific combination.

```
scale(souring, time, factor):
  factor = 0.001 (2 hours): insufficient acidification; pH barely moves
  factor = 0.01 (2–4 hours): partial acidification; 4.0–4.5 pH
  factor = 0.03 (6–12 hours): target acidification; 3.5–3.8 pH (kettle sour range)
  factor = 0.1 (24 hours): fully acidified; 3.2–3.5 pH
  factor = 1.0 (months): traditional biological souring; complex organisms active
  factor = 3.0+ (years): traditional lambic; full mixed-fermentation character

productive ranges depend on which outcome is desired; the factor determines which biological mechanisms are active
```

Document the viable range for each dimension in the derivation log when it is experimentally determined.

---

## Limits

**Hard biological minimums:** Diacetyl rest cannot be compressed below ~48 hours without leaving irreversible buttery character. Yeast flocculation cannot be compressed — it requires time at temperature regardless of other factors. These are biological minimums, not conventions.

**Hard biological maximums:** Extending primary fermentation beyond the point of complete attenuation produces autolysis (yeast self-digestion, meaty/brothy off-flavor). Extending dry-hop contact beyond 7–10 days at cold produces vegetative, grassy off-notes from chlorophyll extraction. These are biological maximums.

**Interaction with other dimensions:** Scaling one dimension often forces concurrent changes to another. scale(temperature, ×2) in fermentation may require scale(time, ×0.5) to prevent over-attenuation. scale(gravity, ×1.5) requires scale(pitch_rate, ×1.5) to maintain yeast-to-fermentable ratio. Never scale a single dimension without auditing which other dimensions are coupled to it.

---

## Composes With

- `invert` — inversion often reveals a dimension to then scale (inv(bitterness_as_primary) ∘ scale(dry_hop, 15×) → NEIPA)
- `fix` — after scaling a dimension, fix it at the optimal value found and explore others
- `substitute` — sometimes the scaled version of a process requires a different organism or ingredient (scale(fermentation_temp, ×2) requires substitute(S.cerevisiae, kveik))
