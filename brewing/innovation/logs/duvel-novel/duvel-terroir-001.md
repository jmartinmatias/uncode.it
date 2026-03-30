---
id: duvel-terroir-001
date: 2026-03-29
brewer: house
layer: 1
operator: terroir
base_spec: belgian-golden-strong/L8
prior_log: duvel-std-001
batch_id: BRW-2026-003
status: hypothesis
---

# Pilsner Malt Provenance Trial — Château Pilsen vs. Weyermann Barke in Belgian Golden Strong

## Observation

The `belgian-golden-strong/L8` spec mandates 88–95% Pilsner malt and explicitly names Pilsner malt
character as the dominant non-yeast variable — the "clean malt platform" is described as
non-negotiable. Yet the spec (and `duvel-std-001`) specify only the grain variety, not the maltster.
In practice, two Pilsner malts of identical variety, color, and declared protein content behave
differently in the mash, the boil, and the glass. Château Malting's Château Pilsen 2RS (Belgium) and
Weyermann's Barke Pilsner (Germany) are both high-quality floor-malted or drum-malted Pilsner malts
marketed at the premium end of the category — same variety, same nominal specification, different
maltster, different production method, and different growing region. The `terroir` operator names this
as a first-class experimental variable and tests whether the choice of maltster is a meaningful design
lever for the Belgian golden strong house standard.

## Hypothesis

**Mechanism:** `terroir(grain: Pilsner malt, provenance_variable: maltster)` — Château Pilsen 2RS
(Belgian floor-malted; high enzymatic activity; noted for soft, bread-like sweetness and low DMS
precursor load) vs. Weyermann Barke Pilsner (German drum-malted heritage barley; elevated FAN content;
notable for richer malt depth, slightly higher protein, more complex malt character in finished beer).

Floor malting (Château) produces lower homogeneity of modification than drum malting (Weyermann Barke)
but with a different enzymatic profile: floor-malted malt tends toward higher beta-glucan content and
softer, more diffuse malt character. Drum-malted premium malt (Barke) provides a more uniform base but
with character from the Barke landrace barley variety, which has a higher proportion of beta-glucan and
a noted contribution of a "grainy-sweet" depth that carries through fermentation into the finished beer.
In a high-Pilsner-malt Belgian golden strong (88–95% malt), these differences — typically diluted in
multi-malt grists — are exposed at full scale.

**Expected delta:**

- **Château Pilsen vessel:** Softer, lighter malt backbone; cleaner finish; slightly lower pre-boil
  clarity due to beta-glucan; the yeast and hop character may read as more dominant because the malt
  recedes; expected SRM identical (~3) but with less perceived malt depth
- **Weyermann Barke vessel:** More perceptible malt sweetness at mid-palate even with identical FG
  (the difference is character, not residual gravity); slightly firmer mouthfeel from Barke barley's
  higher beta-glucan and lipid profile; the "grain platform" is more present in the finished beer;
  ester character from WY3787 reads against a richer base

**Specific sensory prediction:** At 4 weeks bottle conditioning, a blind triangle test with experienced
tasters should correctly identify the two beers in at least 6 of 8 trials. The difference is expected
to be most perceptible at mid-palate and finish — not in aroma — because malt character in a Belgian
golden strong is primarily a mouthfeel and palate-sweetness variable, suppressed in aroma by the
yeast's ester output.

**Failure mode:** Both beers taste identical within normal panel variation (< 50% correct identification
in triangle test). This result would indicate that at house-scale (10 L batch), process variability
(mash temperature fluctuations, small wort volumes, handling differences) swamps the maltster signal.
Secondary failure: one vessel achieves clearly better attenuation than the other due to enzymatic
activity differences, confounding the sensory result with a gravity difference rather than a malt
character difference.

---

## Parameters

### Base recipe
| Component | Value |
|---|---|
| Style / family | Belgian golden strong ale (Duvel-style) |
| OG target | 1.072 (L8 spec midpoint; Duvel reference) |
| FG target | 1.008 (L8 spec; Duvel reference) |
| IBU target | 30 (L8 spec midpoint: 25–35) |
| SRM target | 3 (L8 spec range: 2–4) |
| ABV target | 8.5% (L8 spec: 8.0–9.5%; Duvel reference: 8.5%) |
| Batch size | 2 × 10 L (parallel vessels from single mash; split post-sparge) |
| CO₂ volumes | 4.0 (L8 spec: 3.8–4.5) |

### Changes from base (what the operator does)

Base values from `belgian-golden-strong/L8` spec. Both vessels: identical everything except malt source.

| Component | Base value (L8 / `duvel-std-001`) | Vessel A (Château) | Vessel B (Weyermann Barke) | Reason |
|---|---|---|---|---|
| Pilsner malt source | Weyermann Pilsner (std-001 default) | Château Pilsen 2RS (Belgium, floor-malted) | Weyermann Barke Pilsner (Germany, drum-malted, Barke landrace) | Provenance variable under test |
| Pilsner malt quantity | 4.60 kg / 20 L → 2.30 kg / 10 L | 2.30 kg Château Pilsen 2RS | 2.30 kg Weyermann Barke Pilsner | Scaled 1:1 from std-001 |
| Clear candi sugar | 0.51 kg / 20 L → 0.26 kg / 10 L | 0.26 kg | 0.26 kg | Identical; not the variable |
| Hop schedule | Same as std-001 (scaled 50%) | Styrian Goldings 14 g / Saaz 10 g / Saaz 5 g | Same | Identical; not the variable |
| Yeast strain | WY3787 Trappist High Gravity | WY3787 (single starter, split) | WY3787 (same starter, split) | Identical; pitch from one starter to control for viability/generation |
| Fermentation protocol | 18°C → 22°C ramp (L8 spec) | Standard per std-001 | Standard per std-001 | Identical |
| Water profile | Soft / Belgian-oriented (std-001) | Identical mineral additions | Identical mineral additions | Identical |

### Confound controls
- Single brew day; single mash vessel; single boil; wort split post-boil before pitching
- Both vessels filled from the same kettle at the same time; no sequential transfer that would produce
  temperature or oxidation differences between vessels
- Hop additions, candi sugar, and water profile are identical; only the malt source differs
- Single WY3787 starter (3 L) split equally between vessels after decanting — same cell count, same
  generation, same viability for both ferments
- Fermentation chamber set to single temperature; both vessels side by side; no temperature gradient
- If pre-boil gravity differs between vessels (possible if enzymatic activity differs), record but do
  not correct — enzymatic activity is part of the maltster's character and is a legitimate provenance
  variable; adjust strike water only to correct for grist absorption differences, not efficiency
- Triangle test panel (minimum 6 tasters) at 4 weeks and 8 weeks

---

## Brew Day Plan

### Equipment prep (2 days before)
- [ ] Prepare WY3787 starter: 3 L at 20°C on stir plate for 48 h; single starter to be split between vessels
- [ ] Confirm malt sources: weigh out 2.30 kg Château Pilsen 2RS (Vessel A) and 2.30 kg Weyermann Barke Pilsner (Vessel B) separately; keep labeled and separate until mash-in
- [ ] Weigh hop additions (scaled for 2 × 10 L / single 20 L mash then split): Styrian Goldings 28 g, Saaz 20 g (15 min), Saaz 10 g (flameout)
- [ ] Weigh clear candi sugar: 510 g total (for full 20 L pre-split)
- [ ] Prepare water additions; measure soft water; adjust minerals to std-001 profile
- [ ] Sanitize two 10 L fermenters, airlocks, racking cane; label Vessel A (Château Pilsen) and Vessel B (Weyermann Barke)

### Critical decision: sequential mash or parallel mash
*This batch uses a sequential mash of each malt separately to prevent cross-contamination of maltster sources; the two worts are boiled together (combined kettle), reducing the variable to the malt's enzymatic and flavor contribution before boil rather than the finished beer — OR the two malts are mashed separately and boiled separately to produce genuinely independent terroir worts. The recommended approach is the latter: two independent 10 L mashes and boils on the same day, back-to-back, with identical process parameters.*

**Selected approach: two independent 10 L mashes (sequential, same brew day)**

### Mash A — Château Pilsen 2RS
- [ ] Heat 7.5 L strike water to 68°C; mash in 2.30 kg Château Pilsen; verify 63°C ± 0.5°C
- [ ] Check and record mash pH (target 5.30–5.40); note pH before adjustment — Château tends slightly acidic
- [ ] Rest 75 min at 63°C; iodine test at 60 min
- [ ] Record pre-boil gravity (target ~1.057); note any clarity difference vs. Vessel B
- [ ] Mash-out at 76°C for 10 min; vorlauf; batch sparge 5 L at 76°C; collect ~12 L
- [ ] Transfer to Vessel A kettle; note volume and gravity

### Mash B — Weyermann Barke Pilsner
- [ ] Repeat identical procedure with 2.30 kg Weyermann Barke Pilsner
- [ ] Check and record mash pH; note any difference from Vessel A pre-boil pH
- [ ] Record pre-boil gravity; compare to Vessel A — if > 3 points different, log and continue (do not correct)
- [ ] Transfer to Vessel B kettle

### Boil A and Boil B (run in parallel if equipment allows; sequential if not)
- [ ] Each kettle: 75 min boil with identical hop schedule
  - 60 min: 14 g Styrian Goldings
  - 15 min: 10 g Saaz
  - 10 min: 255 g clear candi sugar (half of total)
  - 5 min: Irish moss / Whirlfloc tablet
  - Flameout: 5 g Saaz; whirlpool 5 min; rest 10 min
- [ ] Measure OG both kettles (target 1.072); record actuals

### Chill and pitch
- [ ] Chill both worts to 18°C; chill Vessel A first (will cool slightly faster or slower depending on protein load from malt — note and record)
- [ ] Transfer Vessel A wort to sanitized 10 L fermenter; aerate vigorously (shake 2 min)
- [ ] Transfer Vessel B wort to sanitized 10 L fermenter; aerate vigorously
- [ ] Decant WY3787 starter; split settled yeast cake equally (by volume) between both fermenters; swirl each to mix
- [ ] Fit airlocks; label with vessel ID, maltster, date, OG
- [ ] Move both vessels to fermentation chamber at 18°C

### Fermentation monitoring (standard protocol per std-001 L8 spec)
- [ ] Day 1: confirm airlock activity both vessels; note any lag difference
- [ ] Day 3: gravity samples both (expect 1.040–1.045)
- [ ] Day 5: begin ramp to 22°C (1°C/day)
- [ ] Day 8: gravity (expect 1.015–1.018)
- [ ] Day 12: check for terminal gravity; note any difference in attenuation between vessels
- [ ] Day 12–14: diacetyl rest at 24°C both vessels (2 days)
- [ ] Day 14: VDK test both vessels; cold crash to 2°C when clear
- [ ] Day 18: confirm terminal FG both vessels; begin cold conditioning
- [ ] Day 35: package (bottle condition both vessels for direct parallel comparison)

### Packaging (bottle condition — parallel)
- [ ] Priming: 92 g table sugar per vessel dissolved in 100 mL boiling water (scaled for 10 L; targets 4.0 vol CO₂ from 2°C)
- [ ] Rehydrate 1.5 g BE-256 per vessel (total 3 g); add to priming solution
- [ ] Bottle both vessels on same day from same bottle lot; minimize any process difference
- [ ] Label bottles clearly: A (Château Pilsen) and B (Weyermann Barke); matching lot numbers
- [ ] Store at 20°C for 3 weeks before evaluation; then refrigerate

---

## Brew Record

### Brew day: [YYYY-MM-DD]

| Parameter | Target | Vessel A Actual (Château) | Vessel B Actual (Weyermann Barke) |
|---|---|---|---|
| Mash temperature | 63°C | | |
| Mash duration | 75 min | | |
| Mash pH | 5.30–5.40 | | |
| Pre-boil volume | 12 L per vessel | | |
| Pre-boil gravity | 1.057 | | |
| Boil duration | 75 min | | |
| Post-boil volume | 11 L per vessel | | |
| OG | 1.072 | | |
| Pitch temperature | 18°C | | |
| DO at pitch (ppb) | <100 | | |
| Yeast lot | WY3787 (split) | | |

### Fermentation

| Date | Gravity A | Gravity B | Temperature | Notes |
|---|---|---|---|---|
| Day 0 | 1.072 | 1.072 | 18°C | Pitch |
| Day 3 | | | 18°C | |
| Day 5 | | | 19°C | Begin ramp |
| Day 8 | | | 21°C | |
| Day 12 | | | 22°C | Check diacetyl |
| Day 14 | | | 24°C | Diacetyl rest |
| Day 16 | | | 2°C | Cold crash |
| Day 35 | | | 2°C | Terminal; package |

### Packaging

| Parameter | Target | Vessel A Actual | Vessel B Actual |
|---|---|---|---|
| FG | 1.008 | | |
| Package date | Day 35 | | |
| CO₂ volumes | 4.0 | | |
| DO at fill (ppb) | <50 | | |
| Volume packaged | 9–9.5 L per vessel | | |

---

## Operator Notes

*Record inline observations here. Key things to watch:*
- *Pre-boil clarity difference between vessels — Château Pilsen is floor-malted and may show more haze before finings; note at first wort collection*
- *Pre-boil gravity difference — if Barke achieves higher efficiency (higher enzymatic activity), log but do not correct; the efficiency delta is part of the maltster's character*
- *Fermentation onset: any lag difference between vessels from the same yeast starter split indicates malt-derived nutrient (FAN/zinc) differences*
- *Gravity at Day 12: if one vessel lags the other by > 5 gravity points, suspect enzymatic or nutrient difference from malt*

---

## Result

### Measurements

| Parameter | Vessel A (Château Pilsen) | Vessel B (Weyermann Barke) |
|---|---|---|
| OG (measured) | | |
| FG (measured) | | |
| ABV (calculated) | | |
| IBU (calculated) | 30 | 30 |
| SRM (measured or calculated) | | |
| pH (finished beer) | | |
| Pre-boil gravity | | |

### Triangle test results

| Evaluation date | Tasters | Correct identifications | Significance (p < 0.05?) |
|---|---|---|---|
| 4 weeks | | | |
| 8 weeks | | | |

### Sensory evaluations

#### At packaging (day 0)
| Dimension | Vessel A Score (1–5) | Notes A | Vessel B Score (1–5) | Notes B |
|---|---|---|---|---|
| Aroma intensity | | | | |
| Aroma character | | Expect: similar esters (same yeast); note any malt-derived grain quality difference | | |
| Malt character (mid-palate) | | Hypothesis: softer/lighter | | Hypothesis: richer/grainier |
| Bitterness | | | | |
| Body / mouthfeel | | | | |
| Finish | | | | |
| Overall | | | | |

#### At 4 weeks
| Dimension | Vessel A Score (1–5) | Notes A | Vessel B Score (1–5) | Notes B |
|---|---|---|---|---|
| Aroma intensity | | | | |
| Aroma character | | | | |
| Malt character (mid-palate) | | | | |
| Bitterness | | | | |
| Body / mouthfeel | | | | |
| Finish | | | | |
| Overall | | | | |

#### At 8 weeks
| Dimension | Vessel A Score (1–5) | Notes A | Vessel B Score (1–5) | Notes B |
|---|---|---|---|---|
| Aroma intensity | | | | |
| Aroma character | | | | |
| Malt character (mid-palate) | | | | |
| Bitterness | | | | |
| Body / mouthfeel | | | | |
| Finish | | | | |
| Overall | | | | |

---

## Assessment

### Delta from base
*To be completed after tasting. Key questions:*
- *Is there a perceptible malt character difference at mid-palate or finish?*
- *Does the triangle test produce significant differentiation (≥ 6/8 correct)?*
- *Does the FG or attenuation differ between vessels, and if so does it affect the sensory result?*
- *Is the difference (if found) consistent between 4 and 8 weeks, or does it fade or develop over time?*

### Hypothesis evaluation
- [ ] Mechanism confirmed
- [ ] Mechanism partially confirmed
- [ ] Mechanism not confirmed
- [ ] Failure mode triggered

*Explain:*

### Outcome label
- [ ] **Dead end** — no perceptible difference; malt provenance is not a meaningful variable at house scale for this style; recommend locking in Weyermann Pilsner as default based on availability
- [ ] **Variant** — detectable difference but below threshold for design significance; inform procurement preference, not recipe specification
- [ ] **Significant** — perceptible and consistent difference across tasters; justifies specifying maltster as a recipe parameter in the house standard; update `duvel-std-001` grain bill accordingly
- [ ] **Candidate** — one provenance produces a genuinely distinct sensory profile that opens a new character not covered by L8 spec; consider a separate spec derivation

---

## Next

**Operator:** `substitute`
**Target spec:** `belgian-golden-strong/L8`
**Parameter:** Pilsner malt source — replace Weyermann default with winning maltster from this trial
**Why:** If one maltster produces a perceptibly better match to the L8 spec's intended character (dry, clean malt platform, pilsner-adjacency visual), that maltster should be locked into `duvel-std-001` as the default; the `substitute` operator formalizes the provenance choice and closes this open variable.

**Secondary path (if both perform well but differ in character):**

**Operator:** `terroir`
**Target spec:** `belgian-golden-strong/L8`
**Parameter:** Expand the provenance grid — add Best Malz Pilsner (Germany, spring barley) and Viking Pilsner Malt (Finland, Scandinavian barley) as third and fourth data points
**Why:** Two maltsters is a binary choice; four maltsters maps the design space and allows the house to identify where on the malt character spectrum the L8 spec is best served; a four-way provenance map becomes a permanent reference for house procurement.

**If failure mode triggered (no difference detected):**
*Note for future experimenters: malt provenance at 10 L batch scale may be indistinguishable in this style; consider testing at 50 L scale where process variability is proportionally smaller relative to batch volume, or test with floor-malted heritage barley varieties (Thomas Fawcett Maris Otter Pilsner) where the provenance signal is stronger than between premium drum-malted continental Pilsner malts.*
