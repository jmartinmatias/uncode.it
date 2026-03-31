---
id: demo-add-001
date: 2025-05-10
brewer: house
layer: 1
operator: add
base_spec: ale/L5
prior_log: null
batch_id: BRW-2025-F01
status: abandoned
abandoned_reason: Buckwheat honey added at flameout (80°C) fermented completely dry — FG dropped to 1.006 vs expected 1.010, producing a thin, astringent beer with no detectable honey aroma or sweetness at 2 weeks. All volatile aromatics were destroyed by heat and fermentation. The intervention removed body without adding any of the intended character. Failure mode triggered.
sensory_score: 2.8
---

# House Pale Ale — Flameout Honey Addition

## Observation

The house pale ale is clean and balanced but lacks complexity in the mid-palate. Honey is widely used in commercial brewing to add subtle sweetness and floral character. Adding buckwheat honey at flameout (80°C) would introduce fermentable sugars and, theoretically, preserve some aromatic compounds that survive high heat.

## Hypothesis

**Mechanism:** Buckwheat honey contains ~90% monosaccharides (glucose and fructose) and trace volatile aromatic esters. Added at 80°C flameout, most of the sugars will dissolve and ferment. Some volatile aromatics may partially survive the temperature and carry through into the finished beer as floral/honey character.

**Expected delta:** FG reduction of 2–4 points vs control (additional fermentable sugar). Slight dry, honey-floral note in orthonasal aroma. ABV increase of ~0.2%. No significant change to bitterness or color.

**Failure mode:** Honey ferments completely with no residual aroma. Mouthfeel becomes thin. No honey character detectable at sensory evaluation.

---

## Parameters

### Base recipe

House pale ale (same as demo-fix-001 target recipe).

### Changes from base (what the operator does)

| Component | Base value | Experimental value | Reason |
|---|---|---|---|
| Adjunct | None | 200g buckwheat honey at flameout | Add floral/honey character |

---

## Brew Record

### Brew day: 2025-05-10

| Parameter | Target | Actual |
|---|---|---|
| OG | 1.054 (with honey) | 1.054 |
| Fermentation temperature | 19°C | 19°C |

### Fermentation

| Date | Gravity | Notes |
|---|---|---|
| 2025-05-10 | 1.054 | Pitched US-05 |
| 2025-05-17 | 1.006 | Unexpectedly low — honey fully fermented |

---

## Result

### Sensory evaluations

#### At 2 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | 2.5 | Faint citrus, no honey |
| Aroma character | 2.5 | Flat, nothing distinctive |
| Flavor accuracy | 2.5 | Too dry, thin body |
| Bitterness | 3.0 | Relatively more prominent due to thin body |
| Body / mouthfeel | 2.0 | Noticeably watery vs reference |
| Finish | 3.0 | Dry and slightly astringent |
| **Overall** | **2.8** | Below acceptable threshold |

---

## Assessment

### Delta from base

Negative delta: thinner body, lower FG than expected (1.006 vs 1.010), no honey character at 2 weeks.

### Hypothesis evaluation

- [x] Failure mode triggered

Honey fermented completely. No aromatic contribution survived. Body reduced significantly. The addition worsened the beer without adding the intended character.

### Outcome label

- [x] **Dead end** — hypothesis falsified. Flameout honey addition in this form destroys body without adding character.

---

## Next

**For future experimenters attempting honey character in pale ale:**

If the goal is honey aroma and sweetness, use cold-side honey addition post-primary fermentation (after terminal gravity is reached). At cold-side temperatures, volatile aromatics are preserved and the honey does not ferment. Typical rate: 50–80g/L, added to keg or conditioning tank. This technique (add operator on conditioning step) has not been tried on this recipe and remains an open cell in the Ideas map.

Do not use fermentable honey additions at flameout on a full-strength pale ale — the body destruction outweighs any potential aroma contribution.
