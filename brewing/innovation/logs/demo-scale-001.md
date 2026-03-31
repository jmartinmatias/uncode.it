---
id: demo-scale-001
date: 2025-04-01
brewer: house
layer: 1
operator: scale
base_spec: ale/L5
prior_log: null
batch_id: BRW-2025-S01
status: closed
sensory_score: 3.8
evidence_for: ale/L5
---

# House Pale Ale — Extended Dry Hop Contact (7 days vs 3 days)

## Observation

The 3-day Citra dry hop at 0°C produces consistent citrus and tropical character. Dry hop contact time is a scale dimension — the question is whether extending from 3 days to 7 days extracts more desirable hop character or begins to extract undesirable compounds (tannins, plant matter, vegetal notes).

## Hypothesis

**Mechanism:** Extended dry hop contact at 0°C continues to extract polyphenols, chlorophylls, and high-molecular-weight compounds from hop matter. Beyond the optimal extraction window, these compounds begin to dominate, producing grassy, plant-like, or astringent notes that mask the desirable terpene and ester contributions extracted in the first 2–3 days.

**Expected delta:** Hop intensity higher at 7 days, but character degraded — grassy/vegetal note present, bitterness perception increased, finish rougher. Overall score lower than the 3-day reference.

**Failure mode:** No significant change from 3-day baseline (which would indicate that 3 days is already at the ceiling of extraction for this hop/temperature combination).

---

## Parameters

### Base recipe

House pale ale (same target as demo-fix-001).

### Changes from base (what the operator does)

| Component | Base value | Experimental value | Reason |
|---|---|---|---|
| Dry hop duration | 3 days at 0°C | 7 days at 0°C | Scale time dimension ×2.3 |

---

## Brew Record

### Brew day: 2025-04-01

Standard brew day — same as reference recipe. All other parameters identical to house pale ale spec.

### Dry-hop

| Date | Addition | Rate | Temperature | Duration |
|---|---|---|---|---|
| 2025-04-12 | Citra pellets | 8g/L | 0°C | 7 days |

---

## Result

### Sensory evaluations

#### At 2 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | 4.5 | Very high hop intensity |
| Aroma character | 3.5 | Citrus present but grassy/vegetal note dominant |
| Flavor accuracy | 3.5 | Off-character — plant matter in mid-palate |
| Bitterness | 3.0 | Rough bitterness, tannin perception elevated |
| Body / mouthfeel | 3.5 | Slightly astringent on finish |
| Finish | 3.0 | Rough, herbal, unpleasant lingering note |
| **Overall** | **3.8** | High intensity but degraded quality |

#### At 4 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | 4.0 | Grassy fading |
| Aroma character | 3.5 | Still present but difficult to enjoy |
| **Overall** | **3.8** | Not improving with age — confirmed off-character |

---

## Assessment

### Delta from base

Increased hop intensity but with dominant grassy/vegetal off-note. Rough tannin bitterness. Finish significantly worse than 3-day reference. Overall score lower despite higher raw intensity.

### Hypothesis evaluation

- [x] Mechanism confirmed — the hypothesis that extended contact extracts undesirable polyphenols was correct.

### Outcome label

- [x] **Variant** — not a dead end. This experiment established the upper bound for dry hop contact on this recipe: **3 days optimal**. Beyond 5 days, tannin and grassy notes dominate. This is now a documented parameter constraint.

---

## Next

This experiment is closed. The finding (3-day optimal contact limit) has been recorded.

**For future experiments:** If exploring higher hop character, increase rate at 3 days (scale quantity dimension) rather than extending time. Scale(dry_hop_rate, ×1.5) on the 3-day contact window would be the next logical experiment.
