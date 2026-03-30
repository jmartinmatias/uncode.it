---
id: [prefix-nnn]
date: [YYYY-MM-DD]
brewer: [name]
layer: [1 | 2 | 3 | 4]
operator: [operator name(s), e.g. fix | substitute ∘ scale]
base_spec: [spec slug(s), e.g. belgian-golden-strong/L8, dry-hopping/L3]
prior_log: [id of prior derivation record this builds on, or null]
batch_id: [physical batch identifier, e.g. BRW-2026-001 — distinct from log id]
status: [hypothesis | brewed | assessed | confirmed | closed | abandoned]
abandoned_reason: [required if status is abandoned — one sentence why this path was not taken]
---

# [Short descriptive title]

## Observation

*What prompted this experiment? One sentence.*

## Hypothesis

**Mechanism:** *Why should this work? The specific process or chemical reason.*

**Expected delta:** *What specific measurable or sensory change from the base recipe?*

**Failure mode:** *What result would indicate the hypothesis is wrong?*

---

## Parameters

### Base recipe
| Component | Value |
|---|---|
| Style / family | |
| OG target | |
| FG target | |
| IBU target | |
| SRM target | |
| ABV target | |
| Batch size | |

### Changes from base (what the operator does)
| Component | Base value | Experimental value | Reason |
|---|---|---|---|
| | | | |
| | | | |

### Confound controls
*What was held constant to prevent other variables from affecting the result?*

---

## Brew Day Plan

*(Optional — use for first brews of a new recipe. Omit for process variation experiments on known recipes.)*

- [ ] Prepare yeast starter [X] days ahead
- [ ] Measure and mill grain
- [ ] Heat strike water to [°C]
- [ ] Mash in at [°C], hold [min]
- [ ] Collect wort, check pre-boil gravity
- [ ] Boil [min]; add hops per schedule
- [ ] Chill to pitch temperature [°C]
- [ ] Transfer, oxygenate, pitch yeast
- [ ] Move to fermentation chamber, set to [°C]
- [ ] *Add additional steps as needed*

---

## Brew Record

### Brew day: [YYYY-MM-DD]

| Parameter | Target | Actual |
|---|---|---|
| Mash temperature | | |
| Mash duration | | |
| Mash pH | | |
| Pre-boil volume | | |
| Pre-boil gravity | | |
| Boil duration | | |
| Post-boil volume | | |
| OG | | |
| Pitch temperature | | |
| DO at pitch (ppb) | | |
| Yeast lot | | |

### Fermentation

| Date | Gravity | Temperature | Notes |
|---|---|---|---|
| | | | |
| | | | |

### Dry-hop / secondary additions (if applicable)

| Date | Addition | Rate | Temperature | Duration |
|---|---|---|---|---|
| | | | | |

### Packaging

| Parameter | Target | Actual |
|---|---|---|
| FG | | |
| Package date | | |
| CO₂ volumes | | |
| DO at fill (ppb) | | |
| Volume packaged | | |

---

## Operator Notes

*Anything unexpected, any deviation from plan, any inline observation. Record at the moment.*

---

## Result

### Measurements

| Parameter | Value |
|---|---|
| OG (measured) | |
| FG (measured) | |
| ABV (calculated) | |
| IBU (measured or calculated) | |
| SRM (measured or calculated) | |
| pH (finished beer) | |

### Sensory evaluations

#### At packaging (day 0)
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Aroma character | | |
| Flavor accuracy | | |
| Bitterness | | |
| Body / mouthfeel | | |
| Finish | | |
| Overall | | |

#### At 2 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Aroma character | | |
| Flavor accuracy | | |
| Bitterness | | |
| Body / mouthfeel | | |
| Finish | | |
| Overall | | |

#### At 4 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Aroma character | | |
| Flavor accuracy | | |
| Bitterness | | |
| Body / mouthfeel | | |
| Finish | | |
| Overall | | |

*Add further timepoints if the hypothesis involves aging or lifecycle effects.*

---

## Assessment

### Delta from base
*What specifically changed from the base recipe, in measurable or sensory terms?*

### Hypothesis evaluation
- [ ] Mechanism confirmed
- [ ] Mechanism partially confirmed
- [ ] Mechanism not confirmed
- [ ] Failure mode triggered

*Explain:*

### Outcome label
- [ ] **Dead end** — hypothesis falsified; defect or no improvement; no interesting lead
- [ ] **Variant** — minor refinement; not distinct enough for a new spec; use in production if preferred
- [ ] **Significant** — clear improvement or genuinely new character; brew 2 confirmation batches
- [ ] **Candidate** — genuinely new; no existing spec covers this; open promotion process

---

## Next

*Must specify at minimum: one concrete operator, one target spec slug, and one parameter to change.*
*Example: `substitute(yeast, WY3787 → WY1214) on ale/L5 to test fruity-forward profile without phenol character`*

**Operator:** [e.g. substitute | transpose | add | fix]
**Target spec:** [e.g. ale/L5, dry-hopping/L3]
**Parameter:** [what changes]
**Why:** [one sentence — what does this next step test?]

*If dead end (failure mode triggered):* What should a future experimenter know before attempting this path?
*If abandoned:* Complete the `abandoned_reason` frontmatter field.
