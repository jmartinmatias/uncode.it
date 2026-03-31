---
id: demo-sub-001
date: 2025-08-20
brewer: house
layer: 1
operator: substitute
base_spec: ale/L5
prior_log: demo-fix-002
batch_id: BRW-2025-003
status: brewed
criteria: [{"text":"Ester intensity at 2 weeks ≥ 3.5/5 (fruity but not overwhelming)","axis":"yeast-as-partner"},{"text":"Attenuation ≥ 78%","axis":"process-integrity"},{"text":"Overall sensory ≥ 4.0","axis":"simplicity-as-mastery"}]
---

# House Pale Ale — WY1318 Yeast Substitution for Ester-Forward Profile

## Observation

The reference batch (demo-fix-002) uses US-05, which produces a clean, neutral profile. Customer feedback suggests the house pale ale would benefit from more fruit character. WY1318 (London Ale III) is known for stone-fruit and apricot esters. The question: does the ester contribution improve the overall profile, or does it clash with the Citra dry-hop character?

## Hypothesis

**Mechanism:** WY1318 carries genes for elevated isoamyl acetate and ethyl hexanoate production at 19°C. These esters — banana, apricot, and fruity notes — will complement the citrus character from Citra dry hopping. Net effect: a more complex, layered fruit profile without changing the hop rate.

**Expected delta:** Ester intensity 3.5–4.5/5 (vs 2.5 on US-05 baseline). Attenuation slightly lower (WY1318 typical 71–75% vs US-05 81%). ABV ~5.0–5.2%.

**Failure mode:** Ester character dominates and masks the hop aroma (ester > 4.5), or attenuation falls below 75% and the beer is cloying. Either would indicate a clash with the Citra profile and this substitution would not improve the house ale.

---

## Parameters

### Base recipe

Identical to demo-fix-001/002 (house pale ale reference) except yeast.

### Changes from base (what the operator does)

| Component | Base value | Experimental value | Reason |
|---|---|---|---|
| Yeast | US-05 lot 2025-04 | WY1318 (London Ale III) | Ester profile substitution |
| Fermentation temp | 19°C | 19°C | Held constant |
| Pitch rate | 0.75M cells/mL/°P | 0.75M cells/mL/°P | Held constant |

### Confound controls

All other parameters identical to demo-fix-001. Same grain, same hops (same lot), same water chemistry, same process temperatures.

---

## Brew Day Plan

- [x] Prepare WY1318 starter 48h ahead (same pitch rate as US-05 control)
- [x] Mill grain same morning
- [x] Mash at 67°C, 60 min
- [x] Collect, boil 60 min, add hops per schedule
- [x] Chill to 18°C, oxygenate, pitch WY1318
- [x] Ferment at 19°C

---

## Brew Record

### Brew day: 2025-08-20

| Parameter | Target | Actual |
|---|---|---|
| Mash temperature | 67°C | 67.1°C |
| Mash pH | 5.3 | 5.30 |
| Pre-boil gravity | 1.042 | 1.041 |
| OG | 1.052 | 1.051 |
| Pitch temperature | 18°C | 18.2°C |
| DO at pitch (ppb) | <100 | 91 |
| Yeast | WY1318 | WY1318 lot 08/2025 |

### Fermentation

| Date | Gravity | Temperature | Notes |
|---|---|---|---|
| 2025-08-20 | 1.051 | 19°C | Pitched |
| 2025-08-22 | 1.033 | 19°C | Active, fruity aroma in airlock |
| 2025-08-25 | 1.016 | 19°C | Slowing |
| 2025-08-28 | 1.014 | 19°C | WY1318 characteristically sluggish |
| 2025-09-01 | 1.013 | 19°C | Still dropping |
| 2025-09-04 | 1.013 | 0°C | Cold crashed — FG confirmed |

### Dry-hop

| Date | Addition | Rate | Temperature | Duration |
|---|---|---|---|---|
| 2025-09-06 | Citra pellets | 8g/L | 0°C | 72h |

### Packaging

| Parameter | Target | Actual |
|---|---|---|
| FG | 1.013–1.016 | 1.013 |
| Package date | 2025-09-09 | 2025-09-09 |
| CO₂ volumes | 2.5 | 2.5 |
| Volume packaged | 18L | 17.8L |

---

## Operator Notes

WY1318 took longer than expected — 15 days total vs 10 days for US-05. Attenuated to 74.5%, within the expected range for this strain. Strong fruity esters noticeable throughout fermentation — promising.

---

## Result

*Tasting evaluation pending — batch packaged 2025-09-09, opening for first evaluation at 2 weeks (2025-09-23).*

---

## Assessment

*To be completed after sensory evaluation at 2 weeks.*

---

## Next

*To be determined after assessment.*
