---
id: demo-fix-002
date: 2025-07-15
brewer: house
layer: 1
operator: fix
base_spec: ale/L5
prior_log: demo-fix-001
batch_id: BRW-2025-002
status: assessed
sensory_score: 4.4
criteria: [{"text":"OG within 3 points of 1.052","axis":"process-integrity"},{"text":"Overall sensory ≥ 4.0 at 2 weeks","axis":"simplicity-as-mastery"},{"text":"No diacetyl detectable at 4 weeks","axis":"yeast-as-partner"}]
criteria_outcomes: [{"index":0,"met":true},{"index":1,"met":true},{"index":2,"met":true}]
evidence_for: ale/L5
---

# House Pale Ale — Confirmation Batch 2

## Observation

demo-fix-001 produced a clean, well-characterised baseline. Before using it as a reference for substitution experiments, we need to confirm it reproduces across batches. One batch is an anecdote; two batches are the beginning of evidence.

## Hypothesis

**Mechanism:** If demo-fix-001 represents a genuinely controlled process, a second identical batch brewed six weeks later should produce a beer within sensory range of the original.

**Expected delta:** Sensory score within ±0.3 of the original (4.3 at 4 weeks). OG within ±3 points.

**Failure mode:** Sensory score below 3.8 or OG deviation of >5 points would indicate the process is not under control and the reference is not yet reliable.

---

## Parameters

### Base recipe

Identical to demo-fix-001. All values fixed at the same specifications.

### Confound controls

Same yeast (US-05 lot 2025-04 remaining stock). Same RO water profile. Grain from same supplier, same lot.

---

## Brew Day Plan

- [x] Prepare yeast starter 48h ahead
- [x] Mill grain same morning
- [x] Heat strike water, mash at 67°C, hold 60 min
- [x] Collect, boil 60 min, add hops per schedule
- [x] Chill to 18°C, oxygenate, pitch
- [x] Ferment at 19°C

---

## Brew Record

### Brew day: 2025-07-15

| Parameter | Target | Actual |
|---|---|---|
| Mash temperature | 67°C | 67.0°C |
| Mash pH | 5.3 | 5.28 |
| Pre-boil gravity | 1.042 | 1.042 |
| OG | 1.052 | 1.052 |
| Pitch temperature | 18°C | 18.0°C |
| DO at pitch (ppb) | <100 | 94 |

### Fermentation

| Date | Gravity | Temperature | Notes |
|---|---|---|---|
| 2025-07-15 | 1.052 | 19°C | Pitched |
| 2025-07-22 | 1.011 | 19°C | Active complete |
| 2025-07-24 | 1.010 | 0°C | Cold crashed |
| 2025-07-26 | — | 0°C | Dry hop 72h |
| 2025-07-29 | — | — | Packaged |

### Packaging

| Parameter | Target | Actual |
|---|---|---|
| FG | 1.010 | 1.010 |
| CO₂ volumes | 2.5 | 2.5 |
| DO at fill (ppb) | <50 | 38 |

---

## Result

### Measurements

| Parameter | Value |
|---|---|
| OG (measured) | 1.052 |
| FG (measured) | 1.010 |
| ABV (calculated) | 5.5% |
| pH (finished beer) | 4.20 |

### Sensory evaluations

#### At 2 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | 4.0 | Citra very consistent with batch 1 |
| Aroma character | 4.5 | Grapefruit + light tropical |
| Flavor accuracy | 4.5 | Cleaner malt bill this time |
| Bitterness | 4.0 | Smooth and integrated |
| Body / mouthfeel | 4.0 | Consistent with batch 1 |
| Finish | 4.5 | Slightly drier, very clean |
| **Overall** | **4.4** | Better than batch 1 — confirms recipe is sound |

#### At 4 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | 4.0 | Holding well |
| Aroma character | 4.5 | Consistent with 2 weeks |
| Finish | 4.5 | No diacetyl, very clean |
| **Overall** | **4.4** | Stable — reference confirmed |

---

## Assessment

### Delta from base

Slightly higher score (4.4 vs 4.3) — within normal batch variation. Process is confirmed reproducible.

### Hypothesis evaluation

- [x] Mechanism confirmed

Two batches, six weeks apart, produced sensory-equivalent results (4.3 and 4.4). Reference spec is valid.

### Outcome label

- [x] **Significant** — reference batch confirmed reproducible. The house pale ale spec (demo-fix-001) is now a valid base for substitution experiments.

---

## Next

**Operator:** substitute
**Target spec:** ale/L5
**Parameter:** yeast strain (US-05 → WY1318)
**Why:** Reference confirmed. First substitution experiment: swap the yeast to explore ester-forward character.
