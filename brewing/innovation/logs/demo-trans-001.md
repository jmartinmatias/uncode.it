---
id: demo-trans-001
date: 2025-09-05
brewer: house
layer: 1
operator: transpose
base_spec: ale/L5
prior_log: demo-fix-001
status: hypothesis
criteria: [{"text":"Ester intensity ≤ 2.5/5 (cleaner than US-05 control)","axis":"process-integrity"},{"text":"Attenuation ≥ 74%","axis":"yeast-as-partner"},{"text":"Overall sensory ≥ 3.8 at 3 weeks","axis":"simplicity-as-mastery"}]
---

# House Pale Ale — Cold Fermentation at 12°C (Lager-Adjacent Profile)

## Observation

Several customers have commented that the house pale ale is "too yeasty" in the mid-palate. US-05 at 19°C produces clean fermentation but some residual ester character. Lager brewers suppress this by fermenting at 10–12°C. Can we transpose this cold-fermentation technique — normally used for lager yeasts — to our US-05 house pale ale, to achieve a cleaner, crisper profile without switching to a lager program?

## Hypothesis

**Mechanism:** US-05 fermented at 12°C will produce significantly fewer esters (isoamyl acetate and ethyl acetate) than at 19°C, as ester synthesis is temperature-dependent. The suppression of ester formation should result in a cleaner malt and hop profile, allowing the Citra dry-hop character to come through without yeast interference.

**Expected delta:** Ester intensity 1.5–2.0/5 vs 2.5–3.0 on the 19°C control. Fermentation time extended to 18–21 days (vs 10 days). Body slightly fuller due to less yeast cell activity and slower conditioning. ABV consistent (~5.4–5.5%).

**Failure mode:** Fermentation stalls above 1.020 (US-05 minimum floor not reached at 12°C), or excessive diacetyl is present at 3 weeks (expected to require a diacetyl rest at 19°C for 48h before packaging, which may re-introduce esters and negate the technique).

---

## Parameters

### Base recipe

Identical to demo-fix-001 (house pale ale reference) except fermentation temperature.

### Changes from base (what the operator does)

| Component | Base value | Experimental value | Reason |
|---|---|---|---|
| Fermentation temp | 19°C | 12°C | Transpose cold-lager technique |
| Fermentation time | 10 days | 18–21 days | Slower at lower temperature |
| Diacetyl rest | None | 48h at 19°C before crash | Required at low temp |

### Confound controls

Same US-05 yeast lot as demo-fix-001. Same grain, hops, water. Only temperature changes.

---

## Brew Day Plan

- [ ] Prepare US-05 starter 48h ahead
- [ ] Mill grain same morning
- [ ] Mash at 67°C, 60 min
- [ ] Collect wort, boil 60 min, add hops per schedule
- [ ] Chill to 13°C (1°C above target, will drop)
- [ ] Pitch yeast at 13°C
- [ ] Set fermentation chamber to 12°C
- [ ] Monitor gravity daily from day 7
- [ ] When FG stable, raise to 19°C for 48h diacetyl rest
- [ ] Cold crash to 0°C, dry hop 72h, package

---

## Assessment

*Not yet brewed — brew day scheduled for 2025-09-15.*
