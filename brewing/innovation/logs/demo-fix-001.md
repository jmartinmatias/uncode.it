---
id: demo-fix-001
date: 2025-06-01
brewer: house
layer: 1
operator: fix
base_spec: ale/L5
prior_log: null
batch_id: BRW-2025-001
status: confirmed
sensory_score: 4.3
criteria: [{"text":"OG within 3 points of 1.052","axis":"process-integrity"},{"text":"Overall sensory ≥ 4.0 at 2 weeks","axis":"simplicity-as-mastery"},{"text":"No diacetyl detectable at 4 weeks","axis":"yeast-as-partner"}]
criteria_outcomes: [{"index":0,"met":true},{"index":1,"met":true},{"index":2,"met":true}]
evidence_for: ale/L5
---

# House Pale Ale — Baseline Reference Batch

## Observation

We have been brewing a house pale ale for 18 months but have never documented it systematically. OG, FG, and sensory results vary batch to batch with no baseline to measure against. Before running any substitution or modification experiments, we need a controlled reference batch where everything is fixed and documented precisely.

## Hypothesis

**Mechanism:** By holding every variable constant (grain bill, water chemistry, hop schedule, yeast, process temperatures), we create a reproducible baseline. The fix operator produces not a single beer but a knowledge asset: a documented recipe that can be reproduced or deliberately deviated from.

**Expected delta:** This is the reference point — no delta is expected or desired. The output is a specification, not a new beer.

**Failure mode:** Batch-to-batch variation in OG exceeding ±4 points or sensory score below 3.5 would indicate the process itself is not under control, and the baseline cannot be used as a reference.

---

## Parameters

### Base recipe
| Component | Value |
|---|---|
| Style / family | American Pale Ale |
| OG target | 1.052 |
| FG target | 1.010 |
| IBU target | 38 |
| SRM target | 5 |
| ABV target | 5.5% |
| Batch size | 20L |

### Changes from base (what the operator does)
| Component | Base value | Fixed value | Reason |
|---|---|---|---|
| Yeast | US-05 (various lots) | US-05 lot 2025-04 | Single lot, measured starter |
| Water | Tap (variable) | RO + 80ppm SO4, 50ppm Cl | Fixed profile |
| Mash temp | 65–68°C (inconsistent) | 67°C | Single target, calibrated probe |
| Dry hop timing | "late fermentation" (vague) | 72h at 0°C | Precise |

### Confound controls

All equipment sanitized identically. Grain milled on same day as brewing. Water treated from RO base. Yeast starter prepared 48h ahead, counted before pitch.

---

## Brew Day Plan

- [x] Prepare yeast starter 48h ahead, count cells
- [x] Measure and mill grain same morning
- [x] Heat strike water to 72°C (67°C mash target)
- [x] Mash in at 67°C, hold 60 min
- [x] Collect wort, check pre-boil gravity
- [x] Boil 60 min; add hops per schedule
- [x] Chill to 18°C pitch temperature
- [x] Transfer, oxygenate (30s pure O2), pitch yeast
- [x] Move to fermentation chamber, set to 19°C

---

## Brew Record

### Brew day: 2025-06-01

| Parameter | Target | Actual |
|---|---|---|
| Mash temperature | 67°C | 67.2°C |
| Mash duration | 60 min | 62 min |
| Mash pH | 5.3 | 5.31 |
| Pre-boil volume | 24L | 23.8L |
| Pre-boil gravity | 1.042 | 1.041 |
| Boil duration | 60 min | 60 min |
| Post-boil volume | 21L | 20.9L |
| OG | 1.052 | 1.051 |
| Pitch temperature | 18°C | 18.1°C |
| DO at pitch (ppb) | <100 | 87 |
| Yeast lot | 2025-04 | 2025-04 |

### Fermentation

| Date | Gravity | Temperature | Notes |
|---|---|---|---|
| 2025-06-01 | 1.051 | 19°C | Pitched |
| 2025-06-03 | 1.030 | 19°C | Active fermentation |
| 2025-06-05 | 1.015 | 19°C | Slowing |
| 2025-06-08 | 1.011 | 19°C | Terminal? |
| 2025-06-10 | 1.010 | 19°C | Confirmed terminal |
| 2025-06-12 | — | 0°C | Cold crashed |
| 2025-06-14 | — | 0°C | Dry hop addition |

### Dry-hop / secondary additions

| Date | Addition | Rate | Temperature | Duration |
|---|---|---|---|---|
| 2025-06-14 | Citra pellets | 8g/L | 0°C | 72h |

### Packaging

| Parameter | Target | Actual |
|---|---|---|
| FG | 1.010 | 1.010 |
| Package date | 2025-06-17 | 2025-06-17 |
| CO₂ volumes | 2.5 | 2.5 |
| DO at fill (ppb) | <50 | 43 |
| Volume packaged | 18L | 17.6L |

---

## Result

### Measurements

| Parameter | Value |
|---|---|
| OG (measured) | 1.051 |
| FG (measured) | 1.010 |
| ABV (calculated) | 5.4% |
| IBU (measured or calculated) | 37 |
| SRM (measured or calculated) | 4.8 |
| pH (finished beer) | 4.22 |

### Sensory evaluations

#### At packaging (day 0)
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | 3.5 | Light Citra citrus, clean |
| Aroma character | 4.0 | Grapefruit, light floral |
| Flavor accuracy | 4.0 | Balanced bitterness, clean malt |
| Bitterness | 3.5 | Medium-firm, appropriate |
| Body / mouthfeel | 4.0 | Medium-light, clean finish |
| Finish | 3.5 | Short-medium, dry |
| **Overall** | **3.8** | Clean, needs conditioning |

#### At 2 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | 4.0 | Citra character developed well |
| Aroma character | 4.5 | Grapefruit + tropical, very clean |
| Flavor accuracy | 4.5 | True to target — refreshing and balanced |
| Bitterness | 4.0 | Smooth integration |
| Body / mouthfeel | 4.0 | Medium-light, good carbonation |
| Finish | 4.0 | Dry with slight resinous note |
| **Overall** | **4.2** | Meets target — good baseline |

#### At 4 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | 4.0 | Holding well |
| Aroma character | 4.5 | Still Citra-forward |
| Flavor accuracy | 4.5 | No off-flavors, clean throughout |
| Bitterness | 4.0 | Slightly softer — pleasant |
| Body / mouthfeel | 4.0 | Consistent |
| Finish | 4.0 | Clean, no diacetyl detectable |
| **Overall** | **4.3** | Confirmed stable baseline |

---

## Assessment

### Delta from base

This was the fix operation: no delta intended. All parameters landed within target range. Process was reproducible enough to use as a reference.

### Hypothesis evaluation

- [x] Mechanism confirmed

The fix operator produced a documented, reproducible reference batch. OG 1.051 (target 1.052), FG 1.010, ABV 5.4%, sensory stable at 2 and 4 weeks. No diacetyl. All three success criteria met.

### Outcome label

- [x] **Candidate** — this recipe is now the house pale ale specification. It is the base for all future substitution, transposition, and scale experiments.

---

## Next

**Operator:** substitute
**Target spec:** ale/L5
**Parameter:** yeast strain
**Why:** With a stable reference batch, we can now substitute the yeast while holding everything else fixed. WY1318 is the first candidate — expected to introduce stone-fruit ester character vs the neutral US-05 baseline.
