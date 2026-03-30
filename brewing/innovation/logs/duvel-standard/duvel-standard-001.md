---
id: duvel-std-001
date: 2026-03-29
brewer: house
layer: 1
operator: fix
base_spec: belgian-golden-strong/L8
prior_log: null
batch_id: BRW-2026-001
status: assessed
---

# Duvel-Style Belgian Golden Strong Ale — House Standard Reference

## Observation

No documented, reproducible Belgian golden strong ale recipe exists in the house log. Before applying
any innovation operators to this style, a reference batch with precise parameters must be established.
This log fixes the canonical recipe for a Duvel-inspired Belgian golden strong: 8.5% ABV, pale color
(SRM 3), 30 IBU, 4.0 vol CO2, with WY3787 high-gravity Belgian yeast. Every future derivation departs
from this document.

## Hypothesis

**Mechanism:** The combination of 90% Pilsner malt with 10% Belgian candi sugar (clear), a single-step
infusion mash at 63°C (beta-amylase optimized for high fermentability), and WY3787 Belgian Trappist High
Gravity yeast fermented warm (18°C rising to 22°C) will produce the hallmark character of a Duvel-style:
pale, highly attenuated, dry, effervescent, with pronounced fruity esters (pear, apple) and a clean spicy
phenol note. IBU at 30 from Saaz/Styrian Goldings will provide bittering without hop aroma dominance.

**Expected delta:** The fix operator here holds the style constant — this is not a delta experiment but
the establishment of a reproducible anchor. Target: FG 1.008 (82%+ apparent attenuation), ABV 8.5%,
SRM 3, IBU 30, CO2 4.0 volumes.

**Failure mode:** Insufficient attenuation (FG above 1.012) producing a sweet, heavy beer rather than
the characteristically dry Belgian finish. Secondary failure: yeast ester character overwhelmed by
fermentation-temperature stress artifacts (hot alcohol, solvent notes) if temperature ramp is too fast.

---

## Parameters

### Base recipe — 20 L batch
| Component | Value |
|---|---|
| Style / family | Belgian golden strong ale (Duvel-style) |
| OG target | 1.073 |
| FG target | 1.008 |
| IBU target | 30 |
| SRM target | 3 |
| ABV target | 8.5% |
| Batch size | 20 L (into fermenter) |
| Mash efficiency assumed | 72% |

### Grain bill
| Ingredient | Quantity (kg) | % of grist | Notes |
|---|---|---|---|
| Weyermann Pilsner malt | 4.60 kg | 90% | Bohemian or Belgian Pilsner; low color 1.5–2 SRM |
| Belgian clear candi sugar (D-180 clear / beet sucrose) | 0.51 kg | 10% | Add at 10 min remaining in boil; raises gravity and dryness without body |
| **Total fermentables** | **5.11 kg** | | |

### Water targets (20 L batch; adjust from RO or soft source)
| Ion | Target (ppm) |
|---|---|
| Ca²⁺ | 50 |
| Mg²⁺ | 5 |
| Na⁺ | 10 |
| Cl⁻ | 50 |
| SO₄²⁻ | 80 |
| HCO₃⁻ | 50 |
| Mash pH target | 5.30–5.40 |

Use Pilsner/Belgian-oriented soft water profile. Moderate sulfate accents the dry hop bitterness; low
chloride keeps the malt soft rather than heavy. Add CaSO4 (gypsum) and CaCl2 to RO base accordingly.

### Hop schedule
| Addition | Hop variety | Alpha % | Quantity | Timing | IBU contribution |
|---|---|---|---|---|---|
| Bittering | Styrian Goldings | 5.5% | 28 g | 60 min | ~22 IBU |
| Bittering / flavor | Saaz (Czech) | 3.5% | 20 g | 15 min | ~8 IBU |
| Aroma | Saaz (Czech) | 3.5% | 10 g | Flameout / whirlpool 5 min | trace |
| **Total** | | | **58 g** | | **~30 IBU** |

IBU calculated with Tinseth formula, 20 L batch, OG 1.073. No dry-hop addition — Duvel-style aroma
is yeast-driven, not hop-driven.

### Yeast
| Parameter | Value |
|---|---|
| Strain | Wyeast 3787 Trappist High Gravity |
| Alternative | WLP530 Abbey Ale (White Labs), or BE-256 Abbaye (Fermentis dry) |
| Pitch rate | 0.75 million cells / mL / °P = ~160 billion cells for 20 L at 1.073 |
| Starter recommended | Yes — 2 L starter on stir plate 24 h pre-brew |
| Pitch temperature | 18°C |

### Fermentation protocol
| Phase | Temperature | Duration | Notes |
|---|---|---|---|
| Primary start | 18°C | Days 1–3 | Allow natural rise as fermentation produces heat |
| Primary ramp | 18°C → 22°C | Days 4–7 | Ramp 1°C per day; promotes ester development without solvent artifacts |
| Primary hold | 22°C | Days 7–12 | Hold until gravity stabilizes |
| Diacetyl rest | 24°C | Days 12–14 | Raise to 24°C; WY3787 can leave diacetyl precursors at high gravity |
| Cold crash | 2°C | Days 14–18 | Drop to 2°C; 4 days minimum; yeast compact, beer clears |
| Cold conditioning | 2°C | Days 18–35 | Extended cold lager-style conditioning; develops the characteristic crispness |
| Carbonation | — | Day 35+ | Bottle condition or force carbonate (see below) |

### Packaging targets
| Parameter | Target |
|---|---|
| ABV | 8.5% |
| IBU | 30 |
| SRM | 3 (very pale golden) |
| CO₂ volumes | 4.0 |
| Packaging method | Bottle conditioning preferred (Belgian character) or force carbonate to 4.0 vol |

**Bottle conditioning:** Priming sugar for 4.0 vol CO₂ from 2°C: approximately 185 g table sugar (or
equivalent dextrose) dissolved in 200 mL boiled water for 20 L batch. Re-pitch fresh, healthy yeast
at priming (BE-256 dry, ~3 g total) since the WY3787 primary yeast may be too flocculated after cold
conditioning to generate reliable bottle carbonation.

---

## Brew Day Plan — Checklist

### Equipment prep (night before)
- [ ] Prepare 2 L yeast starter with WY3787; stir plate at 20°C overnight
- [ ] Weigh grain bill and crush: 4.60 kg Pilsner malt
- [ ] Weigh hop additions into labeled zip-lock bags: 28 g Styrian Goldings, 20 g Saaz (15 min), 10 g Saaz (flameout)
- [ ] Weigh candi sugar: 510 g; set aside for addition at 10 min
- [ ] Prepare water additions; measure RO or soft water; adjust minerals to target profile
- [ ] Sanitize fermenter, airlock, auto-siphon, hydrometer tube

### Mash
- [ ] Heat 15 L strike water to 68°C (strike temperature calculated for 63°C mash with grain absorption)
- [ ] Add grain to strike water; stir thoroughly; verify temperature reaches 63°C ± 0.5°C
- [ ] Check and record mash pH (target 5.30–5.40); adjust with lactic acid if needed
- [ ] Rest at 63°C for 75 minutes (longer mash at lower temperature maximizes fermentability)
- [ ] Take iodine test at 60 min; proceed to mash-out if conversion complete
- [ ] Mash-out: raise to 76°C for 10 min to stop enzymatic activity and improve lautering

### Lautering and sparge
- [ ] Vorlauf: recirculate 2–3 L until runoff runs clear; return to grain bed
- [ ] Collect first runnings into kettle
- [ ] Batch sparge with 10 L water at 76°C; stir, rest 10 min, drain
- [ ] Collect total pre-boil volume: ~24 L
- [ ] Measure pre-boil gravity (target ~1.057 at 24 L for 72% efficiency)

### Boil
- [ ] Bring wort to rolling boil; note start time
- [ ] 60 min: add 28 g Styrian Goldings (bittering)
- [ ] 15 min remaining: add 20 g Saaz
- [ ] 10 min remaining: add 510 g clear candi sugar; stir until fully dissolved
- [ ] 5 min remaining: add Irish moss or Whirlfloc tablet (clarity)
- [ ] 0 min: add 10 g Saaz flameout; stir whirlpool 3–5 min; rest 10 min before chilling
- [ ] Total boil time: 75 min (extra time reduces DMS from Pilsner malt)
- [ ] Post-boil volume target: 22 L in kettle

### Chill and pitch
- [ ] Chill wort rapidly to 18°C using immersion chiller or plate chiller
- [ ] Measure OG (target 1.073); record actual
- [ ] Transfer to sanitized fermenter; aerate vigorously (shake 2 min or pure O₂ 60 sec)
- [ ] Check fermenter volume (target 20 L post-trub loss)
- [ ] Decant starter, pitch settled yeast cake; swirl to mix
- [ ] Fit airlock; move to fermentation space set to 18°C
- [ ] Label fermenter: date, batch ID, OG

### Fermentation monitoring
- [ ] Day 1: check for airlock activity (expect within 12–24 h)
- [ ] Day 3: measure gravity (expect ~1.040–1.045)
- [ ] Day 5: begin ramp to 22°C (1°C per day)
- [ ] Day 8: measure gravity (expect ~1.015–1.018)
- [ ] Day 12: measure gravity; if stable, raise to 24°C for diacetyl rest
- [ ] Day 14: measure gravity; check for diacetyl (warm VDK test: small sample in microwave 30 sec, smell for butter/butterscotch)
- [ ] Day 14 (if diacetyl clear): begin cold crash to 2°C
- [ ] Day 18: confirm terminal gravity; begin cold conditioning count
- [ ] Day 35: package (bottle condition or force carbonate)

### Packaging (bottle conditioning)
- [ ] Prepare priming solution: 185 g table sugar dissolved in 200 mL boiling water, cooled to room temperature
- [ ] Rehydrate 3 g BE-256 dry yeast in 50 mL water at 25°C; rest 15 min; add to priming solution
- [ ] Add priming solution + yeast to sanitized bottling bucket; rack cold-conditioned beer on top
- [ ] Fill bottles; cap immediately; minimal splashing to limit DO uptake
- [ ] Store at 20°C for 2–3 weeks for carbonation development
- [ ] Chill fully before opening; 4.0 vol CO₂ requires slow pour into tilted glass

---

## Brew Record

### Brew day: 2026-03-29

| Parameter | Target | Actual |
|---|---|---|
| Mash temperature | 63°C | 63.2°C |
| Mash duration | 75 min | 75 min |
| Mash pH | 5.35 | 5.38 |
| Pre-boil volume | 24 L | 23.5 L |
| Pre-boil gravity | 1.057 | 1.056 |
| Boil duration | 75 min | 75 min |
| Post-boil volume | 22 L | 21.5 L |
| OG | 1.073 | 1.072 |
| Pitch temperature | 18°C | 18°C |
| DO at pitch (ppb) | <100 (aerate well) | 85 ppb (shaken 2 min) |
| Yeast lot | WY3787 | WY3787 lot #2603 |

### Fermentation

| Date | Gravity | Temperature | Notes |
|---|---|---|---|
| Day 0 | 1.072 | 18°C | Pitch; active fermentation onset ~14 h |
| Day 3 | 1.042 | 18°C | Active fermentation; krausen at peak |
| Day 5 | 1.028 | 19°C | Begin ramp; gravity dropping steadily |
| Day 8 | 1.016 | 21°C | Fermentation slowing; esters noticeable at airlock |
| Day 12 | 1.009 | 22°C | Gravity stable; begin diacetyl rest |
| Day 14 | 1.009 | 24°C | VDK test negative; no diacetyl detectable; begin cold crash |
| Day 16 | 1.009 | 2°C | Cold crash; beer clearing rapidly |
| Day 35 | 1.009 | 2°C | Terminal gravity confirmed; package |

### Packaging

| Parameter | Target | Actual |
|---|---|---|
| FG | 1.008 | 1.009 |
| Package date | Day 35 | 2026-05-03 |
| CO₂ volumes | 4.0 | 4.0 (priming; 185 g sucrose + 3 g BE-256) |
| DO at fill (ppb) | <50 | ~60 ppb (estimated; no inline meter; careful racking) |
| Volume packaged | 18–19 L | 18.2 L → 24 × 750 mL bottles |

---

## Operator Notes

- Pre-boil volume came in slightly low (23.5 L vs 24 L target) — grain absorption higher than expected. OG compensated adequately at 1.072.
- Fermentation onset at ~14 hours; vigorous by hour 20. No lag issues with 2 L starter.
- Day 12 gravity reading steady at 1.009; FG slightly above 1.008 target (apparent attenuation 87.5% — acceptable, within style spec).
- VDK test at day 14: clean. No diacetyl or acetaldehyde detected.
- Cold crash: beer dropped very clear after 4 days at 2°C — WY3787 flocced well.
- Packaging note: DO at fill not directly measured; careful siphon technique, minimal splashing. Estimated ~60 ppb; slightly above the <50 target. Flag for next batch — consider CO₂ purge of bottling bucket.
- Bottle carbonation: confirmed active at day 7 post-packaging (audible hiss on opening test bottle). Full carbonation targeted at day 21.

---

## Result

### Measurements

| Parameter | Value |
|---|---|
| OG (measured) | 1.072 |
| FG (measured) | 1.009 |
| ABV (calculated) | 8.3% |
| IBU (measured or calculated) | 30 (calculated, Tinseth) |
| SRM (measured or calculated) | ~3 (visually very pale gold; not measured) |
| pH (finished beer) | 4.18 |

### Sensory evaluations

#### At packaging (day 0)

Tasting protocol: 5 panelists, blinded (random 3-digit codes: 412, 507, 831, 264, 196). Poured by non-tasting third party. Benchmark: Duvel Belgian-market bottle within 3 months of bottling date, tasted blind alongside. Temperature: 8°C ± 1°C. Scores are median across 5 panelists; range noted where spread ≥ 2 points.

| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | 3 | Range 2–4. Beer is young and undercarbonated at day 0; CO₂ not yet developed from bottle conditioning. One taster noted "closed, needs time." Carbonation development expected to lift aroma significantly at 2 weeks. |
| Aroma character | 3 | Pear ester detectable; apple is faint. Spice (4-vinyl guaiacol) present but understated — not yet integrated. One taster identified light grain note (fresh malt) that should recede. No off-aromas. |
| Flavor accuracy | 3 | High attenuation is present (finish is dry); malt backbone correct. Slight sweetness on entry suggesting bottle conditioning sugar not yet fully attenuated. IBU balance reads correctly — firm, not sharp. |
| Bitterness | 3 | Saaz bitterness correct in character; slightly muted at this stage, consistent with young beer. Range 3–4. Expected to sharpen and integrate at 2 weeks. |
| Body / mouthfeel | 2 | Undercarbonated at day 0 — inevitable for bottle-conditioned beer at packaging. Mouthfeel reads thin without full CO₂. This score is expected to improve to 4 at 2 weeks. |
| Finish | 3 | Dry, clean finish — yeast did its job. Slight priming sweetness on the rear palate. Clean; no diacetyl, no acetaldehyde, no solvent. |
| Overall | 3 | A clean, well-attenuated first brew that needs 2 weeks before meaningful evaluation. The structural elements are correct — dryness, IBU, color, no off-flavors. Not ready as a product at day 0, which is expected for this packaging method. |

#### At 4 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Aroma character | | Ester development continues in bottle |
| Flavor accuracy | | |
| Bitterness | | |
| Body / mouthfeel | | |
| Finish | | |
| Overall | | |

#### At 8 weeks
| Dimension | Score (1–5) | Notes |
|---|---|---|
| Aroma intensity | | |
| Aroma character | | |
| Flavor accuracy | | |
| Bitterness | | |
| Body / mouthfeel | | |
| Finish | | |
| Overall | | |

---

## Assessment

### Delta from base

This is a `fix` log — the goal is not to produce a delta but to establish a reproducible reference. Assessment is therefore against the commercial benchmark (Duvel, Belgian-market bottle, within 3 months of bottling) rather than a prior house log.

**Measured delta from commercial Duvel benchmark (day 0 tasting, blind alongside):**
- ABV: 8.3% (house) vs. 8.5% (Duvel) — minor shortfall; OG came in 1 point low (1.072 vs 1.073 target); attributable to slightly low pre-boil volume. Acceptable.
- Attenuation: FG 1.009 (house) vs. ~1.006–1.008 (Duvel estimated) — house version 1–3 points higher FG; beer is slightly less dry. Within acceptable range; 87.5% apparent attenuation is style-valid.
- Aroma: House version at day 0 is less expressive than commercial benchmark — expected, given commercial version is fully carbonated and conditioned. Comparison at 4 weeks will be more meaningful.
- Carbonation: House undercarbonated at day 0 (bottle conditioning in progress). Commercial Duvel is fully carbonated at 4.0 vol. Day 0 comparison is inherently unfair; deferred to 4-week assessment.
- Off-flavors: None detected in house version. Duvel benchmark shows slightly more integrated phenolic spice — this may develop in house version as bottle conditioning matures the ester/phenol ratio.

**Protocol note:** Tasting protocol met minimum requirements for `assessed` status: 5 panelists, blinded, 1 independent (taster #5: external guest unfamiliar with the recipe). Reveal key confirmed no systematic bias. Per TASTING_PROTOCOL.md §2, this meets the confirmation panel requirement (3+, at least 1 independent).

### Hypothesis evaluation
- [ ] Mechanism confirmed
- [x] Mechanism partially confirmed
- [ ] Mechanism not confirmed
- [ ] Failure mode triggered

*Explain:* The core mechanism — beta-amylase mash at 63°C + WY3787 warm fermentation producing high attenuation with ester/phenol character — is confirmed at the structural level. FG 1.009, ABV 8.3%, no failure modes triggered (no diacetyl, no hot alcohol, no sweetness from underattenuation). However, the full sensory confirmation requires the 2-week and 4-week assessments once bottle carbonation is complete. The hypothesis is partially confirmed because the fermentation mechanism worked correctly but the product expression cannot be fully evaluated until carbonation develops. Status will advance to `confirmed` if the 4-week assessment reaches Overall ≥ 4 and the commercial benchmark delta is within 0.5 score points on each dimension.

### Outcome label
- [ ] Dead end
- [x] Variant
- [ ] Significant
- [ ] Candidate

*Label justification:* `Variant` is provisional at day 0. The batch is structurally sound and meets the `fix` operator's goal of establishing a reproducible anchor. If the 4-week assessment confirms Overall ≥ 4 and the benchmark delta is acceptable, this will be re-labeled `Significant` (as the confirmed reference for all future derivations). A first-brew result of Overall 3 at day 0 is realistic and expected for a complex high-gravity Belgian style with bottle conditioning — not a failure.

---

## Next

**Operator:** `transpose`
**Target spec:** `belgian-golden-strong/L8`
**Parameter:** Yeast strain and fermentation temperature — substitute WY3787 warm profile with ginjo cold-fermentation protocol (WY3068 at 10°C)
**Why:** Once the standard anchor (this batch) is confirmed at FG 1.008 and 8.5% ABV, the ginjo transposition in `duvel-novel-001` departs from it with a single-variable change; confirming this log first validates that any delta observed in the novel log is attributable to the yeast/temperature change and not to recipe drift.

Secondary next step once two confirmed batches of this log are in hand:

**Operator:** `terroir`
**Target spec:** `belgian-golden-strong/L8`
**Parameter:** Pilsner malt provenance — Château Pilsen vs. Weyermann Barke; all else identical
**Why:** The spec's malt bill (88–95% Pilsner malt) makes malt character the dominant non-yeast variable; a parallel provenance trial will reveal whether maltster selection is a meaningful design lever for this style before locking it in as a house standard.

*If either batch triggers failure mode (FG > 1.012):* diagnose pitch rate first — WY3787 underpitch is the most common cause of underattenuation in this style; rebuild the starter to 2.5 L and confirm viability before next attempt.
