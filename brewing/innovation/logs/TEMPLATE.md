---
id: [prefix-nnn]
date: [YYYY-MM-DD]
brewer: [name]
layer: [1 | 2 | 3 | 4]
operator: [operator name(s), e.g. fix | substitute ∘ scale]
base_spec: [spec slug(s), e.g. ale/L5, dry-hopping/L3]
prior_log: [id of prior derivation record this builds on, or null]
status: [hypothesis | brewed | assessed | confirmed | closed]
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

*If continuing this thread: what should the next batch change? Be specific.*

*If dead end: what would a future experimenter need to know?*

*If significant/candidate: confirmation batch parameters.*
